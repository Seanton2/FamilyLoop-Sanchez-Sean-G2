from django.test import RequestFactory, TestCase
from django.urls import reverse

from accounts.models import CustomUser
from dashboard.views import server_error

from .models import FamilyCircle, FamilyMember

PASSWORD = 'S3cure-Pass!9'


def make_user(username):
    return CustomUser.objects.create_user(
        username=username,
        email=f'{username}@example.com',
        password=PASSWORD,
        first_name=username.capitalize(),
    )


def make_circle(owner, name='Sanchez Family'):
    circle = FamilyCircle.objects.create(created_by=owner, circle_name=name)
    FamilyMember.objects.create(family_circle=circle, user=owner, role='ADMIN')
    return circle


def add_member(circle, user, role='MEMBER', status='ACTIVE'):
    return FamilyMember.objects.create(
        family_circle=circle, user=user, role=role, membership_status=status
    )


class CircleTestBase(TestCase):
    """owner = admin of the circle, member = normal member, outsider = not in the circle."""

    def setUp(self):
        self.owner = make_user('owner')
        self.member = make_user('member')
        self.outsider = make_user('outsider')
        self.circle = make_circle(self.owner)
        self.member_row = add_member(self.circle, self.member)

    def login(self, user):
        self.assertTrue(self.client.login(username=user.username, password=PASSWORD))


# ---------------------------------------------------------------- valid input
class ValidInputTests(CircleTestBase):
    def test_create_circle_with_valid_name_makes_creator_admin(self):
        self.login(self.outsider)
        response = self.client.post(reverse('circle_create'), {'circle_name': 'Brand New Circle'})
        circle = FamilyCircle.objects.get(circle_name='Brand New Circle')
        self.assertRedirects(response, reverse('circle_detail_id', args=[circle.id]))
        membership = FamilyMember.objects.get(family_circle=circle, user=self.outsider)
        self.assertEqual(membership.role, 'ADMIN')
        self.assertEqual(len(circle.invite_code), 8)

    def test_join_circle_with_valid_invite_code(self):
        self.login(self.outsider)
        response = self.client.post(reverse('circle_join'), {'invite_code': self.circle.invite_code.lower()})
        self.assertRedirects(response, reverse('circle_detail_id', args=[self.circle.id]))
        membership = FamilyMember.objects.get(family_circle=self.circle, user=self.outsider)
        self.assertEqual(membership.role, 'MEMBER')
        self.assertEqual(membership.membership_status, 'ACTIVE')

    def test_admin_can_rename_circle(self):
        self.login(self.owner)
        response = self.client.post(reverse('circle_edit', args=[self.circle.id]), {'circle_name': 'Renamed Family'})
        self.assertRedirects(response, reverse('circle_detail_id', args=[self.circle.id]))
        self.circle.refresh_from_db()
        self.assertEqual(self.circle.circle_name, 'Renamed Family')

    def test_admin_can_remove_member_after_confirming(self):
        self.login(self.owner)
        url = reverse('remove_member', args=[self.member_row.id])
        self.assertEqual(self.client.get(url).status_code, 200)  # confirmation page only
        self.member_row.refresh_from_db()
        self.assertEqual(self.member_row.membership_status, 'ACTIVE')
        self.client.post(url)
        self.member_row.refresh_from_db()
        self.assertEqual(self.member_row.membership_status, 'REMOVED')

    def test_member_can_leave_circle(self):
        self.login(self.member)
        response = self.client.post(reverse('leave_circle', args=[self.circle.id]))
        self.assertRedirects(response, reverse('dashboard'), fetch_redirect_response=False)
        self.member_row.refresh_from_db()
        self.assertEqual(self.member_row.membership_status, 'REMOVED')

    def test_admin_can_delete_circle_after_confirming(self):
        self.login(self.owner)
        url = reverse('circle_delete', args=[self.circle.id])
        self.assertEqual(self.client.get(url).status_code, 200)
        self.assertTrue(FamilyCircle.objects.filter(pk=self.circle.pk).exists())  # GET never deletes
        self.client.post(url)
        self.assertFalse(FamilyCircle.objects.filter(pk=self.circle.pk).exists())


