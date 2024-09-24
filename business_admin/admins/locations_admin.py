from location.models import Location
from unfold.admin import ModelAdmin
from django.contrib import admin
from business_admin.admins.admin import business_admin_site
from business_admin.forms.location_forms import LocationForm
from uuid import uuid4



# @admin.register(Location)
class LocationAdmin(ModelAdmin):
    list_display = ('name', 'location_id', 'review_url', 'active', 'created_at')
    search_fields = ('name', 'location_id')
    list_filter = ('active', 'created_at')
    form = LocationForm

    # Automatically assign the logged-in user as the owner of the location
    def save_model(self, request, obj, form, change):
        # add set location id
        # if not obj.pk:
        obj.business = request.user.business
        obj.location_id = str(uuid4())
        # if not change:  # Only set user if it's a new object
        obj.save()

    # Display only the locations that belong to the logged-in user
    def get_queryset(self, request):
        qs = super().get_queryset(request)
        if request.user.is_superuser:
            return qs
        return qs.filter(business=request.user.business)

    # Allow only the location owner (or superuser) to edit the location
    def has_change_permission(self, request, obj=None):
        if obj is not None and not request.user.is_superuser:
            return obj.business == request.user.business
        return super().has_change_permission(request, obj)

    # Allow only the location owner (or superuser) to delete the location
    def has_delete_permission(self, request, obj=None):
        if obj is not None and not request.user.is_superuser:
            return obj.business == request.user.business
        return super().has_delete_permission(request, obj)

    # Ensure that the logged-in user can only add locations for themselves
    def get_form(self, request, obj=None, **kwargs):
        form = super().get_form(request, obj, **kwargs)
        return form

business_admin_site.register(Location, LocationAdmin)