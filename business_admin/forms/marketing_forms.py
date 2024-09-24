from marketing.models import Campaign,LeadPoints
from business.models import Business
from location.models import Location
from django import forms
from unfold import forms as ff
from unfold.widgets import (

    UnfoldAdminTextInputWidget,
    UnfoldAdminIntegerFieldWidget,

)
class BusinessAddForm(forms.ModelForm):
    title = forms.CharField(required=True,widget=UnfoldAdminTextInputWidget)
    class Meta:
        model = Business
        fields = ['title', 'description',"logo"]
# Custom form for Campaign model
class CampaignAddForm(forms.ModelForm):
    # locations = 
    class Meta:
        model = Campaign
        fields = ['title', 'location', 'verify_review', 'start_date', 'end_date']

    def __init__(self,*args, **kwargs):
        # Pass the request object so we can filter the locations
        request = kwargs['request']
        del kwargs['request']
        super(CampaignAddForm, self).__init__(*args, **kwargs)
        try:
            del self.fields['leads']
        except:
            pass
        if request:
        #     # Filter the location field to only show locations owned by the current user's business
            try:
                self.fields['location'].queryset = Location.objects.filter(business=request.user.business)
            except KeyError:
                pass
        self.fields['title'].required = True  # Ensure title is required



class LeadPointsUpdateForm(forms.Form):
    points = forms.IntegerField(min_value=0,required=True,widget=UnfoldAdminIntegerFieldWidget)

