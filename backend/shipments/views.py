"""
Views for shipments app
"""
from rest_framework import viewsets, status, filters, permissions
from rest_framework.decorators import action
from rest_framework.response import Response
from django_filters.rest_framework import DjangoFilterBackend
from django.db.models import Q
from django.utils import timezone

from .models import Shipment, ShipmentTracking, ShipmentDocument, ShipmentNote
from .serializers import (
    ShipmentListSerializer, ShipmentDetailSerializer, ShipmentCreateSerializer,
    ShipmentUpdateSerializer, ShipmentTrackingSerializer, ShipmentDocumentSerializer,
    ShipmentNoteSerializer, TrackingNumberSerializer
)
from .permissions import (
    IsShipmentOwnerOrForwarder, IsShipmentOwner, CanAddTrackingUpdate
)


class ShipmentViewSet(viewsets.ModelViewSet):
    """
    ViewSet for managing shipments
    """
    
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ['status', 'priority', 'cargo_type', 'origin_country', 'destination_country']
    search_fields = ['tracking_number', 'origin_city', 'destination_city', 'destination_contact_name']
    ordering_fields = ['created_at', 'pickup_date', 'estimated_delivery_date']
    ordering = ['-created_at']
    
    def get_queryset(self):
        """Filter queryset based on user type"""
        user = self.request.user
        
        if user.user_type == 'admin':
            # Admin sees all shipments
            return Shipment.objects.all()
        elif user.user_type == 'shipper':
            # Shippers see only their own shipments
            return Shipment.objects.filter(shipper=user)
        elif user.user_type == 'forwarder':
            # Forwarders see assigned shipments and pending ones
            return Shipment.objects.filter(
                Q(forwarder=user) | Q(status='pending')
            )
        
        return Shipment.objects.none()
    
    def get_serializer_class(self):
        """Use different serializers for different actions"""
        if self.action == 'list':
            return ShipmentListSerializer
        elif self.action == 'create':
            return ShipmentCreateSerializer
        elif self.action in ['update', 'partial_update']:
            return ShipmentUpdateSerializer
        return ShipmentDetailSerializer
    
    def get_permissions(self):
        """Set permissions based on action"""
        if self.action == 'create':
            return [permissions.IsAuthenticated()]
        elif self.action in ['update', 'partial_update', 'destroy']:
            return [IsShipmentOwner()]
        return [IsShipmentOwnerOrForwarder()]
    
    @action(detail=True, methods=['post'], permission_classes=[CanAddTrackingUpdate])
    def add_tracking(self, request, pk=None):
        """Add a tracking update to the shipment"""
        shipment = self.get_object()
        
        serializer = ShipmentTrackingSerializer(
            data=request.data,
            context={'request': request}
        )
        serializer.is_valid(raise_exception=True)
        
        tracking = serializer.save(
            shipment=shipment,
            created_by=request.user
        )
        
        # Update shipment status if provided
        new_status = request.data.get('update_shipment_status')
        if new_status and new_status in dict(Shipment.STATUS_CHOICES):
            shipment.status = new_status
            shipment.save(update_fields=['status', 'updated_at'])
        
        return Response({
            'message': 'Tracking update added successfully',
            'tracking': serializer.data
        }, status=status.HTTP_201_CREATED)
    
    @action(detail=True, methods=['get'])
    def tracking_history(self, request, pk=None):
        """Get complete tracking history"""
        shipment = self.get_object()
        tracking_updates = shipment.tracking_updates.all()
        serializer = ShipmentTrackingSerializer(tracking_updates, many=True)
        
        return Response(serializer.data)
    
    @action(detail=True, methods=['post'])
    def upload_document(self, request, pk=None):
        """Upload a document for the shipment"""
        shipment = self.get_object()
        
        serializer = ShipmentDocumentSerializer(
            data=request.data,
            context={'request': request}
        )
        serializer.is_valid(raise_exception=True)
        
        # Get file size
        file = request.FILES.get('file')
        file_size = file.size if file else 0
        
        document = serializer.save(
            shipment=shipment,
            uploaded_by=request.user,
            file_size=file_size
        )
        
        return Response({
            'message': 'Document uploaded successfully',
            'document': serializer.data
        }, status=status.HTTP_201_CREATED)
    
    @action(detail=True, methods=['get'])
    def documents(self, request, pk=None):
        """Get all documents for the shipment"""
        shipment = self.get_object()
        documents = shipment.documents.all()
        serializer = ShipmentDocumentSerializer(
            documents, 
            many=True,
            context={'request': request}
        )
        
        return Response(serializer.data)
    
    @action(detail=True, methods=['post'])
    def add_note(self, request, pk=None):
        """Add a note to the shipment"""
        shipment = self.get_object()
        
        serializer = ShipmentNoteSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        note = serializer.save(
            shipment=shipment,
            author=request.user
        )
        
        return Response({
            'message': 'Note added successfully',
            'note': serializer.data
        }, status=status.HTTP_201_CREATED)
    
    @action(detail=True, methods=['get'])
    def notes(self, request, pk=None):
        """Get all notes for the shipment"""
        shipment = self.get_object()
        
        # Filter internal notes for shippers
        notes = shipment.notes.all()
        if request.user.user_type == 'shipper':
            notes = notes.filter(is_internal=False)
        
        serializer = ShipmentNoteSerializer(notes, many=True)
        return Response(serializer.data)
    
    @action(detail=True, methods=['post'], permission_classes=[permissions.IsAuthenticated])
    def assign_forwarder(self, request, pk=None):
        """Assign or accept shipment as forwarder"""
        shipment = self.get_object()
        user = request.user
        
        # Admin can assign any forwarder
        if user.user_type == 'admin':
            forwarder_id = request.data.get('forwarder_id')
            if not forwarder_id:
                return Response({
                    'error': 'forwarder_id is required'
                }, status=status.HTTP_400_BAD_REQUEST)
            
            from django.contrib.auth import get_user_model
            User = get_user_model()
            
            try:
                forwarder = User.objects.get(id=forwarder_id, user_type='forwarder')
                shipment.forwarder = forwarder
                shipment.status = 'assigned'
                shipment.save()
                
                return Response({
                    'message': f'Shipment assigned to {forwarder.get_full_name()}',
                    'shipment': ShipmentDetailSerializer(shipment).data
                })
            except User.DoesNotExist:
                return Response({
                    'error': 'Forwarder not found'
                }, status=status.HTTP_404_NOT_FOUND)
        
        # Forwarder can accept pending shipment
        elif user.user_type == 'forwarder':
            if shipment.status != 'pending':
                return Response({
                    'error': 'Only pending shipments can be accepted'
                }, status=status.HTTP_400_BAD_REQUEST)
            
            shipment.forwarder = user
            shipment.status = 'assigned'
            shipment.save()
            
            return Response({
                'message': 'Shipment accepted successfully',
                'shipment': ShipmentDetailSerializer(shipment).data
            })
        
        return Response({
            'error': 'Permission denied'
        }, status=status.HTTP_403_FORBIDDEN)
    
    @action(detail=True, methods=['post'], permission_classes=[IsShipmentOwner])
    def cancel(self, request, pk=None):
        """Cancel a shipment"""
        shipment = self.get_object()
        
        # Can only cancel if not delivered
        if shipment.status == 'delivered':
            return Response({
                'error': 'Cannot cancel delivered shipment'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        shipment.status = 'cancelled'
        shipment.save()
        
        # Add tracking update
        ShipmentTracking.objects.create(
            shipment=shipment,
            location='System',
            status='cancelled',
            description='Shipment cancelled by shipper',
            timestamp=timezone.now(),
            created_by=request.user
        )
        
        return Response({
            'message': 'Shipment cancelled successfully',
            'shipment': ShipmentDetailSerializer(shipment).data
        })
    
    @action(detail=True, methods=['post'], permission_classes=[CanAddTrackingUpdate])
    def mark_delivered(self, request, pk=None):
        """Mark shipment as delivered"""
        shipment = self.get_object()
        
        shipment.status = 'delivered'
        shipment.actual_delivery_date = timezone.now()
        shipment.save()
        
        # Add tracking update
        ShipmentTracking.objects.create(
            shipment=shipment,
            location=request.data.get('location', shipment.destination_city),
            status='delivered',
            description=request.data.get('description', 'Package delivered successfully'),
            timestamp=timezone.now(),
            created_by=request.user
        )
        
        return Response({
            'message': 'Shipment marked as delivered',
            'shipment': ShipmentDetailSerializer(shipment).data
        })


class PublicTrackingView(viewsets.ViewSet):
    """
    Public endpoint for tracking shipments without authentication
    """
    
    permission_classes = [permissions.AllowAny]
    
    @action(detail=False, methods=['post'])
    def track(self, request):
        """Track shipment by tracking number"""
        serializer = TrackingNumberSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        tracking_number = serializer.validated_data['tracking_number']
        
        try:
            shipment = Shipment.objects.get(tracking_number=tracking_number)
            
            # Return limited public information
            data = {
                'tracking_number': shipment.tracking_number,
                'status': shipment.status,
                'origin_city': shipment.origin_city,
                'origin_country': shipment.origin_country,
                'destination_city': shipment.destination_city,
                'destination_country': shipment.destination_country,
                'pickup_date': shipment.pickup_date,
                'estimated_delivery_date': shipment.estimated_delivery_date,
                'actual_delivery_date': shipment.actual_delivery_date,
                'tracking_updates': ShipmentTrackingSerializer(
                    shipment.tracking_updates.all(),
                    many=True
                ).data
            }
            
            return Response(data)
        except Shipment.DoesNotExist:
            return Response({
                'error': 'Shipment not found'
            }, status=status.HTTP_404_NOT_FOUND)