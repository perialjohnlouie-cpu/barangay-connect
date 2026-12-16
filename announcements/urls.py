from django.urls import path
from . import views

urlpatterns = [
    path('', views.announcement_list, name='announcement_list'),
    path('transparency/', views.transparency_board, name='transparency_board'),
    path('create/', views.create_announcement, name='create_announcement'),
    path('<slug:slug>/', views.announcement_detail, name='announcement_detail'),
    path('<int:pk>/edit/', views.edit_announcement, name='edit_announcement'),
    path('<int:pk>/delete/', views.delete_announcement, name='delete_announcement'),
]
