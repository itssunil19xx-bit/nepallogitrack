"""
Custom permissions for shipments app
"""
from rest_framework import permissions


class IsShipmentOwnerOrForwarder(permissions.BasePermission):
    """
    Permission to allow only shipment owner (shipper) or assigned forwarder to view/edit
    """
    
    def has_object_permission(self, request, view, obj):
        # Admin has full access
        if request.user.user_type == 'admin':
            return True
        
        # Shipper can only access their own shipments
        if request.user.user_type == 'shipper':
            return obj.shipper == request.user
        
        # Forwarder can only access assigned shipments
        if request.user.user_type == 'forwarder':
            return obj.forwarder == request.user
        
        return False


class IsShipmentOwner(permissions.BasePermission):
    """
    Permission to allow only the shipment owner (shipper) to perform action
    """
    
    def has_object_permission(self, request, view, obj):
        # Admin has full access
        if request.user.user_type == 'admin':
            return True
        
        # Only the shipper who created it
        return obj.shipper == request.user


class IsForwarderOrAdmin(permissions.BasePermission):
    """
    Permission for forwarders and admins only
    """
    
    def has_permission(self, request, view):
        return request.user.user_type in ['forwarder', 'admin']


class CanAddTrackingUpdate(permissions.BasePermission):
    """
    Permission to add tracking updates (forwarders and admins)
    """
    
    def has_object_permission(self, request, view, obj):
        # Admin can always add
        if request.user.user_type == 'admin':
            return True
        
        # Forwarder can add if they're assigned to the shipment
        if request.user.user_type == 'forwarder':
            return obj.forwarder == request.user
        
        return False