from django.urls import path, include
from rest_framework.routers import DefaultRouter
from . import views

router = DefaultRouter()
router.register(r'locations', views.LocationViewSet)
router.register(r'sensors', views.SensorViewSet)
router.register(r'sensor-data', views.SensorDataViewSet)
router.register(r'threat-types', views.ThreatTypeViewSet)
router.register(r'threats', views.ThreatViewSet)
router.register(r'alerts', views.AlertViewSet)
router.register(r'user-profiles', views.UserProfileViewSet)
router.register(r'citizen-reports', views.CitizenReportViewSet)
router.register(r'ai-analyses', views.AIAnalysisViewSet)
router.register(r'system-logs', views.SystemLogViewSet)
router.register(r'dashboard', views.DashboardViewSet, basename='dashboard')
router.register(r'ai', views.AIViewSet, basename='ai')

urlpatterns = [
    path('api/', include(router.urls)),
]
