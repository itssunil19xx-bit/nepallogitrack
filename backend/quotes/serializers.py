"""
Serializers for quotes app
"""
from rest_framework import serializers
from .models import QuoteRequest, Quote
from accounts.serializers import UserSerializer


class QuoteSerializer(serializers.ModelSerializer):
    """Serializer for quotes"""
    
    forwarder_detail = UserSerializer(source='forwarder', read_only=True)
    subtotal = serializers.SerializerMethodField()
    tax_amount = serializers.SerializerMethodField()
    total_amount = serializers.SerializerMethodField()
    is_valid = serializers.SerializerMethodField()
    
    class Meta:
        model = Quote
        fields = '__all__'
        read_only_fields = ['forwarder', 'created_at', 'updated_at', 'sent_at', 'accepted_at', 'rejected_at']
    
    def get_subtotal(self, obj):
        return float(obj.calculate_subtotal())
    
    def get_tax_amount(self, obj):
        return float(obj.calculate_tax())
    
    def get_total_amount(self, obj):
        return float(obj.calculate_total())
    
    def get_is_valid(self, obj):
        return obj.is_valid()


class QuoteRequestSerializer(serializers.ModelSerializer):
    """Serializer for quote requests"""
    
    requester_detail = UserSerializer(source='requester', read_only=True)
    quotes = QuoteSerializer(many=True, read_only=True)
    quotes_count = serializers.SerializerMethodField()
    
    class Meta:
        model = QuoteRequest
        fields = '__all__'
        read_only_fields = ['requester', 'status', 'created_at', 'updated_at']
    
    def get_quotes_count(self, obj):
        return obj.get_quotes_count()
    
    def create(self, validated_data):
        """Set requester from request user"""
        request = self.context.get('request')
        validated_data['requester'] = request.user
        return super().create(validated_data)


class QuoteRequestListSerializer(serializers.ModelSerializer):
    """Serializer for listing quote requests"""
    
    requester_name = serializers.SerializerMethodField()
    quotes_count = serializers.SerializerMethodField()
    
    class Meta:
        model = QuoteRequest
        fields = [
            'id', 'origin_city', 'origin_country', 'destination_city', 
            'destination_country', 'cargo_type', 'weight', 'status',
            'requested_pickup_date', 'requester', 'requester_name',
            'quotes_count', 'created_at'
        ]
    
    def get_requester_name(self, obj):
        return obj.requester.get_full_name()
    
    def get_quotes_count(self, obj):
        return obj.get_quotes_count()


class QuoteCreateSerializer(serializers.ModelSerializer):
    """Serializer for creating quotes"""
    
    class Meta:
        model = Quote
        exclude = ['forwarder', 'status', 'sent_at', 'accepted_at', 'rejected_at', 'created_at', 'updated_at']
    
    def validate_quote_request(self, value):
        """Validate that forwarder hasn't already quoted"""
        request = self.context.get('request')
        if Quote.objects.filter(quote_request=value, forwarder=request.user).exists():
            raise serializers.ValidationError("You have already submitted a quote for this request")
        return value