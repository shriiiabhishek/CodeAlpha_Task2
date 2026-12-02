from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse


class AccountFlowTests(TestCase):
    def test_register_login_logout_flow(self):
        register_url = reverse('accounts:register')
        response = self.client.post(
            register_url,
            {
                'full_name': 'Priya Nair',
                'username': 'priya_nair',
                'email': 'priya@example.com',
                'password': 'StrongPassword#2026',
                'confirm_password': 'StrongPassword#2026',
            },
        )
        self.assertRedirects(response, reverse('profiles:edit'))
        user = User.objects.get(username='priya_nair')
        self.assertEqual(user.profile.full_name, 'Priya Nair')

        # Logout
        logout_resp = self.client.post(reverse('accounts:logout'))
        self.assertRedirects(logout_resp, reverse('accounts:login'))

        # Login with username
        login_resp = self.client.post(
            reverse('accounts:login'),
            {'identifier': 'priya_nair', 'password': 'StrongPassword#2026'},
        )
        self.assertRedirects(login_resp, reverse('posts:home'))

        # Unauthenticated home redirects to login
        self.client.post(reverse('accounts:logout'))
        home_resp = self.client.get(reverse('posts:home'))
        self.assertEqual(home_resp.status_code, 302)
