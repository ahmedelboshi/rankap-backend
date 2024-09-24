from django.contrib import admin
from .models import *
from unfold.admin import ModelAdmin
# Register your models here.


@admin.register(Business)
class BusinessAdmin(ModelAdmin):
    pass


@admin.register(Pos)
class PosAdmin(ModelAdmin):
    # list_display = ['business',"username"]
    search_fields = ['business__title']