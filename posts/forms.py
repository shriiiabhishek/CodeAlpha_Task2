from django import forms

from profiles.validators import validate_uploaded_image
from .models import Comment, Post


class PostForm(forms.ModelForm):
    remove_image = forms.BooleanField(required=False, initial=False)

    class Meta:
        model = Post
        fields = ['content', 'image']
        widgets = {
            'content': forms.Textarea(
                attrs={
                    'rows': 3,
                    'placeholder': 'Share a project update, engineering insight, or career milestone...',
                }
            ),
            'image': forms.ClearableFileInput(attrs={'accept': '.jpg,.jpeg,.png,.webp'}),
        }

    def clean_image(self):
        image = self.cleaned_data.get('image')
        if image and hasattr(image, 'read'):
            validate_uploaded_image(image)
        return image

    def clean(self):
        cleaned_data = super().clean()
        content = (cleaned_data.get('content') or '').strip()
        image = cleaned_data.get('image')
        remove_image = cleaned_data.get('remove_image')
        has_existing_image = bool(self.instance and self.instance.pk and self.instance.image and not remove_image)

        if not content and not image and not has_existing_image:
            raise forms.ValidationError('Please write something or attach an image before publishing.')
        cleaned_data['content'] = content
        return cleaned_data


class CommentForm(forms.ModelForm):
    class Meta:
        model = Comment
        fields = ['content']
        widgets = {
            'content': forms.TextInput(
                attrs={
                    'placeholder': 'Write a thoughtful comment...',
                    'maxlength': '1000',
                    'required': True,
                }
            ),
        }

    def clean_content(self):
        content = self.cleaned_data.get('content', '').strip()
        if not content:
            raise forms.ValidationError('Comment cannot be empty.')
        return content
