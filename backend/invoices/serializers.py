"""
Serializers for invoices app
"""
from rest_framework import serializers
from .models import Invoice, InvoiceItem, Payment
from accounts.serializers import UserSerializer


class InvoiceItemSerializer(serializers.ModelSerializer):
    """Serializer for invoice items"""
    
    class Meta:
        model = InvoiceItem
        fields = ['id', 'description', 'quantity', 'unit_price', 'amount']


class PaymentSerializer(serializers.ModelSerializer):
    """Serializer for payments"""
    
    class Meta:
        model = Payment
        fields = '__all__'
        read_only_fields = ['created_at', 'updated_at']


class InvoiceListSerializer(serializers.ModelSerializer):
    """Serializer for invoice list"""
    
    billed_to_name = serializers.SerializerMethodField()
    billed_from_name = serializers.SerializerMethodField()
    is_overdue = serializers.SerializerMethodField()
    
    class Meta:
        model = Invoice
        fields = [
            'id', 'invoice_number', 'total_amount', 'currency', 
            'due_date', 'status', 'billed_to', 'billed_to_name',
            'billed_from', 'billed_from_name', 'is_overdue', 'created_at'
        ]
    
    def get_billed_to_name(self, obj):
        return obj.billed_to.get_full_name()
    
    def get_billed_from_name(self, obj):
        return obj.billed_from.get_full_name()
    
    def get_is_overdue(self, obj):
        from django.utils import timezone
        return obj.status not in ['paid', 'cancelled'] and obj.due_date < timezone.now().date()


class InvoiceDetailSerializer(serializers.ModelSerializer):
    """Detailed serializer for invoice"""
    
    items = InvoiceItemSerializer(many=True, read_only=True)
    payments = PaymentSerializer(many=True, read_only=True)
    billed_to_detail = UserSerializer(source='billed_to', read_only=True)
    billed_from_detail = UserSerializer(source='billed_from', read_only=True)
    total_paid = serializers.SerializerMethodField()
    balance_due = serializers.SerializerMethodField()
    
    class Meta:
        model = Invoice
        fields = '__all__'
        read_only_fields = ['invoice_number', 'created_at', 'updated_at']
    
    def get_total_paid(self, obj):
        return sum(payment.amount for payment in obj.payments.filter(status='completed'))
    
    def get_balance_due(self, obj):
        total_paid = self.get_total_paid(obj)
        return obj.total_amount - total_paid


class InvoiceCreateSerializer(serializers.ModelSerializer):
    """Serializer for creating invoices"""
    
    items = InvoiceItemSerializer(many=True, required=True)
    
    class Meta:
        model = Invoice
        exclude = ['invoice_number', 'created_at', 'updated_at', 'issued_at', 'paid_at']
    
    def validate_items(self, value):
        if not value:
            raise serializers.ValidationError("At least one item is required")
        return value
    
    def create(self, validated_data):
        items_data = validated_data.pop('items')
        invoice = Invoice.objects.create(**validated_data)
        
        for item_data in items_data:
            InvoiceItem.objects.create(invoice=invoice, **item_data)
        
        return invoice