from django.contrib import admin
from django.http import HttpRequest
from business.models import Business, Pos
from business_admin.admins.admin import business_admin_site
from business_admin.forms.marketing_forms import BusinessAddForm
from unfold.admin import ModelAdmin
from business_admin.forms.business_forms import PosUserCreate

@admin.register(Business,site=business_admin_site)
class BusinessAdmin(ModelAdmin):
    form = BusinessAddForm
    list_display = ['title', 'add_at']
    search_fields = ['title']
    list_filter = ['add_at', 'updated_at']

    def get_queryset(self, request):
        """Ensure only the businesses owned by the user are listed"""
        qs = super().get_queryset(request)
        if request.user.is_superuser:
            return qs
        # Todo in future add users
        return qs.filter(owner=request.user)

    def save_model(self, request, obj, form, change):
        """Automatically set the owner to the current user when creating a new object"""
        if not change:  # When creating a new business
            obj.owner = request.user
        obj.save()

    def get_readonly_fields(self, request, obj=None):
        """Set fields to readonly based on whether the object is being created or edited"""
        if obj:  # Editing an existing business
            return ['owner']  # Make the owner field read-only
        return []

    def get_field_queryset(self, db, request, field):
        """Limit the queryset of fields based on the owner"""
        if field.name == 'owner':
            return super().get_field_queryset(db, request, field).filter(id=request.user.id)
        return super().get_field_queryset(db, request, field)

    def has_change_permission(self, request, obj=None):
        """Ensure only the owner can change the business"""
        if obj is not None and not request.user.is_superuser:
            return obj.owner == request.user
        return True

    def has_delete_permission(self, request, obj=None):
        return False

    def get_form(self, request, obj=None, **kwargs):
        """Override the form used for adding and changing"""
        form = super().get_form(request, obj, **kwargs)
        return form

    def has_add_permission(self, request: HttpRequest) -> bool:
        return super().has_add_permission(request) and not request.user.business




@admin.register(Pos,site=business_admin_site)
class PosAdmin(ModelAdmin):
    list_display = ['business', 'username']
    search_fields = ['business__title', 'username']

