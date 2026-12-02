from django.contrib.auth.models import User
from django.db import IntegrityError
from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import Follow


class ToggleFollowAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, username):
        target_user = get_object_or_404(User, username=username)
        if target_user == request.user:
            return Response(
                {'detail': 'You cannot follow yourself.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        existing = Follow.objects.filter(follower=request.user, following=target_user).first()
        if existing:
            existing.delete()
            is_following = False
        else:
            try:
                Follow.objects.create(follower=request.user, following=target_user)
                is_following = True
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
