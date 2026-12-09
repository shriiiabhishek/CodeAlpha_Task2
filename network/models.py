from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.db import models
from django.db.models import F, Q
from django.utils import timezone


class ConnectionRequest(models.Model):
    PENDING = 'pending'
    ACCEPTED = 'accepted'
    REJECTED = 'rejected'
    CANCELED = 'canceled'
    STATUS_CHOICES = [(v, v.title()) for v in (PENDING, ACCEPTED, REJECTED, CANCELED)]
    sender = models.ForeignKey(User, on_delete=models.CASCADE, related_name='sent_connection_requests')
    recipient = models.ForeignKey(User, on_delete=models.CASCADE, related_name='received_connection_requests')
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default=PENDING)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']
        constraints = [
            models.CheckConstraint(check=~Q(sender=F('recipient')), name='prevent_self_connection_request'),
            models.UniqueConstraint(fields=['sender', 'recipient'], condition=Q(status='pending'), name='unique_pending_connection_direction'),
        ]
        indexes = [models.Index(fields=['recipient', 'status']), models.Index(fields=['sender', 'status'])]


class Connection(models.Model):
    user_low = models.ForeignKey(User, on_delete=models.CASCADE, related_name='connections_as_low')
    user_high = models.ForeignKey(User, on_delete=models.CASCADE, related_name='connections_as_high')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=['user_low', 'user_high'], name='unique_connection_pair'),
            models.CheckConstraint(check=Q(user_low__lt=F('user_high')), name='canonical_connection_pair'),
        ]

    @classmethod
    def between(cls, first, second):
        low, high = sorted((first, second), key=lambda user: user.pk)
        return cls.objects.filter(user_low=low, user_high=high)


class Notification(models.Model):
    TYPES = [(value, value.replace('_', ' ').title()) for value in (
        'connection_request', 'connection_accepted', 'new_follower', 'post_liked', 'new_comment',
        'new_message', 'job_application', 'assessment_result', 'interview_invitation', 'application_update')]
    recipient = models.ForeignKey(User, on_delete=models.CASCADE, related_name='notifications')
    actor = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='triggered_notifications')
    kind = models.CharField(max_length=32, choices=TYPES)
    message = models.CharField(max_length=240)
    url = models.CharField(max_length=500, blank=True)
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(default=timezone.now, db_index=True)

    class Meta:
        ordering = ['-created_at']
        indexes = [models.Index(fields=['recipient', 'is_read', '-created_at'])]


class UserBlock(models.Model):
    blocker = models.ForeignKey(User, on_delete=models.CASCADE, related_name='blocks_created')
    blocked = models.ForeignKey(User, on_delete=models.CASCADE, related_name='blocked_by_users')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=['blocker', 'blocked'], name='unique_user_block'),
            models.CheckConstraint(check=~Q(blocker=F('blocked')), name='prevent_self_block'),
        ]


class UserReport(models.Model):
    reporter = models.ForeignKey(User, on_delete=models.CASCADE, related_name='reports_made')
    reported = models.ForeignKey(User, on_delete=models.CASCADE, related_name='reports_received')
    reason = models.CharField(max_length=1000)
    created_at = models.DateTimeField(auto_now_add=True)
    resolved = models.BooleanField(default=False)

    class Meta:
        ordering = ['-created_at']
        constraints = [models.CheckConstraint(check=~Q(reporter=F('reported')), name='prevent_self_report')]


class SkillEndorsement(models.Model):
    endorser = models.ForeignKey(User, on_delete=models.CASCADE, related_name='skill_endorsements_made')
    recipient = models.ForeignKey(User, on_delete=models.CASCADE, related_name='skill_endorsements_received')
    skill = models.CharField(max_length=100)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=['endorser', 'recipient', 'skill'], name='unique_skill_endorsement'),
            models.CheckConstraint(check=~Q(endorser=F('recipient')), name='prevent_self_endorsement'),
        ]


class Follow(models.Model):
    follower = models.ForeignKey(User, on_delete=models.CASCADE, related_name='following_relations')
    following = models.ForeignKey(User, on_delete=models.CASCADE, related_name='follower_relations')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
        constraints = [
            models.UniqueConstraint(fields=['follower', 'following'], name='unique_follow_pair'),
            models.CheckConstraint(check=~Q(follower=F('following')), name='prevent_self_follow'),
        ]

    def clean(self):
        if self.follower_id and self.following_id and self.follower_id == self.following_id:
            raise ValidationError('You cannot follow yourself.')

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)

    def __str__(self):
        return f'{self.follower.username} -> {self.following.username}'
