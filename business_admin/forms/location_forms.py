from django import forms
from location.models import Location

class LocationForm(forms.ModelForm):
    class Meta:
        model = Location
        fields = ['name', 'description', 'review_url' ,'active']

    # # Custom validation for 'review_url'
    # def clean_review_url(self):
    #     review_url = self.cleaned_data.get('review_url')
    #     if not review_url.startswith('https://'):
    #         raise forms.ValidationError('The review URL must start with "https://".')
    #     return review_url

    # Example of another custom validation (e.g., unique location_id within user's locations)
    def clean_location_id(self):
        location_id = self.cleaned_data.get('location_id')
        if Location.objects.filter(location_id=location_id).exists():
            raise forms.ValidationError('A location with this ID already exists.')
        return location_id
