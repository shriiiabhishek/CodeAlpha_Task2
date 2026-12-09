from django.conf import settings
from django.contrib import admin
from django.db.models import Q
from django.urls import include, path, re_path
from django.views.static import serve
from django.http import Http404
from network.models import Connection
from posts.models import Post
from profiles.models import UserProfile
from jobs.models import Application
from messaging.models import Message
from network.models import UserBlock
from messaging.access import can_message_users


def protected_media_serve(request, path):
    private_profile = UserProfile.objects.filter(is_private=True, avatar=path).select_related('user').first()
    private_post = Post.objects.filter(image=path, author__profile__is_private=True).select_related('author').first()
    private_resume = Application.objects.filter(resume=path).select_related('applicant', 'job__company').first()
    private_message = Message.objects.filter(attachment=path).select_related('sender', 'conversation').first()
    if private_resume and (not request.user.is_authenticated or (request.user != private_resume.applicant and request.user.pk != private_resume.job.company.owner_id and not request.user.is_staff)):
        raise Http404
    if private_message:
        if not request.user.is_authenticated or not private_message.conversation.includes(request.user):
            raise Http404
        if not can_message_users(request.user, private_message.conversation.other(request.user)):
            raise Http404
    owner = private_profile.user if private_profile else private_post.author if private_post else None
    if private_message:
        other = private_message.conversation.other(request.user) if request.user.is_authenticated else None
        if other and UserBlock.objects.filter(Q(blocker=request.user, blocked=other) | Q(blocker=other, blocked=request.user)).exists():
            raise Http404
    if owner:
        if not request.user.is_authenticated or (request.user != owner and not Connection.between(request.user, owner).exists()):
            raise Http404
        if UserBlock.objects.filter(Q(blocker=request.user, blocked=owner) | Q(blocker=owner, blocked=request.user)).exists():
            raise Http404
    return serve(request, path, document_root=settings.MEDIA_ROOT)


urlpatterns = [
    path('admin/', admin.site.urls),
    path('accounts/', include('accounts.urls')),
    path('profiles/', include('profiles.urls')),
    path('network/', include('network.urls')),
    path('jobs/', include('jobs.urls')),
    path('messages/', include('messaging.urls')),
    path('analytics/', include('dashboard.urls')),
    path('', include('posts.urls')),
    re_path(r'^static/(?P<path>.*)$', serve, {'document_root': settings.BASE_DIR / 'static'}),
    re_path(r'^media/(?P<path>.*)$', protected_media_serve, name='protected_media'),
]
