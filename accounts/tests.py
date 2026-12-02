from django.test import TestCase
from django.urls import reverse

from .models import CustomUser

PASSWORD = 'S3cure-Pass!9'


def make_user(username, **extra):
    return CustomUser.objects.create_user(
        username=username, email=f'{username}@example.com', password=PASSWORD, **extra
    )


class RegistrationTests(TestCase):
    data = {
        'first_name': 'Sean',
        'last_name': 'Sanchez',
        'username': 'sean',
        'email': 'sean@example.com',
        'password1': PASSWORD,
        'password2': PASSWORD,
    }

    def test_valid_registration_creates_a_member_account(self):
        response = self.client.post(reverse('register'), self.data)
        self.assertRedirects(response, reverse('login'))
        user = CustomUser.objects.get(username='sean')
        self.assertEqual(user.role, 'MEMBER')
        self.assertNotEqual(user.password, PASSWORD)  # stored hashed

    def test_cannot_register_as_admin_by_posting_a_role(self):
        self.client.post(reverse('register'), {**self.data, 'role': 'ADMIN'})
        self.assertEqual(CustomUser.objects.get(username='sean').role, 'MEMBER')

    def test_duplicate_email_is_rejected_case_insensitively(self):
        CustomUser.objects.create_user(username='existing', email='Sean@Example.com', password=PASSWORD)
        response = self.client.post(reverse('register'), self.data)
        self.assertContains(response, 'already registered')
        self.assertFalse(CustomUser.objects.filter(username='sean').exists())

    def test_weak_password_is_rejected(self):
        response = self.client.post(reverse('register'), {**self.data, 'password1': '12345678', 'password2': '12345678'})
        self.assertEqual(response.status_code, 200)
        self.assertFalse(CustomUser.objects.filter(username='sean').exists())

    def test_mismatched_passwords_are_rejected(self):
        response = self.client.post(reverse('register'), {**self.data, 'password2': 'Different-Pass!1'})
        self.assertContains(response, 'Passwords do not match')


class LoginLogoutTests(TestCase):
    def setUp(self):
        self.user = make_user('sean')

    def test_login_with_valid_credentials(self):
        response = self.client.post(reverse('login'), {'username': 'sean', 'password': PASSWORD})
        self.assertRedirects(response, reverse('dashboard'), fetch_redirect_response=False)

    def test_login_with_wrong_password_shows_error(self):
        response = self.client.post(reverse('login'), {'username': 'sean', 'password': 'wrong'})
        self.assertContains(response, 'Invalid username or password')

    def test_logout_requires_post(self):
        self.client.login(username='sean', password=PASSWORD)
        self.assertEqual(self.client.get(reverse('logout')).status_code, 405)
        self.assertEqual(self.client.get(reverse('profile')).status_code, 200)  # still logged in
        self.client.post(reverse('logout'))
        self.assertEqual(self.client.get(reverse('profile')).status_code, 302)  # now logged out


class ProfileAndDashboardTests(TestCase):
    def setUp(self):
        self.user = make_user('sean', first_name='Sean', last_name='Sanchez')
        self.other = make_user('other')

    def test_profile_and_dashboard_require_login(self):
        for name in ('profile', 'edit_profile', 'dashboard', 'member_dashboard', 'admin_dashboard'):
            response = self.client.get(reverse(name))
            self.assertEqual(response.status_code, 302, name)
            self.assertTrue(response.url.startswith(reverse('login')), name)

    def test_member_is_sent_to_member_dashboard_and_blocked_from_admin_dashboard(self):
        self.client.login(username='sean', password=PASSWORD)
        self.assertRedirects(self.client.get(reverse('dashboard')), reverse('member_dashboard'))
        response = self.client.get(reverse('admin_dashboard'))
        self.assertRedirects(response, reverse('dashboard'), fetch_redirect_response=False)

    def test_user_can_update_own_profile(self):
        self.client.login(username='sean', password=PASSWORD)
        response = self.client.post(reverse('edit_profile'), {
            'first_name': 'Sean', 'last_name': 'Sanchez',
            'email': 'new@example.com', 'contact_number': '+63 912 345 6789',
        })
        self.assertRedirects(response, reverse('profile'))
        self.user.refresh_from_db()
        self.assertEqual(self.user.email, 'new@example.com')

    def test_profile_rejects_email_used_by_another_account_and_bad_phone(self):
        self.client.login(username='sean', password=PASSWORD)
        response = self.client.post(reverse('edit_profile'), {
            'first_name': 'Sean', 'last_name': 'Sanchez',
            'email': 'other@example.com', 'contact_number': 'abc',
        })
        self.assertContains(response, 'already used by another account')
        self.assertContains(response, 'valid contact number')
        self.user.refresh_from_db()
        self.assertEqual(self.user.email, 'sean@example.com')

    def test_profile_page_only_ever_shows_the_logged_in_user(self):
        self.client.login(username='sean', password=PASSWORD)
        response = self.client.get(reverse('profile'))
        self.assertContains(response, 'sean@example.com')
        self.assertNotContains(response, 'other@example.com')