# -------------------------------------------------------------- invalid input
class InvalidInputTests(CircleTestBase):
    def test_create_circle_with_short_name_is_rejected(self):
        self.login(self.outsider)
        response = self.client.post(reverse('circle_create'), {'circle_name': 'ab'})
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'at least 3 characters')  # specific message (ISS-01)
        self.assertFalse(FamilyCircle.objects.filter(circle_name='ab').exists())

    def test_create_circle_with_spaces_only_is_rejected(self):
        self.login(self.outsider)
        response = self.client.post(reverse('circle_create'), {'circle_name': '     '})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(FamilyCircle.objects.count(), 1)

    def test_duplicate_circle_name_for_same_owner_is_rejected(self):
        self.login(self.owner)
        response = self.client.post(reverse('circle_create'), {'circle_name': 'sanchez   family'})
        self.assertContains(response, 'already have a circle with that name')
        self.assertEqual(FamilyCircle.objects.filter(created_by=self.owner).count(), 1)

    def test_join_with_badly_formatted_code_shows_specific_error(self):
        self.login(self.outsider)
        response = self.client.post(reverse('circle_join'), {'invite_code': 'abc'})
        self.assertContains(response, 'exactly 8 letters and numbers')
        self.assertFalse(FamilyMember.objects.filter(user=self.outsider).exists())

    def test_join_with_unknown_code_shows_specific_error(self):
        self.login(self.outsider)
        response = self.client.post(reverse('circle_join'), {'invite_code': 'ZZZZZZZZ'})
        self.assertContains(response, 'No family circle uses that invite code')
        self.assertFalse(FamilyMember.objects.filter(user=self.outsider).exists())

    def test_join_circle_you_already_belong_to_does_not_duplicate(self):
        self.login(self.member)
        response = self.client.post(
            reverse('circle_join'), {'invite_code': self.circle.invite_code}, follow=True
        )
        self.assertContains(response, 'already a member')
        self.assertEqual(FamilyMember.objects.filter(family_circle=self.circle, user=self.member).count(), 1)

    def test_invalid_circle_id_returns_404_not_a_crash(self):
        self.login(self.owner)
        self.assertEqual(self.client.get(reverse('circle_detail_id', args=[999999])).status_code, 404)
        self.assertEqual(self.client.get(reverse('remove_member', args=[999999])).status_code, 404)


# ------------------------------------------------------------- login required
class LoginRequiredTests(CircleTestBase):
    def test_every_circle_url_redirects_anonymous_users_to_login(self):
        urls = [
            reverse('circle_detail'),
            reverse('circle_detail_id', args=[self.circle.id]),
            reverse('circle_create'),
            reverse('circle_join'),
            reverse('circle_edit', args=[self.circle.id]),
            reverse('circle_delete', args=[self.circle.id]),
            reverse('leave_circle', args=[self.circle.id]),
            reverse('remove_member', args=[self.member_row.id]),
            reverse('transfer_admin', args=[self.member_row.id]),
        ]
        for url in urls:
            for method in ('get', 'post'):
                response = getattr(self.client, method)(url)
                self.assertEqual(response.status_code, 302, f'{method.upper()} {url}')
                self.assertTrue(response.url.startswith(reverse('login')), f'{method.upper()} {url}')
        # and nothing was changed by the anonymous POSTs
        self.assertTrue(FamilyCircle.objects.filter(pk=self.circle.pk).exists())
        self.assertEqual(FamilyMember.objects.filter(membership_status='ACTIVE').count(), 2)


# ------------------------------------------------ access to another user's data
class AccessControlTests(CircleTestBase):
    def test_outsider_cannot_view_another_circle_by_changing_the_id(self):
        self.login(self.outsider)
        response = self.client.get(reverse('circle_detail_id', args=[self.circle.id]))
        self.assertEqual(response.status_code, 404)
        self.assertNotContains(response, self.circle.invite_code, status_code=404)

    def test_outsider_cannot_edit_delete_or_leave_another_circle(self):
        self.login(self.outsider)
        edit = self.client.post(reverse('circle_edit', args=[self.circle.id]), {'circle_name': 'Hacked Name'})
        delete = self.client.post(reverse('circle_delete', args=[self.circle.id]))
        leave = self.client.post(reverse('leave_circle', args=[self.circle.id]))
        self.assertEqual((edit.status_code, delete.status_code, leave.status_code), (404, 404, 404))
        self.circle.refresh_from_db()
        self.assertEqual(self.circle.circle_name, 'Sanchez Family')

    def test_outsider_cannot_remove_or_promote_members_of_another_circle(self):
        self.login(self.outsider)
        remove = self.client.post(reverse('remove_member', args=[self.member_row.id]))
        promote = self.client.post(reverse('transfer_admin', args=[self.member_row.id]))
        self.assertEqual((remove.status_code, promote.status_code), (404, 404))
        self.member_row.refresh_from_db()
        self.assertEqual(self.member_row.membership_status, 'ACTIVE')
        self.assertEqual(self.member_row.role, 'MEMBER')

    def test_removed_member_can_no_longer_view_the_circle(self):
        self.member_row.membership_status = 'REMOVED'
        self.member_row.save()
        self.login(self.member)
        self.assertEqual(self.client.get(reverse('circle_detail_id', args=[self.circle.id])).status_code, 404)

    def test_regular_member_cannot_use_admin_actions_even_with_direct_urls(self):
        self.login(self.member)
        edit = self.client.post(reverse('circle_edit', args=[self.circle.id]), {'circle_name': 'Member Rename'})
        delete = self.client.post(reverse('circle_delete', args=[self.circle.id]))
        remove = self.client.post(reverse('remove_member', args=[self.member_row.id]))
        for response in (edit, delete, remove):
            self.assertEqual(response.status_code, 302)
        self.circle.refresh_from_db()
        self.assertEqual(self.circle.circle_name, 'Sanchez Family')
        self.assertTrue(FamilyCircle.objects.filter(pk=self.circle.pk).exists())
        self.member_row.refresh_from_db()
        self.assertEqual(self.member_row.membership_status, 'ACTIVE')

    def test_circle_invite_code_is_hidden_from_regular_members(self):
        self.login(self.member)
        response = self.client.get(reverse('circle_detail_id', args=[self.circle.id]))
        self.assertEqual(response.status_code, 200)
        self.assertNotContains(response, self.circle.invite_code)


