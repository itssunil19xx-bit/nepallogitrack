"""
Shipment models for NepalLogiTrack
"""
from django.db import models
from django.contrib.auth import get_user_model
from django.utils.translation import gettext_lazy as _
import uuid

User = get_user_model()


class Shipment(models.Model):
    """Main shipment model"""
    
    STATUS_CHOICES = (
        ('draft', 'Draft'),
        ('pending', 'Pending Assignment'),
        ('assigned', 'Assigned to Forwarder'),
        ('picked_up', 'Picked Up'),
        ('in_transit', 'In Transit'),
        ('customs', 'In Customs'),
        ('out_for_delivery', 'Out for Delivery'),
        ('delivered', 'Delivered'),
        ('cancelled', 'Cancelled'),
        ('on_hold', 'On Hold'),
    )
    
    PRIORITY_CHOICES = (
        ('standard', 'Standard'),
        ('express', 'Express'),
        ('urgent', 'Urgent'),
    )
    
    CARGO_TYPE_CHOICES = (
        ('documents', 'Documents'),
        ('parcels', 'Parcels'),
        ('pallets', 'Pallets'),
        ('containers', 'Containers'),
        ('vehicles', 'Vehicles'),
        ('perishable', 'Perishable Goods'),
        ('hazardous', 'Hazardous Materials'),
        ('fragile', 'Fragile'),
        ('general', 'General Cargo'),
    )
    
    # Tracking
    tracking_number = models.CharField(max_length=50, unique=True, editable=False)
    
    # Parties
    shipper = models.ForeignKey(
        User, 
        on_delete=models.PROTECT, 
        related_name='shipments_sent',
        limit_choices_to={'user_type': 'shipper'}
    )
    forwarder = models.ForeignKey(
        User, 
        on_delete=models.SET_NULL, 
        related_name='shipments_handled',
        null=True, 
        blank=True,
        limit_choices_to={'user_type': 'forwarder'}
    )
    
    # Origin
    origin_address = models.TextField()
    origin_city = models.CharField(max_length=100)
    origin_country = models.CharField(max_length=100, default='Nepal')
    origin_postal_code = models.CharField(max_length=20, blank=True)
    origin_contact_name = models.CharField(max_length=200)
    origin_contact_phone = models.CharField(max_length=20)
    
    # Destination
    destination_address = models.TextField()
    destination_city = models.CharField(max_length=100)
    destination_country = models.CharField(max_length=100)
    destination_postal_code = models.CharField(max_length=20, blank=True)
    destination_contact_name = models.CharField(max_length=200)
    destination_contact_phone = models.CharField(max_length=20)
    
    # Shipment Details
    cargo_type = models.CharField(max_length=50, choices=CARGO_TYPE_CHOICES)
    weight = models.DecimalField(max_digits=10, decimal_places=2, help_text="Weight in KG")
    volume = models.DecimalField(max_digits=10, decimal_places=3, null=True, blank=True, help_text="Volume in m³")
    declared_value = models.DecimalField(max_digits=12, decimal_places=2, help_text="Declared value in NPR")
    
    # Status and Priority
    status = models.CharField(max_length=30, choices=STATUS_CHOICES, default='draft')
    priority = models.CharField(max_length=20, choices=PRIORITY_CHOICES, default='standard')
    
    # Dates
    pickup_date = models.DateField(null=True, blank=True)
    estimated_delivery_date = models.DateField(null=True, blank=True)
    actual_delivery_date = models.DateTimeField(null=True, blank=True)
    
    # Additional Information
    special_instructions = models.TextField(blank=True)
    insurance_required = models.BooleanField(default=False)
    signature_required = models.BooleanField(default=True)
    
    # Internal Notes
    internal_notes = models.TextField(blank=True)
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'shipments'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['tracking_number']),
            models.Index(fields=['status', 'created_at']),
            models.Index(fields=['shipper', 'status']),
            models.Index(fields=['forwarder', 'status']),
        ]
    
    def __str__(self):
        return f"{self.tracking_number} - {self.get_status_display()}"
    
    def save(self, *args, **kwargs):
        """Generate tracking number if not exists"""
        if not self.tracking_number:
            self.tracking_number = self.generate_tracking_number()
        super().save(*args, **kwargs)
    
    @staticmethod
    def generate_tracking_number():
        """Generate unique tracking number"""
        prefix = "NLT"
        unique_id = str(uuid.uuid4().hex[:12].upper())
        return f"{prefix}{unique_id}"
    
    def get_latest_tracking(self):
        """Get the most recent tracking update"""
        return self.tracking_updates.order_by('-timestamp').first()


