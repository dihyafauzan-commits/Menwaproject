from django.contrib import admin
from .models import (
    Activity, 
    MemberProfile, 
    Announcement, 
    ScheduleEvent, 
    EventRSVP
)

admin.site.register(Activity)
admin.site.register(MemberProfile)
admin.site.register(Announcement)
admin.site.register(ScheduleEvent)
admin.site.register(EventRSVP)