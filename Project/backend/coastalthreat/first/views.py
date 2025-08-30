from rest_framework import viewsets, status, permissions
from rest_framework.decorators import action
from rest_framework.response import Response
from django.db.models import Count, Q
from django.utils import timezone
from datetime import timedelta
import json

from .models import (
    Location, Sensor, SensorData, ThreatType, Threat, Alert, 
    UserProfile, CitizenReport, AIAnalysis, SystemLog
)
from .serializers import (
    LocationSerializer, SensorSerializer, SensorDataSerializer, ThreatTypeSerializer,
    ThreatSerializer, AlertSerializer, UserProfileSerializer, CitizenReportSerializer,
    AIAnalysisSerializer, SystemLogSerializer, DashboardThreatSerializer,
    DashboardStatsSerializer, SensorDataChartSerializer
)

class LocationViewSet(viewsets.ModelViewSet):
    queryset = Location.objects.all()
    serializer_class = LocationSerializer
    permission_classes = [permissions.IsAuthenticated]

class SensorViewSet(viewsets.ModelViewSet):
    queryset = Sensor.objects.all()
    serializer_class = SensorSerializer
    permission_classes = [permissions.IsAuthenticated]
    
    @action(detail=True, methods=['get'])
    def data(self, request, pk=None):
        """Get sensor data for a specific sensor"""
        sensor = self.get_object()
        data = SensorData.objects.filter(sensor=sensor).order_by('-timestamp')[:100]
        serializer = SensorDataSerializer(data, many=True)
        return Response(serializer.data)
    
    @action(detail=False, methods=['get'])
    def active(self, request):
        """Get all active sensors"""
        sensors = Sensor.objects.filter(is_active=True)
        serializer = self.get_serializer(sensors, many=True)
        return Response(serializer.data)

class SensorDataViewSet(viewsets.ModelViewSet):
    queryset = SensorData.objects.all()
    serializer_class = SensorDataSerializer
    permission_classes = [permissions.IsAuthenticated]
    
    @action(detail=False, methods=['get'])
    def chart_data(self, request):
        """Get sensor data for charts"""
        sensor_id = request.query_params.get('sensor_id')
        hours = int(request.query_params.get('hours', 24))
        
        if sensor_id:
            queryset = SensorData.objects.filter(
                sensor_id=sensor_id,
                timestamp__gte=timezone.now() - timedelta(hours=hours)
            )
        else:
            queryset = SensorData.objects.filter(
                timestamp__gte=timezone.now() - timedelta(hours=hours)
            )
        
        serializer = SensorDataChartSerializer(queryset.order_by('timestamp'), many=True)
        return Response(serializer.data)

class ThreatTypeViewSet(viewsets.ModelViewSet):
    queryset = ThreatType.objects.all()
    serializer_class = ThreatTypeSerializer
    permission_classes = [permissions.IsAuthenticated]

class ThreatViewSet(viewsets.ModelViewSet):
    queryset = Threat.objects.all()
    serializer_class = ThreatSerializer
    permission_classes = [permissions.IsAuthenticated]
    
    @action(detail=False, methods=['get'])
    def active(self, request):
        """Get active threats"""
        threats = Threat.objects.filter(status__in=['detected', 'confirmed'])
        serializer = DashboardThreatSerializer(threats, many=True)
        return Response(serializer.data)
    
    @action(detail=False, methods=['get'])
    def critical(self, request):
        """Get critical threats"""
        threats = Threat.objects.filter(severity='critical', status__in=['detected', 'confirmed'])
        serializer = DashboardThreatSerializer(threats, many=True)
        return Response(serializer.data)
    
    @action(detail=True, methods=['post'])
    def update_status(self, request, pk=None):
        """Update threat status"""
        threat = self.get_object()
        new_status = request.data.get('status')
        if new_status in dict(Threat.STATUS_CHOICES):
            threat.status = new_status
            if new_status == 'resolved':
                threat.resolved_at = timezone.now()
            threat.save()
            return Response({'status': 'updated'})
        return Response({'error': 'Invalid status'}, status=status.HTTP_400_BAD_REQUEST)

class AlertViewSet(viewsets.ModelViewSet):
    queryset = Alert.objects.all()
    serializer_class = AlertSerializer
    permission_classes = [permissions.IsAuthenticated]
    
    @action(detail=False, methods=['get'])
    def recent(self, request):
        """Get recent alerts"""
        alerts = Alert.objects.filter(
            created_at__gte=timezone.now() - timedelta(hours=24)
        ).order_by('-created_at')[:50]
        serializer = self.get_serializer(alerts, many=True)
        return Response(serializer.data)
    
    @action(detail=True, methods=['post'])
    def mark_delivered(self, request, pk=None):
        """Mark alert as delivered"""
        alert = self.get_object()
        alert.status = 'delivered'
        alert.delivered_at = timezone.now()
        alert.save()
        return Response({'status': 'marked as delivered'})

class UserProfileViewSet(viewsets.ModelViewSet):
    queryset = UserProfile.objects.all()
    serializer_class = UserProfileSerializer
    permission_classes = [permissions.IsAuthenticated]
    
    @action(detail=False, methods=['get'])
    def my_profile(self, request):
        """Get current user's profile"""
        try:
            profile = UserProfile.objects.get(user=request.user)
            serializer = self.get_serializer(profile)
            return Response(serializer.data)
        except UserProfile.DoesNotExist:
            return Response({'error': 'Profile not found'}, status=status.HTTP_404_NOT_FOUND)

