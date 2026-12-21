from django.db import models
from django.contrib.auth.models import User

class Activity(models.Model):
    title = models.CharField(max_length=150)
    description = models.TextField()
    is_featured = models.BooleanField(default=False, help_text="Show this activity on the landing page")
    cover_image = models.ImageField(upload_to='activities/covers/', blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name_plural = "Activities"
        ordering = ['-created_at']

    def __str__(self):
        return self.title

    @property
    def display_cover(self):
        # Uses the chosen landing-page cover image, or falls back to the first slideshow photo
        if self.cover_image:
            return self.cover_image.url
        first_img = self.images.first()
        return first_img.image.url if first_img else ''


class ActivityImage(models.Model):
    activity = models.ForeignKey(Activity, on_delete=models.CASCADE, related_name='images')
    image = models.ImageField(upload_to='activities/gallery/')

    def __str__(self):
        return f"Image for {self.activity.title}"


class MemberProfile(models.Model):
    ROLE_CHOICES = [
        ('PENDING', 'Pending Verification'),
        ('ORGANIK', 'Organik'),
        ('S5', 'S5 (Admin)'),
    ]

    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='profile')
    full_name = models.CharField(max_length=150)
    npm = models.CharField(max_length=20, unique=True)
    diksar_id = models.CharField(max_length=30, unique=True, blank=True, null=True)
    campus_email = models.EmailField(unique=True)
    entry_year = models.PositiveIntegerField()
    faculty = models.CharField(max_length=100)
    program_degree = models.CharField(max_length=100)
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default='PENDING')
    profile_picture = models.ImageField(upload_to='profiles/', blank=True, null=True)

    @property
    def primary_id(self):
        return self.diksar_id if self.diksar_id else self.npm

    @property
    def primary_id_label(self):
        return "Diksar ID" if self.diksar_id else "NPM"

    def __str__(self):
        return f"{self.full_name} ({self.npm}) - {self.role}"

class Announcement(models.Model):
    title = models.CharField(max_length=150)
    content = models.TextField()
    author = models.ForeignKey(User, on_delete=models.SET_NULL, null=True)
    is_pinned = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-is_pinned', '-created_at']

    def __str__(self):
        return self.title


class ScheduleEvent(models.Model):
    DRESS_CODE_CHOICES = [
        ('PDL', 'PDL (Pakaian Dinas Lapangan)'),
        ('PDH', 'PDH (Pakaian Dinas Harian)'),
        ('OLAHRAGA', 'Pakaian Olahraga / Latihan'),
    ]

    title = models.CharField(max_length=150)
    event_date = models.DateTimeField()
    location = models.CharField(max_length=150)
    dress_code = models.CharField(max_length=20, choices=DRESS_CODE_CHOICES, default='PDL')
    notes = models.TextField(blank=True)

    class Meta:
        ordering = ['event_date']

    def __str__(self):
        return f"{self.title} ({self.event_date.strftime('%d %b %Y')})"

    @property
    def hadir_count(self):
        return self.rsvps.filter(status='HADIR').count()

    @property
    def izin_count(self):
        return self.rsvps.filter(status='IZIN').count()


class EventRSVP(models.Model):
    STATUS_CHOICES = [
        ('HADIR', 'Hadir'),
        ('IZIN', 'Izin'),
    ]

    event = models.ForeignKey(ScheduleEvent, on_delete=models.CASCADE, related_name='rsvps')
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    status = models.CharField(max_length=10, choices=STATUS_CHOICES)
    reason = models.CharField(max_length=200, blank=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ('event', 'user')

class DutyRoster(models.Model):
    DAY_CHOICES = [
        (0, 'Senin (Monday)'),
        (1, 'Selasa (Tuesday)'),
        (2, 'Rabu (Wednesday)'),
        (3, 'Kamis (Thursday)'),
        (4, 'Jumat (Friday)'),
        (5, 'Sabtu (Saturday)'),
        (6, 'Minggu (Sunday)'),
    ]

    day_of_week = models.IntegerField(choices=DAY_CHOICES, unique=True)
    members = models.ManyToManyField(MemberProfile, blank=True, related_name='duty_days')
    notes = models.CharField(max_length=150, blank=True, help_text="e.g. Piket Markas / Jaga Mako")

    class Meta:
        ordering = ['day_of_week']

    def __str__(self):
        return self.get_day_of_week_display()

class CalendarNote(models.Model):
    COLOR_CHOICES = [
        ('GREEN', 'Forest Green (Organization Milestone / Briefing)'),
        ('AMBER', 'Amber Gold (Important Reminder / Deadline)'),
        ('RED', 'Crimson Red (Holiday / High-Alert Day)'),
    ]

    title = models.CharField(max_length=150)
    date = models.DateField()
    color = models.CharField(max_length=10, choices=COLOR_CHOICES, default='GREEN')
    description = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['date']

    def __str__(self):
        return f"{self.title} ({self.date})"

