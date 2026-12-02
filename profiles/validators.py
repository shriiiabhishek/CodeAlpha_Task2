import os
from django.core.exceptions import ValidationError
from PIL import Image, UnidentifiedImageError

ALLOWED_IMAGE_EXTENSIONS = {'.jpg', '.jpeg', '.png', '.webp'}
MAX_IMAGE_BYTES = 5 * 1024 * 1024  # 5 MB


def validate_uploaded_image(uploaded_file):
    if not uploaded_file:
        return uploaded_file

    ext = os.path.splitext(uploaded_file.name)[1].lower()
    if ext not in ALLOWED_IMAGE_EXTENSIONS:
        raise ValidationError('Unsupported image format. Please upload JPG, PNG, or WebP.')

    if uploaded_file.size > MAX_IMAGE_BYTES:
        raise ValidationError('Image file size must not exceed 5 MB.')

    try:
        img = Image.open(uploaded_file)
        img.verify()
    except (UnidentifiedImageError, Exception):
        raise ValidationError('The uploaded file is not a valid image.')
    finally:
        uploaded_file.seek(0)

    return uploaded_file
