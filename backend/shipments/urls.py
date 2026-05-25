"""
URL patterns for shipments app
"""
from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import ShipmentViewSet, PublicTrackingView

router = DefaultRouter()
router.register(r'', ShipmentViewSet, basename='shipment')

urlpatterns = [
    path('track/', PublicTrackingView.as_view({'post': 'track'}), name='public-track'),
    
    path('', include(router.urls)),
]