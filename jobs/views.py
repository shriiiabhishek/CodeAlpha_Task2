from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.db import transaction
from django.db.models import Q
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_http_methods, require_POST
from network.models import Notification
from .forms import ApplicationForm, CompanyForm, JobForm
from .models import Application, AssessmentAttempt, AssessmentQuestion, Company, Job


def job_list(request):
    today = timezone.localdate()
    jobs = Job.objects.filter(is_active=True).filter(
        Q(deadline__isnull=True) | Q(deadline__gte=today)
    ).select_related('company')
    query = request.GET.get('q', '').strip()
    category = request.GET.get('category', '').strip()
    mode = request.GET.get('mode', '').strip()
    location = request.GET.get('location', '').strip()
    employment_type = request.GET.get('employment_type', '').strip()
    if query:
        jobs = jobs.filter(
            Q(title__icontains=query)
            | Q(company__name__icontains=query)
            | Q(required_skills__icontains=query)
        )
    if category:
        jobs = jobs.filter(category__iexact=category)
    if mode in dict(Job.MODES):
        jobs = jobs.filter(mode=mode)
    if location:
        jobs = jobs.filter(location__icontains=location)
    if employment_type in dict(Job.EMPLOYMENT_TYPES):
        jobs = jobs.filter(employment_type=employment_type)
    return render(request, 'jobs/list.html', {
        'jobs': jobs,
        'query': query,
        'category': category,
        'mode': mode,
        'location': location,
        'employment_type': employment_type,
        'categories': Job._meta.get_field('category').choices,
        'modes': Job.MODES,
        'employment_types': Job.EMPLOYMENT_TYPES,
    })


def job_detail(request, job_id):
    job = get_object_or_404(Job.objects.select_related('company'), pk=job_id, is_active=True)
    application = Application.objects.filter(job=job, applicant=request.user).first() if request.user.is_authenticated else None
    applications = Application.objects.filter(job=job).select_related('applicant', 'applicant__profile', 'assessment') if request.user.is_authenticated and (request.user.is_staff or request.user.pk == job.company.owner_id) else []
    can_manage = bool(request.user.is_authenticated and (request.user.is_staff or request.user.pk == job.company.owner_id))
    can_apply = not job.deadline or job.deadline >= timezone.localdate()
    return render(request, 'jobs/detail.html', {
        'job': job,
        'application': application,
        'form': ApplicationForm(),
        'applications': applications,
        'can_manage': can_manage,
        'can_apply': can_apply,
    })


@login_required
@require_http_methods(['GET', 'POST'])
def post_job(request):
    if request.method == 'POST':
        form = JobForm(request.POST)
        company_form = CompanyForm(request.POST, request.FILES, prefix='company')
        if form.is_valid() and company_form.is_valid():
            with transaction.atomic():
                company, _ = Company.objects.get_or_create(
                    owner=request.user,
                    name=company_form.cleaned_data['name'],
                )
                company.description = company_form.cleaned_data['description']
                if company_form.cleaned_data.get('logo'):
                    company.logo = company_form.cleaned_data['logo']
                company.save()
                job = form.save(commit=False)
                job.company = company
                job.save()
            messages.success(request, 'Job listing published.')
            return redirect('jobs:detail', job_id=job.pk)
    else:
        form = JobForm()
        company_form = CompanyForm(prefix='company')
    return render(request, 'jobs/post_job.html', {'form': form, 'company_form': company_form})


def company_profile(request, company_id):
    company = get_object_or_404(Company, pk=company_id)
    today = timezone.localdate()
    jobs = company.jobs.filter(is_active=True).filter(
        Q(deadline__isnull=True) | Q(deadline__gte=today)
    )
    return render(request, 'jobs/company_detail.html', {'company': company, 'jobs': jobs})


@login_required
def edit_company(request, company_id):
    company = get_object_or_404(Company, pk=company_id)
    if not request.user.is_staff and company.owner_id != request.user.pk:
        raise PermissionDenied
    form = CompanyForm(request.POST or None, request.FILES or None, instance=company, prefix='company')
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, 'Company profile updated.')
        return redirect('jobs:company_detail', company_id=company.pk)
    return render(request, 'jobs/edit_company.html', {'company': company, 'form': form})


