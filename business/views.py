from django.shortcuts import render, redirect
from django.contrib.auth.models import Group
from django.contrib.auth import login
from .forms import UserRegisterForm, BusinessProfileForm
from .models import Business

def register(request):
    if request.method == 'POST':
        user_form = UserRegisterForm(request.POST)
        business_form = BusinessProfileForm(request.POST)

        if user_form.is_valid() and business_form.is_valid():
            # Create user
            user = user_form.save(commit=False)
            user.email = user_form.cleaned_data.get('email')
            user.save()

            # Create Business Profile
            business = business_form.save(commit=False)
            business.owner = user
            business.save()

            # Add user to 'Business' group
            business_group, created = Group.objects.get_or_create(name='business manager')
            user.groups.add(business_group)

            # Automatically log the user in after registration
            login(request, user,backend='django.contrib.auth.backends.ModelBackend')
            print("hi"*50)
            return redirect('business_admin:index')  # Replace 'home' with your redirect view

    else:
        user_form = UserRegisterForm()
        business_form = BusinessProfileForm()

    context = {
        'user_form': user_form,
        'business_form': business_form
    }

    return render(request, 'business/register.html', context)
