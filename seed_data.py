import os
import django
import sys

# Setup django environment
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'barangay_system.settings')
django.setup()

from django.utils import timezone
from accounts.models import User
from complaints.models import Category
from announcements.models import Announcement, AnnouncementCategory
from reports.models import BarangayRecord

def seed():
    print("Seeding database...")
    
    # 1. Get or create official user
    admin_user = User.objects.filter(is_superuser=True).first()
    if not admin_user:
        admin_user = User.objects.filter(role='admin').first()
    if not admin_user:
        admin_user = User.objects.create_superuser(
            username='admin',
            email='admin@barangay.gov.ph',
            password='admin',
            first_name='Admin',
            last_name='User',
            role='admin',
            position='System Admin'
        )
        print("Created superuser: admin (password: admin)")

    # 2. Get or create categories
    Category.objects.get_or_create(name='Roads and Infrastructure', description='Potholes, streetlights, and drainage issues.')
    Category.objects.get_or_create(name='Sanitation and Garbage', description='Waste disposal, garbage collection, and clean-up concerns.')
    Category.objects.get_or_create(name='Peace and Order', description='Noise complaints, neighborhood disputes, and security issues.')
    Category.objects.get_or_create(name='Health and Safety', description='Medical assistance, pest control, and hazard advisories.')
    
    # 3. Get or create Announcement categories
    ann_cat, _ = AnnouncementCategory.objects.get_or_create(name='Public Safety', color='#D9534F')
    ann_cat_infra, _ = AnnouncementCategory.objects.get_or_create(name='Infrastructure', color='#0275D8')
    ann_cat_admin, _ = AnnouncementCategory.objects.get_or_create(name='Administration', color='#F0AD4E')

    # 4. Seed Announcements (Ordinance, Project, Notice)
    if not Announcement.objects.filter(announcement_type='ordinance').exists():
        Announcement.objects.create(
            title="Barangay Curfew Reinforcement",
            announcement_type='ordinance',
            category=ann_cat,
            content="To promote peace and order in our community, the Barangay Council hereby reinstates the reinforcement of curfew hours for minors under 18 years old. Curfew hours are strictly set from 10:00 PM to 4:00 AM daily. Exceptions are granted only to individuals accompanied by parents, or those with valid educational/work purposes.",
            summary="Reinforcement of curfew hours for minors (18 below) from 10:00 PM to 4:00 AM daily.",
            is_published=True,
            is_pinned=True,
            posted_by=admin_user,
            published_at=timezone.now()
        )
        print("Created ordinance announcement.")

    if not Announcement.objects.filter(announcement_type='project').exists():
        Announcement.objects.create(
            title="Sector 3/4 Road Rehabilitation",
            announcement_type='project',
            category=ann_cat_infra,
            content="We are pleased to announce the upcoming road rehabilitation program covering the main streets of Sector 3 and 4. Starting next Monday, contractors will begin paving, pothole repairs, and drainage de-clogging. Motorists are advised to take alternate routes to avoid delays.",
            summary="Upcoming road rehabilitation and drainage clearing starting next Monday. Expect temporary detours.",
            is_published=True,
            posted_by=admin_user,
            published_at=timezone.now()
        )
        print("Created project announcement.")

    if not Announcement.objects.filter(announcement_type='notice').exists():
        Announcement.objects.create(
            title="Power Interruption - June 5",
            announcement_type='notice',
            category=ann_cat_admin,
            content="Please be advised that there will be a scheduled power interruption on Friday, June 5, 2026, from 9:00 AM to 3:00 PM. This is due to Meralco grid maintenance and transformer replacements in our area. Please take necessary preparations.",
            summary="Scheduled power interruption on Friday, June 5, from 9:00 AM to 3:00 PM due to system maintenance.",
            is_published=True,
            is_urgent=True,
            posted_by=admin_user,
            published_at=timezone.now()
        )
        print("Created notice announcement.")

    # 5. Seed Barangay Records (Documents)
    if not BarangayRecord.objects.filter(record_type='budget').exists():
        BarangayRecord.objects.create(
            title="Annual Barangay Budget Report 2026",
            record_type='budget',
            description="Official fiscal year allocation sheet detailing projected revenues, administration costs, health program allocations, and infrastructure funds.",
            is_public=True,
            year=2026,
            uploaded_by=admin_user,
            file_url="https://placeholder.com/budget_2026.pdf"
        )
        print("Created budget record.")

    if not BarangayRecord.objects.filter(record_type='minutes').exists():
        BarangayRecord.objects.create(
            title="General Assembly Meeting Minutes — Q1 2026",
            record_type='minutes',
            description="Official transcripts and discussions of the first townhall assembly. Covered security measures, solid waste management, and upcoming community events.",
            is_public=True,
            year=2026,
            uploaded_by=admin_user,
            file_url="https://placeholder.com/minutes_q1_2026.pdf"
        )
        print("Created meeting minutes record.")

    print("Database seeding completed successfully!")

if __name__ == "__main__":
    seed()
