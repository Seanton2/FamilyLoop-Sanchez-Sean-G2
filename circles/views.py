from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from .forms import CircleForm, JoinCircleForm
from .models import FamilyCircle, FamilyMember


# ---------- helpers ----------
def first_error(form):
    """The first specific validation message of a form (fixes ISS-01)."""
    for errors in form.errors.values():
        return errors[0]
    return 'Please fix the errors below.'


def get_my_membership_or_404(user, circle_id):
    """The logged-in user's ACTIVE membership of this circle, or a 404.

    Anyone who is not an active member gets a 404, so changing the ID in the
    URL never reveals that another family's circle exists.
    """
    return get_object_or_404(
        FamilyMember.objects.select_related('family_circle'),
        user=user,
        family_circle_id=circle_id,
        membership_status=FamilyMember.Status.ACTIVE,
    )


def get_target_member_or_404(user, member_id):
    """A member row the user is allowed to know about (same circle), or a 404."""
    return get_object_or_404(
        FamilyMember.objects.select_related('user', 'family_circle'),
        id=member_id,
        membership_status=FamilyMember.Status.ACTIVE,
        family_circle__memberships__user=user,
        family_circle__memberships__membership_status=FamilyMember.Status.ACTIVE,
    )


def deny_not_admin(request, membership):
    messages.error(request, 'Only the circle administrator can do that.')
    return redirect('circle_detail_id', circle_id=membership.family_circle_id)


def confirm_page(request, *, title, message, button, cancel_url_name, cancel_args):
    return render(request, 'circles/confirm_action.html', {
        'title': title,
        'message': message,
        'button': button,
        'cancel_url_name': cancel_url_name,
        'cancel_args': cancel_args,
    })


# ---------- views ----------
@login_required
def circle_create(request):
    if request.method == 'POST':
        form = CircleForm(request.POST, user=request.user)
        if form.is_valid():
            with transaction.atomic():  # circle + admin membership are saved together
                circle = form.save(commit=False)
                circle.created_by = request.user
                circle.save()
                FamilyMember.objects.create(
                    family_circle=circle,
                    user=request.user,
                    role=FamilyMember.Role.ADMIN,
                    joined_at=timezone.now(),
                )
            messages.success(request, f'Your circle "{circle.circle_name}" was created!')
            return redirect('circle_detail_id', circle_id=circle.id)
        messages.error(request, first_error(form))
    else:
        form = CircleForm(user=request.user)
    return render(request, 'circles/circle_form.html', {
        'form': form,
        'heading': 'Create a family circle',
        'button': 'Create circle',
    })


@login_required
def circle_detail(request, circle_id=None):
    if circle_id is None:
        memberships = list(
            FamilyMember.objects.filter(
                user=request.user,
                membership_status=FamilyMember.Status.ACTIVE,
                family_circle__is_active=True,
            )
            .select_related('family_circle')
            .order_by('-family_circle__created_at')
        )
        if not memberships:
            return redirect('circle_join')
        return render(request, 'circles/circle_list.html', {
            'memberships': memberships,
        })

    membership = get_my_membership_or_404(request.user, circle_id)
    circle = membership.family_circle
    members = circle.memberships.filter(membership_status='ACTIVE').select_related('user')
    return render(request, 'circles/circle_detail.html', {
        'circle': circle,
        'membership': membership,
        'members': members,
    })


@login_required
def circle_edit(request, circle_id):
    membership = get_my_membership_or_404(request.user, circle_id)
    if membership.role != FamilyMember.Role.ADMIN:
        return deny_not_admin(request, membership)

    circle = membership.family_circle
    if request.method == 'POST':
        form = CircleForm(request.POST, instance=circle)
        if form.is_valid():
            form.save()
            messages.success(request, 'Your circle name was updated.')
            return redirect('circle_detail_id', circle_id=circle.id)
        messages.error(request, first_error(form))
    else:
        form = CircleForm(instance=circle)
    return render(request, 'circles/circle_form.html', {
        'form': form,
        'heading': 'Edit your circle',
        'button': 'Save changes',
    })


@login_required
def circle_delete(request, circle_id):
    membership = get_my_membership_or_404(request.user, circle_id)
    if membership.role != FamilyMember.Role.ADMIN:
        return deny_not_admin(request, membership)

    circle = membership.family_circle
    if request.method == 'POST':
        name = circle.circle_name
        circle.delete()
        messages.success(request, f'The circle "{name}" was deleted.')
        return redirect('dashboard')

    # GET only shows the confirmation page. Nothing is deleted on GET.
    return confirm_page(
        request,
        title='Delete this circle?',
        message=f'"{circle.circle_name}" will be deleted for everyone. This cannot be undone.',
        button='Yes, delete circle',
        cancel_url_name='circle_detail_id',
        cancel_args=[circle.id],
    )


