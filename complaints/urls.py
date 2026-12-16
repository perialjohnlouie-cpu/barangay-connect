from django.urls import path
from . import views

urlpatterns = [
    path('submit/',              views.submit_complaint,  name='submit_complaint'),
    path('success/<str:code>/',  views.complaint_success, name='complaint_success'),
    path('track/',               views.track_complaint,   name='track_complaint'),
    
    # Official Views
    path('official/',            views.official_complaints_list,   name='official_complaints_list'),
    path('official/<int:pk>/',   views.official_complaint_detail, name='official_complaint_detail'),
    path('official/<int:pk>/update-status/', views.update_complaint_status, name='update_complaint_status'),
    path('map/',                 views.complaints_map_view,       name='complaints_map'),
    path('geojson/',             views.complaints_geojson,        name='complaints_geojson'),
]
