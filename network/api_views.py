from django.contrib.auth.models import User
from django.db import IntegrityError
from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from django.db.models import Q
from .models import Connection, Follow, Notification, UserBlock


class ToggleFollowAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, username):
        target_user = get_object_or_404(User, username=username)
        if target_user == request.user:
            return Response(
                {'detail': 'You cannot follow yourself.'},
                status=status.HTTP_400_BAD_REQUEST,
            )
        if UserBlock.objects.filter(Q(blocker=request.user, blocked=target_user) | Q(blocker=target_user, blocked=request.user)).exists():
            return Response({'detail': 'Member unavailable.'}, status=status.HTTP_404_NOT_FOUND)
        if target_user.profile.is_private and not Connection.between(request.user, target_user).exists():
            return Response({'detail': 'Send a connection request to follow this private profile.'}, status=status.HTTP_403_FORBIDDEN)

        existing = Follow.objects.filter(follower=request.user, following=target_user).first()
        if existing:
            existing.delete()
            is_following = False
        else:
            try:
                Follow.objects.create(follower=request.user, following=target_user)
                is_following = True
                Notification.objects.create(recipient=target_user, actor=request.user, kind='new_follower', message=f'{request.user.username} started following you.', url=f'/profiles/{request.user.username}/')
            except IntegrityError:
                is_following = True

        return Response(
            {
                'username': target_user.username,
                'following': is_following,
                'followers_count': Follow.objects.filter(following=target_user).count(),
                'my_following_count': Follow.objects.filter(follower=request.user).count(),
            }
        )
