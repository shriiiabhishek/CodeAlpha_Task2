from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.db.models import Count, Prefetch, Q
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_http_methods

from network.models import Follow
from posts.forms import CommentForm
from posts.models import Comment, Like, Post
from .forms import UserProfileForm
from .models import UserProfile


@login_required
def profile_detail_view(request, username=None):
    target_user = request.user if username is None else get_object_or_404(User, username=username)
    profile, _ = UserProfile.objects.get_or_create(
        user=target_user,
        defaults={'full_name': target_user.get_full_name().strip() or target_user.username},
    )

    is_own_profile = target_user == request.user
    is_following = (
        False
        if is_own_profile
        else Follow.objects.filter(follower=request.user, following=target_user).exists()
    )

    followers_count = Follow.objects.filter(following=target_user).count()
    following_count = Follow.objects.filter(follower=target_user).count()

    posts_qs = (
        Post.objects.filter(author=target_user)
        .select_related('author', 'author__profile')
        .prefetch_related(
            Prefetch('comments', queryset=Comment.objects.select_related('author', 'author__profile')),
        )
        .annotate(likes_count=Count('likes', distinct=True), comments_count=Count('comments', distinct=True))
        .order_by('-created_at', '-id')
    )
    liked_post_ids = set(
        Like.objects.filter(user=request.user, post__in=posts_qs).values_list('post_id', flat=True)
    )

    return render(
        request,
        'profiles/profile_detail.html',
        {
            'profile_user': target_user,
            'profile': profile,
            'is_own_profile': is_own_profile,
            'is_following': is_following,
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
        },
    )