@login_required
@require_POST
def apply(request, job_id):
    job = get_object_or_404(Job, pk=job_id, is_active=True)
    if job.deadline and job.deadline < timezone.localdate():
        raise Http404
    form = ApplicationForm(request.POST, request.FILES)
    if not form.is_valid():
        messages.error(request, 'Upload a valid PDF or DOCX resume no larger than 5 MB.')
        return redirect('jobs:detail', job_id=job.pk)
    has_assessment = AssessmentQuestion.objects.filter(category__iexact=job.category).exists()
    with transaction.atomic():
        application, created = Application.objects.get_or_create(
            job=job,
            applicant=request.user,
            defaults={
                'resume': form.cleaned_data['resume'],
                'status': 'assessment_pending' if has_assessment else 'pending',
            },
        )
        if not created:
            messages.info(request, 'You have already applied for this role.')
        else:
            Notification.objects.create(recipient=job.company.owner, actor=request.user, kind='job_application', message=f'{request.user.username} applied for {job.title}.', url=f'/jobs/{job.pk}/manage/')
            messages.success(request, 'Application submitted.')
            if has_assessment:
                messages.info(request, 'A role assessment is available for this application.')
    return redirect('jobs:assessment', job_id=job.pk) if created and has_assessment else redirect('jobs:my_applications')


@login_required
def my_applications(request):
    applications = Application.objects.filter(applicant=request.user).select_related(
        'job', 'job__company', 'assessment'
    ).order_by('-created_at')
    return render(request, 'jobs/my_applications.html', {'applications': applications})


@login_required
@require_http_methods(['GET', 'POST'])
def assessment(request, job_id):
    application = get_object_or_404(Application.objects.select_related('job'), job_id=job_id, applicant=request.user)
    attempt, _ = AssessmentAttempt.objects.get_or_create(application=application)
    if attempt.is_complete:
        return redirect('jobs:my_applications')
    questions = list(AssessmentQuestion.objects.filter(category__iexact=application.job.category).order_by('id')[:20])
    if not questions:
        messages.info(request, 'No assessment is configured for this job category yet.')
        return redirect('jobs:my_applications')
    if request.method == 'POST':
        answers = {}
        score = 0
        for question in questions:
            submitted = request.POST.get(f'q_{question.pk}', '')
            try:
                answer = int(submitted)
            except (TypeError, ValueError):
                answer = -1
            if answer < 0 or answer >= len(question.choices):
                answer = -1
            answers[str(question.pk)] = answer
            score += int(answer == question.correct_index)
        attempt.answers = answers
        attempt.score = round(score * 100 / len(questions))
        attempt.passed = attempt.score >= 60
        attempt.completed_at = timezone.now()
        attempt.save(update_fields=['answers', 'score', 'passed', 'completed_at'])
        application.status = 'assessment_completed' if attempt.passed else 'rejected'
        application.save(update_fields=['status', 'updated_at'])
        Notification.objects.create(recipient=request.user, kind='assessment_result', message=f'Your {application.job.title} assessment score is {attempt.score}%.')
        Notification.objects.create(recipient=application.job.company.owner, actor=request.user, kind='application_update', message=f'{request.user.username} completed the {application.job.title} assessment.', url=f'/jobs/{job_id}/manage/')
        return redirect('jobs:my_applications')
    return render(request, 'jobs/assessment.html', {'job': application.job, 'questions': questions})


@login_required
@require_POST
def manage_applications(request, job_id):
    job = get_object_or_404(Job.objects.select_related('company'), pk=job_id)
    if not (request.user.is_staff or job.company.owner_id == request.user.pk):
        raise PermissionDenied
    application = get_object_or_404(Application, pk=request.POST.get('application_id'), job=job)
    new_status = request.POST.get('status')
    allowed = {'shortlisted', 'interview_review', 'interview_scheduled', 'selected', 'rejected'}
    if new_status not in allowed:
        raise Http404
    has_assessment = AssessmentQuestion.objects.filter(category__iexact=job.category).exists()
    if has_assessment and new_status in {'shortlisted', 'interview_review', 'interview_scheduled', 'selected'}:
        attempt = getattr(application, 'assessment', None)
        if not attempt or not attempt.is_complete or not attempt.passed:
            raise PermissionDenied('Applicants must pass the assessment before advancing.')
    application.status = new_status
    application.save(update_fields=['status', 'updated_at'])
    Notification.objects.create(recipient=application.applicant, actor=request.user, kind='interview_invitation' if new_status == 'interview_scheduled' else 'application_update', message=f'Your application for {job.title} is now {new_status.replace("_", " ")}.', url='/jobs/applications/mine/')
    return redirect('jobs:detail', job_id=job.pk)