class CitizenReportViewSet(viewsets.ModelViewSet):
    queryset = CitizenReport.objects.all()
    serializer_class = CitizenReportSerializer
    permission_classes = [permissions.IsAuthenticated]
    
    @action(detail=False, methods=['get'])
    def pending(self, request):
        """Get pending reports"""
        reports = CitizenReport.objects.filter(is_verified=False)
        serializer = self.get_serializer(reports, many=True)
        return Response(serializer.data)
    
    @action(detail=True, methods=['post'])
    def verify(self, request, pk=None):
        """Verify a citizen report"""
        report = self.get_object()
        report.is_verified = True
        report.verified_by = request.user
        report.verified_at = timezone.now()
        report.save()
        return Response({'status': 'verified'})

class AIAnalysisViewSet(viewsets.ModelViewSet):
    queryset = AIAnalysis.objects.all()
    serializer_class = AIAnalysisSerializer
    permission_classes = [permissions.IsAuthenticated]

class SystemLogViewSet(viewsets.ModelViewSet):
    queryset = SystemLog.objects.all()
    serializer_class = SystemLogSerializer
    permission_classes = [permissions.IsAuthenticated]
    
    @action(detail=False, methods=['get'])
    def recent_logs(self, request):
        """Get recent system logs"""
        logs = SystemLog.objects.filter(
            timestamp__gte=timezone.now() - timedelta(hours=24)
        ).order_by('-timestamp')[:100]
        serializer = self.get_serializer(logs, many=True)
        return Response(serializer.data)

class DashboardViewSet(viewsets.ViewSet):
    permission_classes = [permissions.IsAuthenticated]
    
    @action(detail=False, methods=['get'])
    def stats(self, request):
        """Get dashboard statistics"""
        now = timezone.now()
        last_24h = now - timedelta(hours=24)
        
        stats = {
            'total_threats': Threat.objects.count(),
            'active_threats': Threat.objects.filter(status__in=['detected', 'confirmed']).count(),
            'critical_threats': Threat.objects.filter(severity='critical', status__in=['detected', 'confirmed']).count(),
            'total_sensors': Sensor.objects.count(),
            'active_sensors': Sensor.objects.filter(is_active=True).count(),
            'total_reports': CitizenReport.objects.count(),
            'pending_reports': CitizenReport.objects.filter(is_verified=False).count(),
            'recent_alerts': Alert.objects.filter(created_at__gte=last_24h).count(),
        }
        
        serializer = DashboardStatsSerializer(stats)
        return Response(serializer.data)
    
    @action(detail=False, methods=['get'])
    def threat_summary(self, request):
        """Get threat summary by type"""
        threats = Threat.objects.values('threat_type__name').annotate(
            count=Count('id')
        ).order_by('-count')
        return Response(threats)
    
    @action(detail=False, methods=['get'])
    def sensor_status(self, request):
        """Get sensor status summary"""
        sensors = Sensor.objects.values('sensor_type').annotate(
            total=Count('id'),
            active=Count('id', filter=Q(is_active=True))
        )
        return Response(sensors)

# AI/ML Integration Views
class AIViewSet(viewsets.ViewSet):
    permission_classes = [permissions.IsAuthenticated]
    
    @action(detail=False, methods=['post'])
    def analyze_sensor_data(self, request):
        """Analyze sensor data for anomalies"""
        sensor_id = request.data.get('sensor_id')
        hours = request.data.get('hours', 24)
        
        # Mock AI analysis - in real implementation, this would call ML models
        analysis_result = {
            'anomaly_detected': False,
            'confidence_score': 0.85,
            'recommendations': ['Continue monitoring', 'Check sensor calibration'],
            'risk_level': 'low'
        }
        
        # Log the analysis
        SystemLog.objects.create(
            level='info',
            message=f'AI analysis completed for sensor {sensor_id}',
            source='ai_model',
            metadata=analysis_result
        )
        
        return Response(analysis_result)
    
    @action(detail=False, methods=['post'])
    def predict_threat(self, request):
        """Predict potential threats based on current data"""
        location_id = request.data.get('location_id')
        
        # Mock threat prediction
        prediction = {
            'predicted_threats': [
                {
                    'type': 'storm_surge',
                    'probability': 0.3,
                    'timeframe': '24-48 hours',
                    'severity': 'medium'
                }
            ],
            'confidence': 0.75,
            'recommendations': ['Monitor weather conditions', 'Prepare evacuation plans']
        }
        
        return Response(prediction)
    
    @action(detail=False, methods=['post'])
    def chatbot_query(self, request):
        """AI chatbot for user queries"""
        query = request.data.get('query', '')
        
        # Mock chatbot response
        responses = {
            'fishing': 'Current conditions are safe for fishing. Water quality is good and no storms are predicted.',
            'weather': 'Weather conditions are stable. No severe weather warnings in effect.',
            'safety': 'All systems are operational. No immediate threats detected.',
            'default': 'I can help you with information about fishing conditions, weather, safety alerts, and coastal threats. What would you like to know?'
        }
        
        response = responses.get('default')
        for key, value in responses.items():
            if key in query.lower():
                response = value
                break
        
        return Response({
            'response': response,
            'confidence': 0.9,
            'sources': ['sensor_data', 'weather_api', 'historical_data']
        })
