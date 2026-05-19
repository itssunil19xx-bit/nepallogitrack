"""
Serializers for shipments app
"""
from rest_framework import serializers
from .models import Shipment, ShipmentItem, ShipmentTracking, ShipmentDocument, ShipmentNote
from accounts.serializers import UserSerializer


class ShipmentItemSerializer(serializers.ModelSerializer):
    """Serializer for shipment items"""
    
    total_weight = serializers.ReadOnlyField()
    total_value = serializers.ReadOnlyField()
    
    class Meta:
        model = ShipmentItem
        fields = [
            'id', 'description', 'quantity', 'unit_weight', 'unit_value',
            'hs_code', 'category', 'total_weight', 'total_value'
        ]


class ShipmentTrackingSerializer(serializers.ModelSerializer):
    """Serializer for tracking updates"""
    
    created_by_name = serializers.SerializerMethodField()
    
    class Meta:
        model = ShipmentTracking
        fields = [
            'id', 'location', 'status', 'description', 'timestamp',
            'latitude', 'longitude', 'created_by', 'created_by_name', 'created_at'
        ]
        read_only_fields = ['created_by', 'created_at']
    
    def get_created_by_name(self, obj):
        if obj.created_by:
            return obj.created_by.get_full_name()
        return None


class ShipmentDocumentSerializer(serializers.ModelSerializer):
    """Serializer for shipment documents"""
    
    uploaded_by_name = serializers.SerializerMethodField()
    file_url = serializers.SerializerMethodField()
    
    class Meta:
        model = ShipmentDocument
        fields = [
            'id', 'document_type', 'title', 'file', 'file_url', 'file_size',
            'uploaded_by', 'uploaded_by_name', 'uploaded_at'
        ]
        read_only_fields = ['uploaded_by', 'uploaded_at', 'file_size']
    
    def get_uploaded_by_name(self, obj):
        if obj.uploaded_by:
            return obj.uploaded_by.get_full_name()
        return None
    
    def get_file_url(self, obj):
        request = self.context.get('request')
        if obj.file and request:
            return request.build_absolute_uri(obj.file.url)
        return None


class ShipmentNoteSerializer(serializers.ModelSerializer):
    """Serializer for shipment notes"""
    
    author_name = serializers.SerializerMethodField()
    
    class Meta:
        model = ShipmentNote
        fields = [
            'id', 'note', 'is_internal', 'author', 'author_name',
            'created_at', 'updated_at'
        ]
        read_only_fields = ['author', 'created_at', 'updated_at']
    
    def get_author_name(self, obj):
        if obj.author:
            return obj.author.get_full_name()
        return None


class ShipmentListSerializer(serializers.ModelSerializer):
    """Serializer for shipment list view"""
    
    shipper_name = serializers.SerializerMethodField()
    forwarder_name = serializers.SerializerMethodField()
    latest_tracking = serializers.SerializerMethodField()
    items_count = serializers.SerializerMethodField()
    
    class Meta:
        model = Shipment
        fields = [
            'id', 'tracking_number', 'status', 'priority', 'cargo_type',
            'origin_city', 'origin_country', 'destination_city', 'destination_country',
            'weight', 'declared_value', 'pickup_date', 'estimated_delivery_date',
            'shipper', 'shipper_name', 'forwarder', 'forwarder_name',
            'latest_tracking', 'items_count', 'created_at'
        ]
    
    def get_shipper_name(self, obj):
        return obj.shipper.get_full_name()
    
    def get_forwarder_name(self, obj):
        if obj.forwarder:
            return obj.forwarder.get_full_name()
        return None
    
    def get_latest_tracking(self, obj):
        latest = obj.get_latest_tracking()
        if latest:
            return {
                'location': latest.location,
                'status': latest.status,
                'timestamp': latest.timestamp
            }
        return None
    
    def get_items_count(self, obj):
        return obj.items.count()


class ShipmentDetailSerializer(serializers.ModelSerializer):
    """Detailed serializer for shipment"""
    
    items = ShipmentItemSerializer(many=True, read_only=True)
    tracking_updates = ShipmentTrackingSerializer(many=True, read_only=True)
    documents = ShipmentDocumentSerializer(many=True, read_only=True)
    notes = ShipmentNoteSerializer(many=True, read_only=True)
    shipper_detail = UserSerializer(source='shipper', read_only=True)
    forwarder_detail = UserSerializer(source='forwarder', read_only=True)
    
    class Meta:
        model = Shipment
        fields = '__all__'
        read_only_fields = ['tracking_number', 'created_at', 'updated_at']


class ShipmentCreateSerializer(serializers.ModelSerializer):
    """Serializer for creating shipments"""
    
    items = ShipmentItemSerializer(many=True, required=True)
    
    class Meta:
        model = Shipment
        exclude = ['tracking_number', 'created_at', 'updated_at', 'shipper']
    
    def validate_items(self, value):
        """Validate that at least one item is provided"""
        if not value:
            raise serializers.ValidationError("At least one item is required")
        return value
    
    def validate(self, attrs):
        """Validate shipment data"""
        # Ensure pickup date is not in the past for non-draft shipments
        if attrs.get('status') != 'draft' and attrs.get('pickup_date'):
            from django.utils import timezone
            if attrs['pickup_date'] < timezone.now().date():
                raise serializers.ValidationError({
                    'pickup_date': 'Pickup date cannot be in the past'
                })
        
        return attrs
    
    def create(self, validated_data):
        """Create shipment with items"""
        items_data = validated_data.pop('items')
        
        # Set shipper from request user
        request = self.context.get('request')
        validated_data['shipper'] = request.user
        
        shipment = Shipment.objects.create(**validated_data)
        
        # Create items
        for item_data in items_data:
            ShipmentItem.objects.create(shipment=shipment, **item_data)
        
        return shipment


class ShipmentUpdateSerializer(serializers.ModelSerializer):
    """Serializer for updating shipments"""
    
    class Meta:
        model = Shipment
        exclude = ['tracking_number', 'shipper', 'created_at', 'updated_at']
    
    def validate_status(self, value):
        """Validate status transitions"""
        instance = self.instance
        if instance:
            # Prevent reverting from delivered to other statuses
            if instance.status == 'delivered' and value != 'delivered':
                raise serializers.ValidationError(
                    "Cannot change status of delivered shipment"
                )
            
            # Prevent changing cancelled shipments
            if instance.status == 'cancelled':
                raise serializers.ValidationError(
                    "Cannot change status of cancelled shipment"
                )
        
        return value


class TrackingNumberSerializer(serializers.Serializer):
    """Serializer for public tracking by tracking number"""
    
    tracking_number = serializers.CharField(required=True)