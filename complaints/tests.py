from django.test import TestCase, Client
from django.urls import reverse
from accounts.models import User
from complaints.models import Complaint, Category

class ComplaintModelTest(TestCase):

    def setUp(self):
        self.category = Category.objects.create(name='Road Damage')

    def test_tracking_code_auto_generated(self):
        complaint = Complaint.objects.create(
            submitter_name='Juan Dela Cruz',
            category=self.category,
            title='Pothole on main street',
            description='Large pothole causing accidents.',
        )
        self.assertTrue(len(complaint.tracking_code) > 0)
        self.assertEqual(len(complaint.tracking_code), 8)

    def test_complaint_default_status_is_pending(self):
        complaint = Complaint.objects.create(
            submitter_name='Juan Dela Cruz',
            title='Test',
            description='Test description',
        )
        self.assertEqual(complaint.status, 'pending')

    def test_tracking_codes_are_unique(self):
        c1 = Complaint.objects.create(
            submitter_name='Juan Dela Cruz', title='C1', description='desc'
        )
        c2 = Complaint.objects.create(
            submitter_name='Juan Dela Cruz', title='C2', description='desc'
        )
        self.assertNotEqual(c1.tracking_code, c2.tracking_code)


class ComplaintViewTest(TestCase):

    def setUp(self):
        self.client = Client()
        self.official = User.objects.create_user(
            username='official1', password='pass123', role='official'
        )

    def test_submit_complaint_does_not_require_login(self):
        response = self.client.get(reverse('submit_complaint'))
        self.assertEqual(response.status_code, 200)

    def test_guest_can_submit_complaint(self):
        response = self.client.post(reverse('submit_complaint'), {
            'submitter_name': 'Juan Dela Cruz',
            'title': 'Test Guest Complaint',
            'description': 'This is a guest complaint test.',
        })
        self.assertEqual(Complaint.objects.count(), 1)
        self.assertEqual(response.status_code, 302)  # Redirects to success

    def test_track_complaint_by_code(self):
        complaint = Complaint.objects.create(
            submitter_name='Juan Dela Cruz',
            title='Road Issue',
            description='Road is broken'
        )
        response = self.client.post(reverse('track_complaint'), {
            'tracking_code': complaint.tracking_code
        })
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, complaint.title)


class AnnouncementViewTest(TestCase):

    def setUp(self):
        self.client = Client()
        self.official = User.objects.create_user(
            username='official2', password='pass123', role='official'
        )

    def test_announcement_list_is_public(self):
        response = self.client.get(reverse('announcement_list'))
        self.assertEqual(response.status_code, 200)

    def test_create_announcement_requires_login(self):
        # Guests should be redirected to login
        response = self.client.get(reverse('create_announcement'))
        self.assertEqual(response.status_code, 302)
        
        # Logged-in officials should be allowed (200)
        self.client.login(username='official2', password='pass123')
        response = self.client.get(reverse('create_announcement'))
        self.assertEqual(response.status_code, 200)




