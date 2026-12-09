from django.contrib.auth.signals import user_logged_in, user_logged_out
from django.dispatch import receiver
from django.utils import timezone

from .models import UserPresence


@receiver(user_logged_in)
def mark_user_logged_in(sender, request, user, **kwargs):
    if request is not None:
        UserPresence.objects.update_or_create(
            user=user,
            defaults={'last_seen': timezone.now(), 'is_active': True},
        )


@receiver(user_logged_out)
def mark_user_logged_out(sender, request, user, **kwargs):
    if user is not None:
        UserPresence.objects.filter(user=user).update(
            last_seen=timezone.now(),
            is_active=False,
        )
