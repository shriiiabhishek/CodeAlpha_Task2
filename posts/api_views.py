from django.db import IntegrityError
from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.exceptions import PermissionDenied
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import Comment, Like, Post
from .permissions import can_view_post, get_visible_post
from network.models import Notification
from .serializers import CommentSerializer, PostSerializer


class PostListCreateAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        posts = Post.objects.select_related('author', 'author__profile').prefetch_related('comments', 'likes')
        posts = [post for post in posts if can_view_post(request.user, post)]
        serializer = PostSerializer(posts[:50], many=True, context={'request': request})
        return Response({'results': serializer.data})

    def post(self, request):
        serializer = PostSerializer(data=request.data, context={'request': request})
        if serializer.is_valid():
            content = (serializer.validated_data.get('content') or '').strip()
            image = serializer.validated_data.get('image')
            if not content and not image:
                return Response({'detail': 'Post content or image is required.'}, status=status.HTTP_400_BAD_REQUEST)
            post = serializer.save(author=request.user, content=content)
            return Response(PostSerializer(post, context={'request': request}).data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class PostDetailAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, post_id):
        post = get_visible_post(request.user, post_id)
        return Response(PostSerializer(post, context={'request': request}).data)

    def patch(self, request, post_id):
        post = get_visible_post(request.user, post_id)
        if post.author != request.user:
            raise PermissionDenied('You can only edit your own posts.')
        serializer = PostSerializer(post, data=request.data, partial=True, context={'request': request})
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    def delete(self, request, post_id):
        post = get_visible_post(request.user, post_id)
        if post.author != request.user:
            raise PermissionDenied('You can only delete your own posts.')
        if post.image:
            post.image.delete(save=False)
        post.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


class ToggleLikeAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, post_id):
        post = get_visible_post(request.user, post_id)
        existing = Like.objects.filter(post=post, user=request.user).first()
        if existing:
            existing.delete()
            liked = False
        else:
            try:
                Like.objects.create(post=post, user=request.user)
                liked = True
                if post.author_id != request.user.pk:
                    Notification.objects.create(recipient=post.author, actor=request.user, kind='post_liked', message=f'{request.user.username} liked your post.', url='/')
            except IntegrityError:
                liked = True
        return Response({'post_id': post.id, 'liked': liked, 'likes_count': post.likes.count()})


class CommentCreateAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, post_id):
        post = get_visible_post(request.user, post_id)
        serializer = CommentSerializer(data=request.data)
        if serializer.is_valid():
            content = serializer.validated_data['content'].strip()
            if not content:
                return Response({'detail': 'Comment cannot be empty.'}, status=status.HTTP_400_BAD_REQUEST)
            comment = Comment.objects.create(post=post, author=request.user, content=content)
            if post.author_id != request.user.pk:
                Notification.objects.create(recipient=post.author, actor=request.user, kind='new_comment', message=f'{request.user.username} commented on your post.', url='/')
            return Response(CommentSerializer(comment).data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class CommentDeleteAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def delete(self, request, comment_id):
        comment = get_object_or_404(Comment, pk=comment_id)
        if comment.author != request.user:
            raise PermissionDenied('You can only delete your own comments.')
        comment.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)
