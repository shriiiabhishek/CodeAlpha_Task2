from django.urls import path
from . import views

app_name = 'messaging'
urlpatterns = [
    path('', views.inbox, name='inbox'),
    path('presence/heartbeat/', views.presence_heartbeat, name='presence_heartbeat'),
    path('start/<str:username>/', views.start_conversation, name='start'),
    path('<int:conversation_id>/', views.conversation_view, name='conversation'),
    path('<int:conversation_id>/send/', views.send_message, name='send'),
    path('delete/<int:message_id>/', views.delete_message, name='delete'),
]
