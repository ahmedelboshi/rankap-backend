from django.contrib import admin
from .models import Location
from unfold.admin import ModelAdmin

# Register your models here.
@admin.register(Location)
class LocationAdmin(ModelAdmin):
    list_display = ('name', 'business__owner', 'location_id', 'active', 'created_at', 'updated_at')
    list_filter = ('active', 'created_at', 'updated_at')
    search_fields = ('name', 'location_id', 'business__owner__email')
    readonly_fields = ('uuid', 'created_at', 'updated_at')
    fieldsets = (
        (None, {
            'fields': ('uuid', 'business', 'name', 'description', 'location_id', 'review_url', 'data', 'active')
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )

    def get_form(self, request, obj=None, **kwargs):
        form = super().get_form(request, obj, **kwargs)
        # for field_name, field in form.base_fields.items():
        #     field.widget.attrs.update({'class': 'input input-bordered w-full max-w-xs'})  # TailwindCSS classes
        return form
