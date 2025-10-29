from django.utils import timezone
from django.shortcuts import redirect, render,  get_object_or_404
from django.urls.exceptions import Http404
from django.views.generic import ListView, DetailView, CreateView
from django.views.decorators.http import require_POST
from django.http import JsonResponse
from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin
from .models import UserProfile, Report
from django.db.models import Q

from django.contrib.auth.models import User
from django.contrib.auth import authenticate, login, logout
from django import forms

from .models import Post, Reply

def guidelines(request):
    return render(request, 'guidelines.html')

def about(request):
    return render(request, 'about.html')
 
class UserRegistrationForm(forms.ModelForm):
    username = forms.CharField(max_length=150, required=True)
    password = forms.CharField(widget=forms.PasswordInput, required=True)
    password_confirm = forms.CharField(widget=forms.PasswordInput, required=True)
    email = forms.EmailField(required=True)
    email_confirm = forms.EmailField(required=True)

    def clean(self):
        cleaned_data = super().clean()
        password = cleaned_data.get("password")
        password_confirm = cleaned_data.get("password_confirm")
        email = cleaned_data.get("email")
        email_confirm = cleaned_data.get("email_confirm")

        def clean_username(self):
            username = self.cleaned_data.get('username')
            forbidden_usernames = ['admin', 'root', 'superuser']
            if username in forbidden_usernames:
                raise forms.ValidationError("This username is not allowed.")
            return username

        if password != password_confirm:
            raise forms.ValidationError("Passwords do not match.")
        
        if email != email_confirm:
            raise forms.ValidationError("Emails do not match.")
        
        if username := cleaned_data.get("username"):
            if User.objects.filter(username=username).exists():
                raise forms.ValidationError("Username already exists.")
        if email and User.objects.filter(email=email).exists():
            raise forms.ValidationError("Email already exists.")
        if len(password) < 8:
            raise forms.ValidationError("Password must be at least 8 characters long.")
        if username == "":
            raise forms.ValidationError("Username cannot be empty.")
        

        return cleaned_data

    class Meta:
        model = User
        fields = ['username', 'password', 'email']

def register(request):
    if request.method == 'POST':
        form = UserRegistrationForm(request.POST)
        if form.is_valid():
            user = form.save(commit=False)
            user.set_password(form.cleaned_data['password'])
            user.save()
            UserProfile.objects.create(user=user)
            return redirect('login')
    else:
        form = UserRegistrationForm()
    return render(request, 'Registration.html', {'form': form})

def login_view(request):
    if request.method == 'POST':
        form = UserLoginForm(request.POST)
        username = request.POST.get('username')
        password = request.POST.get('password')
        user = authenticate(request, username=username, password=password)
        if user is not None:
            login(request, user)
            return redirect('blog')
        else:
            return render(request, 'Login.html', {
                'form': form,
                'error': 'Invalid credentials'
                })
    else:
        form = UserLoginForm()
        return render(request, 'Login.html', {'form': form})
    
def logout_view(request):
    logout(request)
    return redirect('login')



class UserLoginForm(forms.ModelForm):
    username = forms.CharField(max_length=150, required=True, error_messages={
        'required': 'Username is required.',
        'max_length': 'Username cannot exceed 150 characters.'
    })
    password = forms.CharField(widget=forms.PasswordInput, required=True, error_messages={
        'required': 'Password is required.'
    })

    class Meta:
        model = User
        fields = ['username', 'password']    

    

class PostListView(ListView):
    model = Post
    template_name = 'index.html'
    ordering = ['-created_at']
    context_object_name = 'followed_posts'  
    paginate_by = 20

    def get_queryset(self):
        return Post.objects.select_related('author').order_by('-created_at')
    
    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        u = self.request.user

        if u.is_authenticated:
            following_user_ids = u.userprofile.following.values_list('user_id', flat=True)
            ctx['followed_posts'] = (
                Post.objects
                .select_related('author')
                .filter(author_id__in=following_user_ids)
                .order_by('-created_at')[:20]
            )
            ctx['has_following'] = u.userprofile.following.exists()
        else:
            ctx['followed_posts'] = Post.objects.none()
            ctx['has_following'] = False

        return ctx



class PostDetailView(DetailView):
    model = Post
    template_name = 'embedDetails.html'
    context_object_name = 'post' 

    def get_object(self, queryset=None):
        try:
            return Post.objects.get(author__username__iexact=self.kwargs.get('author'), pk=self.kwargs.get('pk'))
        except Post.DoesNotExist:
            raise Http404("Post does not exist")    
    
