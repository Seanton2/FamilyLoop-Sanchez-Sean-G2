from django.test import TestCase
from django.urls import reverse

from accounts.models import CustomUser
from circles.models import FamilyCircle, FamilyMember

PASSWORD = 'S3cure-Pass!9'


class ComingSoonTests(TestCase):
    def setUp(self):
        self.user = CustomUser.objects.create_user(username='sean', email='sean@example.com', password=PASSWORD)

    def test_coming_soon_pages_require_login(self):
        for slug in ('map', 'history', 'sharing', 'notifications'):
            response = self.client.get(reverse('coming_soon', args=[slug]))
            self.assertEqual(response.status_code, 302, slug)
            self.assertTrue(response.url.startswith(reverse('login')), slug)

    def test_map_and_history_show_coming_soon_message(self):
        self.client.login(username='sean', password=PASSWORD)
        for slug, title in (('map', 'Interactive Map'), ('history', 'Location History')):
            response = self.client.get(reverse('coming_soon', args=[slug]))
            self.assertContains(response, title)
            self.assertContains(response, 'Coming soon')

    def test_unknown_coming_soon_feature_is_404(self):
        self.client.login(username='sean', password=PASSWORD)
        self.assertEqual(self.client.get('/coming-soon/teleport/').status_code, 404)


class DashboardTests(TestCase):
    def setUp(self):
        self.member = CustomUser.objects.create_user(username='member', email='m@example.com', password=PASSWORD)
        self.admin = CustomUser.objects.create_user(
            username='sysadmin', email='a@example.com', password=PASSWORD, role='ADMIN'
        )
        circle = FamilyCircle.objects.create(created_by=self.member, circle_name='Reyes Family')
        FamilyMember.objects.create(family_circle=circle, user=self.member, role='ADMIN')
        self.circle = circle

    def test_member_dashboard_lists_circles_and_coming_soon_tiles(self):
        self.client.login(username='member', password=PASSWORD)
        response = self.client.get(reverse('member_dashboard'))
        self.assertContains(response, 'Reyes Family')
        self.assertContains(response, reverse('coming_soon', args=['map']))
        self.assertContains(response, reverse('coming_soon', args=['history']))

    def test_family_administrator_account_can_create_a_circle(self):
        self.client.login(username='sysadmin', password=PASSWORD)
        self.assertEqual(self.client.get(reverse('admin_dashboard')).status_code, 200)
        self.client.post(reverse('circle_create'), {'circle_name': 'Admin Family'})
        self.assertTrue(FamilyCircle.objects.filter(circle_name='Admin Family', created_by=self.admin).exists())

    def test_member_dashboard_shows_member_count(self):
        self.client.login(username='member', password=PASSWORD)
        response = self.client.get(reverse('member_dashboard'))
        self.assertEqual(response.context['memberships'][0].active_members, 1)
