from django.urls import path

from . import api_views, views

app_name = 'network'

urlpatterns = [
    path('', views.my_network_view, name='my_network'),
    path('follow/<str:username>/', views.toggle_follow_view, name='toggle_follow'),
    path('connect/<str:username>/', views.send_connection_request, name='connect'),
    path('requests/<int:request_id>/<str:action>/', views.respond_connection_request, name='connection_request_action'),
    path('remove/<str:username>/', views.remove_connection, name='remove_connection'),
    path('block/<str:username>/', views.toggle_block, name='toggle_block'),
    path('blocked/', views.blocked_users, name='blocked_users'),
    path('report/<str:username>/', views.report_user, name='report_user'),
    path('endorse/<str:username>/', views.endorse_skill, name='endorse_skill'),
    path('notifications/', views.notifications_view, name='notifications'),
    path('notifications/read-all/', views.mark_notification_read, name='mark_all_notifications_read'),
    path('notifications/<int:notification_id>/read/', views.mark_notification_read, name='mark_notification_read'),
    path('<str:username>/followers/', views.followers_list_view, name='followers_list'),
    path('<str:username>/following/', views.following_list_view, name='following_list'),
    path('api/follow/<str:username>/', api_views.ToggleFollowAPIView.as_view(), name='api_toggle_follow'),
]
