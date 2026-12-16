from django import forms
from .models import User

class OfficialCreationForm(forms.ModelForm):
    password = forms.CharField(
        widget=forms.PasswordInput(attrs={
            'class': 'px-4 py-2 border border-border-custom bg-white text-sm font-semibold rounded-sm focus:outline-none focus:border-primary text-text-primary',
            'placeholder': 'Enter temporary password'
        }),
        help_text='A secure password that the official will use to sign in.'
    )

    class Meta:
        model = User
        fields = ['username', 'password', 'first_name', 'last_name', 'email', 'phone_number', 'position', 'role']
        widgets = {
            'username': forms.TextInput(attrs={'class': 'px-4 py-2 border border-border-custom bg-white text-sm font-semibold rounded-sm focus:outline-none focus:border-primary text-text-primary'}),
            'first_name': forms.TextInput(attrs={'class': 'px-4 py-2 border border-border-custom bg-white text-sm font-semibold rounded-sm focus:outline-none focus:border-primary text-text-primary'}),
            'last_name': forms.TextInput(attrs={'class': 'px-4 py-2 border border-border-custom bg-white text-sm font-semibold rounded-sm focus:outline-none focus:border-primary text-text-primary'}),
            'email': forms.EmailInput(attrs={'class': 'px-4 py-2 border border-border-custom bg-white text-sm font-semibold rounded-sm focus:outline-none focus:border-primary text-text-primary'}),
            'phone_number': forms.TextInput(attrs={'class': 'px-4 py-2 border border-border-custom bg-white text-sm font-semibold rounded-sm focus:outline-none focus:border-primary text-text-primary'}),
            'position': forms.TextInput(attrs={'class': 'px-4 py-2 border border-border-custom bg-white text-sm font-semibold rounded-sm focus:outline-none focus:border-primary text-text-primary', 'placeholder': 'e.g. Barangay Captain, Secretary, Kagawad'}),
            'role': forms.Select(attrs={'class': 'px-4 py-2 border border-border-custom bg-white text-sm font-semibold rounded-sm focus:outline-none focus:border-primary text-text-primary'}),
        }

    def save(self, commit=True):
        user = super().save(commit=False)
        user.set_password(self.cleaned_data['password'])
        if commit:
            user.save()
        return user


class OfficialEditForm(forms.ModelForm):
    new_password = forms.CharField(
        required=False,
        widget=forms.PasswordInput(attrs={
            'class': 'px-4 py-2 border border-border-custom bg-white text-sm font-semibold rounded-sm focus:outline-none focus:border-primary text-text-primary',
            'placeholder': 'Leave blank to keep current password'
        }),
        label='Reset Password (Optional)',
        help_text='Only enter a value if you want to reset this official\'s password.'
    )

    class Meta:
        model = User
        fields = ['username', 'first_name', 'last_name', 'email', 'phone_number', 'position', 'role']
        widgets = {
            'username': forms.TextInput(attrs={'class': 'px-4 py-2 border border-border-custom bg-white text-sm font-semibold rounded-sm focus:outline-none focus:border-primary text-text-primary'}),
            'first_name': forms.TextInput(attrs={'class': 'px-4 py-2 border border-border-custom bg-white text-sm font-semibold rounded-sm focus:outline-none focus:border-primary text-text-primary'}),
            'last_name': forms.TextInput(attrs={'class': 'px-4 py-2 border border-border-custom bg-white text-sm font-semibold rounded-sm focus:outline-none focus:border-primary text-text-primary'}),
            'email': forms.EmailInput(attrs={'class': 'px-4 py-2 border border-border-custom bg-white text-sm font-semibold rounded-sm focus:outline-none focus:border-primary text-text-primary'}),
            'phone_number': forms.TextInput(attrs={'class': 'px-4 py-2 border border-border-custom bg-white text-sm font-semibold rounded-sm focus:outline-none focus:border-primary text-text-primary'}),
            'position': forms.TextInput(attrs={'class': 'px-4 py-2 border border-border-custom bg-white text-sm font-semibold rounded-sm focus:outline-none focus:border-primary text-text-primary'}),
            'role': forms.Select(attrs={'class': 'px-4 py-2 border border-border-custom bg-white text-sm font-semibold rounded-sm focus:outline-none focus:border-primary text-text-primary'}),
        }

    def save(self, commit=True):
        user = super().save(commit=False)
        new_password = self.cleaned_data.get('new_password')
        if new_password:
            user.set_password(new_password)
        if commit:
            user.save()
        return user
