from django.contrib import admin
from unfold.admin import ModelAdmin
from .models import Shipment

@admin.register(Shipment)
class ShipmentAdmin(ModelAdmin):
    """Admin interface for Shipment model"""
    
    list_display = ('tracking_number', 'shipper', 'forwarder', 'status', 'created_at')
    list_filter = ('status', 'created_at')
    search_fields = ('tracking_number', 'shipper__username', 'forwarder__username')
    readonly_fields = ('tracking_number',)


