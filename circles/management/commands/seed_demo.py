from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from accounts.models import CustomUser
from circles.models import FamilyCircle, FamilyMember

TEST_PASSWORD = 'Test-Pass-123!'
DEMO_INVITE_CODE = 'FAMILY26'
DEMO_CIRCLE_NAME = 'The Sanchez Family'

# username, first name, last name, account role, contact number
DEMO_USERS = [
    ('admin_test', 'Alma', 'Administrator', 'ADMIN', '0917 000 0001'),
    ('owner_test', 'Olivia', 'Sanchez', 'MEMBER', '0917 000 0002'),
    ('member_test', 'Miguel', 'Sanchez', 'MEMBER', '0917 000 0003'),
    ('parent_test', 'Maria', 'Sanchez', 'MEMBER', '0917 000 0004'),
    ('outsider_test', 'Oscar', 'Reyes', 'MEMBER', '0917 000 0005'),
]


class Command(BaseCommand):
    help = 'Creates the demo test accounts and a sample family circle. Safe to run many times.'

    @transaction.atomic
    def handle(self, *args, **options):
        users = {}
        for username, first, last, role, phone in DEMO_USERS:
            user, _ = CustomUser.objects.update_or_create(
                username=username,
                defaults={
                    'first_name': first,
                    'last_name': last,
                    'email': f'{username}@example.com',
                    'role': role,
                    'contact_number': phone,
                    'is_active': True,
                },
            )
            user.set_password(TEST_PASSWORD)
            user.save()
            users[username] = user

        circle, _ = FamilyCircle.objects.get_or_create(
            invite_code=DEMO_INVITE_CODE,
            defaults={'created_by': users['owner_test'], 'circle_name': DEMO_CIRCLE_NAME},
        )
        circle.is_active = True
        circle.save()

        roster = [('owner_test', 'ADMIN'), ('member_test', 'MEMBER'), ('parent_test', 'MEMBER')]
        for username, role in roster:
            FamilyMember.objects.update_or_create(
                family_circle=circle,
                user=users[username],
                defaults={
                    'role': role,
                    'membership_status': 'ACTIVE',
                    'joined_at': timezone.now(),
                },
            )

        self.stdout.write(self.style.SUCCESS(
            f'Demo data ready: {len(users)} test accounts and the circle "{circle.circle_name}" '
            f'(invite code {circle.invite_code}).'
        ))
