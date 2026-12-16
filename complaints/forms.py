from django import forms
from .models import Complaint

ALLOWED_IMAGE_TYPES = {'image/jpeg', 'image/png', 'image/webp'}
MAX_IMAGE_SIZE      = 5 * 1024 * 1024  # 5 MB

class ComplaintForm(forms.ModelForm):
    # Visible fields
    submitter_name    = forms.CharField(
        max_length=100,
        label='Your full name',
        widget=forms.TextInput(attrs={'placeholder': 'e.g. Juan dela Cruz', 'autocomplete': 'name'})
    )
    submitter_contact = forms.EmailField(
        required=True,
        label='Email address',
        widget=forms.EmailInput(attrs={'placeholder': 'e.g. juan@example.com', 'autocomplete': 'email'})
    )
    image = forms.ImageField(required=True, label='Attach photo')

    # Hidden — filled by JavaScript from the map
    latitude         = forms.DecimalField(widget=forms.HiddenInput(), required=False)
    longitude        = forms.DecimalField(widget=forms.HiddenInput(), required=False)
    location_address = forms.CharField(widget=forms.HiddenInput(), required=False)

    class Meta:
        model  = Complaint
        fields = [
            'submitter_name', 'submitter_contact',
            'category', 'title', 'description',
            'image', 'latitude', 'longitude', 'location_address',
        ]
        widgets = {
            'description': forms.Textarea(attrs={'rows': 5, 'placeholder': 'Describe the issue in detail...'}),
            'title': forms.TextInput(attrs={'placeholder': 'Brief title of your complaint'}),
        }

    def clean_image(self):
        image = self.cleaned_data.get('image')
        if image:
            if image.content_type not in ALLOWED_IMAGE_TYPES:
                raise forms.ValidationError(
                    'Only JPEG, PNG, and WebP images are accepted.'
                )
            if image.size > MAX_IMAGE_SIZE:
                raise forms.ValidationError(
                    'Image must be smaller than 5MB.'
                )
        return image
