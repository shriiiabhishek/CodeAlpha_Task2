from django.contrib import admin
from .models import Application, AssessmentAttempt, AssessmentQuestion, Company, Job


@admin.register(Company)
class CompanyAdmin(admin.ModelAdmin):
    list_display = ('name', 'owner', 'is_verified', 'created_at')
    search_fields = ('name', 'owner__username')
    list_filter = ('is_verified',)


@admin.register(Job)
class JobAdmin(admin.ModelAdmin):
    list_display = ('title', 'company', 'category', 'employment_type', 'is_demo', 'is_active', 'created_at')
    search_fields = ('title', 'company__name', 'required_skills')
    list_filter = ('category', 'employment_type', 'mode', 'is_demo', 'is_active')


admin.site.register([Application, AssessmentQuestion, AssessmentAttempt])
