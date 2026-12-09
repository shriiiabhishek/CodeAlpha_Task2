from django.urls import path
from . import views

app_name = 'jobs'
urlpatterns = [
    path('', views.job_list, name='list'),
    path('post/', views.post_job, name='post'),
    path('companies/<int:company_id>/', views.company_profile, name='company_detail'),
    path('companies/<int:company_id>/edit/', views.edit_company, name='company_edit'),
    path('<int:job_id>/', views.job_detail, name='detail'),
    path('<int:job_id>/apply/', views.apply, name='apply'),
    path('applications/mine/', views.my_applications, name='my_applications'),
    path('<int:job_id>/assessment/', views.assessment, name='assessment'),
    path('<int:job_id>/manage/', views.manage_applications, name='manage'),
]
