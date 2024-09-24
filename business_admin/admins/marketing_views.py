from django.views import View
from django.views.generic import TemplateView
from unfold.admin import ModelAdmin
from unfold.views import UnfoldModelAdminViewMixin
from marketing.models import LeadPoints
from django.utils.translation import gettext_lazy as _
from django.shortcuts import render,get_object_or_404
from django.contrib.auth.mixins import PermissionRequiredMixin
from business_admin.forms.marketing_forms import LeadPointsUpdateForm
from django.contrib.messages import add_message

class PermissionMixin(PermissionRequiredMixin):
    permission_required = []  # required: tuple of permissions


class LeadPointChangeView(PermissionMixin, UnfoldModelAdminViewMixin, TemplateView):
    title = _("Lead Points")
    template_name = "marketing/lead_points_change.html"

    def get(self, request, pk, *args, **kwargs):
        context = self.get_context_data(**kwargs)

        lead_point = get_object_or_404(LeadPoints,pk=pk, business=request.user.business)
        form = LeadPointsUpdateForm(initial={"points": lead_point.points})
        context["lead_point"] = lead_point
        context["points_form"] = form
        context['show_save_and_continue']=True
        context['show_save']=True
        # Todo validate user if has permission to update points
        return render(
            request=request, template_name=self.template_name, context=context
        )

    def post(self, request,pk, *args, **kwargs):
        context = self.get_context_data(**kwargs)

        lead_point = get_object_or_404(LeadPoints,pk=pk, business=request.user.business)
        context["lead_point"] = lead_point
        context['show_save_and_continue']=True
        context['show_save']=True
        print(request.POST)
        form = LeadPointsUpdateForm(data=request.POST)
        context["points_form"] = form
        if form.is_valid():
            lead_point.points = form.cleaned_data['points']
            lead_point.save()
            # add messages
            add_message(request=request,level=1,message=_("lead points updated successfully"))
        # Todo validate user if has permission to update points
        return render(
            request=request, template_name=self.template_name, context=context
        )
