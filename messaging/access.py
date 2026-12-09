from django.db.models import Q

from network.models import Connection, UserBlock


def can_message_users(first, second):
    if (
        not getattr(first, 'is_authenticated', False)
        or not getattr(second, 'is_authenticated', False)
        or first.pk == second.pk
    ):
        return False
    if not Connection.between(first, second).exists():
        return False
    return not UserBlock.objects.filter(
        Q(blocker=first, blocked=second) | Q(blocker=second, blocked=first)
    ).exists()


def connected_user_ids(user):
    pairs = Connection.objects.filter(Q(user_low=user) | Q(user_high=user)).values_list(
        'user_low_id', 'user_high_id'
    )
    connected_ids = {
        high if low == user.pk else low
        for low, high in pairs
    }
    if not connected_ids:
        return set()
    blocked_ids = set(
        UserBlock.objects.filter(Q(blocker=user) | Q(blocked=user)).values_list(
            'blocker_id', 'blocked_id'
        ).distinct()
    )
    blocked_ids = {
        second if first == user.pk else first
        for first, second in blocked_ids
    }
    return connected_ids - blocked_ids
