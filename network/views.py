from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.db import IntegrityError
from django.db.models import Count
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from profiles.models import UserProfile
from .models import Follow


def _is_ajax(request):
    return (
        request.headers.get('X-Requested-With') == 'XMLHttpRequest'
        or 'application/json' in request.headers.get('Accept', '')
    )


@login_required
def my_network_view(request):
    active_tab = request.GET.get('tab', 'suggestions')

    following_ids = list(
        Follow.objects.filter(follower=request.user).values_list('following_id', flat=True)
    )
    follower_ids = list(
        Follow.objects.filter(following=request.user).values_list('follower_id', flat=True)
    )

    suggestions = (
        UserProfile.objects.select_related('user')
        .exclude(user=request.user)
        .exclude(user_id__in=following_ids)
        .annotate(followers_count=Count('user__follower_relations', distinct=True))
        .order_by('-followers_count', 'full_name')
    )

    following_profiles = (
        UserProfile.objects.select_related('user')
        .filter(user_id__in=following_ids)
        .annotate(followers_count=Count('user__follower_relations', distinct=True))
    )

    follower_profiles = (
        UserProfile.objects.select_related('user')
        .filter(user_id__in=follower_ids)
        .annotate(followers_count=Count('user__follower_relations', distinct=True))
    )

    return render(
        request,
        'network/my_network.html',
        {
            'active_tab': active_tab,
            'suggestions': suggestions,
            'following_profiles': following_profiles,
            'follower_profiles': follower_profiles,
            'following_ids': set(following_ids),
            'followers_count': len(follower_ids),
            'following_count': len(following_ids),
            'suggestions_count': suggestions.count(),
        },
    )


@login_required
@require_POST
def toggle_follow_view(request, username):
    target_user = get_object_or_404(User, username=username)
    if target_user == request.user:
        if _is_ajax(request):
            return JsonResponse({'status': 'error', 'error': 'You cannot follow yourself.'}, status=400)
        messages.error(request, 'You cannot follow yourself.')
        return redirect(request.META.get('HTTP_REFERER') or 'network:my_network')

    existing = Follow.objects.filter(follower=request.user, following=target_user).first()
    if existing:
        existing.delete()
        is_following = False
    else:
        try:
            Follow.objects.create(follower=request.user, following=target_user)
            is_following = True
        except IntegrityError:
            is_following = True

    target_followers_count = Follow.objects.filter(following=target_user).count()
    my_following_count = Follow.objects.filter(follower=request.user).count()

    if _is_ajax(request):
        return JsonResponse({
            'status': 'ok',
            'username': target_user.username,
            'following': is_following,
            'followers_count': target_followers_count,
            'my_following_count': my_following_count,
        })

    action_label = 'followed' if is_following else 'unfollowed'
    messages.success(request, f'You {action_label} @{target_user.username}.')
    return redirect(request.META.get('HTTP_REFERER') or 'network:my_network')


@login_required
def followers_list_view(request, username):
    target_user = get_object_or_404(User, username=username)
    follower_ids = Follow.objects.filter(following=target_user).values_list('follower_id', flat=True)
    profiles_list = (
        UserProfile.objects.select_related('user')
        .filter(user_id__in=follower_ids)
        .annotate(followers_count=Count('user__follower_relations', distinct=True))
    )
    following_ids = set(
        Follow.objects.filter(follower=request.user).values_list('following_id', flat=True)
    )
    return render(
        request,
        'network/connections_list.html',
        {
            'target_user': target_user,
            'list_type': 'Followers',
            'profiles_list': profiles_list,
            'following_ids': following_ids,
        },
    )


@login_required
def following_list_view(request, username):
    target_user = get_object_or_404(User, username=username)
    followed_ids = Follow.objects.filter(follower=target_user).values_list('following_id', flat=True)
    profiles_list = (
        UserProfile.objects.select_related('user')
        .filter(user_id__in=followed_ids)
        .annotate(followers_count=Count('user__follower_relations', distinct=True))
    )
    following_ids = set(
        Follow.objects.filter(follower=request.user).values_list('following_id', flat=True)
    )
    return render(
        request,
        'network/connections_list.html',
        {
            'target_user': target_user,
            'list_type': 'Following',
            'profiles_list': profiles_list,
            'following_ids': following_ids,
        },
    )
