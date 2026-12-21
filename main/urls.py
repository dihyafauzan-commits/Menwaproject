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
]