@login_required
def circle_join(request):
    if request.method == 'POST':
        form = JoinCircleForm(request.POST)
        if form.is_valid():
            code = form.cleaned_data['invite_code']
            circle = FamilyCircle.objects.filter(invite_code=code, is_active=True).first()
            if circle is None:
                form.add_error('invite_code', 'No family circle uses that invite code.')
            else:
                with transaction.atomic():
                    membership, created = FamilyMember.objects.get_or_create(
                        family_circle=circle,
                        user=request.user,
                        defaults={'role': FamilyMember.Role.MEMBER, 'joined_at': timezone.now()},
                    )
                    already_active = (
                        not created
                        and membership.membership_status == FamilyMember.Status.ACTIVE
                    )
                    if not created and not already_active:
                        # Re-joining after leaving or being removed
                        membership.membership_status = FamilyMember.Status.ACTIVE
                        membership.role = FamilyMember.Role.MEMBER
                        membership.location_sharing_enabled = False
                        membership.joined_at = timezone.now()
                        membership.save()
                if already_active:
                    messages.info(request, f'You are already a member of "{circle.circle_name}".')
                else:
                    messages.success(request, f'You joined "{circle.circle_name}"!')
                return redirect('circle_detail_id', circle_id=circle.id)
        messages.error(request, first_error(form))
    else:
        form = JoinCircleForm()
    return render(request, 'circles/circle_join.html', {'form': form})


@login_required
def leave_circle(request, circle_id):
    membership = get_my_membership_or_404(request.user, circle_id)
    circle = membership.family_circle

    if membership.role == FamilyMember.Role.ADMIN:
        messages.error(
            request,
            'A circle must always have an administrator. '
            'Make another member the administrator first, or delete the circle.',
        )
        return redirect('circle_detail_id', circle_id=circle.id)

    if request.method == 'POST':
        membership.membership_status = FamilyMember.Status.REMOVED
        membership.location_sharing_enabled = False
        membership.save()
        messages.success(request, f'You left "{circle.circle_name}".')
        return redirect('dashboard')

    return confirm_page(
        request,
        title='Leave this circle?',
        message=f'You will no longer see "{circle.circle_name}" or its members.',
        button='Yes, leave circle',
        cancel_url_name='circle_detail_id',
        cancel_args=[circle.id],
    )


@login_required
def remove_member(request, member_id):
    target = get_target_member_or_404(request.user, member_id)
    circle = target.family_circle
    membership = get_my_membership_or_404(request.user, circle.id)

    if membership.role != FamilyMember.Role.ADMIN:
        return deny_not_admin(request, membership)

    if target.user_id == request.user.id:
        messages.error(request, 'You cannot remove yourself. Transfer admin rights or delete the circle instead.')
        return redirect('circle_detail_id', circle_id=circle.id)

    if request.method == 'POST':
        target.membership_status = FamilyMember.Status.REMOVED
        target.location_sharing_enabled = False
        target.save()
        messages.success(request, f'{target.user.first_name or target.user.username} was removed from the circle.')
        return redirect('circle_detail_id', circle_id=circle.id)

    return confirm_page(
        request,
        title='Remove this member?',
        message=f'{target.user.first_name or target.user.username} will be removed from "{circle.circle_name}".',
        button='Yes, remove member',
        cancel_url_name='circle_detail_id',
        cancel_args=[circle.id],
    )


@login_required
def transfer_admin(request, member_id):
    """Give admin rights to another member (fixes ISS-02, keeps BR-09)."""
    target = get_target_member_or_404(request.user, member_id)
    circle = target.family_circle
    membership = get_my_membership_or_404(request.user, circle.id)

    if membership.role != FamilyMember.Role.ADMIN:
        return deny_not_admin(request, membership)

    if target.user_id == request.user.id:
        messages.error(request, 'You are already the administrator.')
        return redirect('circle_detail_id', circle_id=circle.id)

    if request.method == 'POST':
        with transaction.atomic():  # promote and demote together: never zero or two admins
            pair = list(
                FamilyMember.objects.select_for_update()
                .filter(pk__in=[membership.pk, target.pk])
            )
            for row in pair:
                row.role = (
                    FamilyMember.Role.ADMIN if row.pk == target.pk else FamilyMember.Role.MEMBER
                )
                row.save()
        messages.success(request, f'{target.user.first_name or target.user.username} is now the circle administrator.')
        return redirect('circle_detail_id', circle_id=circle.id)

    return confirm_page(
        request,
        title='Make this member the administrator?',
        message=(
            f'{target.user.first_name or target.user.username} will become the administrator of '
            f'"{circle.circle_name}" and you will become a regular member.'
        ),
        button='Yes, make administrator',
        cancel_url_name='circle_detail_id',
        cancel_args=[circle.id],
    )