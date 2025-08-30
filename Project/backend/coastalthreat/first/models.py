from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone
import uuid

class Location(models.Model):
    """Geographic locations for monitoring"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=200)
    latitude = models.DecimalField(max_digits=9, decimal_places=6)
    longitude = models.DecimalField(max_digits=9, decimal_places=6)
    description = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return self.name

class Sensor(models.Model):
    """Physical sensors for data collection"""
    SENSOR_TYPES = [
        ('tide_gauge', 'Tide Gauge'),
        ('weather_station', 'Weather Station'),
        ('water_quality', 'Water Quality Sensor'),
        ('camera', 'Surveillance Camera'),
        ('satellite', 'Satellite Feed'),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=200)
    sensor_type = models.CharField(max_length=20, choices=SENSOR_TYPES)
    location = models.ForeignKey(Location, on_delete=models.CASCADE, related_name='sensors')
    is_active = models.BooleanField(default=True)
    last_maintenance = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return f"{self.name} ({self.get_sensor_type_display()})"

class SensorData(models.Model):
    """Raw sensor data readings"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    sensor = models.ForeignKey(Sensor, on_delete=models.CASCADE, related_name='data')
    timestamp = models.DateTimeField()
    value = models.FloatField()
    unit = models.CharField(max_length=20)
    metadata = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['-timestamp']

class ThreatType(models.Model):
    """Types of coastal threats"""
    THREAT_CATEGORIES = [
        ('storm_surge', 'Storm Surge'),
        ('coastal_erosion', 'Coastal Erosion'),
        ('pollution', 'Pollution'),
        ('illegal_dumping', 'Illegal Dumping'),
        ('algal_bloom', 'Algal Bloom'),
        ('cyclone', 'Cyclone'),
        ('tsunami', 'Tsunami'),
        ('sea_level_rise', 'Sea Level Rise'),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=100)
    category = models.CharField(max_length=20, choices=THREAT_CATEGORIES)
    description = models.TextField()
    severity_levels = models.JSONField(default=list)  # ['low', 'medium', 'high', 'critical']
    created_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return self.name

class Threat(models.Model):
    """Detected threats"""
    SEVERITY_LEVELS = [
        ('low', 'Low'),
        ('medium', 'Medium'),
        ('high', 'High'),
        ('critical', 'Critical'),
    ]
    
    STATUS_CHOICES = [
        ('detected', 'Detected'),
        ('confirmed', 'Confirmed'),
        ('mitigated', 'Mitigated'),
        ('resolved', 'Resolved'),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    threat_type = models.ForeignKey(ThreatType, on_delete=models.CASCADE)
    location = models.ForeignKey(Location, on_delete=models.CASCADE)
    severity = models.CharField(max_length=10, choices=SEVERITY_LEVELS)
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='detected')
    detected_at = models.DateTimeField(auto_now_add=True)
    resolved_at = models.DateTimeField(null=True, blank=True)
    description = models.TextField()
    confidence_score = models.FloatField(default=0.0)  # AI confidence in detection
    ai_reasoning = models.TextField(blank=True)  # Explainable AI reasoning
    metadata = models.JSONField(default=dict, blank=True)
    
    class Meta:
        ordering = ['-detected_at']

class Alert(models.Model):
    """Alert notifications"""
    ALERT_TYPES = [
        ('sms', 'SMS'),
        ('email', 'Email'),
        ('push', 'Push Notification'),
        ('web', 'Web Dashboard'),
        ('voice', 'Voice Call'),
    ]
    
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('sent', 'Sent'),
        ('delivered', 'Delivered'),
        ('failed', 'Failed'),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    threat = models.ForeignKey(Threat, on_delete=models.CASCADE, related_name='alerts')
    alert_type = models.CharField(max_length=10, choices=ALERT_TYPES)
    recipient = models.CharField(max_length=200)  # phone, email, or user ID
    message = models.TextField()
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='pending')
    sent_at = models.DateTimeField(null=True, blank=True)
    delivered_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['-created_at']

class UserProfile(models.Model):
    """Extended user profile for stakeholders"""
    USER_TYPES = [
        ('admin', 'Administrator'),
        ('disaster_management', 'Disaster Management'),
        ('government', 'Government Official'),
        ('ngo', 'NGO Representative'),
        ('fisherfolk', 'Fisherfolk'),
        ('civil_defence', 'Civil Defence'),
        ('community', 'Community Member'),
    ]
    
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    user_type = models.CharField(max_length=20, choices=USER_TYPES)
    phone_number = models.CharField(max_length=20, blank=True)
    location = models.ForeignKey(Location, on_delete=models.SET_NULL, null=True, blank=True)
    notification_preferences = models.JSONField(default=dict)  # {'sms': True, 'email': False, 'push': True}
    language_preference = models.CharField(max_length=10, default='en')
    created_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return f"{self.user.username} ({self.get_user_type_display()})"

class CitizenReport(models.Model):
    """Community reports from citizens"""
    REPORT_TYPES = [
        ('oil_spill', 'Oil Spill'),
        ('erosion', 'Coastal Erosion'),
        ('pollution', 'Water Pollution'),
        ('illegal_dumping', 'Illegal Dumping'),
        ('unusual_activity', 'Unusual Activity'),
        ('other', 'Other'),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    reporter = models.ForeignKey(User, on_delete=models.CASCADE, null=True, blank=True)
    report_type = models.CharField(max_length=20, choices=REPORT_TYPES)
    location = models.ForeignKey(Location, on_delete=models.CASCADE)
    description = models.TextField()
    image_url = models.URLField(blank=True)
    latitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    longitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    is_verified = models.BooleanField(default=False)
    verified_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='verified_reports')
    verified_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['-created_at']

class AIAnalysis(models.Model):
    """AI/ML analysis results"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    threat = models.ForeignKey(Threat, on_delete=models.CASCADE, related_name='ai_analyses')
    model_name = models.CharField(max_length=100)
    prediction = models.TextField()
    confidence_score = models.FloatField()
    features_used = models.JSONField(default=list)
    model_version = models.CharField(max_length=50)
    analysis_timestamp = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return f"AI Analysis for {self.threat} - {self.model_name}"

class SystemLog(models.Model):
    """System activity logs"""
    LOG_LEVELS = [
        ('info', 'Info'),
        ('warning', 'Warning'),
        ('error', 'Error'),
        ('critical', 'Critical'),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    level = models.CharField(max_length=10, choices=LOG_LEVELS)
    message = models.TextField()
    source = models.CharField(max_length=100)  # 'sensor', 'ai_model', 'alert_system', etc.
    metadata = models.JSONField(default=dict, blank=True)
    timestamp = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['-timestamp']
