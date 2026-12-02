from django.contrib import messages
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.db import transaction
from django.shortcuts import redirect, render
from django.views.decorators.http import require_http_methods

from .forms import LoginForm, RegisterForm


@require_http_methods(['GET', 'HEAD', 'POST'])
def register_view(request):
    if request.user.is_authenticated:
        return redirect('posts:home')

    form = RegisterForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        with transaction.atomic():
            full_name = form.cleaned_data['full_name']
            parts = full_name.split(None, 1)
            first_name = parts[0]
            last_name = parts[1] if len(parts) > 1 else ''
            user = User.objects.create_user(
                username=form.cleaned_data['username'],
                email=form.cleaned_data['email'],
                password=form.cleaned_data['password'],
                first_name=first_name,
                last_name=last_name,
            )
            profile = user.profile
            profile.full_name = full_name
            profile.headline = 'Member at LinkedIn Lite'
            profile.save(update_fields=['full_name', 'headline'])

        login(request, user)
        messages.success(request, f'Welcome to LinkedIn Lite, {full_name}!')
        return redirect('profiles:edit')

    return render(request, 'accounts/register.html', {'form': form})


@require_http_methods(['GET', 'HEAD', 'POST'])
def login_view(request):
    if request.user.is_authenticated:
        return redirect('posts:home')

    form = LoginForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        user = form.cleaned_data['user']
        login(request, user)
        next_url = request.GET.get('next') or request.POST.get('next')
        if next_url and next_url.startswith('/') and not next_url.startswith('//'):
            return redirect(next_url)
        return redirect('posts:home')

    return render(request, 'accounts/login.html', {'form': form})


@login_required
@require_http_methods(['POST'])
def logout_view(request):
    logout(request)
    messages.info(request, 'You have been signed out.')
    return redirect('accounts:login')
