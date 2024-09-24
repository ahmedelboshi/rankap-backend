from django.contrib.admin import AdminSite
from django.contrib.auth.models import Group
from django.http import HttpResponseForbidden
from unfold.sites import UnfoldAdminSite


class BusinessAdminSite(UnfoldAdminSite):
    site_header = "Business Admin"
    index_title = "Dashboard"

    # Override the has_permission method to restrict access to 'business' group
    def has_permission(self, request):
        # Check if the user is authenticated and is part of the 'business' group
        return (request.user.is_active and request.user.groups.filter(name='business manager').exists() ) or request.user.is_superuser



   # Override the admin_view method to ensure only 'business' group members can access
    def admin_view(self, view, cacheable=False):
        def inner(request, *args, **kwargs):
            if not self.has_permission(request):
                return HttpResponseForbidden("You do not have permission to access this page.")
            return view(request, *args, **kwargs)

        return super().admin_view(inner, cacheable)

# Instantiate the custom admin site
business_admin_site = BusinessAdminSite(name='business_admin')


from .locations_admin import *
from .marketing_admin import *
from .business_admin import *