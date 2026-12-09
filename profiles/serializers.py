from rest_framework import serializers

from network.models import Connection, Follow
from .models import UserProfile


class UserProfileSerializer(serializers.ModelSerializer):
    username = serializers.CharField(source='user.username', read_only=True)
    user_id = serializers.IntegerField(source='user.id', read_only=True)
    display_name = serializers.CharField(read_only=True)
    initials = serializers.CharField(read_only=True)
    skills_list = serializers.ListField(child=serializers.CharField(), read_only=True)
    avatar_url = serializers.SerializerMethodField()
    followers_count = serializers.SerializerMethodField()
    following_count = serializers.SerializerMethodField()
    is_following = serializers.SerializerMethodField()

    class Meta:
        model = UserProfile
        fields = [
            'user_id',
            'username',
            'full_name',
            'display_name',
            'initials',
            'headline',
            'about',
            'education',
            'skills',
            'skills_list',
            'location',
            'contact_info',
            'avatar_url',
            'followers_count',
            'following_count',
            'is_following',
            'is_private',
        ]

    def get_avatar_url(self, obj):
        if obj.is_private and not self._can_view(obj):
            return ''
        return obj.avatar.url if obj.avatar else ''

    def _can_view(self, obj):
        request = self.context.get('request')
        return bool(request and request.user.is_authenticated and (request.user == obj.user or Connection.between(request.user, obj.user).exists()))

    def to_representation(self, instance):
        data = super().to_representation(instance)
        request = self.context.get('request')
        allowed = request and request.user.is_authenticated and (request.user == instance.user or Connection.between(request.user, instance.user).exists())
        if instance.is_private and not allowed:
            for key in ('about', 'education', 'skills', 'skills_list', 'location', 'contact_info', 'avatar_url'):
                data.pop(key, None)
        return data

    def get_followers_count(self, obj):
        return Follow.objects.filter(following=obj.user).count()

    def get_following_count(self, obj):
        return Follow.objects.filter(follower=obj.user).count()

    def get_is_following(self, obj):
        request = self.context.get('request')
        if request and request.user.is_authenticated and request.user != obj.user:
            return Follow.objects.filter(follower=request.user, following=obj.user).exists()
        return False