class PostCreateView(LoginRequiredMixin, CreateView):
    model = Post
    template_name = 'post_form.html'
    fields = ['title', 'categoryInput', 'content', 'image']

    def form_valid(self, form):
        form.instance.author = self.request.user  
        profile = UserProfile.objects.get(user=self.request.user)
        profile.post_count += 1
        profile.save()
        return super().form_valid(form)

@login_required
def ReplyCreateView(request, pk):
    post = get_object_or_404(Post, pk=pk)
    author = post.author
    if request.method == 'POST':
        reply = Reply()
        reply.post = post
        reply.blogComment = request.POST.get('blogComment')
        reply.author = request.user
        reply.save()
        profile = UserProfile.objects.get(user=request.user)
        profile.comments.add(reply)
        profile.save()
        return redirect('embedDetails', author=post.author, pk=post.pk)
    else:
        comments = post.comments.all()
        return render(request, 'embedDetails.html', {
            'post': post,
            'comments': comments,
        })

@require_POST
def like_post(request, pk):
    post = get_object_or_404(Post, pk=pk)
    if request.user in post.likes.all():
        post.likes.remove(request.user)
        liked = False
        profile = UserProfile.objects.get(user=post.author)
        if not liked:
            profile.likes.remove(post)
            profile.save()
    elif request.user in post.dislikes.all():
        post.dislikes.remove(request.user)
        post.likes.add(request.user)
        liked = True
        profile = UserProfile.objects.get(user=post.author)
        if liked:
            profile.likes.add(post)
            profile.save()

    else:
        post.likes.add(request.user)
        liked = True
        profile = UserProfile.objects.get(user=post.author)
        if liked:
            profile.likes.add(post)
            profile.save()


    return JsonResponse({
        'liked': liked,
        'total_likes': post.total_likes(),
        'total_dislikes': post.total_dislikes(),
    })

@require_POST
def dislike_post(request, pk):
    post = get_object_or_404(Post, pk=pk)
    if request.user in post.dislikes.all():
        post.dislikes.remove(request.user)
        disliked = False
    elif request.user in post.likes.all():
        post.likes.remove(request.user)
        post.dislikes.add(request.user)
        disliked = True
    else:
        post.dislikes.add(request.user)
        disliked = True
    return JsonResponse({
        'disliked': disliked,
        'total_likes': post.total_likes(),
        'total_dislikes': post.total_dislikes(),
    })

@require_POST
def like_comment(request, pk, comment_pk):
    comment = get_object_or_404(Reply, pk=comment_pk)
    if request.user in comment.likes.all():
        comment.likes.remove(request.user)
        commentLikes = False
    elif request.user in comment.dislikes.all():
        comment.dislikes.remove(request.user)
        comment.likes.add(request.user)
        commentLikes = True
    else:
        comment.likes.add(request.user)
        commentLikes = True

    return JsonResponse({
        'commentLikes': commentLikes,
        'total_likes': comment.total_likes(),
        'total_dislikes': comment.total_dislikes(),
    })


@require_POST
def dislike_comment(request, pk, comment_pk):
    comment = get_object_or_404(Reply, pk=comment_pk)
    if request.user in comment.dislikes.all():
        comment.dislikes.remove(request.user)
        commentDislikes = False
    elif request.user in comment.likes.all():
        comment.likes.remove(request.user)
        comment.dislikes.add(request.user)
        commentDislikes = True
    else:
        comment.dislikes.add(request.user)
        commentDislikes = True

    return JsonResponse({
        'commentDislikes': commentDislikes,
        'total_likes': comment.total_likes(),
        'total_dislikes': comment.total_dislikes(),
    })



@require_POST
def delete_comment(request, pk, comment_pk):
    post = get_object_or_404(Post, pk=pk)
    comment = get_object_or_404(Reply, pk=comment_pk, post=post)
    if request.user.pk is not comment.author.pk:
        print("User is NOT author")
        return redirect('embedDetails', author=post.author, pk=pk)
    
    print("Deleting comment:", comment_pk)
    post_pk = comment.post.pk
    comment.delete()
    request.user.userprofile.comments.remove(comment)
    request.user.userprofile.save()
    return redirect('embedDetails', author=post.author, pk=pk)

