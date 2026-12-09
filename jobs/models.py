import os
import uuid
from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models


def resume_upload_path(instance, filename):
    ext = os.path.splitext(filename)[1].lower()
    return f'private/resumes/{uuid.uuid4().hex}{ext}'


JOB_CATEGORIES = (
    ('Full Stack Engineer', 'Full Stack Engineer'),
    ('Python Developer', 'Python Developer'),
    ('Java Developer', 'Java Developer'),
    ('SQL Developer', 'SQL Developer'),
    ('Frontend Developer', 'Frontend Developer'),
    ('Data Analyst', 'Data Analyst'),
    ('Machine Learning Intern', 'Machine Learning Intern'),
    ('DevOps Engineer', 'DevOps Engineer'),
)


class Company(models.Model):
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='companies')
    name = models.CharField(max_length=160, db_index=True)
    description = models.TextField(max_length=3000, blank=True)
    logo = models.ImageField(upload_to='company-logos/', blank=True)
    is_verified = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=['owner', 'name'], name='unique_company_owner_name')]

    def __str__(self):
        return self.name


class Job(models.Model):
    MODES = [('remote', 'Remote'), ('onsite', 'On-site'), ('hybrid', 'Hybrid')]
    EMPLOYMENT_TYPES = [
        ('internship', 'Internship'),
        ('full_time', 'Full Time'),
        ('contract', 'Contract'),
    ]
    company = models.ForeignKey(Company, on_delete=models.CASCADE, related_name='jobs')
    title = models.CharField(max_length=180, db_index=True)
    category = models.CharField(max_length=80, choices=JOB_CATEGORIES, default='Python Developer', db_index=True)
    description = models.TextField(max_length=5000)
    eligibility = models.TextField(max_length=2000, blank=True)
    required_skills = models.CharField(max_length=500, blank=True)
    location = models.CharField(max_length=160, blank=True)
    mode = models.CharField(max_length=10, choices=MODES, default='remote')
    employment_type = models.CharField(max_length=12, choices=EMPLOYMENT_TYPES, default='full_time')
    experience = models.CharField(max_length=120, blank=True)
    compensation = models.CharField(max_length=120, blank=True)
    deadline = models.DateField(null=True, blank=True)
    vacancies = models.PositiveIntegerField(default=1)
    is_active = models.BooleanField(default=True)
    is_demo = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['is_active', 'category', 'created_at']),
            models.Index(fields=['is_active', 'category', 'mode', 'employment_type']),
            models.Index(fields=['location']),
        ]

    def __str__(self):
        return f'{self.title} — {self.company.name}'


class Application(models.Model):
    STATUSES = [
        ('pending', 'Pending'),
        ('shortlisted', 'Shortlisted'),
        ('rejected', 'Rejected'),
        ('selected', 'Selected'),
        ('applied', 'Pending'),
        ('assessment_pending', 'Pending · Assessment required'),
        ('assessment_completed', 'Pending · Assessment complete'),
        ('interview_review', 'Shortlisted · In review'),
        ('interview_scheduled', 'Shortlisted · Interview scheduled'),
    ]
    job = models.ForeignKey(Job, on_delete=models.CASCADE, related_name='applications')
    applicant = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='job_applications')
    resume = models.FileField(upload_to=resume_upload_path)
    status = models.CharField(max_length=24, choices=STATUSES, default='pending', db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=['job', 'applicant'], name='unique_job_application')]


class AssessmentQuestion(models.Model):
    category = models.CharField(max_length=80, db_index=True)
    prompt = models.CharField(max_length=500)
    choices = models.JSONField()
    correct_index = models.PositiveSmallIntegerField()

    def clean(self):
        if not isinstance(self.choices, list) or len(self.choices) < 2 or self.correct_index >= len(self.choices):
            raise ValidationError('A question needs at least two choices and a valid answer index.')


class AssessmentAttempt(models.Model):
    application = models.OneToOneField(Application, on_delete=models.CASCADE, related_name='assessment')
    answers = models.JSONField(default=dict)
    score = models.PositiveSmallIntegerField(null=True, blank=True)
    passed = models.BooleanField(null=True, blank=True)
    completed_at = models.DateTimeField(null=True, blank=True)

    @property
    def is_complete(self):
        return self.completed_at is not None


def validate_resume(upload):
    if upload.size > 5 * 1024 * 1024:
        raise ValidationError('Resume must be 5 MB or smaller.')
    extension = os.path.splitext(upload.name)[1].lower()
    allowed = {'.pdf': 'application/pdf', '.docx': 'application/vnd.openxmlformats-officedocument.wordprocessingml.document'}
    if extension not in allowed or upload.content_type != allowed[extension]:
        raise ValidationError('Upload a PDF or DOCX resume.')
    upload.seek(0)
    signature = upload.read(8)
    upload.seek(0)
    if (extension == '.pdf' and not signature.startswith(b'%PDF-')) or (extension == '.docx' and not signature.startswith(b'PK')):
        raise ValidationError('The resume content does not match its file type.')
