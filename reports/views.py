import csv
from django.shortcuts import render, redirect, get_object_or_404
from django.http import HttpResponse
from django.contrib import messages
from django.db.models import Count
from django.utils import timezone
from datetime import timedelta
from complaints.models import Complaint
from complaints.supabase_storage import upload_file_to_supabase, delete_image_from_supabase
from announcements.models import Announcement
from accounts.models import User
from accounts.decorators import official_required
from .models import BarangayRecord

@official_required
def official_dashboard(request):
    today = timezone.now().date()
    thirty_days_ago = today - timedelta(days=30)

    # Complaint stats
    all_complaints = Complaint.objects.all()
    stats = {
        'total': all_complaints.count(),
        'pending': all_complaints.filter(status='pending').count(),
        'under_review': all_complaints.filter(status='under_review').count(),
        'in_progress': all_complaints.filter(status='in_progress').count(),
        'resolved': all_complaints.filter(status='resolved').count(),
        'this_month': all_complaints.filter(
            submitted_at__date__gte=thirty_days_ago
        ).count(),
    }

    # Recent complaints (latest 10)
    recent_complaints = all_complaints.order_by('-submitted_at')[:10]

    # Complaints by category
    by_category = (
        all_complaints.values('category__name')
        .annotate(count=Count('id'))
        .order_by('-count')[:6]
    )

    # Complaints by status
    by_status = (
        all_complaints.values('status')
        .annotate(count=Count('id'))
    )

    # Unique guest submitters count
    resident_count = all_complaints.values('submitter_name').distinct().count()

    # Recent announcements
    recent_announcements = (
        Announcement.objects.filter(is_published=True)
        .order_by('-published_at')[:5]
    )

    context = {
        'stats': stats,
        'recent_complaints': recent_complaints,
        'by_category': list(by_category),
        'by_status': list(by_status),
        'resident_count': resident_count,
        'recent_announcements': recent_announcements,
    }
    return render(request, 'reports/dashboard.html', context)


@official_required
def export_complaints_csv(request):
    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = 'attachment; filename="complaints.csv"'

    writer = csv.writer(response)
    writer.writerow([
        'Tracking Code', 'Title', 'Category', 'Status',
        'Priority', 'Submitter Name', 'Submitter Email', 'Submitter Address',
        'Latitude', 'Longitude', 'Location Address',
        'Submitted At', 'Resolved At'
    ])

    for c in Complaint.objects.select_related('category').all():
        writer.writerow([
            c.tracking_code,
            c.title,
            c.category.name if c.category else '',
            c.get_status_display(),
            c.get_priority_display(),
            c.submitter_name,
            c.submitter_contact,
            c.submitter_address,
            c.latitude or '',
            c.longitude or '',
            c.location_address,
            c.submitted_at.strftime('%Y-%m-%d %H:%M'),
            c.resolved_at.strftime('%Y-%m-%d %H:%M') if c.resolved_at else '',
        ])

    return response


@official_required
def records_manage(request):
    """Upload and manage public barangay records (stored in Supabase Storage)."""
    if request.method == 'POST':
        title = request.POST.get('title', '').strip()
        record_type = request.POST.get('record_type', 'other')
        description = request.POST.get('description', '').strip()
        year = request.POST.get('year', '').strip()
        is_public = request.POST.get('is_public') == 'on'
        uploaded = request.FILES.get('file')

        if not title or not year.isdigit():
            messages.error(request, 'Please provide a valid document title and year.')
            return redirect('records_manage')

        file_url = ''
        if uploaded:
            if uploaded.size > 15 * 1024 * 1024:
                messages.error(request, 'File must be 15 MB or smaller.')
                return redirect('records_manage')
            try:
                file_url = upload_file_to_supabase(uploaded, folder='records')
            except Exception as exc:
                messages.error(request, f'Upload failed: {exc}')
                return redirect('records_manage')

        BarangayRecord.objects.create(
            title=title,
            record_type=record_type,
            description=description,
            file_url=file_url,
            is_public=is_public,
            year=int(year),
            uploaded_by=request.user,
        )
        messages.success(request, f'Record "{title}" saved.')
        return redirect('records_manage')

    records = BarangayRecord.objects.select_related('uploaded_by').all()
    return render(request, 'reports/records.html', {
        'records': records,
        'record_types': BarangayRecord.RECORD_TYPE_CHOICES,
        'current_year': timezone.now().year,
    })


@official_required
def record_toggle_public(request, pk):
    if request.method == 'POST':
        rec = get_object_or_404(BarangayRecord, pk=pk)
        rec.is_public = not rec.is_public
        rec.save(update_fields=['is_public'])
        state = 'published to' if rec.is_public else 'hidden from'
        messages.success(request, f'"{rec.title}" is now {state} the Transparency Board.')
    return redirect('records_manage')


@official_required
def record_delete(request, pk):
    if request.method == 'POST':
        rec = get_object_or_404(BarangayRecord, pk=pk)
        if rec.file_url:
            delete_image_from_supabase(rec.file_url)
        title = rec.title
        rec.delete()
        messages.success(request, f'Deleted record "{title}".')
    return redirect('records_manage')
