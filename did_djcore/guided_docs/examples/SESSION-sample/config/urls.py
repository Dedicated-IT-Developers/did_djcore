
from django.contrib import admin
from django.urls import path, include

urlpatterns = [
    path('admin/', admin.site.urls),
    path('auth/', include('did_djcore.auth.urls')),
    path('customer/', include('customer.urls')),
]
