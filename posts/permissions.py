from django.shortcuts import get_object_or_404

from network.models import Connection, UserBlock
from django.db.models import Q
from .models import Post


def can_view_post(user, post):
    if user.is_authenticated and UserBlock.objects.filter(Q(blocker=user, blocked=post.author) | Q(blocker=post.author, blocked=user)).exists():
        return False
    if not post.author.profile.is_private or post.author_id == user.pk:
        return True
    return Connection.between(user, post.author).exists()


def get_visible_post(user, post_id):
    post = get_object_or_404(Post.objects.select_related('author__profile'), pk=post_id)
    if not can_view_post(user, post):
        from django.http import Http404
        raise Http404
    return post
