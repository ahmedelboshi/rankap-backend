from business.models import Pos
from django.contrib.auth import get_user_model
from django import forms
from unfold.widgets import UnfoldAdminTextInputWidget,UnfoldAdminPasswordInput

User = get_user_model()
class PosUserCreate(forms.Form):
    name = forms.CharField(max_length=100)
    password = forms.CharField(widget=UnfoldAdminPasswordInput)
    password_confirm = forms.CharField(widget=UnfoldAdminPasswordInput)
    phone = forms.CharField(max_length=20)
    location = forms.CharField(max_length=200)