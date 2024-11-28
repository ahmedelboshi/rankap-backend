from django.contrib import admin
from .models import *
from unfold.admin import ModelAdmin

# Register your models here.

admin.site.register(Campaign)
@admin.register(Lead)
class LeadAdmin(ModelAdmin):
    pass


@admin.register(LeadPoints)
class LeadPointsAdmin(ModelAdmin):
    list_display = ['lead', 'business', 'points', 'add_at']
    search_fields = ['lead__user__phone', 'business__title']
    list_filter = ['add_at']

@admin.register(PointsRequest)
class PointsRequestAdmin(ModelAdmin):
    list_display = ['campaign', 'points', 'comment', 'used', 'valid_from', 'valid_to']
    search_fields = ['campaign__title', 'comment']
    list_filter = ['used', 'valid_from', 'valid_to']
    readonly_fields = ["redeem_code"]
# admin.site.register(LeadPoints)
@admin.register(BusinessPointGifts)
class BusinessPointGiftsAdmin(ModelAdmin):
    list_display=["title","points_count","business"]

@admin.register(Voucher)
class VoucherAdmin(ModelAdmin):
    list_display = ['lead_point', 'valid_from', 'valid_to', 'used', 'used_at', 'gift']
    search_fields = ['lead_point__lead__user__phone', 'gift__title']
    list_filter = ['used','lead_point__business', 'valid_from', 'valid_to']


# admin.site.register(TransactionLogs)
# admin.site.register(CampaignTarget)
# admin.site.register(CampaignResult)