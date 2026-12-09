from django import forms

from .models import UserProfile
from .validators import validate_uploaded_image


class UserProfileForm(forms.ModelForm):
    remove_avatar = forms.BooleanField(required=False, initial=False)

    class Meta:
        model = UserProfile
        fields = [
            'full_name',
            'headline',
            'location',
            'about',
            'education',
            'skills',
            'contact_info',
            'is_private',
            'avatar',
        ]
        widgets = {
            'full_name': forms.TextInput(attrs={'placeholder': 'Your full name', 'required': True}),
            'headline': forms.TextInput(attrs={'placeholder': 'e.g. CS Graduate | Full-Stack Python & Django Developer'}),
            'location': forms.TextInput(attrs={'placeholder': 'e.g. Bengaluru, India'}),
            'about': forms.Textarea(attrs={'rows': 4, 'placeholder': 'Summarize your background, projects, and career focus...'}),
            'education': forms.Textarea(attrs={'rows': 3, 'placeholder': 'e.g. B.Tech in Computer Science, NIT (2022 - 2026)'}),
            'skills': forms.TextInput(attrs={'placeholder': 'Python, Django, SQLite, HTML5, CSS3, JavaScript'}),
            'contact_info': forms.TextInput(attrs={'placeholder': 'Optional email, portfolio URL, or GitHub handle'}),
            'avatar': forms.ClearableFileInput(attrs={'accept': '.jpg,.jpeg,.png,.webp'}),
            'is_private': forms.CheckboxInput(),
        }

    def clean_full_name(self):
        value = self.cleaned_data.get('full_name', '').strip()
        if len(value) < 2:
            raise forms.ValidationError('Full name must be at least 2 characters.')
        return value

    def clean_avatar(self):
        avatar = self.cleaned_data.get('avatar')
        if avatar and hasattr(avatar, 'read'):
            validate_uploaded_image(avatar)
        return avatar