class ShipmentItem(models.Model):
    """Individual items in a shipment"""
    
    shipment = models.ForeignKey(Shipment, on_delete=models.CASCADE, related_name='items')
    description = models.CharField(max_length=500)
    quantity = models.PositiveIntegerField(default=1)
    unit_weight = models.DecimalField(max_digits=8, decimal_places=2, help_text="Weight per unit in KG")
    unit_value = models.DecimalField(max_digits=10, decimal_places=2, help_text="Value per unit in NPR")
    hs_code = models.CharField(max_length=20, blank=True, help_text="Harmonized System code")
    category = models.CharField(max_length=100, blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        db_table = 'shipment_items'
        ordering = ['id']
    
    def __str__(self):
        return f"{self.quantity}x {self.description}"
    
    @property
    def total_weight(self):
        """Calculate total weight for this item"""
        return self.quantity * self.unit_weight
    
    @property
    def total_value(self):
        """Calculate total value for this item"""
        return self.quantity * self.unit_value


class ShipmentTracking(models.Model):
    """Tracking updates for shipments"""
    
    shipment = models.ForeignKey(Shipment, on_delete=models.CASCADE, related_name='tracking_updates')
    location = models.CharField(max_length=200)
    status = models.CharField(max_length=30)
    description = models.TextField()
    timestamp = models.DateTimeField()
    
    # GPS coordinates (optional)
    latitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    longitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    
    # Who created this update
    created_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        db_table = 'shipment_tracking'
        ordering = ['-timestamp']
        indexes = [
            models.Index(fields=['shipment', '-timestamp']),
        ]
    
    def __str__(self):
        return f"{self.shipment.tracking_number} - {self.location} - {self.timestamp}"


class ShipmentDocument(models.Model):
    """Documents related to shipments"""
    
    DOCUMENT_TYPE_CHOICES = (
        ('invoice', 'Commercial Invoice'),
        ('packing_list', 'Packing List'),
        ('bill_of_lading', 'Bill of Lading'),
        ('customs', 'Customs Declaration'),
        ('certificate', 'Certificate'),
        ('insurance', 'Insurance Document'),
        ('license', 'License/Permit'),
        ('photo', 'Photo'),
        ('other', 'Other'),
    )
    
    shipment = models.ForeignKey(Shipment, on_delete=models.CASCADE, related_name='documents')
    document_type = models.CharField(max_length=50, choices=DOCUMENT_TYPE_CHOICES)
    title = models.CharField(max_length=200)
    file = models.FileField(upload_to='shipments/documents/')
    file_size = models.PositiveIntegerField(help_text="File size in bytes")
    
    # Metadata
    uploaded_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True)
    uploaded_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        db_table = 'shipment_documents'
        ordering = ['-uploaded_at']
    
    def __str__(self):
        return f"{self.get_document_type_display()} - {self.title}"


class ShipmentNote(models.Model):
    """Internal notes and comments on shipments"""
    
    shipment = models.ForeignKey(Shipment, on_delete=models.CASCADE, related_name='notes')
    author = models.ForeignKey(User, on_delete=models.SET_NULL, null=True)
    note = models.TextField()
    is_internal = models.BooleanField(default=True, help_text="Internal notes not visible to shipper")
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'shipment_notes'
        ordering = ['-created_at']
    
    def __str__(self):
        return f"Note on {self.shipment.tracking_number} by {self.author}"