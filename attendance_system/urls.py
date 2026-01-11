from django.contrib import admin
from django.urls import path, include
from django.views.generic import RedirectView
from app_attendance import views as attendance_views

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', RedirectView.as_view(pattern_name='login', permanent=False)),
    path('', include('app_attendance.urls')),
]