from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.models import User
from django.contrib import messages
from .models import Activity, MemberProfile, ActivityImage
from .forms import MemberRegistrationForm

def is_s5(user):
    if not user.is_authenticated:
        return False
    if user.is_superuser:
        return True
    return hasattr(user, 'profile') and user.profile.role == 'S5'

def show_main(request):
    featured_activities = Activity.objects.filter(is_featured=True)
    context = {
        'activities': featured_activities,
        'can_manage': is_s5(request.user),
    }
    return render(request, 'index.html', context)

def profile_view(request):
    # Handle Login submission right on the Profile page
    if request.method == 'POST' and 'login_submit' in request.POST:
        npm = request.POST.get('npm')
        password = request.POST.get('password')

        # Check if user exists first to give a clear message if still pending approval
        existing_user = User.objects.filter(username=npm).first()
        if existing_user and not existing_user.is_active:
            messages.warning(request, "Your registration is still pending S5 verification.")
            return redirect('main:profile')

        user = authenticate(request, username=npm, password=password)
        if user is not None:
            login(request, user)
            return redirect('main:profile')
        else:
            messages.error(request, "Invalid NPM or password.")

    # Handle Profile Picture Upload for logged-in members
    if request.method == 'POST' and 'upload_avatar' in request.POST and request.user.is_authenticated:
        uploaded_file = request.FILES.get('profile_picture')
        if uploaded_file and hasattr(request.user, 'profile'):
            request.user.profile.profile_picture = uploaded_file
            request.user.profile.save()
            messages.success(request, "Profile picture updated!")
        return redirect('main:profile')

    context = {
        'is_s5': is_s5(request.user),
        'pending_members': MemberProfile.objects.filter(role='PENDING') if is_s5(request.user) else None,
        'all_members': MemberProfile.objects.exclude(role='PENDING') if is_s5(request.user) else None,
    }
    return render(request, 'profile.html', context)

def register_view(request):
    if request.user.is_authenticated:
        return redirect('main:profile')

    if request.method == 'POST':
        form = MemberRegistrationForm(request.POST)
        if form.is_valid():
            data = form.cleaned_data
            # Create inactive user until S5 manually approves
            user = User.objects.create_user(
                username=data['npm'],
                email=data['campus_email'],
                password=data['password'],
                is_active=False
            )
            MemberProfile.objects.create(
                user=user,
                full_name=data['full_name'],
                npm=data['npm'],
                campus_email=data['campus_email'],
                entry_year=data['entry_year'],
                faculty=data['faculty'],
                program_degree=data['program_degree'],
                role='PENDING'
            )
            messages.success(request, "Registration submitted! Please wait for S5 to verify your Menwa membership.")
            return redirect('main:profile')
    else:
        form = MemberRegistrationForm()

    return render(request, 'register.html', {'form': form})

def approve_member(request, profile_id):
    if not is_s5(request.user):
        return redirect('main:profile')

    profile = get_object_or_404(MemberProfile, id=profile_id)
    action = request.POST.get('action')

    if action == 'approve_organik':
        profile.role = 'ORGANIK'
        profile.user.is_active = True
        profile.user.save()
        profile.save()
        messages.success(request, f"{profile.full_name} has been approved as Organik.")
    elif action == 'reject':
        user = profile.user
        profile.delete()
        user.delete()
        messages.info(request, "Registration request rejected and removed.")

    return redirect('main:profile')

def logout_view(request):
    logout(request)
    return redirect('main:show_main')

def activities_page(request):
    # Step 1 Form: S5 creates a new activity with multiple slideshow images
    if request.method == 'POST' and is_s5(request.user):
        title = request.POST.get('title')
        description = request.POST.get('description')
        uploaded_images = request.FILES.getlist('images')

        if title and description:
            activity = Activity.objects.create(title=title, description=description)
            for img in uploaded_images:
                ActivityImage.objects.create(activity=activity, image=img)
            messages.success(request, f"Activity '{title}' created! Now choose if you want to showcase it on the landing page.")
            return redirect('main:activities')

    all_activities = Activity.objects.prefetch_related('images').all()
    context = {
        'activities': all_activities,
        'can_manage': is_s5(request.user),
    }
    return render(request, 'activities.html', context)

def configure_showcase(request, activity_id):
    # Step 2 Form: S5 selects whether it appears on the landing page & picks the cover photo
    if not is_s5(request.user) or request.method != 'POST':
        return redirect('main:activities')

    activity = get_object_or_404(Activity, id=activity_id)
    activity.is_featured = request.POST.get('is_featured') == 'on'

    # S5 can either pick one of the existing slideshow images or upload a custom cover
    selected_image_id = request.POST.get('selected_image_id')
    custom_cover = request.FILES.get('custom_cover')

    if custom_cover:
        activity.cover_image = custom_cover
    elif selected_image_id:
        chosen_img = ActivityImage.objects.filter(id=selected_image_id, activity=activity).first()
        if chosen_img:
            activity.cover_image = chosen_img.image

    activity.save()
    messages.success(request, f"Landing page showcase settings updated for '{activity.title}'.")
    return redirect('main:activities')

def delete_activity(request, activity_id):
    if not is_s5(request.user) or request.method != 'POST':
        return redirect('main:activities')

    activity = get_object_or_404(Activity, id=activity_id)
    activity.delete()
    messages.info(request, "Activity deleted.")
    return redirect('main:activities')