from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import CustomUser
from django.utils.translation import gettext_lazy as _
from unfold.admin import ModelAdmin

class CustomUserAdmin(ModelAdmin,UserAdmin):
    """Custom UserAdmin for managing users with phone instead of username."""
    list_display = ('phone', 'name',"business", "date_joined", 'is_staff')
    fieldsets = (
        (None, {'fields': ('phone', 'password')}),
        (_('Personal info'), {'fields': ('name', )}),
        (_('Permissions'), {'fields': ('is_staff', 'is_active', 'groups', 'user_permissions')}),
        (_('Important dates'), {'fields': ('last_login', 'date_joined')}),
    )
    add_fieldsets = (
        (None, {
            'classes': ('wide',),
            'fields': ('phone', 'password1', 'password2'),
        }),
    )
    search_fields = ('phone', 'name', )
    ordering = ('phone',)

admin.site.register(CustomUser, CustomUserAdmin)
