import calendar
import datetime
from django.utils import timezone
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.models import User
from django.contrib import messages
from .models import Activity, MemberProfile, ActivityImage, Announcement, ScheduleEvent, EventRSVP, DutyRoster, CalendarNote
from .forms import MemberRegistrationForm
from django.db.models import Q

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

    # Handle Edit Profile (Email + Profile Picture) for logged-in members
    if request.method == 'POST' and 'edit_profile' in request.POST and request.user.is_authenticated:
        if hasattr(request.user, 'profile'):
            profile = request.user.profile
            new_email = request.POST.get('campus_email', '').strip()
            uploaded_file = request.FILES.get('profile_picture')

            # Check if another member already uses this email
            if new_email and new_email != profile.campus_email:
                if MemberProfile.objects.filter(campus_email=new_email).exclude(id=profile.id).exists():
                    messages.error(request, "That campus email is already in use by another member.")
                    return redirect('main:profile')
                profile.campus_email = new_email
                request.user.email = new_email
                request.user.save()

            if uploaded_file:
                profile.profile_picture = uploaded_file

            profile.save()
            messages.success(request, "Profile updated successfully!")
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

def dashboard_view(request):
    if not request.user.is_authenticated:
        messages.warning(request, "Please log in to access the member dashboard.")
        return redirect('main:profile')

    # Use local WIB time to get today's weekday (0 = Monday ... 6 = Sunday)
    local_now = timezone.localtime(timezone.now())
    today_weekday = local_now.weekday()

    # Ensure all 7 days exist in DutyRoster so S5 can configure any day immediately
    full_roster = []
    for day_num, _ in DutyRoster.DAY_CHOICES:
        roster_obj, _ = DutyRoster.objects.get_or_create(day_of_week=day_num)
        full_roster.append(roster_obj)

    todays_duty = next((r for r in full_roster if r.day_of_week == today_weekday), None)

    upcoming_events = ScheduleEvent.objects.filter(event_date__gte=timezone.now())
    user_rsvps = {
        rsvp.event_id: rsvp
        for rsvp in EventRSVP.objects.filter(user=request.user, event__in=upcoming_events)
    }
    for event in upcoming_events:
        event.my_rsvp = user_rsvps.get(event.id)

    verified_members = MemberProfile.objects.exclude(role='PENDING').order_by('full_name')

    context = {
        'is_s5': is_s5(request.user),
        'active_organik_count': verified_members.count(),
        'pending_count': MemberProfile.objects.filter(role='PENDING').count(),
        'activity_count': Activity.objects.count(),
        'next_event': upcoming_events.first(),
        'announcements': Announcement.objects.all()[:6],
        'upcoming_events': upcoming_events,
        'todays_duty': todays_duty,
        'today_date': local_now,
        'full_roster': full_roster,
        'verified_members': verified_members,
    }
    return render(request, 'dashboard.html', context)

def update_duty_roster(request):
    if not is_s5(request.user) or request.method != 'POST':
        return redirect('main:dashboard')

    day_num = int(request.POST.get('day_of_week', 0))
    member_ids = request.POST.getlist('member_ids')
    notes = request.POST.get('notes', '').strip()

    roster_obj, _ = DutyRoster.objects.get_or_create(day_of_week=day_num)
    roster_obj.members.set(member_ids)
    roster_obj.notes = notes
    roster_obj.save()

    messages.success(request, f"Duty roll updated for {roster_obj.get_day_of_week_display()}.")
    return redirect('main:dashboard')

def post_announcement(request):
    if not is_s5(request.user) or request.method != 'POST':
        return redirect('main:dashboard')

    title = request.POST.get('title', '').strip()
    content = request.POST.get('content', '').strip()
    is_pinned = request.POST.get('is_pinned') == 'on'

    if title and content:
        Announcement.objects.create(
            title=title,
            content=content,
            author=request.user,
            is_pinned=is_pinned
        )
        messages.success(request, "Announcement posted.")
    return redirect('main:dashboard')


