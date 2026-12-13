from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import Http404, HttpResponseNotFound, HttpResponseServerError, HttpResponseForbidden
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
    return render(request, 'dashboard/admin_dashboard.html', circle_context(request.user))


@login_required
def member_dashboard(request):
    if request.user.role != 'MEMBER':
        messages.error(request, "You don't have access to that page.")
        return redirect('dashboard')
    return render(request, 'dashboard/member_dashboard.html', circle_context(request.user))


# Features that are planned but not built yet. Shown as "Coming soon" pages.
COMING_SOON = {
    'map': {
        'icon': '🗺️',
        'title': 'Interactive Map',
        'summary': 'See where family members are on a live map.',
        'plans': [
            'Markers for every circle member who has turned location sharing on',
            'Only approved members of the same circle can see each other (BR-04)',
            'Members who are not sharing are shown as "not sharing" instead of a pin',
        ],
    },
    'history': {
        'icon': '🕒',
        'title': 'Location History',
        'summary': 'Review recently shared locations for a limited time.',
        'plans': [
            'A short timeline of previously recorded locations',
            'Visible only to authorized family members (BR-10)',
            'Old records removed automatically after the retention period',
        ],
    },
    'sharing': {
        'icon': '📍',
        'title': 'Location Sharing',
        'summary': 'Turn your own location sharing on or off at any time.',
        'plans': [
            'One switch per circle to start or stop sharing (BR-05)',
            'A clear "sharing" or "not sharing" status for each member',
            'Updates at least once every 60 seconds while sharing (BR-06)',
        ],
    },
    'notifications': {
        'icon': '🔔',
        'title': 'Notifications',
        'summary': 'Get alerts about family activity.',
        'plans': [
            'Alerts when someone joins or leaves your circle',
            'Alerts about invitations and location-sharing changes',
            'Settings to choose which alerts you receive',
        ],
    },
}


@login_required
def coming_soon(request, slug):
    feature = COMING_SOON.get(slug)
    if feature is None:
        raise Http404('Unknown feature')
    return render(request, 'dashboard/coming_soon.html', {'feature': feature})


# ---------- Custom error pages ----------
def page_not_found(request, exception=None):
    return HttpResponseNotFound(render_to_string('404.html', request=request))


def permission_denied(request, exception=None):
    return HttpResponseForbidden(render_to_string('403.html', request=request))


def server_error(request):
    # 500.html is standalone (does not extend base.html) so it still renders
    # even if the failure came from the database or a context processor.
    return HttpResponseServerError(render_to_string('500.html'))

