from django import forms
from django.contrib.auth.forms import UserCreationForm
from .models import Business
from unfold.widgets import UnfoldAdminEmailInputWidget,UnfoldAdminTextInputWidget,UnfoldAdminPasswordInput,UnfoldAdminTextareaWidget
from django.contrib.auth import get_user_model

User = get_user_model()

class UserRegisterForm(UserCreationForm):
    phone = forms.CharField(widget=UnfoldAdminTextInputWidget())
    email = forms.EmailField(widget=UnfoldAdminEmailInputWidget())
    name = forms.CharField(widget=UnfoldAdminTextInputWidget())
    password1 = forms.CharField(widget=UnfoldAdminPasswordInput())
    password2 = forms.CharField(widget=UnfoldAdminPasswordInput())

    class Meta:
        model = User
        fields = ["phone","email", "name", 'password1', 'password2']

class BusinessProfileForm(forms.ModelForm):
    title = forms.CharField(widget=UnfoldAdminTextInputWidget())
    # description = forms.CharField(widget=UnfoldAdminTextareaWidget())

    class Meta:
        model = Business
        fields = ['title']