def delete_announcement(request, ann_id):
    if not is_s5(request.user) or request.method != 'POST':
        return redirect('main:dashboard')

    ann = get_object_or_404(Announcement, id=ann_id)
    ann.delete()
    messages.info(request, "Announcement removed.")
    return redirect('main:dashboard')


def create_schedule(request):
    if not is_s5(request.user) or request.method != 'POST':
        return redirect('main:dashboard')

    title = request.POST.get('title', '').strip()
    event_date = request.POST.get('event_date')
    location = request.POST.get('location', '').strip()
    dress_code = request.POST.get('dress_code', 'PDL')
    notes = request.POST.get('notes', '').strip()

    if title and event_date and location:
        ScheduleEvent.objects.create(
            title=title,
            event_date=event_date,
            location=location,
            dress_code=dress_code,
            notes=notes
        )
        messages.success(request, "Training / Duty schedule added.")
    return redirect('main:dashboard')


def submit_rsvp(request, event_id):
    if not request.user.is_authenticated or request.method != 'POST':
        return redirect('main:dashboard')

    event = get_object_or_404(ScheduleEvent, id=event_id)
    status = request.POST.get('status')
    reason = request.POST.get('reason', '').strip()

    if status in ['HADIR', 'IZIN']:
        EventRSVP.objects.update_or_create(
            event=event,
            user=request.user,
            defaults={'status': status, 'reason': reason if status == 'IZIN' else ''}
        )
        messages.success(request, f"Attendance updated: {status} for {event.title}.")
    return redirect('main:dashboard')

def member_directory_view(request):
    if not is_s5(request.user):
        messages.error(request, "Access restricted to S5 administrators.")
        return redirect('main:show_main')

    query = request.GET.get('q', '').strip()
    role_filter = request.GET.get('role', '').strip()

    profiles = MemberProfile.objects.select_related('user').all().order_by('-id')

    if query:
        profiles = profiles.filter(
            Q(full_name__icontains=query) |
            Q(diksar_id__icontains=query) |
            Q(npm__icontains=query) |
            Q(campus_email__icontains=query) |
            Q(faculty__icontains=query) |
            Q(program_degree__icontains=query) |
            Q(entry_year__icontains=query)
        )

    if role_filter in ['PENDING', 'ORGANIK', 'S5']:
        profiles = profiles.filter(role=role_filter)

    context = {
        'profiles': profiles,
        'query': query,
        'role_filter': role_filter,
        'total_count': profiles.count(),
    }
    return render(request, 'member_directory.html', context)

def assign_diksar_id(request, profile_id):
    if not is_s5(request.user) or request.method != 'POST':
        return redirect('main:member_directory')

    profile = get_object_or_404(MemberProfile, id=profile_id)
    new_diksar_id = request.POST.get('diksar_id', '').strip()

    if new_diksar_id:
        if MemberProfile.objects.filter(diksar_id=new_diksar_id).exclude(id=profile.id).exists():
            messages.error(request, f"Diksar ID '{new_diksar_id}' is already assigned to another member.")
            return redirect('main:member_directory')
        profile.diksar_id = new_diksar_id
        messages.success(request, f"Assigned Diksar ID ({new_diksar_id}) to {profile.full_name}.")
    else:
        profile.diksar_id = None
        messages.info(request, f"Cleared Diksar ID for {profile.full_name} (reverted to NPM).")

    profile.save()
    return redirect('main:member_directory')

def delete_member_view(request, profile_id):
    if not is_s5(request.user) or request.method != 'POST':
        return redirect('main:member_directory')

    profile = get_object_or_404(MemberProfile, id=profile_id)

    # Prevent S5 from accidentally deleting their own account
    if profile.user == request.user:
        messages.error(request, "You cannot delete your own active S5 account.")
        return redirect('main:member_directory')

    full_name = profile.full_name
    user = profile.user
    profile.delete()
    user.delete()
    messages.info(request, f"User '{full_name}' has been permanently deleted.")
    return redirect('main:member_directory')

