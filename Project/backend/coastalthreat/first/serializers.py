from rest_framework import serializers
from django.contrib.auth.models import User
from .models import (
    Location, Sensor, SensorData, ThreatType, Threat, Alert, 
    UserProfile, CitizenReport, AIAnalysis, SystemLog
)

class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ['id', 'username', 'email', 'first_name', 'last_name']

class LocationSerializer(serializers.ModelSerializer):
    class Meta:
        model = Location
        fields = '__all__'

class SensorSerializer(serializers.ModelSerializer):
    location = LocationSerializer(read_only=True)
    location_id = serializers.UUIDField(write_only=True)
    
    class Meta:
        model = Sensor
        fields = '__all__'

class SensorDataSerializer(serializers.ModelSerializer):
    sensor = SensorSerializer(read_only=True)
    sensor_id = serializers.UUIDField(write_only=True)
    
    class Meta:
        model = SensorData
        fields = '__all__'

class ThreatTypeSerializer(serializers.ModelSerializer):
    class Meta:
        model = ThreatType
        fields = '__all__'

class ThreatSerializer(serializers.ModelSerializer):
    threat_type = ThreatTypeSerializer(read_only=True)
    location = LocationSerializer(read_only=True)
    threat_type_id = serializers.UUIDField(write_only=True)
    location_id = serializers.UUIDField(write_only=True)
    
    class Meta:
        model = Threat
        fields = '__all__'

class AlertSerializer(serializers.ModelSerializer):
    threat = ThreatSerializer(read_only=True)
    threat_id = serializers.UUIDField(write_only=True)
    
    class Meta:
        model = Alert
        fields = '__all__'

class UserProfileSerializer(serializers.ModelSerializer):
    user = UserSerializer(read_only=True)
    location = LocationSerializer(read_only=True)
    user_id = serializers.IntegerField(write_only=True)
    location_id = serializers.UUIDField(write_only=True, required=False, allow_null=True)
    
    class Meta:
        model = UserProfile
        fields = '__all__'

class CitizenReportSerializer(serializers.ModelSerializer):
    reporter = UserSerializer(read_only=True)
    location = LocationSerializer(read_only=True)
    verified_by = UserSerializer(read_only=True)
    location_id = serializers.UUIDField(write_only=True)
    
    class Meta:
        model = CitizenReport
        fields = '__all__'

class AIAnalysisSerializer(serializers.ModelSerializer):
    threat = ThreatSerializer(read_only=True)
    threat_id = serializers.UUIDField(write_only=True)
    
    class Meta:
        model = AIAnalysis
        fields = '__all__'

class SystemLogSerializer(serializers.ModelSerializer):
    class Meta:
        model = SystemLog
        fields = '__all__'

# Dashboard-specific serializers
class DashboardThreatSerializer(serializers.ModelSerializer):
    threat_type = ThreatTypeSerializer(read_only=True)
    location = LocationSerializer(read_only=True)
    alert_count = serializers.SerializerMethodField()
    
    class Meta:
        model = Threat
        fields = '__all__'
    
    def get_alert_count(self, obj):
        return obj.alerts.count()

class DashboardStatsSerializer(serializers.Serializer):
    total_threats = serializers.IntegerField()
    active_threats = serializers.IntegerField()
    critical_threats = serializers.IntegerField()
    total_sensors = serializers.IntegerField()
    active_sensors = serializers.IntegerField()
    total_reports = serializers.IntegerField()
    pending_reports = serializers.IntegerField()
    recent_alerts = serializers.ListField()

class SensorDataChartSerializer(serializers.ModelSerializer):
    sensor_name = serializers.CharField(source='sensor.name')
    sensor_type = serializers.CharField(source='sensor.sensor_type')
    
    class Meta:
        model = SensorData
        fields = ['id', 'timestamp', 'value', 'unit', 'sensor_name', 'sensor_type']
