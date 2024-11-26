from collections.abc import Callable, Sequence
from typing import Any, List
from django.contrib import admin
from django.http import HttpRequest
from django.http.response import HttpResponse
from django.urls import URLPattern
from marketing.models import  Campaign, Lead, LeadPoints, BusinessPointGifts, TransactionLogs,PointsRequest
from .admin import business_admin_site
from business.models import Business
from unfold.admin import ModelAdmin
from business_admin.forms.marketing_forms import BusinessAddForm,CampaignAddForm,LeadPointsUpdateForm
from django import forms
from location.models import Location
from .marketing_views import LeadPointChangeView
from django.urls import path
# Custom admin mixin to restrict actions to the business owner
class OwnerAdminMixin:
    def get_queryset(self, request):
        """Ensure that only the objects belonging to the user are listed"""
        qs = super().get_queryset(request)
        if request.user.is_superuser:
            return qs
        return qs.filter(owner=request.user)

    def save_model(self, request, obj, form, change):
        """Automatically assign the owner when creating a new object"""
        if not change:  # When creating a new object
            obj.owner = request.user
        obj.save()

    def has_change_permission(self, request, obj=None):
        """Ensure only the owner can edit the object"""
        if obj is not None and not request.user.is_superuser:
            return obj.owner == request.user
        return True

    def has_delete_permission(self, request, obj=None):
        """Ensure only the owner can delete the object"""
        if obj is not None and not request.user.is_superuser:
            return obj.owner == request.user
        return True


@admin.register(Campaign,site=business_admin_site)
class CampaignAdmin(ModelAdmin):
    form = CampaignAddForm
    list_display = ['title', 'business', 'location', 'start_date', 'end_date']
    search_fields = ['title']
    list_filter = ['start_date', 'end_date']


    def get_form(self, request, obj=None, **kwargs):
        """Override the form to pass the request object and filter locations."""
        # Custom form for Campaign model
        default_form = super().get_form(request, obj, **kwargs)
        class RequestCampForm(default_form):
            def __new__(cls,*args, **kwargs):
                kwargs['request'] = request
                return default_form(*args, **kwargs)

        return RequestCampForm
        # form.request = request  # Pass the request object to the form
        # return CampaignAddForm(request=request, **kwargs)

    def get_queryset(self, request):
        """Ensure only campaigns from the current user's business are listed."""
        qs = super().get_queryset(request)
        if request.user.is_superuser:
            return qs
        return qs.filter(business=request.user.business)

    def save_model(self, request, obj, form, change):
        """Automatically set the business to the current user's business when creating a new object."""
        # validate business own the camping location
        if not change:  # When creating a new campaign
            obj.business = Business.objects.get(owner=request.user)
        print(obj)
        obj.save()

    def get_readonly_fields(self, request, obj=None):
        """Set fields to readonly based on whether the object is being created or edited."""
        if obj:  # Editing an existing campaign
            return ['location']
        return []

    def has_change_permission(self, request, obj=None):
        """Ensure only the business owner can change the campaign."""
        if obj is not None and not request.user.is_superuser:
            return obj.business.owner == request.user
        return True

    def has_delete_permission(self, request, obj=None):
        """Ensure only the business owner can delete the campaign."""
        if obj is not None and not request.user.is_superuser:
            return obj.business.owner == request.user
        return True


@admin.register(LeadPoints,site=business_admin_site)
class LeadPointsAdmin(ModelAdmin):
    # form = LeadPointsUpdateForm
    list_display = ['lead','lead__user__name', 'business', 'points', 'add_at']
    search_fields = ['lead__user__name', 'business__title']
    list_filter = ['add_at']
    change_form_template = "marketing/lead_points_change_form.html"
    def get_urls(self) -> List[URLPattern]:
        return super().get_urls()+[
            path(
                "ch/",LeadPointChangeView.as_view(model_admin=self),name="lead_point_change"
            )
        ]

    def change_view(self, request: HttpRequest, object_id: str, form_url: str = ..., extra_context: dict[str, bool] | None = ...) -> HttpResponse:

        return LeadPointChangeView.as_view(model_admin=self)(request,object_id)
        return super().change_view(request, object_id, form_url, extra_context)

    def get_queryset(self, request):
        qs = super().get_queryset(request)
        if request.user.is_superuser:
            return qs
        return qs.filter(business=request.user.business)

    # Todo add lead adding view
    def has_add_permission(self, request: HttpRequest) -> bool:
        # return super().has_add_permission(request)
        return False


    def has_change_permission(self, request, obj=None):
        return super().has_change_permission(request, obj)

    def has_delete_permission(self, request, obj=None):
        return super().has_delete_permission(request, obj)

    

@admin.register(BusinessPointGifts,site=business_admin_site)
class BusinessPointGiftsAdmin(ModelAdmin):
    list_display = ['title', 'points_count',]
    search_fields = ['title', ]
    list_filter = ['points_count']
    fields=['title','description','points_count',"active"]
    def get_queryset(self, request):
        """Ensure only campaigns from the current user's business are listed."""
        qs = super().get_queryset(request)
        if request.user.is_superuser:
            return qs
        return qs.filter(business=request.user.business)

    def save_model(self, request, obj, form, change):
        """Automatically set the business to the current user's business when creating a new object."""
        # validate business own the camping location
        if not change:  # When creating a new campaign
            obj.business = Business.objects.get(owner=request.user)
        print(obj)
        obj.save()

    def get_readonly_fields(self, request, obj=None):
        """Set fields to readonly based on whether the object is being created or edited."""
        if obj:  # Editing an existing campaign
            return ['business']
        return []
    def get_fields(self, request: HttpRequest, obj: Any | None = ...) -> Sequence[Callable[..., Any] | str]:
        return super().get_fields(request, obj)

@admin.register(PointsRequest,site=business_admin_site)
class PointsRequestAdmin(ModelAdmin):
    pass
    
# @admin.register(TransactionLogs)
# class TransactionLogsAdmin(OwnerAdminMixin, ModelAdmin):
#     list_display = ['lead', 'business', 'description', 'created_at']
#     search_fields = ['lead__name', 'business__title']
#     list_filter = ['created_at']
