from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.db.models import Count, Prefetch, Q
from django.http import Http404, HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views.decorators.http import require_http_methods
from io import BytesIO

from network.access import connection_status_ids, profile_connection_state
from network.models import Connection, Follow, SkillEndorsement, UserBlock
from posts.forms import CommentForm
from posts.models import Comment, Like, Post
from .forms import UserProfileForm
from .models import UserProfile


def profile_detail_view(request, username=None):
    if username is None and not request.user.is_authenticated:
        return redirect('accounts:login')
    target_user = request.user if username is None else get_object_or_404(User, username=username)
    profile, _ = UserProfile.objects.get_or_create(
        user=target_user,
        defaults={'full_name': target_user.get_full_name().strip() or target_user.username},
    )

    is_own_profile = target_user == request.user
    if request.user.is_authenticated and UserBlock.objects.filter(Q(blocker=request.user, blocked=target_user) | Q(blocker=target_user, blocked=request.user)).exists():
        raise Http404
    connection_status, relationship_request = profile_connection_state(request.user, target_user)
    is_connected = connection_status == 'connected' or is_own_profile
    incoming_request = (
        relationship_request
        if connection_status == 'pending'
        and relationship_request.recipient_id == request.user.pk
        else None
    )
    outgoing_request = (
        relationship_request
        if connection_status == 'pending'
        and relationship_request.sender_id == request.user.pk
        else None
    )
    if not is_own_profile and profile.is_private and not is_connected:
        return render(request, 'profiles/private_profile.html', {
            'profile_user': target_user,
            'profile': profile,
            'is_own_profile': False,
            'connection_status': connection_status,
            'incoming_request': incoming_request,
            'outgoing_request': outgoing_request,
        })
    is_following = (
        False
        if is_own_profile or not request.user.is_authenticated
        else Follow.objects.filter(follower=request.user, following=target_user).exists()
    )

    followers_count = Follow.objects.filter(following=target_user).count()
    following_count = Follow.objects.filter(follower=target_user).count()
    target_connections = Connection.objects.filter(Q(user_low=target_user) | Q(user_high=target_user)).values_list('user_low_id', 'user_high_id')
    own_connections = Connection.objects.filter(Q(user_low=request.user) | Q(user_high=request.user)).values_list('user_low_id', 'user_high_id') if request.user.is_authenticated else []
    own_ids = {high if low == request.user.pk else low for low, high in own_connections}
    target_ids = {high if low == target_user.pk else low for low, high in target_connections}
    skills_with_endorsements = [{'name': skill, 'count': SkillEndorsement.objects.filter(recipient=target_user, skill__iexact=skill).count()} for skill in profile.skills_list]

    posts_qs = (
        Post.objects.filter(author=target_user)
        .select_related('author', 'author__profile')
        .prefetch_related(
            Prefetch('comments', queryset=Comment.objects.select_related('author', 'author__profile')),
        )
        .annotate(likes_count=Count('likes', distinct=True), comments_count=Count('comments', distinct=True))
        .order_by('-created_at', '-id')
    )
    liked_post_ids = set(Like.objects.filter(user=request.user, post__in=posts_qs).values_list('post_id', flat=True)) if request.user.is_authenticated else set()

    return render(
        request,
        'profiles/profile_detail.html',
        {
            'profile_user': target_user,
            'profile': profile,
            'is_own_profile': is_own_profile,
            'is_following': is_following,
            'is_connected': is_connected,
            'connection_status': connection_status,
            'incoming_request': incoming_request,
            'outgoing_request': outgoing_request,
            'mutual_connections_count': len(own_ids & target_ids),
            'skills_with_endorsements': skills_with_endorsements,
            'followers_count': followers_count,
            'following_count': following_count,
            'posts': posts_qs,
            'liked_post_ids': liked_post_ids,
            'comment_form': CommentForm(),
        },
    )


@login_required
@require_http_methods(['GET', 'POST'])
def profile_edit_view(request):
    profile, _ = UserProfile.objects.get_or_create(
        user=request.user,
        defaults={'full_name': request.user.get_full_name().strip() or request.user.username},
    )
    form = UserProfileForm(request.POST or None, request.FILES or None, instance=profile)

    if request.method == 'POST' and form.is_valid():
        updated_profile = form.save(commit=False)
        if form.cleaned_data.get('remove_avatar') and not request.FILES.get('avatar'):
            if updated_profile.avatar:
                updated_profile.avatar.delete(save=False)
            updated_profile.avatar = None
        updated_profile.save()

        parts = updated_profile.full_name.split(None, 1)
        request.user.first_name = parts[0]
        request.user.last_name = parts[1] if len(parts) > 1 else ''
        request.user.save(update_fields=['first_name', 'last_name'])

        messages.success(request, 'Your profile has been updated.')
        return redirect('profiles:my_profile')

    return render(request, 'profiles/profile_edit.html', {'form': form, 'profile': profile})


@login_required
def search_members_view(request):
    query = request.GET.get('q', '').strip()
    profiles_qs = UserProfile.objects.select_related('user').annotate(
        followers_count=Count('user__follower_relations', distinct=True),
        following_count=Count('user__following_relations', distinct=True),
    )

    if query:
        profiles_qs = profiles_qs.filter(
            Q(full_name__icontains=query)
            | Q(user__username__icontains=query)
            | Q(headline__icontains=query)
            | Q(skills__icontains=query)
            | Q(location__icontains=query)
        )

    from network.models import UserBlock
    if request.user.is_authenticated:
        pairs = UserBlock.objects.filter(Q(blocker=request.user) | Q(blocked=request.user)).values_list('blocker_id', 'blocked_id')
        hidden = {second if first == request.user.pk else first for first, second in pairs}
        profiles_qs = profiles_qs.exclude(user_id__in=hidden)

    statuses = connection_status_ids(request.user)
    following_ids = set(
        Follow.objects.filter(follower=request.user).values_list('following_id', flat=True)
    )

    return render(
        request,
        'profiles/search.html',
        {
            'query': query,
            'results': profiles_qs,
            'following_ids': following_ids,
            **statuses,
        },
    )


@login_required
def download_profile_qr(request, username):
    profile = get_object_or_404(UserProfile.objects.select_related('user'), user__username=username)
    if profile.is_private and profile.user_id != request.user.pk:
        from network.models import Connection
        if not Connection.between(request.user, profile.user).exists():
            raise Http404
    import qrcode
    target = request.build_absolute_uri(reverse('profiles:detail', args=[profile.user.username]))
    buffer = BytesIO()
    qrcode.make(target).save(buffer, format='PNG')
    response = HttpResponse(buffer.getvalue(), content_type='image/png')
    response['Content-Disposition'] = f'attachment; filename="{profile.user.username}-profile-qr.png"'
    return response


@login_required
def download_resume(request):
    profile = request.user.profile
    from .resume_generator import build_profile_pdf
    response = HttpResponse(build_profile_pdf(profile), content_type='application/pdf')
    response['Content-Disposition'] = 'attachment; filename="profile-resume.pdf"'
    return response
