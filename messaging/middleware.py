from datetime import timedelta

from django.utils import timezone

from .models import UserPresence


class UserActivityMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        user = getattr(request, 'user', None)
        if user is not None and user.is_authenticated:
            now = timezone.now()
            UserPresence.objects.filter(
                is_active=True,
                last_seen__lt=now - timedelta(minutes=2),
            ).update(is_active=False)
            presence, created = UserPresence.objects.get_or_create(
                user_id=user.pk,
                defaults={'last_seen': now, 'is_active': True},
            )
            if not created:
                updates = {}
                if not presence.is_active:
                    updates['is_active'] = True
                if presence.last_seen < now - timedelta(seconds=30):
                    updates['last_seen'] = now
                if updates:
                    UserPresence.objects.filter(pk=presence.pk).update(**updates)
        return self.get_response(request)
