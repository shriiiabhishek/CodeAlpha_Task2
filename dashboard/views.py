from datetime import timedelta
from django.contrib.admin.views.decorators import staff_member_required
from django.contrib.auth.models import User
from django.db.models import Count
from django.http import JsonResponse
from django.shortcuts import render
from django.utils import timezone
from jobs.models import Application
from messaging.models import Message
from network.models import Connection, ConnectionRequest
from posts.models import Comment, Like, Post
from profiles.models import UserProfile


@staff_member_required
def dashboard(request):
    names = [('growth', 'Weekly network growth'), ('requests', 'Connection requests'), ('applications', 'Application status'), ('privacy', 'User privacy'), ('skills', 'Skills distribution'), ('engagement', 'Post engagement')]
    return render(request, 'dashboard/index.html', {'chart_names': names})


@staff_member_required
def analytics_api(request):
    try:
        days = max(7, min(365, int(request.GET.get('days', 30))))
    except ValueError:
        days = 30
    since = timezone.now() - timedelta(days=days)
    weekly_growth = []
    for offset in range(7, -1, -1):
        week_end = timezone.now() - timedelta(days=offset * 7)
        week_start = week_end - timedelta(days=7)
        weekly_growth.append({'week': week_start.date().isoformat(), 'connections': Connection.objects.filter(created_at__gte=week_start, created_at__lt=week_end).count(), 'users': User.objects.filter(date_joined__gte=week_start, date_joined__lt=week_end).count()})
    privacy = {'public': UserProfile.objects.filter(is_private=False).count(), 'private': UserProfile.objects.filter(is_private=True).count()}
    requests = {status: ConnectionRequest.objects.filter(status=status, created_at__gte=since).count() for status, _ in ConnectionRequest.STATUS_CHOICES}
    applications = {status: Application.objects.filter(status=status, created_at__gte=since).count() for status, _ in Application.STATUSES}
    skills = {}
    for value in UserProfile.objects.exclude(skills='').values_list('skills', flat=True):
        for skill in value.split(','):
            key = skill.strip()
            if key:
                skills[key] = skills.get(key, 0) + 1
    post_data = list(Post.objects.filter(created_at__gte=since).annotate(likes_total=Count('likes', distinct=True), comments_total=Count('comments', distinct=True)).values('id', 'likes_total', 'comments_total').order_by('-likes_total')[:10])
    return JsonResponse({
        'range_days': days,
        'summary': {
            'users': User.objects.count(), 'public_users': privacy['public'], 'private_users': privacy['private'],
            'connections': Connection.objects.count(), 'pending_requests': ConnectionRequest.objects.filter(status=ConnectionRequest.PENDING).count(),
            'posts': Post.objects.filter(created_at__gte=since).count(), 'likes': Like.objects.filter(created_at__gte=since).count(),
            'comments': Comment.objects.filter(created_at__gte=since).count(), 'messages': Message.objects.filter(created_at__gte=since).count(),
            'applications': Application.objects.filter(created_at__gte=since).count(),
            'assessment_passed': sum(1 for x in Application.objects.filter(assessment__completed_at__gte=since).select_related('assessment') if x.assessment.passed),
            'assessment_failed': sum(1 for x in Application.objects.filter(assessment__completed_at__gte=since).select_related('assessment') if not x.assessment.passed),
            'interviews': Application.objects.filter(status='interview_scheduled', updated_at__gte=since).count(),
        },
        'weekly_growth': weekly_growth, 'request_status': requests, 'application_status': applications,
        'privacy': privacy, 'skills': dict(sorted(skills.items(), key=lambda item: (-item[1], item[0]))[:12]),
        'post_engagement': post_data,
    })
