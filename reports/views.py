import csv
from django.shortcuts import render
from django.http import HttpResponse
from django.db.models import Count
from django.utils import timezone
from datetime import timedelta
from complaints.models import Complaint
from announcements.models import Announcement
from accounts.models import User
from accounts.decorators import official_required

@official_required
def official_dashboard(request):
    today = timezone.now().date()
    thirty_days_ago = today - timedelta(days=30)

    # Complaint stats
    all_complaints = Complaint.objects.all()
    stats = {
        'total': all_complaints.count(),
        'pending': all_complaints.filter(status='pending').count(),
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
