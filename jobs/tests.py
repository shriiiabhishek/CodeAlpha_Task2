+from django.contrib.auth.models import User
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase
from django.urls import reverse
from network.models import Notification
from .models import Application, AssessmentAttempt, AssessmentQuestion, Company, Job


class JobWorkflowTests(TestCase):
    def setUp(self):
        self.recruiter = User.objects.create_user(username='recruiter', password='StrongPassword#1')
        self.applicant = User.objects.create_user(username='candidate', password='StrongPassword#1')
        self.company = Company.objects.create(owner=self.recruiter, name='Fictional Labs')
        self.job = Job.objects.create(company=self.company, title='Python Developer', category='Python Developer', description='Build web applications')
        self.question = AssessmentQuestion.objects.create(category='Python Developer', prompt='What creates a function?', choices=['def', 'class'], correct_index=0)

    def test_application_assessment_and_recruiter_status_flow(self):
        self.client.login(username='candidate', password='StrongPassword#1')
        resume = SimpleUploadedFile('resume.pdf', b'%PDF-1.4 fictional resume', content_type='application/pdf')
        response = self.client.post(reverse('jobs:apply', args=[self.job.pk]), {'resume': resume})
        application = Application.objects.get(applicant=self.applicant, job=self.job)
        self.assertRedirects(response, reverse('jobs:assessment', args=[self.job.pk]))
        self.assertTrue(Notification.objects.filter(recipient=self.recruiter, kind='job_application').exists())
        response = self.client.post(reverse('jobs:assessment', args=[self.job.pk]), {f'q_{self.question.pk}': '0'})
        self.assertRedirects(response, reverse('jobs:my_applications'))
        attempt = AssessmentAttempt.objects.get(application=application)
        self.assertEqual(attempt.score, 100)
        self.assertEqual(Application.objects.get(pk=application.pk).status, 'assessment_completed')
        self.client.logout()
        self.client.login(username='recruiter', password='StrongPassword#1')
        response = self.client.post(reverse('jobs:manage', args=[self.job.pk]), {'application_id': application.pk, 'status': 'selected'})
        self.assertEqual(response.status_code, 302)
        self.assertEqual(Application.objects.get(pk=application.pk).status, 'selected')

    def test_resume_type_and_permission_are_enforced(self):
        self.client.login(username='candidate', password='StrongPassword#1')
        invalid = SimpleUploadedFile('resume.exe', b'bad', content_type='application/octet-stream')
        self.client.post(reverse('jobs:apply', args=[self.job.pk]), {'resume': invalid})
        self.assertFalse(Application.objects.filter(job=self.job, applicant=self.applicant).exists())
        self.client.logout()
        self.client.login(username='recruiter', password='StrongPassword#1')
        response = self.client.post(reverse('jobs:manage', args=[self.job.pk]), {'application_id': 999, 'status': 'selected'})
        self.assertEqual(response.status_code, 404)

    def test_job_search_filters_and_duplicate_applications(self):
        java_job = Job.objects.create(
            company=self.company,
            title='Java Backend Engineer',
            category='Java Developer',
            description='Build Java services',
            required_skills='Java, SQL, REST',
            location='Bengaluru',
            mode='hybrid',
            employment_type='internship',
            is_demo=True,
        )
        response = self.client.get(reverse('jobs:list'), {
            'q': 'Java',
            'category': 'Java Developer',
            'location': 'Bengaluru',
            'mode': 'hybrid',
            'employment_type': 'internship',
        })
        self.assertEqual(list(response.context['jobs']), [java_job])
        self.assertTrue(response.context['jobs'][0].is_demo)

        self.client.login(username='candidate', password='StrongPassword#1')
        first_resume = SimpleUploadedFile('resume.pdf', b'%PDF-1.4 fictional resume', content_type='application/pdf')
        self.client.post(reverse('jobs:apply', args=[self.job.pk]), {'resume': first_resume})
        duplicate_resume = SimpleUploadedFile('resume.pdf', b'%PDF-1.4 another resume', content_type='application/pdf')
        duplicate_response = self.client.post(reverse('jobs:apply', args=[self.job.pk]), {'resume': duplicate_resume})
        self.assertRedirects(duplicate_response, reverse('jobs:my_applications'))
        self.assertEqual(Application.objects.filter(job=self.job, applicant=self.applicant).count(), 1)

    def test_job_pages_and_resume_are_scoped(self):
        self.assertEqual(self.client.get(reverse('jobs:list')).status_code, 200)
        self.assertEqual(self.client.get(reverse('jobs:detail', args=[self.job.pk])).status_code, 200)
        self.client.login(username='candidate', password='StrongPassword#1')
        resume = SimpleUploadedFile('resume.pdf', b'%PDF-1.4 fictional resume', content_type='application/pdf')
        self.client.post(reverse('jobs:apply', args=[self.job.pk]), {'resume': resume})
        application = Application.objects.get(job=self.job, applicant=self.applicant)
        self.assertEqual(self.client.get(application.resume.url).status_code, 200)
        self.client.logout()
        stranger = User.objects.create_user(username='stranger', password='StrongPassword#1')
        self.client.login(username='stranger', password='StrongPassword#1')
        self.assertEqual(self.client.get(application.resume.url).status_code, 404)
        self.client.logout()
        self.client.login(username='recruiter', password='StrongPassword#1')
        self.assertEqual(self.client.get(reverse('jobs:detail', args=[self.job.pk])).status_code, 200)
        self.assertEqual(self.client.get(application.resume.url).status_code, 200)