def calendar_view(request):
    local_now = timezone.localtime(timezone.now())
    try:
        year = int(request.GET.get('year', local_now.year))
        month = int(request.GET.get('month', local_now.month))
    except ValueError:
        year, month = local_now.year, local_now.month

    # Handle month overflow/underflow cleanly
    if month < 1:
        month = 12
        year -= 1
    elif month > 12:
        month = 1
        year += 1

    prev_month = 12 if month == 1 else month - 1
    prev_year = year - 1 if month == 1 else year
    next_month = 1 if month == 12 else month + 1
    next_year = year + 1 if month == 12 else year

    # Fetch Training & Duty Schedules for this month
    schedules = ScheduleEvent.objects.filter(event_date__year=year, event_date__month=month)
    # Fetch Custom S5 Calendar Markers for this month
    custom_notes = CalendarNote.objects.filter(date__year=year, date__month=month)

    # Group all items by day number (1..31)
    events_by_day = {}
    for s in schedules:
        local_dt = timezone.localtime(s.event_date)
        day_num = local_dt.day
        events_by_day.setdefault(day_num, []).append({
            'id': s.id,
            'type': 'schedule',
            'title': s.title,
            'color_class': 'badge-purple',
            'subtitle': f"{local_dt.strftime('%H:%M')} WIB · {s.location} ({s.get_dress_code_display()})",
            'description': s.notes or 'Official Training / Duty Schedule.',
        })

    for n in custom_notes:
        day_num = n.date.day
        color_map = {
            'GREEN': 'badge-green',
            'AMBER': 'badge-amber',
            'RED': 'badge-red',
        }
        events_by_day.setdefault(day_num, []).append({
            'id': n.id,
            'type': 'custom',
            'title': n.title,
            'color_class': color_map.get(n.color, 'badge-green'),
            'subtitle': f"Marked Date · {n.date.strftime('%d %b %Y')}",
            'description': n.description or 'No additional description.',
        })

    # Build a 2D list of weeks (Sunday-first or Monday-first)
    cal = calendar.Calendar(firstweekday=0) # 0 = Monday
    month_weeks = []
    for week in cal.monthdayscalendar(year, month):
        week_cells = []
        for idx, day_num in enumerate(week):
            is_sunday = (idx == 6 and day_num != 0)
            cell_items = list(events_by_day.get(day_num, [])) if day_num != 0 else []

            # Automatically add a Sunday Holiday marker to every Sunday
            if is_sunday:
                cell_items.insert(0, {
                    'id': f"sun-{year}-{month}-{day_num}",
                    'type': 'holiday',
                    'title': 'Hari Libur (Minggu)',
                    'color_class': 'badge-red',
                    'subtitle': f"Weekly Holiday · Sunday, {day_num} {calendar.month_name[month]} {year}",
                    'description': 'Regular Sunday holiday (Hari Libur Mingguan).',
                })

            week_cells.append({
                'day': day_num,
                'is_sunday': is_sunday,
                'is_today': (year == local_now.year and month == local_now.month and day_num == local_now.day),
                'items': events_by_day.get(day_num, []) if day_num != 0 else [],
            })
        month_weeks.append(week_cells)

    context = {
        'is_s5': is_s5(request.user),
        'year': year,
        'month': month,
        'month_name': calendar.month_name[month],
        'prev_year': prev_year,
        'prev_month': prev_month,
        'next_year': next_year,
        'next_month': next_month,
        'month_weeks': month_weeks,
        'default_date': f"{year}-{month:02d}-01",
    }
    return render(request, 'calendar.html', context)

def add_calendar_note(request):
    if not is_s5(request.user) or request.method != 'POST':
        return redirect('main:calendar')

    title = request.POST.get('title', '').strip()
    date_str = request.POST.get('date')
    color = request.POST.get('color', 'GREEN')
    description = request.POST.get('description', '').strip()

    if title and date_str:
        CalendarNote.objects.create(
            title=title,
            date=date_str,
            color=color,
            description=description
        )
        messages.success(request, f"Marked '{title}' on the calendar.")
    return redirect('main:calendar')

def delete_calendar_note(request, note_id):
    if not is_s5(request.user) or request.method != 'POST':
        return redirect('main:calendar')

    note = get_object_or_404(CalendarNote, id=note_id)
    note.delete()
    messages.info(request, "Calendar marker removed.")
    return redirect('main:calendar')