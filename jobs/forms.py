from django import forms
from .models import Application, Company, Job, validate_resume


class JobForm(forms.ModelForm):
    class Meta:
        model = Job
        fields = [
            'title', 'category', 'description', 'required_skills', 'location',
            'mode', 'employment_type', 'compensation', 'experience', 'eligibility',
            'deadline', 'vacancies',
        ]
        widgets = {'deadline': forms.DateInput(attrs={'type': 'date'}), 'description': forms.Textarea(attrs={'rows': 5})}


class CompanyForm(forms.ModelForm):
    class Meta:
        model = Company
        fields = ['name', 'description', 'logo']
        widgets = {
            'description': forms.Textarea(attrs={'rows': 4}),
            'logo': forms.ClearableFileInput(attrs={'accept': 'image/*'}),
        }


class ApplicationForm(forms.ModelForm):
    class Meta:
        model = Application
        fields = ['resume']
        widgets = {'resume': forms.ClearableFileInput(attrs={'accept': '.pdf,.docx'})}

    def clean_resume(self):
        resume = self.cleaned_data['resume']
        validate_resume(resume)
        return resume
