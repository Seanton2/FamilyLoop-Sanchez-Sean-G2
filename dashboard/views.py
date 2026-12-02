from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import HttpResponseNotFound, HttpResponseServerError, HttpResponseForbidden
from django.shortcuts import redirect, render
from django.template.loader import render_to_string
from circles.utils import circle_context


@login_required
def dashboard(request):
    if request.user.role == 'ADMIN':
        return redirect('admin_dashboard')
    return redirect('member_dashboard')


@login_required
def admin_dashboard(request):
    if request.user.role != 'ADMIN':
        messages.error(request, "You don't have access to that page.")
        return redirect('dashboard')
    return render(request, 'dashboard/admin_dashboard.html')


@login_required
def member_dashboard(request):
    if request.user.role != 'MEMBER':
        messages.error(request, "You don't have access to that page.")
        return redirect('dashboard')
    return render(request, 'dashboard/member_dashboard.html', circle_context(request.user))


# ---------- Custom error pages ----------
def page_not_found(request, exception=None):
    return HttpResponseNotFound(render_to_string('404.html', request=request))


def permission_denied(request, exception=None):
    return HttpResponseForbidden(render_to_string('403.html', request=request))


def server_error(request):
    # 500.html is standalone (does not extend base.html) so it still renders
    # even if the failure came from the database or a context processor.
    return HttpResponseServerError(render_to_string('500.html'))

