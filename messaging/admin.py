from django.contrib import admin

from .models import Conversation, Message, TypingState, UserPresence


class ReadOnlyModelAdmin(admin.ModelAdmin):
    def get_readonly_fields(self, request, obj=None):
        return tuple(field.name for field in self.model._meta.fields)

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return request.method in ('GET', 'HEAD')

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(Conversation)
class ConversationAdmin(ReadOnlyModelAdmin):
    list_display = ('id', 'user_low', 'user_high', 'created_at')
    search_fields = ('user_low__username', 'user_high__username')


@admin.register(Message)
class MessageAdmin(ReadOnlyModelAdmin):
    list_display = ('id', 'conversation', 'sender', 'created_at', 'read_at')
    search_fields = ('sender__username', 'body')
    list_filter = ('created_at', 'read_at')


@admin.register(UserPresence)
class UserPresenceAdmin(ReadOnlyModelAdmin):
    list_display = ('user', 'is_active', 'online_now', 'last_seen')
    list_filter = ('is_active',)
    search_fields = ('user__username', 'user__email')

    @admin.display(boolean=True, description='Online now')
    def online_now(self, obj):
        return obj.is_online


@admin.register(TypingState)
class TypingStateAdmin(ReadOnlyModelAdmin):
    list_display = ('conversation', 'user', 'updated_at')
    search_fields = ('user__username', 'conversation__user_low__username', 'conversation__user_high__username')
