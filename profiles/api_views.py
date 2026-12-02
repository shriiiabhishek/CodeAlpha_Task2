from django.db.models import Q
from django.shortcuts import get_object_or_404
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import UserProfile
from .serializers import UserProfileSerializer


class MemberSearchAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        query = request.GET.get('q', '').strip()
        qs = UserProfile.objects.select_related('user').all()
        if query:
            qs = qs.filter(
                Q(full_name__icontains=query)
                | Q(user__username__icontains=query)
                | Q(headline__icontains=query)
                | Q(skills__icontains=query)
                | Q(location__icontains=query)
            )
        serializer = UserProfileSerializer(qs[:30], many=True, context={'request': request})
        return Response({'results': serializer.data, 'count': len(serializer.data)})


class ProfileDetailAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, username):
        profile = get_object_or_404(UserProfile.objects.select_related('user'), user__username=username)
        serializer = UserProfileSerializer(profile, context={'request': request})
        return Response(serializer.data)
