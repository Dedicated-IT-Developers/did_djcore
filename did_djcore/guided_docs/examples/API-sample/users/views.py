from django.shortcuts import render
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework import serializers
from .models import CustomUser

# Login Page
def login_view(request):
    # Implement your login logic here
    return render(request, 'users/login.html')

def register_view(request):
    # Implement your registration logic here
    return render(request, 'users/register.html')


def profile_view(request):
    # Implement your profile logic here
    return render(request, 'users/profile.html')

class ProfileSerializer(serializers.ModelSerializer):
    class Meta:
        model = CustomUser
        fields = ("first_name", "last_name", "email")


class ProfileAPIView(APIView):
    permission_classes = [IsAuthenticated] # Only authenticated users can access

    def get(self, request):
        return Response(ProfileSerializer(request.user).data) # Return the user's profile

    def put(self, request):
        serializer = ProfileSerializer(request.user, data=request.data) # Update the user's profile
        serializer.is_valid(raise_exception=True)
        if serializer.validated_data.get("email", request.user.email).lower() != request.user.email.lower():
            return Response({"detail": "Email changes are not supported here."}, status=400)
        serializer.save()
        return Response(serializer.data)