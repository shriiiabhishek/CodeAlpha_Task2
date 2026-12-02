from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.test import TestCase
from django.urls import reverse

from .models import Follow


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
