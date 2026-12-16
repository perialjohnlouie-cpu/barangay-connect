from django.shortcuts import render, get_object_or_404, redirect
from django.contrib import messages
from django.core.paginator import Paginator
from django.utils import timezone
from .models import Announcement
from .forms import AnnouncementForm
from accounts.decorators import official_required
from complaints.supabase_storage import upload_image_to_supabase

# --- PUBLIC VIEWS ---

def announcement_list(request):
    """Public listing — no login required."""
    ann_type = request.GET.get('type', '')
    announcements = Announcement.objects.filter(is_published=True)
    if ann_type:
        announcements = announcements.filter(announcement_type=ann_type)

    paginator = Paginator(announcements, 10)
    page_obj = paginator.get_page(request.GET.get('page'))

    return render(request, 'announcements/list.html', {
        'page_obj': page_obj,
        'active_type': ann_type,
        'type_choices': Announcement.TYPE_CHOICES,
    })

def announcement_detail(request, slug):
    """Public detail view."""
    ann = get_object_or_404(Announcement, slug=slug, is_published=True)
    # Increment view count
    Announcement.objects.filter(pk=ann.pk).update(view_count=ann.view_count + 1)
    return render(request, 'announcements/detail.html', {'announcement': ann})

def transparency_board(request):
    """
    Public-facing transparency page showing:
    - Official ordinances
    - Barangay projects
    - Public notices
    - Budget information (BarangayRecords)
    """
    from reports.models import BarangayRecord
    ordinances = Announcement.objects.filter(
        is_published=True, announcement_type='ordinance'
    )[:5]
    projects = Announcement.objects.filter(
        is_published=True, announcement_type='project'
    )[:5]
    notices = Announcement.objects.filter(
        is_published=True, announcement_type='notice'
    )[:5]
    events = Announcement.objects.filter(
        is_published=True, announcement_type='event'
    )[:5]
    public_records = BarangayRecord.objects.filter(is_public=True)[:10]

    return render(request, 'announcements/transparency.html', {
        'ordinances': ordinances,
        'projects': projects,
        'notices': notices,
        'events': events,
        'public_records': public_records,
    })

# --- OFFICIAL VIEWS ---

@official_required
def create_announcement(request):
    if request.method == 'POST':
        form = AnnouncementForm(request.POST, request.FILES)
        if form.is_valid():
            ann = form.save(commit=False)
            ann.posted_by = request.user

            # Upload cover image to Supabase
            if 'cover_image' in request.FILES:
                try:
                    uploaded_url = upload_image_to_supabase(
                        request.FILES['cover_image'], folder='announcements'
                    )
                    ann.cover_image_url = uploaded_url
                    if uploaded_url.startswith('http'):
                        ann.cover_image = None
                except Exception:
                    pass

            ann.save()
            messages.success(request, 'Announcement published!')
            return redirect('announcement_detail', slug=ann.slug)
    else:
        form = AnnouncementForm()
    return render(request, 'announcements/form.html', {
        'form': form, 'action': 'Create'
    })

@official_required
def edit_announcement(request, pk):
    ann = get_object_or_404(Announcement, pk=pk)
    if request.method == 'POST':
        form = AnnouncementForm(request.POST, request.FILES, instance=ann)
        if form.is_valid():
            ann = form.save(commit=False)
            
            # Upload cover image to Supabase
            if 'cover_image' in request.FILES:
                try:
                    uploaded_url = upload_image_to_supabase(
                        request.FILES['cover_image'], folder='announcements'
                    )
                    ann.cover_image_url = uploaded_url
                    if uploaded_url.startswith('http'):
                        ann.cover_image = None
                except Exception:
                    pass
            
            ann.save()
            messages.success(request, 'Announcement updated!')
            return redirect('announcement_detail', slug=ann.slug)
    else:
        form = AnnouncementForm(instance=ann)
    return render(request, 'announcements/form.html', {
        'form': form, 'action': 'Edit', 'announcement': ann
    })

@official_required
def delete_announcement(request, pk):
    ann = get_object_or_404(Announcement, pk=pk)
    if request.method == 'POST':
        ann.delete()
        messages.success(request, 'Announcement deleted.')
        return redirect('announcement_list')
    return render(request, 'announcements/confirm_delete.html', {'ann': ann})
