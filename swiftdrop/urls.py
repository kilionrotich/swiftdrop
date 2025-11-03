from django.contrib import admin
from django.urls import path, include  # ✅ include links to app-level URLs

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', include('core.urls')),  # ✅ Delegates routing to core/urls.py
]