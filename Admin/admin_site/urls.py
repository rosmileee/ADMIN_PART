from django.contrib import admin
from django.urls import path, include

urlpatterns = [
    path('admin/', admin.site.urls),  # Django's built-in admin site
    path('', include('admin_panel.urls')),  # Include your admin_panel app URLs
    
]
