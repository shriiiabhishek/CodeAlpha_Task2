from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.test import TestCase
from django.urls import reverse

from .models import Connection, ConnectionRequest, Follow, Notification, SkillEndorsement


class FollowNetworkTests(TestCase):
    def setUp(self):
        self.user_a = User.objects.create_user(username='user_a', password='Password#1234')
        self.user_b = User.objects.create_user(username='user_b', password='Password#1234')

    def test_follow_unfollow_and_constraints(self):
        self.client.login(username='user_a', password='Password#1234')

        # Cannot follow self via view
        self_resp = self.client.post(
            reverse('network:toggle_follow', args=['user_a']),
            HTTP_X_REQUESTED_WITH='XMLHttpRequest',
        )
        self.assertEqual(self_resp.status_code, 400)

        # Cannot follow self at model layer
        with self.assertRaises(ValidationError):
            Follow.objects.create(follower=self.user_a, following=self.user_a)

        # Follow user_b
        follow_resp = self.client.post(
            reverse('network:toggle_follow', args=['user_b']),
            HTTP_X_REQUESTED_WITH='XMLHttpRequest',
        )
        self.assertEqual(follow_resp.status_code, 200)
        self.assertEqual(follow_resp.json()['following'], True)
        self.assertEqual(follow_resp.json()['followers_count'], 1)

        # Prevent duplicate follow at model layer
        with self.assertRaises(ValidationError):
            Follow.objects.create(follower=self.user_a, following=self.user_b)

        # Unfollow user_b
        unfollow_resp = self.client.post(
            reverse('network:toggle_follow', args=['user_b']),
            HTTP_X_REQUESTED_WITH='XMLHttpRequest',
        )
        self.assertEqual(unfollow_resp.status_code, 200)
        self.assertEqual(unfollow_resp.json()['following'], False)
        self.assertEqual(unfollow_resp.json()['followers_count'], 0)

    def test_connection_request_accept_and_notification(self):
        self.client.login(username='user_a', password='Password#1234')
        sent = self.client.post(reverse('network:connect', args=['user_b']), HTTP_X_REQUESTED_WITH='XMLHttpRequest')
        self.assertEqual(sent.status_code, 201)
        request = ConnectionRequest.objects.get(sender=self.user_a, recipient=self.user_b)
        self.assertTrue(Notification.objects.filter(recipient=self.user_b, kind='connection_request').exists())
        self.client.logout()
        self.client.login(username='user_b', password='Password#1234')
        accepted = self.client.post(reverse('network:connection_request_action', args=[request.pk, 'accept']), HTTP_X_REQUESTED_WITH='XMLHttpRequest')
        self.assertEqual(accepted.status_code, 200)
        self.assertTrue(Connection.between(self.user_a, self.user_b).exists())
        self.assertTrue(Notification.objects.filter(recipient=self.user_a, kind='connection_accepted').exists())

    def test_profile_actions_reflect_connection_state(self):
        self.client.login(username='user_a', password='Password#1234')
        profile_url = reverse('profiles:detail', args=['user_b'])
        self.assertContains(self.client.get(profile_url), 'Connect First')

        self.client.post(reverse('network:connect', args=['user_b']))
        request = ConnectionRequest.objects.get(sender=self.user_a, recipient=self.user_b)
        self.assertContains(self.client.get(profile_url), 'Request Pending')

        self.client.logout()
        self.client.login(username='user_b', password='Password#1234')
        self.client.post(reverse('network:connection_request_action', args=[request.pk, 'accept']))
        self.client.logout()
        self.client.login(username='user_a', password='Password#1234')
        connected_profile = self.client.get(profile_url)
        self.assertContains(connected_profile, reverse('messaging:start', args=['user_b']))

    def test_private_profile_hides_details_until_connected(self):
        self.user_b.profile.is_private = True
        self.user_b.profile.about = 'Secret profile text'
        self.user_b.profile.save()
        self.client.login(username='user_a', password='Password#1234')
        response = self.client.get(reverse('profiles:detail', args=['user_b']))
        self.assertContains(response, 'private profile')
        api = self.client.get(reverse('profiles:api_detail', args=['user_b']))
        self.assertNotIn('about', api.json())
        low, high = sorted((self.user_a, self.user_b), key=lambda user: user.pk)
        Connection.objects.create(user_low=low, user_high=high)
        response = self.client.get(reverse('profiles:detail', args=['user_b']))
        self.assertContains(response, 'Secret profile text')

    def test_block_hides_profile_and_can_be_reversed(self):
        self.client.login(username='user_a', password='Password#1234')
        blocked = self.client.post(reverse('network:toggle_block', args=['user_b']))
        self.assertEqual(blocked.status_code, 302)
        self.assertEqual(self.client.get(reverse('profiles:detail', args=['user_b'])).status_code, 404)
        unblocked = self.client.post(reverse('network:toggle_block', args=['user_b']))
        self.assertEqual(unblocked.status_code, 302)
        self.assertEqual(self.client.get(reverse('profiles:detail', args=['user_b'])).status_code, 200)

    def test_skill_endorsement_only_uses_listed_skills(self):
        self.user_b.profile.skills = 'Python, Django'
        self.user_b.profile.save()
        self.client.login(username='user_a', password='Password#1234')
        response = self.client.post(reverse('network:endorse_skill', args=['user_b']), {'skill': 'Python'}, HTTP_X_REQUESTED_WITH='XMLHttpRequest')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(SkillEndorsement.objects.count(), 1)
        invalid = self.client.post(reverse('network:endorse_skill', args=['user_b']), {'skill': 'Rust'}, HTTP_X_REQUESTED_WITH='XMLHttpRequest')
        self.assertEqual(invalid.status_code, 400)
