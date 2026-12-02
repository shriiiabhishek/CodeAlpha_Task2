from django.urls import path

from . import api_views, views

app_name = 'network'

urlpatterns = [
    path('', views.my_network_view, name='my_network'),
    path('follow/<str:username>/', views.toggle_follow_view, name='toggle_follow'),
    path('<str:username>/followers/', views.followers_list_view, name='followers_list'),
    path('<str:username>/following/', views.following_list_view, name='following_list'),
    path('api/follow/<str:username>/', api_views.ToggleFollowAPIView.as_view(), name='api_toggle_follow'),
]
