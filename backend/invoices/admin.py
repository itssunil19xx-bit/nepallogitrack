from django.contrib import admin
from unfold.admin import ModelAdmin
from .models import Invoice, InvoiceItem, Payment   

@admin.register(Invoice)
class InvoiceAdmin(ModelAdmin):
    """Admin interface for Invoice model"""
    
    list_display = ('invoice_number', 'billed_to', 'billed_from', 'total_amount', 'currency', 'due_date', 'status', 'created_at')
    list_filter = ('status', 'due_date', 'created_at')
    search_fields = ('invoice_number', 'billed_to__username', 'billed_from__username')
    readonly_fields = ('invoice_number',)

@admin.register(InvoiceItem)
class InvoiceItemAdmin(ModelAdmin):
    """Admin interface for InvoiceItem model"""
    
    list_display = ('invoice', 'description', 'quantity', 'unit_price', 'amount')
    search_fields = ('invoice__invoice_number', 'description')  

@admin.register(Payment)
class PaymentAdmin(ModelAdmin):
    """Admin interface for Payment model"""
    
    list_display = ('invoice', 'amount', 'payment_method', 'payment_date', 'created_at')
    search_fields = ('invoice__invoice_number',)
    
        

