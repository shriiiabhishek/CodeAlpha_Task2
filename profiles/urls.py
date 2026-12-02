from django.urls import path

from . import api_views, views

app_name = 'profiles'

urlpatterns = [
    path('me/', views.profile_detail_view, name='my_profile'),
    path('edit/', views.profile_edit_view, name='edit'),
    path('search/', views.search_members_view, name='search'),
    path('api/search/', api_views.MemberSearchAPIView.as_view(), name='api_search'),
    path('api/<str:username>/', api_views.ProfileDetailAPIView.as_view(), name='api_detail'),
    path('<str:username>/', views.profile_detail_view, name='detail'),
]
