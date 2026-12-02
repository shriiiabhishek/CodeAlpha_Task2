from rest_framework import serializers

from network.models import Follow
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
        ]

    def get_avatar_url(self, obj):
        return obj.avatar.url if obj.avatar else ''

    def get_followers_count(self, obj):
        return Follow.objects.filter(following=obj.user).count()

    def get_following_count(self, obj):
        return Follow.objects.filter(follower=obj.user).count()

    def get_is_following(self, obj):
        request = self.context.get('request')
        if request and request.user.is_authenticated and request.user != obj.user:
            return Follow.objects.filter(follower=request.user, following=obj.user).exists()
        return False
