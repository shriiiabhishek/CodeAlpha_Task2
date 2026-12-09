from network.models import Connection, Follow, Notification
from posts.models import Post
from django.db.models import Q
from messaging.models import Message
from messaging.access import connected_user_ids


def current_user_summary(request):
    if not request.user.is_authenticated:
        return {}

    user = request.user
    profile = getattr(user, 'profile', None)
    connected_ids = connected_user_ids(user)
    if connected_ids:
        unread_messages = Message.objects.filter(
            read_at__isnull=True,
            conversation__user_low=user,
            conversation__user_high_id__in=connected_ids,
        ).exclude(sender=user).count() + Message.objects.filter(
            read_at__isnull=True,
            conversation__user_high=user,
            conversation__user_low_id__in=connected_ids,
        ).exclude(sender=user).count()
    else:
        unread_messages = 0

    return {
        'nav_profile': profile,
        'nav_followers_count': Follow.objects.filter(following=user).count(),
        'nav_following_count': Follow.objects.filter(follower=user).count(),
        'nav_posts_count': Post.objects.filter(author=user).count(),
        'nav_unread_notifications': Notification.objects.filter(recipient=user, is_read=False).count(),
        'nav_connections_count': Connection.objects.filter(Q(user_low=user) | Q(user_high=user)).count(),
        'nav_unread_messages': unread_messages,
    }
