from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.db import IntegrityError
from django.db.models import Count, Prefetch, Q
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils.timesince import timesince
from django.views.decorators.http import require_POST

from network.models import Connection, Follow, Notification, UserBlock
from profiles.models import UserProfile
from .forms import CommentForm, PostForm
from .models import Comment, Like, Post
from .permissions import get_visible_post


def _is_ajax(request):
    return (
        request.headers.get('X-Requested-With') == 'XMLHttpRequest'
        or 'application/json' in request.headers.get('Accept', '')
    )


def _visible_posts(user):
    connected = Connection.objects.filter(Q(user_low=user) | Q(user_high=user)).values_list('user_low_id', 'user_high_id')
    allowed = set()
    for low, high in connected:
        allowed.add(high if low == user.pk else low)
    pairs = UserBlock.objects.filter(Q(blocker=user) | Q(blocked=user)).values_list('blocker_id', 'blocked_id')
    hidden = {second if first == user.pk else first for first, second in pairs}
    return (Q(author__profile__is_private=False) | Q(author=user) | Q(author_id__in=allowed)) & ~Q(author_id__in=hidden)


@login_required
def home_feed_view(request):
    feed_filter = request.GET.get('filter', 'all')
    following_ids = list(
        Follow.objects.filter(follower=request.user).values_list('following_id', flat=True)
    )

    posts_qs = (
        Post.objects.filter(_visible_posts(request.user)).select_related('author', 'author__profile')
        .prefetch_related(
            Prefetch('comments', queryset=Comment.objects.select_related('author', 'author__profile')),
        )
        .annotate(likes_count=Count('likes', distinct=True), comments_count=Count('comments', distinct=True))
        .order_by('-created_at', '-id')
    )

    if feed_filter == 'following':
        posts_qs = posts_qs.filter(author_id__in=following_ids + [request.user.id])

    liked_post_ids = set(
        Like.objects.filter(user=request.user, post__in=posts_qs).values_list('post_id', flat=True)
    )

    suggested_profiles = (
        UserProfile.objects.select_related('user')
        .exclude(user=request.user)
        .exclude(user_id__in=following_ids)
        .annotate(followers_count=Count('user__follower_relations', distinct=True))
        .order_by('-followers_count', 'full_name')[:4]
    )

    popular_profiles = (
        UserProfile.objects.select_related('user')
        .exclude(user=request.user)
        .annotate(
            followers_count=Count('user__follower_relations', distinct=True),
            posts_count=Count('user__posts', distinct=True),
        )
        .order_by('-followers_count', '-posts_count')[:4]
    )

    return render(
        request,
        'posts/home.html',
        {
            'posts': posts_qs,
            'liked_post_ids': liked_post_ids,
            'post_form': PostForm(),
            'comment_form': CommentForm(),
            'feed_filter': feed_filter,
            'suggested_profiles': suggested_profiles,
            'popular_profiles': popular_profiles,
            'following_ids': set(following_ids),
        },
    )


@login_required
@require_POST
def create_post_view(request):
    form = PostForm(request.POST, request.FILES)
    if form.is_valid():
        post = form.save(commit=False)
        post.author = request.user
        post.save()
        messages.success(request, 'Your post has been published.')
    else:
        for error in form.non_field_errors():
            messages.error(request, error)
        for field_errors in form.errors.values():
            for error in field_errors:
                if error not in form.non_field_errors():
                    messages.error(request, error)
    return redirect('posts:home')


@login_required
def edit_post_view(request, post_id):
    post = get_visible_post(request.user, post_id)
    if post.author != request.user:
        raise PermissionDenied('You can only edit your own posts.')

    if request.method == 'POST':
        form = PostForm(request.POST, request.FILES, instance=post)
        if form.is_valid():
            updated = form.save(commit=False)
            if form.cleaned_data.get('remove_image') and not request.FILES.get('image'):
                if updated.image:
                    updated.image.delete(save=False)
                updated.image = None
            updated.save()
            if _is_ajax(request):
                return JsonResponse({
                    'status': 'ok',
                    'post_id': updated.id,
                    'content': updated.content,
                    'image_url': updated.image.url if updated.image else '',
                    'is_edited': updated.is_edited,
                })
            messages.success(request, 'Post updated successfully.')
            next_url = request.POST.get('next')
            if next_url and next_url.startswith('/') and not next_url.startswith('//'):
                return redirect(next_url)
            return redirect('posts:home')

        if _is_ajax(request):
            error_msg = next(iter(form.non_field_errors()), 'Invalid post content.')
            return JsonResponse({'status': 'error', 'error': error_msg}, status=400)
    else:
        form = PostForm(instance=post)

    return render(request, 'posts/edit_post.html', {'form': form, 'post': post})


