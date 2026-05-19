"""
Quote models for NepalLogiTrack
"""
from django.db import models
from django.contrib.auth import get_user_model
from django.utils.translation import gettext_lazy as _

User = get_user_model()


class QuoteRequest(models.Model):
    """Request for shipping quote"""
    
    STATUS_CHOICES = (
        ('pending', 'Pending Quotes'),
        ('quoted', 'Quotes Received'),
        ('accepted', 'Quote Accepted'),
        ('rejected', 'Rejected'),
        ('expired', 'Expired'),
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
    
    requester = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='quote_requests',
        limit_choices_to={'user_type': 'shipper'}
    )
    
    # Origin & Destination
    origin_city = models.CharField(max_length=100)
    origin_country = models.CharField(max_length=100, default='Nepal')
    destination_city = models.CharField(max_length=100)
    destination_country = models.CharField(max_length=100)
    
    # Cargo Details
    cargo_type = models.CharField(max_length=50, choices=CARGO_TYPE_CHOICES)
    weight = models.DecimalField(max_digits=10, decimal_places=2, help_text="Weight in KG")
    volume = models.DecimalField(max_digits=10, decimal_places=3, null=True, blank=True, help_text="Volume in m³")
    quantity = models.PositiveIntegerField(default=1)
    description = models.TextField()
    
    # Dates
    requested_pickup_date = models.DateField()
    required_delivery_date = models.DateField(null=True, blank=True)
    
    # Additional Requirements
    insurance_required = models.BooleanField(default=False)
    customs_clearance_required = models.BooleanField(default=True)
    special_handling = models.TextField(blank=True)
    
    # Status
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    expires_at = models.DateTimeField(null=True, blank=True)
    
    class Meta:
        db_table = 'quote_requests'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['requester', 'status']),
            models.Index(fields=['status', 'created_at']),
        ]
    
    def __str__(self):
        return f"Quote Request #{self.id} - {self.origin_city} to {self.destination_city}"
    
    def get_quotes_count(self):
        """Get number of quotes received"""
        return self.quotes.count()


class Quote(models.Model):
    """Quote provided by forwarder"""
    
    STATUS_CHOICES = (
        ('draft', 'Draft'),
        ('sent', 'Sent to Customer'),
        ('accepted', 'Accepted'),
        ('rejected', 'Rejected'),
        ('expired', 'Expired'),
        ('withdrawn', 'Withdrawn'),
    )
    
    quote_request = models.ForeignKey(
        QuoteRequest,
        on_delete=models.CASCADE,
        related_name='quotes'
    )
    forwarder = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='quotes_provided',
        limit_choices_to={'user_type': 'forwarder'}
    )
    
    # Pricing Breakdown
    base_rate = models.DecimalField(max_digits=10, decimal_places=2, help_text="Base shipping rate")
    fuel_surcharge = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    customs_clearance_fee = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    handling_fee = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    insurance_fee = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    additional_charges = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    discount = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    tax_percentage = models.DecimalField(max_digits=5, decimal_places=2, default=13, help_text="VAT %")
    
    # Currency
    currency = models.CharField(max_length=3, default='NPR')
    
    # Terms
    validity_days = models.PositiveIntegerField(default=7, help_text="Quote valid for X days")
    validity_date = models.DateField(null=True, blank=True)
    estimated_transit_days = models.PositiveIntegerField(help_text="Estimated delivery time in days")
    payment_terms = models.CharField(max_length=100, default='Net 30')
    terms_and_conditions = models.TextField(blank=True)
    
    # Status
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='draft')
    
    # Notes
    notes = models.TextField(blank=True)
    internal_notes = models.TextField(blank=True, help_text="Internal notes not visible to customer")
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    sent_at = models.DateTimeField(null=True, blank=True)
    accepted_at = models.DateTimeField(null=True, blank=True)
    rejected_at = models.DateTimeField(null=True, blank=True)
    
    class Meta:
        db_table = 'quotes'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['quote_request', 'status']),
            models.Index(fields=['forwarder', 'status']),
        ]
        unique_together = ['quote_request', 'forwarder']  # One quote per forwarder per request
    
    def __str__(self):
        return f"Quote #{self.id} by {self.forwarder.company_name}"
    
    def calculate_subtotal(self):
        """Calculate subtotal before tax"""
        subtotal = (
            self.base_rate +
            self.fuel_surcharge +
            self.customs_clearance_fee +
            self.handling_fee +
            self.insurance_fee +
            self.additional_charges -
            self.discount
        )
        return subtotal
    
    def calculate_tax(self):
        """Calculate tax amount"""
        subtotal = self.calculate_subtotal()
        return subtotal * (self.tax_percentage / 100)
    
    def calculate_total(self):
        """Calculate total amount"""
        subtotal = self.calculate_subtotal()
        tax = self.calculate_tax()
        return subtotal + tax
    
    def is_valid(self):
        """Check if quote is still valid"""
        from django.utils import timezone
        if self.validity_date:
            return timezone.now().date() <= self.validity_date
        return False
    
    def save(self, *args, **kwargs):
        """Auto-calculate validity date"""
        if not self.validity_date and self.validity_days:
            from django.utils import timezone
            from datetime import timedelta
            self.validity_date = (timezone.now() + timedelta(days=self.validity_days)).date()
        super().save(*args, **kwargs)


class QuoteComparison(models.Model):
    """Track which quotes were compared by shipper"""
    
    quote_request = models.ForeignKey(QuoteRequest, on_delete=models.CASCADE)
    quotes_compared = models.ManyToManyField(Quote)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        db_table = 'quote_comparisons'
        ordering = ['-created_at']
    
    def __str__(self):
        return f"Comparison for Request #{self.quote_request.id}"