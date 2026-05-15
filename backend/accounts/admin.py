from django.contrib import admin
from django.contrib.auth import get_user_model
from .models import UserProfile, PasswordResetToken 
User = get_user_model()

@admin.register(User)
class UserAdmin(admin.ModelAdmin):
    """Admin interface for User model"""
    list_display = ('email', 'user_type', 'is_active', 'is_verified', 'created_at')
    search_fields = ('email', 'first_name', 'last_name')
    list_filter = ('user_type', 'is_active', 'is_verified')
    ordering = ('-created_at',)

    
