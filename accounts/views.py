from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login, logout, authenticate
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from .decorators import admin_required
from .forms import OfficialCreationForm, OfficialEditForm
from .models import User

def login_view(request):
    # Redirect already-logged-in officials
    if request.user.is_authenticated:
        return redirect('official_dashboard')

    if request.method == 'POST':
        username = request.POST.get('username', '').strip()
        password = request.POST.get('password', '')
        user = authenticate(request, username=username, password=password)
        if user:
            login(request, user)
            messages.success(request, f'Welcome, {user.get_full_name() or user.username}!')
            return redirect('official_dashboard')
        messages.error(request, 'Invalid username or password.')

    return render(request, 'accounts/login.html')

def logout_view(request):
    logout(request)
    messages.info(request, 'You have been logged out.')
    return redirect('home')

@login_required
def profile_view(request):
    if request.method == 'POST':
        user = request.user
        user.first_name = request.POST.get('first_name', user.first_name)
        user.last_name  = request.POST.get('last_name', user.last_name)
        user.position = request.POST.get('position', user.position)
        user.save()
        messages.success(request, 'Profile updated.')
        return redirect('profile')
    return render(request, 'accounts/profile.html')

@login_required
@admin_required
def user_list_view(request):
    users = User.objects.all().order_by('-created_at')
    return render(request, 'accounts/user_list.html', {'users': users})

@login_required
@admin_required
def user_create_view(request):
    if request.method == 'POST':
        form = OfficialCreationForm(request.POST)
        if form.is_valid():
            user = form.save()
            messages.success(request, f"Official account for {user.username} created successfully.")
            return redirect('user_list')
    else:
        form = OfficialCreationForm()
    return render(request, 'accounts/user_form.html', {'form': form, 'title': 'Add New Barangay Official', 'is_create': True})

@login_required
@admin_required
def user_edit_view(request, pk):
    user = get_object_or_404(User, pk=pk)
    if request.method == 'POST':
        form = OfficialEditForm(request.POST, instance=user)
        if form.is_valid():
            form.save()
            messages.success(request, f"Account for {user.username} has been updated.")
            return redirect('user_list')
    else:
        form = OfficialEditForm(instance=user)
    return render(request, 'accounts/user_form.html', {'form': form, 'title': f'Edit Account: {user.username}', 'is_create': False})

@login_required
@admin_required
def user_delete_view(request, pk):
    user = get_object_or_404(User, pk=pk)
    if user == request.user:
        messages.error(request, "You cannot delete your own account.")
        return redirect('user_list')
    
    if request.method == 'POST':
        user.delete()
        messages.success(request, f"Account for {user.username} has been deleted.")
        return redirect('user_list')
    return render(request, 'accounts/user_confirm_delete.html', {'target_user': user})
