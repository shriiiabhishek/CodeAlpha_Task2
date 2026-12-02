from django.contrib.auth.models import User
from django.db import IntegrityError, transaction
from django.test import TestCase
from django.urls import reverse

from .models import Comment, Like, Post


class PostLikeCommentTests(TestCase):
    def setUp(self):
        self.author = User.objects.create_user(username='author_one', password='Password#1234')
        self.other = User.objects.create_user(username='member_two', password='Password#1234')

    def test_create_edit_delete_post_and_ownership(self):
        self.client.login(username='author_one', password='Password#1234')
        resp = self.client.post(reverse('posts:create_post'), {'content': 'Hello LinkedIn Lite!'})
        self.assertRedirects(resp, reverse('posts:home'))
        post = Post.objects.get(author=self.author)

        # Edit own post via AJAX
        edit_resp = self.client.post(
            reverse('posts:edit_post', args=[post.id]),
            {'content': 'Updated post text'},
            HTTP_X_REQUESTED_WITH='XMLHttpRequest',
        )
        self.assertEqual(edit_resp.status_code, 200)
        post.refresh_from_db()
        self.assertEqual(post.content, 'Updated post text')

        # Non-owner cannot edit or delete
        self.client.login(username='member_two', password='Password#1234')
        self.assertEqual(
            self.client.post(reverse('posts:edit_post', args=[post.id]), {'content': 'Hack'}).status_code,
            403,
        )
        self.assertEqual(
            self.client.post(reverse('posts:delete_post', args=[post.id])).status_code,
            403,
        )

        # Owner can delete
        self.client.login(username='author_one', password='Password#1234')
        del_resp = self.client.post(
            reverse('posts:delete_post', args=[post.id]),
            HTTP_X_REQUESTED_WITH='XMLHttpRequest',
        )
        self.assertEqual(del_resp.status_code, 200)
        self.assertFalse(Post.objects.filter(pk=post.id).exists())

    def test_like_unlike_and_comment_permissions(self):
        post = Post.objects.create(author=self.author, content='Testing interactions')
        self.client.login(username='member_two', password='Password#1234')

        # Like and unlike
        like_resp = self.client.post(
            reverse('posts:toggle_like', args=[post.id]),
            HTTP_X_REQUESTED_WITH='XMLHttpRequest',
        )
        self.assertEqual(like_resp.json()['liked'], True)
        self.assertEqual(like_resp.json()['likes_count'], 1)

        # DB prevents duplicate like
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                Like.objects.create(post=post, user=self.other)

        unlike_resp = self.client.post(
            reverse('posts:toggle_like', args=[post.id]),
            HTTP_X_REQUESTED_WITH='XMLHttpRequest',
        )
        self.assertEqual(unlike_resp.json()['liked'], False)
        self.assertEqual(unlike_resp.json()['likes_count'], 0)

        # Add comment
        comment_resp = self.client.post(
            reverse('posts:add_comment', args=[post.id]),
            {'content': 'Great insight!'},
            HTTP_X_REQUESTED_WITH='XMLHttpRequest',
        )
        self.assertEqual(comment_resp.status_code, 200)
        comment_id = comment_resp.json()['comment']['id']

        # Author of post cannot delete someone else's comment
        self.client.login(username='author_one', password='Password#1234')
        self.assertEqual(
            self.client.post(reverse('posts:delete_comment', args=[comment_id])).status_code,
            403,
        )

        # Comment author can delete own comment
        self.client.login(username='member_two', password='Password#1234')
        del_comment_resp = self.client.post(
            reverse('posts:delete_comment', args=[comment_id]),
            HTTP_X_REQUESTED_WITH='XMLHttpRequest',
        )
        self.assertEqual(del_comment_resp.status_code, 200)
        self.assertFalse(Comment.objects.filter(pk=comment_id).exists())
