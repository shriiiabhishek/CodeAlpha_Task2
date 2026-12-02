from rest_framework import serializers

from .models import Comment, Post


class CommentSerializer(serializers.ModelSerializer):
    author_username = serializers.CharField(source='author.username', read_only=True)
    author_name = serializers.SerializerMethodField()

    class Meta:
        model = Comment
        fields = ['id', 'post', 'author_username', 'author_name', 'content', 'created_at']
        read_only_fields = ['id', 'post', 'author_username', 'author_name', 'created_at']

    def get_author_name(self, obj):
        profile = getattr(obj.author, 'profile', None)
        return profile.display_name if profile else obj.author.username


class PostSerializer(serializers.ModelSerializer):
    author_username = serializers.CharField(source='author.username', read_only=True)
    author_name = serializers.SerializerMethodField()
    likes_count = serializers.SerializerMethodField()
    comments_count = serializers.SerializerMethodField()
    liked_by_me = serializers.SerializerMethodField()
    image_url = serializers.SerializerMethodField()
    comments = CommentSerializer(many=True, read_only=True)

    class Meta:
        model = Post
        fields = [
            'id',
            'author_username',
            'author_name',
            'content',
            'image',
            'image_url',
            'likes_count',
            'comments_count',
            'liked_by_me',
            'comments',
            'created_at',
            'updated_at',
        ]
        read_only_fields = ['id', 'author_username', 'author_name', 'created_at', 'updated_at']

    def get_author_name(self, obj):
        profile = getattr(obj.author, 'profile', None)
        return profile.display_name if profile else obj.author.username

    def get_likes_count(self, obj):
        return obj.likes.count()

    def get_comments_count(self, obj):
        return obj.comments.count()

    def get_liked_by_me(self, obj):
        request = self.context.get('request')
        if request and request.user.is_authenticated:
            return obj.likes.filter(user=request.user).exists()
        return False

    def get_image_url(self, obj):
        return obj.image.url if obj.image else ''