@require_POST
def delete_post(request, pk):
    post = get_object_or_404(Post, pk=pk)
    if request.user.pk is not post.author.pk:
        print("User is NOT author")
        return redirect('blog')
    
    print("Deleting post:", pk)
    post.delete()
    request.user.userprofile.post_count -= 1
    request.user.userprofile.save()
    return redirect('blog')

@require_POST
def edit_comment(request, comment_pk, author):
    comment = get_object_or_404(Reply, pk=comment_pk)
    post_pk = comment.post.pk
    blogComment = request.POST.get('blogComment')
    print("Received blogComment:", blogComment)
    if not blogComment:
        print("No comment content provided for editing.")
        return redirect('embedDetails', pk=post_pk)
    if request.user.pk is not comment.author.pk:
        print("User is NOT author")
        return redirect('embedDetails', pk=comment_pk)
    
    print("Editing comment:", comment_pk)
    post_pk = comment.post.pk
    edited_ids = request.session.get('edited_comment_ids', [])
    if comment_pk not in edited_ids:
        edited_ids.append(comment_pk)
        request.session['edited_comment_ids'] = edited_ids
    comment.blogComment = request.POST.get('blogComment')
    comment.save()
    return redirect('embedDetails', author=comment.post.author.username, pk=post_pk)

@require_POST
def edit_post(request, author, pk):
    post = get_object_or_404(Post, pk=pk)
    author = post.author
    if request.user.pk is not post.author.pk:
        print("User is NOT author")
        return redirect('blog')
    
    print("Editing post:", pk)
    post.content = request.POST.get('content')
    post.updated_at = timezone.now()
    post.save()
    return redirect('embedDetails', author=author, pk=pk)

def edit_profile(request):
    user = request.user
    if request.method == 'POST':
        profile = UserProfile.objects.get(user=user)
        pfp = request.FILES.get('externalPfp')
        bio = request.POST.get('externalBio')
        if bio:
            profile.bio = bio
            print("Bio updated:", bio)
            profile.save()
        if pfp:
            profile.pfp = pfp
            profile.save()
        return redirect('profile', username=user.username)
    return render(request, 'edit_profile.html', {'user': user})

@login_required
def profile(request, username):
    user = get_object_or_404(User, username=username)
    posts = Post.objects.filter(author=user)
    comments = Reply.objects.filter(author=user)
    is_following = False
    if request.user.is_authenticated and request.user != user:
        is_following = user.userprofile.followers.filter(pk=request.user.pk).exists()
    return render(request, 'Profile.html', {
        'user_profile': user,
        'is_following': is_following,
        'posts': posts,
        'comments': comments,
    })

@login_required
def settings(request):
    user = request.user
    if request.method == 'POST':
        form = UserRegistrationForm(request.POST, instance=user)
        if form.is_valid():
            user = form.save(commit=False)
            user.set_password(form.cleaned_data['password'])
            user.save()
            form.save_m2m()
            return redirect('profile')
    else:
        form = UserRegistrationForm(instance=user)
    return render(request, 'settings.html', {'form': form})

@login_required
def report(request, username):
    user = get_object_or_404(User, username=username)
    if request.method == 'POST':
        reason = request.POST.get('reason')
        if reason:
            Report.objects.create(
                reporter=request.user,
                reported_user=user,
                reason=reason
            )
            print(f"Report submitted for {user.username}: {reason}")
            return redirect('profile', username=user.username)
    return render(request, 'report.html', {'user_profile': user})

@login_required
def edit_post_image(request, author, pk):
    post = get_object_or_404(Post, pk=pk)
    if request.user.pk is not post.author.pk:
        print("User is NOT author")
        return redirect('blog')
    
    if request.method == 'POST':
        image = request.FILES.get('image')
        if image:
            post.image = image
            post.save()
            print("Post image updated:", pk)
        return redirect('embedDetails', author=author, pk=pk)
    
@login_required
def follow_user(request, username):
    target_user = get_object_or_404(User, username=username)
    target_profile = get_object_or_404(UserProfile, user=target_user)
    current_profile = get_object_or_404(UserProfile, user=request.user)

    if request.user == target_user:
        return JsonResponse({'error': 'You cannot follow yourself.'}, status=400)

    if target_profile in current_profile.following.all():
        current_profile.following.remove(target_profile)
        followed = False
    else:
        current_profile.following.add(target_profile)
        followed = True

    return JsonResponse({
        'followed': followed,
        'followers_count': target_profile.followers.count(),
        'following_count': target_profile.following.count(),
    })