@login_required
@require_POST
def delete_post_view(request, post_id):
    post = get_visible_post(request.user, post_id)
    if post.author != request.user:
        raise PermissionDenied('You can only delete your own posts.')

    if post.image:
        post.image.delete(save=False)
    post.delete()

    if _is_ajax(request):
        return JsonResponse({'status': 'ok', 'deleted': True, 'post_id': post_id})

    messages.success(request, 'Post deleted.')
    next_url = request.POST.get('next')
    if next_url and next_url.startswith('/') and not next_url.startswith('//'):
        return redirect(next_url)
    return redirect('posts:home')


@login_required
@require_POST
def toggle_like_view(request, post_id):
    post = get_visible_post(request.user, post_id)
    existing = Like.objects.filter(post=post, user=request.user).first()
    if existing:
        existing.delete()
        liked = False
    else:
        try:
            Like.objects.create(post=post, user=request.user)
            liked = True
            if post.author_id != request.user.pk:
                Notification.objects.create(recipient=post.author, actor=request.user, kind='post_liked', message=f'{request.user.username} liked your post.', url='/')
        except IntegrityError:
            liked = True

    likes_count = Like.objects.filter(post=post).count()
    if _is_ajax(request):
        return JsonResponse({
            'status': 'ok',
            'post_id': post.id,
            'liked': liked,
            'likes_count': likes_count,
        })
    return redirect(request.META.get('HTTP_REFERER') or 'posts:home')


@login_required
@require_POST
def add_comment_view(request, post_id):
    post = get_visible_post(request.user, post_id)
    form = CommentForm(request.POST)

    if form.is_valid():
        comment = form.save(commit=False)
        comment.post = post
        comment.author = request.user
        comment.save()
        if post.author_id != request.user.pk:
            Notification.objects.create(recipient=post.author, actor=request.user, kind='new_comment', message=f'{request.user.username} commented on your post.', url='/')

        comments_count = Comment.objects.filter(post=post).count()
        profile = request.user.profile
        if _is_ajax(request):
            return JsonResponse({
                'status': 'ok',
                'comment': {
                    'id': comment.id,
                    'content': comment.content,
                    'author_name': profile.display_name,
                    'author_username': request.user.username,
                    'author_headline': profile.headline,
                    'author_initials': profile.initials,
                    'author_avatar_url': profile.avatar.url if profile.avatar else '',
                    'profile_url': reverse('profiles:detail', args=[request.user.username]),
                    'delete_url': reverse('posts:delete_comment', args=[comment.id]),
                    'created_at_display': f'{timesince(comment.created_at)} ago',
                    'can_delete': True,
                },
                'comments_count': comments_count,
            })
        messages.success(request, 'Comment added.')
    elif _is_ajax(request):
        error_msg = form.errors.get('content', ['Invalid comment.'])[0]
        return JsonResponse({'status': 'error', 'error': error_msg}, status=400)
    else:
        messages.error(request, 'Comment cannot be empty.')

    return redirect(request.META.get('HTTP_REFERER') or 'posts:home')


@login_required
@require_POST
def delete_comment_view(request, comment_id):
    comment = get_object_or_404(Comment, pk=comment_id)
    if comment.author != request.user:
        raise PermissionDenied('You can only delete your own comments.')

    post_id = comment.post_id
    comment.delete()
    comments_count = Comment.objects.filter(post_id=post_id).count()

    if _is_ajax(request):
        return JsonResponse({
            'status': 'ok',
            'deleted': True,
            'comment_id': comment_id,
            'post_id': post_id,
            'comments_count': comments_count,
        })
    messages.success(request, 'Comment deleted.')
    return redirect(request.META.get('HTTP_REFERER') or 'posts:home')
