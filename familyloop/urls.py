from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path('admin/', admin.site.urls),
    path('accounts/', include('accounts.urls')),
    path('circle/', include('circles.urls')),
    path('', include('dashboard.urls')),
]

# Custom error pages (shown whenever DEBUG=False)
handler403 = 'dashboard.views.permission_denied'
handler404 = 'dashboard.views.page_not_found'
handler500 = 'dashboard.views.server_error'
