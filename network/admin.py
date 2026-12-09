from django.contrib import admin
from .models import Connection, ConnectionRequest, Follow, Notification, SkillEndorsement, UserBlock, UserReport


@admin.register(Follow)
class FollowAdmin(admin.ModelAdmin):
    list_display = ('id', 'follower', 'following', 'created_at')
    search_fields = ('follower__username', 'following__username')


admin.site.register([Connection, ConnectionRequest, Notification, SkillEndorsement, UserBlock, UserReport])
