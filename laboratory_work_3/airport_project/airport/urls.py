from django.urls import include, path
from rest_framework.routers import DefaultRouter

from . import views

router = DefaultRouter()
router.register('airlines', views.AirlineViewSet)
router.register('aircraft-types', views.AircraftTypeViewSet)
router.register('aircraft', views.AircraftViewSet)
router.register('airports', views.AirportViewSet)
router.register('routes', views.RouteViewSet)
router.register('employees', views.EmployeeViewSet)
router.register('employments', views.EmploymentViewSet)
router.register('crews', views.CrewViewSet)
router.register('crew-members', views.CrewMemberViewSet)
router.register('flights', views.FlightViewSet)
router.register('transit-stops', views.TransitStopViewSet)
router.register('clearances', views.FlightClearanceViewSet)

urlpatterns = [
    path('', include(router.urls)),
    path('analytics/popular-type/', views.PopularTypeView.as_view(), name='popular-type'),
    path('analytics/low-occupancy/', views.LowOccupancyView.as_view(), name='low-occupancy'),
    path('analytics/flights/<int:pk>/free-seats/', views.FreeSeatsView.as_view(), name='free-seats'),
    path('analytics/maintenance/', views.MaintenanceView.as_view(), name='maintenance'),
    path('analytics/employees/', views.EmployeeCountView.as_view(), name='employee-count'),
    path('reports/fleet/', views.FleetReportView.as_view(), name='fleet-report'),
]
