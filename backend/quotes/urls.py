"""
URL patterns for quotes app
"""
from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import QuoteRequestViewSet, QuoteViewSet

router = DefaultRouter()
router.register(r'requests', QuoteRequestViewSet, basename='quote-request')
router.register(r'', QuoteViewSet, basename='quote')

# urlpatterns = [
#     path('', include(router.urls)),
# ]