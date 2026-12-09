from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.db import IntegrityError, transaction
from django.db.models import Count, Q
from django.http import Http404, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from .access import connection_status_ids
from profiles.models import UserProfile
from .models import Connection, ConnectionRequest, Follow, Notification, SkillEndorsement, UserBlock, UserReport


def _is_ajax(request):
    return (
        request.headers.get('X-Requested-With') == 'XMLHttpRequest'
        or 'application/json' in request.headers.get('Accept', '')
    )


@login_required
def my_network_view(request):
    active_tab = request.GET.get('tab', 'suggestions')

    following_ids = set(
        Follow.objects.filter(follower=request.user).values_list('following_id', flat=True)
    )
    follower_ids = set(
        Follow.objects.filter(following=request.user).values_list('follower_id', flat=True)
    )
    received_requests = ConnectionRequest.objects.filter(recipient=request.user, status=ConnectionRequest.PENDING).select_related('sender', 'sender__profile')
    sent_requests = ConnectionRequest.objects.filter(sender=request.user, status=ConnectionRequest.PENDING).select_related('recipient', 'recipient__profile')
    statuses = connection_status_ids(request.user)
    accepted_ids = statuses['connected_ids']

    suggestions = (
        UserProfile.objects.select_related('user')
        .exclude(user=request.user)
        .exclude(user_id__in=following_ids | accepted_ids | statuses['pending_ids'])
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
    connection_profiles = UserProfile.objects.select_related('user').filter(
        user_id__in=accepted_ids
    ).order_by('full_name', 'user__username')

    return render(
        request,
        'network/my_network.html',
        {
            'active_tab': active_tab,
            'suggestions': suggestions,
            'following_profiles': following_profiles,
            'follower_profiles': follower_profiles,
            'connection_profiles': connection_profiles,
            **statuses,
            'following_ids': set(following_ids),
            'followers_count': len(follower_ids),
            'following_count': len(following_ids),
            'suggestions_count': suggestions.count(),
            'received_requests': received_requests,
            'sent_requests': sent_requests,
            'received_count': received_requests.count(),
            'sent_count': sent_requests.count(),
            'connections_count': len(accepted_ids),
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
    if UserBlock.objects.filter(Q(blocker=request.user, blocked=target_user) | Q(blocker=target_user, blocked=request.user)).exists():
        raise Http404
    if target_user.profile.is_private and not Connection.between(request.user, target_user).exists():
        if _is_ajax(request):
            return JsonResponse({'status': 'error', 'error': 'Send a connection request to follow this private profile.'}, status=403)
        messages.error(request, 'Send a connection request to follow this private profile.')
        return redirect('profiles:detail', username=target_user.username)

    existing = Follow.objects.filter(follower=request.user, following=target_user).first()
    if existing:
        existing.delete()
        is_following = False
    else:
        try:
            with transaction.atomic():
                Follow.objects.create(follower=request.user, following=target_user)
                Notification.objects.create(recipient=target_user, actor=request.user, kind='new_follower', message=f'{request.user.username} started following you.', url=f'/profiles/{request.user.username}/')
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
@require_POST
def send_connection_request(request, username):
    recipient = get_object_or_404(User, username=username)
    if recipient == request.user:
        return JsonResponse({'error': 'You cannot connect with yourself.'}, status=400)
    if UserBlock.objects.filter(Q(blocker=request.user, blocked=recipient) | Q(blocker=recipient, blocked=request.user)).exists():
        return JsonResponse({'error': 'You cannot connect with this member.'}, status=404)
    if Connection.between(request.user, recipient).exists():
        return JsonResponse({'error': 'You are already connected.'}, status=409)
    with transaction.atomic():
        reverse = ConnectionRequest.objects.select_for_update().filter(sender=recipient, recipient=request.user, status=ConnectionRequest.PENDING).first()
        if reverse:
            reverse.status = ConnectionRequest.ACCEPTED
            reverse.save(update_fields=['status', 'updated_at'])
            low, high = sorted((request.user, recipient), key=lambda user: user.pk)
            Connection.objects.get_or_create(user_low=low, user_high=high)
            Notification.objects.create(recipient=recipient, actor=request.user, kind='connection_accepted', message=f'{request.user.username} accepted your connection request.', url=f'/profiles/{request.user.username}/')
            return JsonResponse({'status': 'connected', 'connections_count': Connection.between(request.user, recipient).count()})
        current, created = ConnectionRequest.objects.get_or_create(sender=request.user, recipient=recipient, status=ConnectionRequest.PENDING)
        if not created:
            return JsonResponse({'status': 'pending', 'request_id': current.pk})
        Notification.objects.create(recipient=recipient, actor=request.user, kind='connection_request', message=f'{request.user.username} sent you a connection request.', url='/network/?tab=requests')
    if not _is_ajax(request):
        return redirect('profiles:detail', username=recipient.username)
    return JsonResponse({'status': 'pending', 'request_id': current.pk}, status=201)


@login_required
@require_POST
def respond_connection_request(request, request_id, action):
    if action not in ('accept', 'reject', 'cancel'):
        return JsonResponse({'error': 'Unsupported action.'}, status=400)
    with transaction.atomic():
        query = ConnectionRequest.objects.select_for_update().filter(pk=request_id, status=ConnectionRequest.PENDING)
        if action == 'cancel':
            item = get_object_or_404(query, sender=request.user)
            item.status = ConnectionRequest.CANCELED
        else:
            item = get_object_or_404(query, recipient=request.user)
            item.status = ConnectionRequest.ACCEPTED if action == 'accept' else ConnectionRequest.REJECTED
            if action == 'accept':
                low, high = sorted((item.sender, item.recipient), key=lambda user: user.pk)
                Connection.objects.get_or_create(user_low=low, user_high=high)
                Notification.objects.create(recipient=item.sender, actor=request.user, kind='connection_accepted', message=f'{request.user.username} accepted your connection request.', url=f'/profiles/{request.user.username}/')
        item.save(update_fields=['status', 'updated_at'])
    if not _is_ajax(request):
        return redirect('network:my_network')
    return JsonResponse({'status': item.status, 'connections_count': Connection.objects.filter(Q(user_low=request.user) | Q(user_high=request.user)).count()})


@login_required
@require_POST
def remove_connection(request, username):
    target = get_object_or_404(User, username=username)
    deleted, _ = Connection.between(request.user, target).delete()
    if _is_ajax(request):
        return JsonResponse({'removed': bool(deleted)})
    return redirect('profiles:my_profile')


@login_required
def notifications_view(request):
    items = Notification.objects.filter(recipient=request.user)
    return render(request, 'network/notifications.html', {'notifications': items, 'unread_count': items.filter(is_read=False).count()})


@login_required
@require_POST
def toggle_block(request, username):
    target = get_object_or_404(User, username=username)
    if target == request.user:
        return JsonResponse({'error': 'You cannot block yourself.'}, status=400)
    block, created = UserBlock.objects.get_or_create(blocker=request.user, blocked=target)
    if not created:
        block.delete()
        blocked = False
    else:
        blocked = True
        Follow.objects.filter(follower=request.user, following=target).delete()
        Follow.objects.filter(follower=target, following=request.user).delete()
        Connection.between(request.user, target).delete()
        ConnectionRequest.objects.filter(sender=request.user, recipient=target, status=ConnectionRequest.PENDING).update(status=ConnectionRequest.CANCELED)
        ConnectionRequest.objects.filter(sender=target, recipient=request.user, status=ConnectionRequest.PENDING).update(status=ConnectionRequest.CANCELED)
    if _is_ajax(request):
        return JsonResponse({'blocked': blocked})
    return redirect('network:blocked_users' if blocked else 'profiles:detail', **({} if blocked else {'username': target.username}))


@login_required
def blocked_users(request):
    blocks = UserBlock.objects.filter(blocker=request.user).select_related('blocked', 'blocked__profile')
    return render(request, 'network/blocked_users.html', {'blocks': blocks})


@login_required
@require_POST
def report_user(request, username):
    target = get_object_or_404(User, username=username)
    reason = request.POST.get('reason', '').strip()[:1000]
    if target == request.user or len(reason) < 10:
        return JsonResponse({'error': 'Please provide at least 10 characters describing the report.'}, status=400)
    UserReport.objects.create(reporter=request.user, reported=target, reason=reason)
    if _is_ajax(request):
        return JsonResponse({'reported': True}, status=201)
    messages.success(request, 'Your report was sent for review.')
    return redirect('profiles:search')


@login_required
@require_POST
def endorse_skill(request, username):
    target = get_object_or_404(User, username=username)
    skill = request.POST.get('skill', '').strip()[:100]
    if target == request.user or skill.lower() not in [value.lower() for value in target.profile.skills_list]:
        return JsonResponse({'error': 'Choose a skill listed on this member profile.'}, status=400)
    if UserBlock.objects.filter(Q(blocker=request.user, blocked=target) | Q(blocker=target, blocked=request.user)).exists():
        return JsonResponse({'error': 'Endorsement is unavailable.'}, status=404)
    _, created = SkillEndorsement.objects.get_or_create(endorser=request.user, recipient=target, skill=skill)
    count = SkillEndorsement.objects.filter(recipient=target, skill__iexact=skill).count()
    if not _is_ajax(request):
        messages.success(request, f'Endorsed {target.username} for {skill}.')
        return redirect('profiles:detail', username=target.username)
    return JsonResponse({'endorsed': created, 'skill': skill, 'count': count})


@login_required
@require_POST
def mark_notification_read(request, notification_id=None):
    query = Notification.objects.filter(recipient=request.user, is_read=False)
    if notification_id is None:
        count = query.update(is_read=True)
    else:
        count = query.filter(pk=notification_id).update(is_read=True)
    if not _is_ajax(request):
        return redirect('network:notifications')
    return JsonResponse({'updated': count, 'unread_count': Notification.objects.filter(recipient=request.user, is_read=False).count()})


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
            **connection_status_ids(request.user),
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
            **connection_status_ids(request.user),
        },
    )
