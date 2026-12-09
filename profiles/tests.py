import io
import importlib.util
from unittest import skipUnless
from django.contrib.auth.models import User
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase
from django.urls import reverse
from network.models import Connection
from PIL import Image


def make_test_image(name='avatar.png'):
    buffer = io.BytesIO()
    img = Image.new('RGB', (40, 40), color=(10, 102, 194))
    img.save(buffer, format='PNG')
    buffer.seek(0)
    return SimpleUploadedFile(name, buffer.read(), content_type='image/png')


class ProfileAndSearchTests(TestCase):
    def setUp(self):
        self.user1 = User.objects.create_user(username='alice_dev', email='alice@test.dev', password='Password#1234')
        self.user1.profile.full_name = 'Alice Morgan'
        self.user1.profile.headline = 'Backend Python Engineer'
        self.user1.profile.skills = 'Python, Django, PostgreSQL'
        self.user1.profile.save()

        self.user2 = User.objects.create_user(username='bob_ux', email='bob@test.dev', password='Password#1234')
        self.user2.profile.full_name = 'Bob Carter'
        self.user2.profile.headline = 'UI/UX Designer'
        self.user2.profile.skills = 'Figma, CSS3, HTML5'
        self.user2.profile.save()

    def test_update_profile_and_avatar(self):
        self.client.login(username='alice_dev', password='Password#1234')
        resp = self.client.post(
            reverse('profiles:edit'),
            {
                'full_name': 'Alice M. Morgan',
                'headline': 'Senior Django Developer',
                'location': 'Hyderabad, India',
                'about': 'Building APIs',
                'education': 'B.Tech CSE',
                'skills': 'Python, Django, SQLite',
                'contact_info': 'alice@test.dev',
                'avatar': make_test_image(),
            },
        )
        self.assertRedirects(resp, reverse('profiles:my_profile'))
        self.user1.profile.refresh_from_db()
        self.assertEqual(self.user1.profile.full_name, 'Alice M. Morgan')
        self.assertTrue(bool(self.user1.profile.avatar))
        self.user1.profile.avatar.delete(save=False)

    def test_home_shows_only_the_logged_in_users_account_details(self):
        self.user1.profile.location = 'Hyderabad, India'
        self.user1.profile.save(update_fields=['location'])
        self.client.login(username='alice_dev', password='Password#1234')

        response = self.client.get(reverse('posts:home'))

        self.assertContains(response, 'Welcome, Alice Morgan')
        self.assertContains(response, 'Login time:')
        self.assertContains(response, 'data-local-time')
        self.assertContains(response, '@alice_dev')
        self.assertContains(response, 'alice@test.dev')
        self.assertContains(response, 'Hyderabad, India')
        self.assertNotContains(response, 'bob@test.dev')

    def test_admin_lists_users_and_shows_profile_details_only_to_staff(self):
        changelist = reverse('admin:auth_user_changelist')
        self.client.login(username='alice_dev', password='Password#1234')
        self.assertEqual(self.client.get(changelist).status_code, 302)

        staff = User.objects.create_superuser(
            username='staff_admin',
            email='staff@test.dev',
            password='Password#1234',
        )
        self.client.login(username=staff.username, password='Password#1234')
        response = self.client.get(changelist)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'alice@test.dev')

        detail = self.client.get(reverse('admin:auth_user_change', args=[self.user1.pk]))
        self.assertEqual(detail.status_code, 200)
        self.assertContains(detail, 'Backend Python Engineer')
        self.assertContains(detail, 'PostgreSQL')
        self.assertNotContains(detail, 'pbkdf2_sha256$')

    def test_search_members_by_skill_and_headline(self):
        self.client.login(username='alice_dev', password='Password#1234')
        resp = self.client.get(reverse('profiles:search'), {'q': 'Figma'})
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, 'Bob Carter')
        self.assertNotContains(resp, 'Alice Morgan')

        api_resp = self.client.get(reverse('profiles:api_search'), {'q': 'Django'})
        self.assertEqual(api_resp.status_code, 200)
        self.assertEqual(api_resp.json()['count'], 1)

    def test_public_profile_is_anonymous_accessible_and_private_media_is_blocked(self):
        public_response = self.client.get(reverse('profiles:detail', args=['alice_dev']))
        self.assertEqual(public_response.status_code, 200)
        self.user1.profile.is_private = True
        self.user1.profile.avatar = make_test_image()
        self.user1.profile.save()
        avatar_url = self.user1.profile.avatar.url
        self.client.logout()
        private_media_response = self.client.get(avatar_url)
        self.assertEqual(private_media_response.status_code, 404)
        self.client.login(username='bob_ux', password='Password#1234')
        stranger_media_response = self.client.get(avatar_url)
        self.assertEqual(stranger_media_response.status_code, 404)
        low, high = sorted((self.user1, self.user2), key=lambda user: user.pk)
        Connection.objects.create(user_low=low, user_high=high)
        connection_media_response = self.client.get(avatar_url)
        self.assertEqual(connection_media_response.status_code, 200)
        connection_media_response.close()
        self.user1.profile.avatar.delete(save=False)

    def test_profile_resume_download_contains_pdf_and_only_profile_data(self):
        self.user1.profile.about = 'Fictional candidate summary'
        self.user1.profile.save()
        self.client.login(username='alice_dev', password='Password#1234')
        response = self.client.get(reverse('profiles:resume_pdf'))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response['Content-Type'], 'application/pdf')
        self.assertTrue(response.content.startswith(b'%PDF-1.4'))
        self.assertIn(b'Fictional candidate summary', response.content)

    @skipUnless(importlib.util.find_spec('qrcode'), 'Install requirements.txt to run QR-code tests.')
    def test_profile_qr_is_a_png_and_private_qr_is_scoped(self):
        self.client.login(username='alice_dev', password='Password#1234')
        response = self.client.get(reverse('profiles:qr_png', args=['alice_dev']))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response['Content-Type'], 'image/png')
        self.user1.profile.is_private = True
        self.user1.profile.save()
        self.client.logout()
        self.client.login(username='bob_ux', password='Password#1234')
        self.assertEqual(self.client.get(reverse('profiles:qr_png', args=['alice_dev'])).status_code, 404)
