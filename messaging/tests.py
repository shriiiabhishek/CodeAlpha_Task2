from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone
from network.models import Connection
from .models import Conversation, Message, UserPresence


class MessagingAccessTests(TestCase):
    def setUp(self):
        self.sender = User.objects.create_user(username='sender', password='StrongPassword#1')
        self.recipient = User.objects.create_user(username='recipient', password='StrongPassword#1')
        User.objects.create_user(username='outsider', password='StrongPassword#1')

    def test_only_accepted_connections_can_message(self):
        self.client.login(username='sender', password='StrongPassword#1')
        denied = self.client.post(reverse('messaging:start', args=['recipient']))
        self.assertEqual(denied.status_code, 403)

        low, high = sorted((self.sender, self.recipient), key=lambda user: user.pk)
        conversation = Conversation.objects.create(user_low=low, user_high=high)
        existing_message = Message.objects.create(
            conversation=conversation,
            sender=self.sender,
            body='Should not be visible without a connection',
        )
        self.assertEqual(
            self.client.get(reverse('messaging:conversation', args=[conversation.pk])).status_code,
            404,
        )
        self.assertEqual(
            self.client.post(reverse('messaging:send', args=[conversation.pk]), {'body': 'Denied'}).status_code,
            404,
        )

        Connection.objects.create(user_low=low, user_high=high)
        started = self.client.post(reverse('messaging:start', args=['recipient']))
        self.assertEqual(started.status_code, 200)
        conversation_id = started.json()['conversation_id']
        sent = self.client.post(reverse('messaging:send', args=[conversation_id]), {'body': 'Hello there'})
        self.assertEqual(sent.status_code, 201)
        self.assertTrue(Message.objects.filter(body='Hello there').exists())
        data = self.client.get(reverse('messaging:conversation', args=[conversation_id]), HTTP_ACCEPT='application/json').json()
        self.assertIn('Hello there', [item['body'] for item in data['messages']])

        Connection.between(self.sender, self.recipient).delete()
        self.assertEqual(
            self.client.get(reverse('messaging:conversation', args=[conversation_id])).status_code,
            404,
        )
        self.assertEqual(
            self.client.post(reverse('messaging:send', args=[conversation_id]), {'body': 'No longer allowed'}).status_code,
            404,
        )
        self.assertEqual(
            self.client.post(reverse('messaging:delete', args=[existing_message.pk])).status_code,
            404,
        )

    def test_private_message_requires_connection_and_hides_conversations(self):
        self.recipient.profile.is_private = True
        self.recipient.profile.save()
        self.client.login(username='sender', password='StrongPassword#1')
        self.assertEqual(self.client.post(reverse('messaging:start', args=['recipient'])).status_code, 403)
        low, high = sorted((self.sender, self.recipient), key=lambda user: user.pk)
        Connection.objects.create(user_low=low, user_high=high)
        started = self.client.post(reverse('messaging:start', args=['recipient']))
        self.assertEqual(started.status_code, 200)
        conversation_id = started.json()['conversation_id']
        self.assertEqual(self.client.post(reverse('messaging:send', args=[conversation_id]), {'body': 'Private hello'}).status_code, 201)
        self.client.logout()
        self.client.login(username='outsider', password='StrongPassword#1')
        self.assertEqual(self.client.get(reverse('messaging:conversation', args=[conversation_id])).status_code, 404)

    def test_login_activity_is_stored_in_sqlite_and_visible_to_staff(self):
        self.client.login(username='sender', password='StrongPassword#1')
        presence = UserPresence.objects.get(user=self.sender)
        self.assertTrue(presence.is_active)

        heartbeat = self.client.post(reverse('messaging:presence_heartbeat'))
        self.assertEqual(heartbeat.status_code, 200)
        self.assertTrue(heartbeat.json()['active'])

        stale_user = User.objects.get(username='outsider')
        stale_presence = UserPresence.objects.create(
            user=stale_user,
            last_seen=timezone.now() - timezone.timedelta(minutes=3),
            is_active=True,
        )
        self.client.get(reverse('posts:home'))
        presence.refresh_from_db()
        self.assertTrue(presence.is_online)
        stale_presence.refresh_from_db()
        self.assertFalse(stale_presence.is_active)

        self.client.post(reverse('accounts:logout'))
        presence.refresh_from_db()
        self.assertFalse(presence.is_active)
        self.assertFalse(presence.is_online)

        admin = User.objects.create_superuser(
            username='presence_admin',
            email='presence-admin@example.test',
            password='StrongPassword#1',
        )
        self.client.login(username=admin.username, password='StrongPassword#1')
        response = self.client.get(reverse('admin:messaging_userpresence_changelist'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'sender')
        self.assertContains(response, 'Online now')

    def test_staff_can_view_message_records_but_cannot_edit_them(self):
        staff = User.objects.create_user(username='staff', password='StrongPassword#1', is_staff=True)
        low, high = sorted((self.sender, self.recipient), key=lambda user: user.pk)
        conversation = Conversation.objects.create(user_low=low, user_high=high)
        message = Message.objects.create(conversation=conversation, sender=self.sender, body='Private record')
        self.client.login(username=staff.username, password='StrongPassword#1')

        change_url = reverse('admin:messaging_message_change', args=[message.pk])
        self.assertContains(self.client.get(change_url), 'Private record')
        self.assertEqual(self.client.post(change_url, {'body': 'Changed'}).status_code, 403)
        message.refresh_from_db()
        self.assertEqual(message.body, 'Private record')