# ----------------------------------------------------- business rules (BR-07/09)
class BusinessRuleTests(CircleTestBase):
    def test_admin_cannot_leave_without_transferring_admin_rights(self):
        self.login(self.owner)
        self.client.post(reverse('leave_circle', args=[self.circle.id]))
        admin_row = FamilyMember.objects.get(family_circle=self.circle, user=self.owner)
        self.assertEqual(admin_row.membership_status, 'ACTIVE')
        self.assertEqual(admin_row.role, 'ADMIN')

    def test_admin_cannot_remove_themselves(self):
        self.login(self.owner)
        admin_row = FamilyMember.objects.get(family_circle=self.circle, user=self.owner)
        self.client.post(reverse('remove_member', args=[admin_row.id]))
        admin_row.refresh_from_db()
        self.assertEqual(admin_row.membership_status, 'ACTIVE')

    def test_transfer_admin_leaves_exactly_one_admin(self):
        self.login(self.owner)
        url = reverse('transfer_admin', args=[self.member_row.id])
        self.assertEqual(self.client.get(url).status_code, 200)  # confirmation page
        self.client.post(url)
        admins = FamilyMember.objects.filter(family_circle=self.circle, role='ADMIN', membership_status='ACTIVE')
        self.assertEqual(admins.count(), 1)
        self.assertEqual(admins.first().user, self.member)

    def test_former_admin_can_leave_after_transfer_iss_02(self):
        self.login(self.owner)
        self.client.post(reverse('transfer_admin', args=[self.member_row.id]))
        self.client.post(reverse('leave_circle', args=[self.circle.id]))
        old_admin_row = FamilyMember.objects.get(family_circle=self.circle, user=self.owner)
        self.assertEqual(old_admin_row.membership_status, 'REMOVED')
        self.assertTrue(
            FamilyMember.objects.filter(family_circle=self.circle, role='ADMIN', membership_status='ACTIVE').exists()
        )

    def test_removed_member_can_rejoin_once_with_code_without_duplicate_rows(self):
        self.member_row.membership_status = 'REMOVED'
        self.member_row.save()
        self.login(self.member)
        self.client.post(reverse('circle_join'), {'invite_code': self.circle.invite_code})
        rows = FamilyMember.objects.filter(family_circle=self.circle, user=self.member)
        self.assertEqual(rows.count(), 1)
        self.assertEqual(rows.first().membership_status, 'ACTIVE')

    def test_leaving_turns_location_sharing_off(self):
        self.member_row.location_sharing_enabled = True
        self.member_row.save()
        self.login(self.member)
        self.client.post(reverse('leave_circle', args=[self.circle.id]))
        self.member_row.refresh_from_db()
        self.assertFalse(self.member_row.location_sharing_enabled)


# ----------------------------------------------------------- error pages
class ErrorPageTests(CircleTestBase):
    def test_unknown_url_shows_custom_404_page(self):
        response = self.client.get('/this/page/does/not/exist/')
        self.assertContains(response, 'Page not found', status_code=404)

    def test_custom_500_page_renders_without_debug_traceback(self):
        response = server_error(RequestFactory().get('/'))
        self.assertEqual(response.status_code, 500)
        self.assertIn('Something went wrong', response.content.decode())
        self.assertNotIn('Traceback', response.content.decode())
