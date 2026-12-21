from django.urls import path
from .views import (
    show_main, 
    profile_view, 
    register_view, 
    approve_member, 
    logout_view,
    activities_page,
    configure_showcase,
    delete_activity,
    dashboard_view,
    post_announcement,
    delete_announcement,
    create_schedule,
    submit_rsvp,
    member_directory_view,
    delete_member_view,
)

app_name = 'main'

urlpatterns = [
    path('', show_main, name='show_main'),
    path('profile/', profile_view, name='profile'),
    path('register/', register_view, name='register'),
    path('approve-member/<int:profile_id>/', approve_member, name='approve_member'),
    path('logout/', logout_view, name='logout'),

    #khusus S5
    path('activities/', activities_page, name='activities'),
    path('activities/<int:activity_id>/showcase/', configure_showcase, name='configure_showcase'),
    path('activities/delete/<int:activity_id>/', delete_activity, name='delete_activity'),
    path('members/', member_directory_view, name='member_directory'),
    path('members/<int:profile_id>/delete/', delete_member_view, name='delete_member'),
    
    # Member Command Dashboard
    path('dashboard/', dashboard_view, name='dashboard'),
    path('dashboard/announcement/add/', post_announcement, name='post_announcement'),
    path('dashboard/announcement/<int:ann_id>/delete/', delete_announcement, name='delete_announcement'),
    path('dashboard/schedule/add/', create_schedule, name='create_schedule'),
    path('dashboard/schedule/<int:event_id>/rsvp/', submit_rsvp, name='submit_rsvp'),
]
