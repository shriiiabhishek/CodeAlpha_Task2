from django.urls import path

from . import api_views, views

app_name = 'posts'

urlpatterns = [
    path('', views.home_feed_view, name='home'),
    path('posts/create/', views.create_post_view, name='create_post'),
    path('posts/<int:post_id>/edit/', views.edit_post_view, name='edit_post'),
    path('posts/<int:post_id>/delete/', views.delete_post_view, name='delete_post'),
    path('posts/<int:post_id>/like/', views.toggle_like_view, name='toggle_like'),
    path('posts/<int:post_id>/comment/', views.add_comment_view, name='add_comment'),
    path('comments/<int:comment_id>/delete/', views.delete_comment_view, name='delete_comment'),
    path('api/posts/', api_views.PostListCreateAPIView.as_view(), name='api_posts'),
    path('api/posts/<int:post_id>/', api_views.PostDetailAPIView.as_view(), name='api_post_detail'),
    path('api/posts/<int:post_id>/like/', api_views.ToggleLikeAPIView.as_view(), name='api_toggle_like'),
    path('api/posts/<int:post_id>/comments/', api_views.CommentCreateAPIView.as_view(), name='api_add_comment'),
    path('api/comments/<int:comment_id>/', api_views.CommentDeleteAPIView.as_view(), name='api_delete_comment'),
]
