from django.db.models import Q

from .models import Connection, ConnectionRequest


def connection_status_ids(user):
    if not getattr(user, 'is_authenticated', False):
        return {'connected_ids': set(), 'pending_ids': set(), 'rejected_ids': set()}

    pairs = Connection.objects.filter(Q(user_low=user) | Q(user_high=user)).values_list(
        'user_low_id', 'user_high_id'
    )
    connected_ids = {
        high if low == user.pk else low
        for low, high in pairs
    }

    requests = ConnectionRequest.objects.filter(
        Q(sender=user) | Q(recipient=user)
    ).order_by('-created_at', '-pk').values_list('sender_id', 'recipient_id', 'status')
    pending_ids = set()
    rejected_ids = set()
    seen_ids = set()
    for sender_id, recipient_id, status in requests:
        other_id = recipient_id if sender_id == user.pk else sender_id
        if other_id in seen_ids:
            continue
        seen_ids.add(other_id)
        if status == ConnectionRequest.PENDING:
            pending_ids.add(other_id)
        elif status == ConnectionRequest.REJECTED:
            rejected_ids.add(other_id)

    pending_ids -= connected_ids
    rejected_ids -= connected_ids | pending_ids
    return {
        'connected_ids': connected_ids,
        'pending_ids': pending_ids,
        'rejected_ids': rejected_ids,
    }


def profile_connection_state(user, target):
    if not getattr(user, 'is_authenticated', False) or user == target:
        return 'not_connected', None

    connection = Connection.between(user, target)
    if connection.exists():
        return 'connected', None

    request = ConnectionRequest.objects.filter(
        Q(sender=user, recipient=target) | Q(sender=target, recipient=user)
    ).order_by('-created_at').first()
    if request and request.status == ConnectionRequest.PENDING:
        return 'pending', request
    if request and request.status == ConnectionRequest.REJECTED:
        return 'rejected', request
    return 'not_connected', None
