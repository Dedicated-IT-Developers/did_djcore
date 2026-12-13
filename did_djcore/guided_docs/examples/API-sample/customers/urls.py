from django.urls import path
from .views import CustomersDashboardAPIView, customers_dashboard_view
urlpatterns = [
    # ----------------------------------------------------
    # Pages
    # ----------------------------------------------------
    path('customer/', customers_dashboard_view, name='customer'),
    # ----------------------------------------------------
    # APIs
    # ----------------------------------------------------
    path("api/customer/",CustomersDashboardAPIView.as_view(),name="api-customer",),
    path("api/customer/<int:course_id>/",CustomersDashboardAPIView.as_view(),name="api-customer-detail",),
]
