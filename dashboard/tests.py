from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse
from network.models import Connection


class AnalyticsTests(TestCase):
    def test_dashboard_and_api_are_admin_only_and_use_database_counts(self):
        user = User.objects.create_user(username='one', password='StrongPassword#1')
        second = User.objects.create_user(username='two', password='StrongPassword#1', is_staff=True)
        denied = self.client.get(reverse('dashboard:api'))
        self.assertEqual(denied.status_code, 302)
        self.client.login(username='two', password='StrongPassword#1')
        low, high = sorted((user, second), key=lambda item: item.pk)
        Connection.objects.create(user_low=low, user_high=high)
        response = self.client.get(reverse('dashboard:api'), {'days': 30})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()['summary']['connections'], 1)
        self.assertEqual(response.json()['summary']['users'], 2)
