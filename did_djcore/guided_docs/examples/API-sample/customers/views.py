from django.shortcuts import render
from rest_framework.views import APIView
from rest_framework.response import Response
# security layer
from rest_framework.permissions import IsAuthenticated
from did_djcore.auth.permissions import role_permission

# Create your views here.
def customers_dashboard_view(request):
    # UI template
    return render(request, 'customers/customers.html')

# API
class CustomersDashboardAPIView(APIView):
    permission_classes = [
        # only authenticated user can access
        IsAuthenticated,
        # role customer can access this API
        role_permission("customer") # role_permission("admin", "teacher")
    ]
    
    def get(self, request, id=None):
        return Response({"result": 'Customers Dashboard'})
    
    def post(self, request):
        pass
    def put(self, request, id):
        pass
    def delete(self, request, id):
        pass