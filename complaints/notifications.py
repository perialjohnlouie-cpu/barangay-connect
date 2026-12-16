import logging
from django.core.mail import send_mail
from django.template.loader import render_to_string
from django.conf import settings

logger = logging.getLogger(__name__)

STATUS_MESSAGES = {
    'pending': 'Your complaint has been received and is awaiting review.',
    'under_review': 'Your complaint is now being reviewed by barangay officials.',
    'in_progress': 'Action is being taken on your complaint.',
    'resolved': 'Your complaint has been resolved. Thank you for reporting.',
    'rejected': 'Your complaint could not be processed. Please see the official response.',
}

def send_submission_confirmation(complaint):
    """Email the resident their tracking code right after they submit a complaint."""
    recipient_email = complaint.submitter_contact
    if not recipient_email or '@' not in recipient_email:
        return  # No valid email, skip

    subject = f"Complaint Received — Tracking Code {complaint.tracking_code}"
    track_url = f"{settings.SITE_URL}/complaints/track/?code={complaint.tracking_code}"
    text_message = (
        f"Hello {complaint.submitter_name},\n\n"
        f"Your complaint has been received.\n\n"
        f"Tracking code: {complaint.tracking_code}\n"
        f"Title: {complaint.title}\n\n"
        f"Use this code to track your complaint's status here:\n{track_url}\n\n"
        f"Please keep this code for your records.\n\n"
        f"— Barangay Connect"
    )

    try:
        html_message = render_to_string('emails/submission_confirmation.html', {
            'resident_name': complaint.submitter_name,
            'tracking_code': complaint.tracking_code,
            'complaint_title': complaint.title,
            'track_url': track_url,
        })
    except Exception:
        html_message = None

    try:
        send_mail(
            subject=subject,
            message=text_message,
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[recipient_email],
            html_message=html_message,
            fail_silently=False,
        )
    except Exception as exc:
        logger.error("Failed to send submission confirmation to %s: %s", recipient_email, exc)
        print(f"[EMAIL ERROR] Submission confirmation to {recipient_email} failed: {exc}")


def send_status_notification(complaint, new_status: str):
    """Send an email notification to the resident when status changes."""
    recipient_email = complaint.submitter_contact
    
    # Check if contact is actually an email address
    if not recipient_email or '@' not in recipient_email:
        return  # No email, skip

    subject = f"Barangay Update — Complaint #{complaint.tracking_code}"
    status_message = STATUS_MESSAGES.get(new_status, 'Your complaint status has been updated.')

    try:
        html_message = render_to_string('emails/status_update.html', {
            'resident_name': complaint.submitter_name,
            'tracking_code': complaint.tracking_code,
            'complaint_title': complaint.title,
            'new_status': new_status.replace('_', ' ').title(),
            'status_message': status_message,
            'complaint_url': f"{settings.SITE_URL}/complaints/track/",
        })
    except Exception:
        html_message = None

    try:
        send_mail(
            subject=subject,
            message=status_message,  # Plain text fallback
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[recipient_email],
            html_message=html_message,
            fail_silently=False,
        )
    except Exception as exc:
        logger.error("Failed to send status update to %s: %s", recipient_email, exc)
        print(f"[EMAIL ERROR] Status update to {recipient_email} failed: {exc}")
