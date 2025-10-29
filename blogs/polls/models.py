from django.db import models
from django.contrib.auth.models import User
from django.urls import reverse
from django.templatetags.static import static


class UserProfile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    bio = models.TextField(blank=True, null=True)
    pfp = models.ImageField(upload_to='pfps/', blank=True, null=True)
    post_count = models.PositiveIntegerField(default=0)
    following = models.ManyToManyField('self', symmetrical=False, related_name='followers', blank=True)
    likes = models.ManyToManyField('Post', related_name='liked_by', blank=True)
    comments = models.ManyToManyField('Reply', related_name='commented_by', blank=True)

    def __str__(self):
        return f"{self.user.username}'s Profile"

    def get_absolute_url(self):
        return reverse('profile', kwargs={'pk': self.pk})
    
    def pfp_url(self):
        return self.pfp.url if self.pfp else static('images/house.png')

class Post(models.Model):
    title = models.CharField(max_length=100)
    content = models.TextField()
    categoryInput = models.CharField(max_length=300, blank=True, null=True)
    image = models.ImageField(upload_to='post_images/', blank=True, null=True)
    author = models.ForeignKey(User, on_delete=models.CASCADE)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    likes = models.ManyToManyField(User, related_name='liked_posts', blank=True)
    dislikes = models.ManyToManyField(User, related_name='disliked_posts', blank=True)

    def total_likes(self):
        return self.likes.count()
    
    def total_dislikes(self):
        return self.dislikes.count()

    def __str__(self):
        return f"{self.title} - {str(self.author)}"
    
    def get_absolute_url(self):
        return reverse('blog')

class Reply(models.Model):
    post = models.ForeignKey(Post, on_delete=models.CASCADE, related_name='comments')
    blogComment = models.TextField()
    author = models.ForeignKey(User, on_delete=models.CASCADE)
    created_at = models.DateTimeField(auto_now_add=True)
    likes = models.ManyToManyField(User, related_name='liked_comments', blank=True)
    dislikes = models.ManyToManyField(User, related_name='disliked_comments', blank=True)

    def total_likes(self):
        return self.likes.count()
    
    def total_dislikes(self):
        return self.dislikes.count()

    def __str__(self):
        return f"Reply by {str(self.author)} on {str(self.post.title)}"
    
class Report(models.Model):
    reporter = models.ForeignKey(User, related_name='reports_made', on_delete=models.CASCADE)    
    reported_user = models.ForeignKey(User, related_name='reports_received', on_delete=models.CASCADE)
    reason = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Reason: {self.reason[:50]}... by {self.reporter.username} on {self.reported_user.username} ({self.created_at.strftime('%Y-%m-%d')})"
    def get_absolute_url(self):
        return reverse('profile', kwargs={'username': self.reported_user.username})

    






