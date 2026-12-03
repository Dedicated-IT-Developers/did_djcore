from django.urls import path
from .views import *

urlpatterns = [
    path("login/", login_view, name="login"), # login page
    path("register/", register_view, name="register"), # register page
    
    path("profile/", profile_view, name="profile"), # profile page
    path("api/profile/", ProfileAPIView.as_view(), name="api-profile"), # API for update profile or password
]
