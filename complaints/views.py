from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.core.paginator import Paginator
from django.db.models import Q
from django.utils import timezone
from django.http import JsonResponse

from .models import Complaint, Category, ComplaintResponse, StatusHistory
from .forms import ComplaintForm
from .supabase_storage import upload_image_to_supabase
from .notifications import send_status_notification, send_submission_confirmation
from accounts.decorators import official_required

def submit_complaint(request):
    """
    Public view — no login required.
    Any resident can submit a complaint using their full name.
    Logged-in officials/admins are redirected to the official complaints desk.
    """
    if request.user.is_authenticated:
        return redirect('official_complaints_list')
    if request.method == 'POST':
        form = ComplaintForm(request.POST, request.FILES)
        if form.is_valid():
            complaint = form.save(commit=False)

            # Upload image to Supabase Storage if provided
            if 'image' in request.FILES:
                try:
                    uploaded_url = upload_image_to_supabase(
                        request.FILES['image']
                    )
                    complaint.image_url = uploaded_url
                    if uploaded_url.startswith('http'):
                        # Stored in Supabase; avoid writing to read-only local disk on Vercel
                        complaint.image = None
                except Exception:
                    # Supabase upload failed, fallback is handled inside supabase_storage
                    pass

            complaint.save()

            # Email the tracking code to the resident
            send_submission_confirmation(complaint)

            # Show the tracking code immediately
            messages.success(
                request,
                f'Complaint submitted! Your tracking code is: '
                f'{complaint.tracking_code} — please save this.'
            )
            return redirect('complaint_success', code=complaint.tracking_code)
    else:
        form = ComplaintForm()

    return render(request, 'complaints/submit.html', {'form': form})


def complaint_success(request, code):
    """
    Page shown after successful submission.
    Displays the tracking code prominently so residents save it.
    """
    try:
        complaint = Complaint.objects.get(tracking_code=code)
    except Complaint.DoesNotExist:
        return redirect('submit_complaint')

    return render(request, 'complaints/success.html', {'complaint': complaint})


def track_complaint(request):
    """
    Public tracking page — no login required.
    Resident enters their tracking code to see status and responses.
    """
    complaint      = None
    status_history = []
    code = request.GET.get('code', '').strip().upper()

    if request.method == 'POST':
        code = request.POST.get('tracking_code', '').strip().upper()

    if code:
        try:
            complaint      = Complaint.objects.get(tracking_code=code)
            status_history = complaint.status_history.all()
        except Complaint.DoesNotExist:
            messages.error(request, f'No complaint found with code "{code}". Please check and try again.')

    return render(request, 'complaints/track.html', {
        'complaint':      complaint,
        'status_history': status_history,
        'tracking_code':  code,
    })


# --- OFFICIAL VIEWS ---

@official_required
def official_complaints_list(request):
    """All complaints with search and filter."""
    complaints = Complaint.objects.select_related('category')

    # Search
    search = request.GET.get('search', '')
    if search:
        complaints = complaints.filter(
            Q(title__icontains=search) |
            Q(tracking_code__icontains=search) |
            Q(submitter_name__icontains=search) |
            Q(submitter_contact__icontains=search)
        )

    # Filter by status
    status = request.GET.get('status', '')
    if status:
        complaints = complaints.filter(status=status)

    # Filter by category
    category = request.GET.get('category', '')
    if category:
        complaints = complaints.filter(category__id=category)

    # Sort
    sort = request.GET.get('sort', '-submitted_at')
    complaints = complaints.order_by(sort)

    # Paginate
    paginator = Paginator(complaints, 20)
    page_obj = paginator.get_page(request.GET.get('page'))

    return render(request, 'complaints/official_list.html', {
        'page_obj': page_obj,
        'status_choices': Complaint.STATUS_CHOICES,
        'categories': Category.objects.all(),
        'search': search,
        'active_status': status,
    })


@official_required
def official_complaint_detail(request, pk):
    """Full complaint detail for officials with response form."""
    complaint = get_object_or_404(Complaint, pk=pk)
    responses = complaint.responses.all()
    history = complaint.status_history.all()

    return render(request, 'complaints/official_detail.html', {
        'complaint': complaint,
        'responses': responses,
        'history': history,
        'status_choices': Complaint.STATUS_CHOICES,
    })


@official_required
def update_complaint_status(request, pk):
    """Handles official status changes, logging changes to history and sending notifications."""
    complaint = get_object_or_404(Complaint, pk=pk)

    if request.method == 'POST':
        new_status = request.POST.get('status')
        notes = request.POST.get('notes', '')
        response_message = request.POST.get('response_message', '')

        old_status = complaint.status
        if new_status and new_status != old_status:
            # Save status history
            StatusHistory.objects.create(
                complaint=complaint,
                old_status=old_status,
                new_status=new_status,
                changed_by=request.user,
                notes=notes
            )

            complaint.status = new_status
            if new_status == 'resolved':
                complaint.resolved_at = timezone.now()
            complaint.save()

            # Add official response if provided
            if response_message:
                ComplaintResponse.objects.create(
                    complaint=complaint,
                    official=request.user,
                    message=response_message,
                    is_public=True
                )

            # OOP Demonstration: Polymorphic notification dispatch
            # Demonstrates Abstraction, Inheritance, Polymorphism, and Encapsulation
            from .services import EmailNotificationService, SMSNotificationService, dispatch_alert
            
            subject = f"Complaint #{complaint.tracking_code} Status Update"
            body_text = f"Hello {complaint.submitter_name},\n\nYour complaint status has been updated to: {complaint.get_status_display()}.\n\nNotes: {notes}"
            
            if complaint.submitter_contact:
                if '@' in complaint.submitter_contact:
                    # Instantiates EmailNotificationService (Inheritance & Encapsulation)
                    notifier = EmailNotificationService(complaint.submitter_contact)
                else:
                    # Instantiates SMSNotificationService (Inheritance & Encapsulation)
                    notifier = SMSNotificationService(complaint.submitter_contact)
                
                # Triggers polymorphic dispatch (Polymorphism)
                dispatch_alert(notifier, subject, body_text)

            # Send standard email notification to resident
            send_status_notification(complaint, new_status)
            messages.success(request, 'Status updated and resident notified (OOP services invoked).')

        return redirect('official_complaint_detail', pk=pk)

    return render(request, 'complaints/update_status.html', {
        'complaint': complaint,
        'status_choices': Complaint.STATUS_CHOICES
    })


@official_required
def complaints_map_view(request):
    """Map showing all geo-tagged complaints."""
    return render(request, 'complaints/map.html')


@official_required
def complaints_geojson(request):
    """API endpoint: return complaints as GeoJSON."""
    complaints = Complaint.objects.exclude(
        latitude=None, longitude=None
    ).select_related('category')

    features = []
    for c in complaints:
        features.append({
            "type": "Feature",
            "geometry": {
                "type": "Point",
                "coordinates": [float(c.longitude), float(c.latitude)]
            },
            "properties": {
                "id": c.pk,
                "title": c.title,
                "status": c.status,
                "category": str(c.category) if c.category else "Uncategorized",
                "submitted": c.submitted_at.strftime("%Y-%m-%d"),
                "tracking_code": c.tracking_code,
                "url": f"/complaints/official/{c.pk}/",
            }
        })

    return JsonResponse({"type": "FeatureCollection", "features": features})
