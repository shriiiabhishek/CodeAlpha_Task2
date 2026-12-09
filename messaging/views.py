from datetime import timedelta
from django.contrib.auth.decorators import login_required
from django.core.exceptions import ValidationError
from django.db.models import Count, Prefetch, Q
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_GET, require_http_methods, require_POST
from network.models import Notification
from .access import can_message_users, connected_user_ids
from .models import Conversation, Message, TypingState, UserPresence, validate_message_attachment
from django.contrib.auth.models import User


@login_required
@require_GET
def inbox(request):
    connected_ids = connected_user_ids(request.user)
    if connected_ids:
        conversations = Conversation.objects.filter(
            Q(user_low=request.user, user_high_id__in=connected_ids)
            | Q(user_high=request.user, user_low_id__in=connected_ids)
        )
    else:
        conversations = Conversation.objects.none()
    conversations = conversations.select_related(
        'user_low__profile', 'user_high__profile'
    ).annotate(
        unread_count=Count(
            'messages',
            filter=Q(messages__read_at__isnull=True) & ~Q(messages__sender=request.user),
        )
    ).prefetch_related(
        Prefetch(
            'messages',
            queryset=Message.objects.select_related('sender').order_by('-created_at')[:1],
            to_attr='latest_messages',
        )
    )
    query = request.GET.get('q', '').strip()
    if query:
        conversations = conversations.filter(Q(user_low__username__icontains=query) | Q(user_high__username__icontains=query) | Q(user_low__profile__full_name__icontains=query) | Q(user_high__profile__full_name__icontains=query)).distinct()
    conversations = list(conversations)
    for conversation in conversations:
        conversation.last_message = conversation.latest_messages[0] if conversation.latest_messages else None
    search_users = User.objects.none()
    if query and connected_ids:
        search_users = User.objects.filter(pk__in=connected_ids).select_related('profile').filter(
            Q(username__icontains=query)
            | Q(profile__full_name__icontains=query)
            | Q(profile__headline__icontains=query)
        )
    return render(
        request,
        'messaging/inbox.html',
        {'conversations': conversations, 'query': query, 'search_users': search_users},
    )


@login_required
@require_POST
def presence_heartbeat(request):
    return JsonResponse({'active': True})


@login_required
@require_http_methods(['GET', 'POST'])
def start_conversation(request, username):
    recipient = get_object_or_404(User, username=username)
    if recipient == request.user:
        return JsonResponse({'error': 'You cannot message yourself.'}, status=400)
    if not can_message_users(request.user, recipient):
        return JsonResponse({'error': 'Only accepted connections can message each other.'}, status=403)
    low, high = sorted((request.user, recipient), key=lambda user: user.pk)
    conversation, _ = Conversation.objects.get_or_create(user_low=low, user_high=high)
    if request.method == 'GET':
        return redirect('messaging:conversation', conversation_id=conversation.pk)
    return JsonResponse({'conversation_id': conversation.pk, 'url': f'/messages/{conversation.pk}/'})


@login_required
@require_GET
def conversation_view(request, conversation_id):
    conversation = get_object_or_404(Conversation.objects.select_related('user_low__profile', 'user_high__profile'), pk=conversation_id)
    if not conversation.includes(request.user):
        return JsonResponse({'error': 'Not a participant.'}, status=404)
    other_user = conversation.other(request.user)
    if not can_message_users(request.user, other_user):
        return JsonResponse({'error': 'Conversation unavailable.'}, status=404)
    UserPresence.objects.update_or_create(user=request.user, defaults={'last_seen': timezone.now()})
    if request.GET.get('typing') == '1':
        TypingState.objects.update_or_create(conversation=conversation, user=request.user, defaults={'updated_at': timezone.now()})
    else:
        TypingState.objects.filter(conversation=conversation, user=request.user).delete()
    unread = conversation.messages.filter(read_at__isnull=True).exclude(sender=request.user)
    unread.update(read_at=timezone.now())
    messages = list(conversation.messages.select_related('sender').order_by('-created_at', '-id')[:200])
    messages.reverse()
    other = other_user
    if request.headers.get('Accept', '').startswith('application/json'):
        typing = TypingState.objects.filter(conversation=conversation, updated_at__gte=timezone.now() - timedelta(seconds=10)).exclude(user=request.user).exists()
        presence = getattr(other, 'presence', None)
        return JsonResponse({'conversation_id': conversation.pk, 'other_user': other.username, 'other_online': bool(presence and presence.is_online), 'typing': typing, 'messages': [
            {'id': m.pk, 'sender': m.sender.username, 'body': m.body, 'attachment': m.attachment.url if m.attachment else '', 'sent_at': m.created_at.isoformat(), 'read': m.read_at is not None}
            for m in messages]})
    return render(request, 'messaging/conversation.html', {'conversation': conversation, 'other_user': other, 'messages': messages})


@login_required
@require_POST
def send_message(request, conversation_id):
    conversation = get_object_or_404(Conversation, pk=conversation_id)
    if not conversation.includes(request.user):
        return JsonResponse({'error': 'Not a participant.'}, status=404)
    other_user = conversation.other(request.user)
    if not can_message_users(request.user, other_user):
        return JsonResponse({'error': 'Conversation unavailable.'}, status=404)
    body = request.POST.get('body', '').strip()[:4000]
    attachment = request.FILES.get('attachment')
    if attachment:
        try:
            validate_message_attachment(attachment)
        except ValidationError as exc:
            return JsonResponse({'error': exc.messages[0]}, status=400)
    if not body and not attachment:
        return JsonResponse({'error': 'Message text or an attachment is required.'}, status=400)
    message = Message(conversation=conversation, sender=request.user, body=body, attachment=attachment or '')
    message.full_clean(exclude=['attachment'])
    message.save()
    recipient = conversation.other(request.user)
    Notification.objects.create(recipient=recipient, actor=request.user, kind='new_message', message=f'New message from {request.user.username}.', url=f'/messages/{conversation.pk}/')
    return JsonResponse({'id': message.pk, 'body': message.body, 'sender': request.user.username, 'attachment': message.attachment.url if message.attachment else '', 'sent_at': message.created_at.isoformat()}, status=201)


@login_required
@require_POST
def delete_message(request, message_id):
    message = get_object_or_404(Message.objects.select_related('conversation'), pk=message_id)
    if message.sender_id != request.user.pk or not message.conversation.includes(request.user):
        return JsonResponse({'error': 'You can only delete your own messages.'}, status=403)
    if not can_message_users(request.user, message.conversation.other(request.user)):
        return JsonResponse({'error': 'Conversation unavailable.'}, status=404)
    message.delete()
    return JsonResponse({'deleted': True})
