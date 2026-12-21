import datetime
from django import forms
from django.contrib.auth.models import User
from .models import MemberProfile

class MemberRegistrationForm(forms.Form):
    current_year = datetime.date.today().year
    min_year = current_year - 15  # 15-year window (adjust between 10 and 20 as needed)

    full_name = forms.CharField(
        max_length=150,
        widget=forms.TextInput(attrs={'placeholder': 'e.g. Burhan Ibn Burhan'})
    )
    npm = forms.CharField(
        max_length=20,
        label="NPM",
        widget=forms.TextInput(attrs={'placeholder': 'e.g. 2607777777'})
    )
    campus_email = forms.EmailField(
        widget=forms.EmailInput(attrs={'placeholder': 'name@ui.ac.id'})
    )
    entry_year = forms.IntegerField(
        initial=current_year,
        min_value=min_year,
        max_value=current_year,
        widget=forms.NumberInput(attrs={
            'min': min_year,
            'max': current_year,
            'value': current_year,
        })
    )
    faculty = forms.CharField(
        max_length=100,
        widget=forms.TextInput(attrs={'placeholder': 'e.g. Fakultas Ilmu Komputer'})
    )
    program_degree = forms.CharField(
        max_length=100,
        widget=forms.TextInput(attrs={'placeholder': 'e.g. S1 Ilmu Komputer KKI'})
    )
    password = forms.CharField(
        widget=forms.PasswordInput(attrs={'placeholder': 'Create password'})
    )
    confirm_password = forms.CharField(
        widget=forms.PasswordInput(attrs={'placeholder': 'Confirm password'})
    )

    def clean_npm(self):
        npm = self.cleaned_data['npm']
        if User.objects.filter(username=npm).exists() or MemberProfile.objects.filter(npm=npm).exists():
            raise forms.ValidationError("An account with this NPM is already registered.")
        return npm

    def clean(self):
        cleaned_data = super().clean()
        if cleaned_data.get("password") != cleaned_data.get("confirm_password"):
            raise forms.ValidationError("Passwords do not match.")
        return cleaned_data
