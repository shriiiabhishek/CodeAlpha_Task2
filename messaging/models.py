import os
import uuid
from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.db.models import F, Q
from django.utils import timezone


def message_upload_path(instance, filename):
    ext = os.path.splitext(filename)[1].lower()
    return f'private/messages/{uuid.uuid4().hex}{ext}'


class Conversation(models.Model):
    user_low = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='conversations_as_low')
    user_high = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='conversations_as_high')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=['user_low', 'user_high'], name='unique_conversation_pair'),
            models.CheckConstraint(check=Q(user_low__lt=F('user_high')), name='canonical_conversation_pair'),
        ]

    @classmethod
    def between(cls, first, second):
        low, high = sorted((first, second), key=lambda user: user.pk)
        return cls.objects.filter(user_low=low, user_high=high)

    def includes(self, user):
        return user.pk in (self.user_low_id, self.user_high_id)

    def other(self, user):
        return self.user_high if user.pk == self.user_low_id else self.user_low


class Message(models.Model):
    conversation = models.ForeignKey(Conversation, on_delete=models.CASCADE, related_name='messages')
    sender = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='sent_messages')
    body = models.TextField(max_length=4000, blank=True)
    attachment = models.FileField(upload_to=message_upload_path, blank=True)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    read_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ['created_at', 'id']
        indexes = [
            models.Index(fields=['conversation', 'read_at', 'created_at']),
        ]

    @property
    def is_audio(self):
        return os.path.splitext(self.attachment.name)[1].lower() in {'.webm', '.wav', '.mp3', '.ogg'} if self.attachment else False

    def clean(self):
        if not self.body.strip() and not self.attachment:
            raise ValidationError('A message needs text or an attachment.')


class UserPresence(models.Model):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='presence')
    last_seen = models.DateTimeField(default=timezone.now, db_index=True)
    is_active = models.BooleanField(default=False, db_index=True)

    @property
    def is_online(self):
        return self.is_active and self.last_seen >= timezone.now() - timezone.timedelta(minutes=2)


class TypingState(models.Model):
    conversation = models.ForeignKey(Conversation, on_delete=models.CASCADE, related_name='typing_states')
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=['conversation', 'user'], name='unique_typing_user_conversation')]


def validate_message_attachment(upload):
    if upload.size > 12 * 1024 * 1024:
        raise ValidationError('Attachments must be 12 MB or smaller.')
    ext = os.path.splitext(upload.name)[1].lower()
    allowed = {
        '.pdf': 'application/pdf', '.docx': 'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
        '.png': 'image/png', '.jpg': 'image/jpeg', '.jpeg': 'image/jpeg', '.webp': 'image/webp',
        '.webm': 'audio/webm', '.wav': 'audio/wav', '.mp3': 'audio/mpeg', '.ogg': 'audio/ogg',
    }
    if ext not in allowed or upload.content_type != allowed[ext]:
        raise ValidationError('Use a PNG/JPG/WebP image, PDF/DOCX document, or WebM/WAV/MP3/OGG audio file.')
    upload.seek(0)
    signature = upload.read(12)
    upload.seek(0)
    if ext == '.pdf' and not signature.startswith(b'%PDF-'):
        raise ValidationError('File contents do not match a PDF.')
    if ext in {'.docx', '.doc'} and not signature.startswith(b'PK'):
        raise ValidationError('File contents do not match a DOCX document.')
    if ext in {'.jpg', '.jpeg'} and not signature.startswith(b'\xff\xd8\xff'):
        raise ValidationError('File contents do not match a JPEG image.')
    if ext == '.png' and not signature.startswith(b'\x89PNG\r\n\x1a\n'):
        raise ValidationError('File contents do not match a PNG image.')
