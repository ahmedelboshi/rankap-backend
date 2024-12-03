from django.contrib import admin
from .models import *
from unfold.admin import ModelAdmin
# Register your models here.


@admin.register(Business)
class BusinessAdmin(ModelAdmin):
    list_display=["title","owner"]
    add_fieldsets=(
        (None, {
            'fields': ('title', 'description', 'logo', 'owner'),
        }),
    )
    readonly_fields = ["slug"]

@admin.register(Pos)
class PosAdmin(ModelAdmin):
    # list_display = ['business',"username"]
    search_fields = ['business__title']