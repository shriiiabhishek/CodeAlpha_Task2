import os
import uuid
from django.contrib.auth.models import User
from django.db import models


def avatar_upload_path(instance, filename):
    ext = os.path.splitext(filename)[1].lower() or '.jpg'
    return f'avatars/{uuid.uuid4().hex}{ext}'


class UserProfile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='profile')
    full_name = models.CharField(max_length=120, blank=True)
    headline = models.CharField(max_length=180, blank=True)
    about = models.TextField(max_length=2000, blank=True)
    education = models.TextField(max_length=1000, blank=True)
    skills = models.CharField(max_length=500, blank=True)
    location = models.CharField(max_length=120, blank=True)
    contact_info = models.CharField(max_length=180, blank=True)
    is_private = models.BooleanField(default=False)
    avatar = models.ImageField(upload_to=avatar_upload_path, blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['full_name', 'user__username']

    def __str__(self):
        return f'{self.display_name} (@{self.user.username})'

    @property
    def display_name(self):
        if self.full_name.strip():
            return self.full_name.strip()
        full = self.user.get_full_name().strip()
        return full if full else self.user.username

    @property
    def initials(self):
        parts = self.display_name.split()
        if len(parts) >= 2:
            return (parts[0][0] + parts[-1][0]).upper()
        return self.display_name[:2].upper()

    @property
    def skills_list(self):
        return [item.strip() for item in self.skills.split(',') if item.strip()]
