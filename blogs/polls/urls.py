from django.urls import path, re_path
from django.contrib import admin
from . import views

urlpatterns = [
    path('admin/', admin.site.urls),
    path('<str:username>/profile/', views.profile, name='profile'),
    path('settings/', views.settings, name='settings'),
    path('', views.PostListView.as_view(), name='blog'),
    path('register/', views.register, name='register'),
    path('accounts/login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),
    path('<str:username>/report/', views.report, name='report'),
    path('<str:author>/posts/<int:pk>/', views.PostDetailView.as_view(), name='embedDetails'),
    path('post_create/', views.PostCreateView.as_view(), name='post_create'),
    path('articles/<int:pk>/reply/', views.ReplyCreateView, name='commentsCreate'),
    path('articles/<int:pk>/like/', views.like_post, name='like_post'),
    path('articles/<int:pk>/dislike/', views.dislike_post, name='dislike_post'),
    path('articles/<int:pk>/like/<int:comment_pk>/', views.like_comment, name='like_comment'),
    path('articles/<int:pk>/dislike/<int:comment_pk>/', views.dislike_comment, name='dislike_comment'),
    path('articles/<int:pk>/delete_comment/<int:comment_pk>/', views.delete_comment, name='delete_comment'),
    path('articles/<int:pk>/delete_post/', views.delete_post, name='delete_post'),
    path('<str:author>/edit/<int:pk>/', views.edit_post, name='edit_post'),
    path('<str:author>/edit_comment/<int:comment_pk>/', views.edit_comment, name='edit_comment'),
    path('guidelines/', views.guidelines, name='guidelines'),
    path('edit_profile/', views.edit_profile, name='edit_profile'),
    path('follow/<str:username>/', views.follow_user, name='follow_user'),
    path('about/', views.about, name='about'),
]
