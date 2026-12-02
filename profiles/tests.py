import io
from django.contrib.auth.models import User
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase
from django.urls import reverse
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

    def test_search_members_by_skill_and_headline(self):
        self.client.login(username='alice_dev', password='Password#1234')
        resp = self.client.get(reverse('profiles:search'), {'q': 'Figma'})
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, 'Bob Carter')
        self.assertNotContains(resp, 'Alice Morgan')

        api_resp = self.client.get(reverse('profiles:api_search'), {'q': 'Django'})
        self.assertEqual(api_resp.status_code, 200)
        self.assertEqual(api_resp.json()['count'], 1)
