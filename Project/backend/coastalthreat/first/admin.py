from django.contrib import admin
from .models import (
    Location, Sensor, SensorData, ThreatType, Threat, Alert, 
    UserProfile, CitizenReport, AIAnalysis, SystemLog
)

@admin.register(Location)
class LocationAdmin(admin.ModelAdmin):
    list_display = ['name', 'latitude', 'longitude', 'created_at']
    search_fields = ['name', 'description']
    list_filter = ['created_at']

@admin.register(Sensor)
class SensorAdmin(admin.ModelAdmin):
    list_display = ['name', 'sensor_type', 'location', 'is_active', 'created_at']
    list_filter = ['sensor_type', 'is_active', 'created_at']
    search_fields = ['name', 'location__name']
    list_editable = ['is_active']

@admin.register(SensorData)
class SensorDataAdmin(admin.ModelAdmin):
    list_display = ['sensor', 'timestamp', 'value', 'unit', 'created_at']
    list_filter = ['sensor__sensor_type', 'timestamp', 'unit']
    search_fields = ['sensor__name']
    readonly_fields = ['created_at']
    date_hierarchy = 'timestamp'

@admin.register(ThreatType)
class ThreatTypeAdmin(admin.ModelAdmin):
    list_display = ['name', 'category', 'created_at']
    list_filter = ['category', 'created_at']
    search_fields = ['name', 'description']

@admin.register(Threat)
class ThreatAdmin(admin.ModelAdmin):
    list_display = ['threat_type', 'location', 'severity', 'status', 'detected_at', 'confidence_score']
    list_filter = ['threat_type__category', 'severity', 'status', 'detected_at']
    search_fields = ['threat_type__name', 'location__name', 'description']
    readonly_fields = ['detected_at', 'confidence_score']
    list_editable = ['status']
    date_hierarchy = 'detected_at'

@admin.register(Alert)
class AlertAdmin(admin.ModelAdmin):
    list_display = ['threat', 'alert_type', 'recipient', 'status', 'created_at']
    list_filter = ['alert_type', 'status', 'created_at']
    search_fields = ['recipient', 'message']
    readonly_fields = ['created_at']
    list_editable = ['status']

@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):
    list_display = ['user', 'user_type', 'phone_number', 'location', 'created_at']
    list_filter = ['user_type', 'created_at']
    search_fields = ['user__username', 'user__email', 'phone_number']
    readonly_fields = ['created_at']

@admin.register(CitizenReport)
class CitizenReportAdmin(admin.ModelAdmin):
    list_display = ['report_type', 'location', 'reporter', 'is_verified', 'created_at']
    list_filter = ['report_type', 'is_verified', 'created_at']
    search_fields = ['description', 'location__name']
    readonly_fields = ['created_at']
    list_editable = ['is_verified']

@admin.register(AIAnalysis)
class AIAnalysisAdmin(admin.ModelAdmin):
    list_display = ['threat', 'model_name', 'confidence_score', 'analysis_timestamp']
    list_filter = ['model_name', 'analysis_timestamp']
    search_fields = ['threat__threat_type__name', 'prediction']
    readonly_fields = ['analysis_timestamp']

@admin.register(SystemLog)
class SystemLogAdmin(admin.ModelAdmin):
    list_display = ['level', 'source', 'message', 'timestamp']
    list_filter = ['level', 'source', 'timestamp']
    search_fields = ['message', 'source']
    readonly_fields = ['timestamp']
    date_hierarchy = 'timestamp'
