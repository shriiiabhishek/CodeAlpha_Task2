from network.models import Follow
from posts.models import Post


def current_user_summary(request):
    if not request.user.is_authenticated:
        return {}

    user = request.user
    profile = getattr(user, 'profile', None)
    return {
        'nav_profile': profile,
        'nav_followers_count': Follow.objects.filter(following=user).count(),
        'nav_following_count': Follow.objects.filter(follower=user).count(),
        'nav_posts_count': Post.objects.filter(author=user).count(),
    }
