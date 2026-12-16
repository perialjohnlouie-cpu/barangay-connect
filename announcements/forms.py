from django import forms
from .models import Announcement

class AnnouncementForm(forms.ModelForm):
    class Meta:
        model = Announcement
        fields = [
            'title', 'announcement_type', 'category', 'summary',
            'content', 'cover_image', 'attachment', 'attachment_name',
            'event_date', 'event_location',
            'is_published', 'is_pinned', 'is_urgent'
        ]
        widgets = {
            'content': forms.Textarea(attrs={'rows': 10, 'placeholder': 'Write announcement content...'}),
            'summary': forms.Textarea(attrs={'rows': 2, 'placeholder': 'Brief summary...'}),
            'title': forms.TextInput(attrs={'placeholder': 'Announcement title'}),
            'event_date': forms.DateInput(attrs={'type': 'date'}),
            'event_location': forms.TextInput(attrs={'placeholder': 'Event location (if applicable)'}),
            'attachment_name': forms.TextInput(attrs={'placeholder': 'Display name for attachment'}),
        }

    def clean_cover_image(self):
        image = self.cleaned_data.get('cover_image')
        if image and image.size > 5 * 1024 * 1024:
            raise forms.ValidationError('Cover image must be under 5MB.')
        return image

    def clean_attachment(self):
        file = self.cleaned_data.get('attachment')
        if file:
            allowed = ['application/pdf', 'application/msword',
                       'application/vnd.openxmlformats-officedocument.wordprocessingml.document']
            if file.content_type not in allowed:
                raise forms.ValidationError('Only PDF and Word documents are allowed.')
            if file.size > 20 * 1024 * 1024:
                raise forms.ValidationError('Attachment must be under 20MB.')
        return file
