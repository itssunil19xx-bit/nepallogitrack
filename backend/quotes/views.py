"""
Views for quotes app
"""
from rest_framework import viewsets, status, permissions
from rest_framework.decorators import action
from rest_framework.response import Response
from django.db.models import Q
from django.utils import timezone

from .models import QuoteRequest, Quote
from .serializers import (
    QuoteRequestSerializer, QuoteRequestListSerializer,
    QuoteSerializer, QuoteCreateSerializer
)


class QuoteRequestViewSet(viewsets.ModelViewSet):
    """ViewSet for quote requests"""
    
    def get_queryset(self):
        """Filter based on user type"""
        user = self.request.user
        
        if user.user_type == 'admin':
            return QuoteRequest.objects.all()
        elif user.user_type == 'shipper':
            return QuoteRequest.objects.filter(requester=user)
        elif user.user_type == 'forwarder':
            # Forwarders see all pending requests and ones they've quoted
            return QuoteRequest.objects.filter(
                Q(status='pending') | Q(quotes__forwarder=user)
            ).distinct()
        
        return QuoteRequest.objects.none()
    
    def get_serializer_class(self):
        """Different serializers for different actions"""
        if self.action == 'list':
            return QuoteRequestListSerializer
        return QuoteRequestSerializer
    
    @action(detail=True, methods=['get'])
    def quotes_received(self, request, pk=None):
        """Get all quotes for this request"""
        quote_request = self.get_object()
        quotes = quote_request.quotes.all()
        
        serializer = QuoteSerializer(quotes, many=True)
        return Response(serializer.data)
    
    @action(detail=True, methods=['post'])
    def cancel(self, request, pk=None):
        """Cancel quote request"""
        quote_request = self.get_object()
        
        # Only requester can cancel
        if quote_request.requester != request.user:
            return Response({
                'error': 'Only the requester can cancel this request'
            }, status=status.HTTP_403_FORBIDDEN)
        
        if quote_request.status == 'accepted':
            return Response({
                'error': 'Cannot cancel accepted quote request'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        quote_request.status = 'rejected'
        quote_request.save()
        
        return Response({
            'message': 'Quote request cancelled'
        })


class QuoteViewSet(viewsets.ModelViewSet):
    """ViewSet for quotes"""
    
    def get_queryset(self):
        """Filter based on user type"""
        user = self.request.user
        
        if user.user_type == 'admin':
            return Quote.objects.all()
        elif user.user_type == 'shipper':
            # Shippers see quotes for their requests
            return Quote.objects.filter(quote_request__requester=user)
        elif user.user_type == 'forwarder':
            # Forwarders see only their own quotes
            return Quote.objects.filter(forwarder=user)
        
        return Quote.objects.none()
    
    def get_serializer_class(self):
        """Different serializers for different actions"""
        if self.action == 'create':
            return QuoteCreateSerializer
        return QuoteSerializer
    
    def get_permissions(self):
        """Set permissions based on action"""
        if self.action == 'create':
            # Only forwarders can create quotes
            return [permissions.IsAuthenticated()]
        return [permissions.IsAuthenticated()]
    
    def create(self, request, *args, **kwargs):
        """Create quote as forwarder"""
        if request.user.user_type != 'forwarder':
            return Response({
                'error': 'Only forwarders can create quotes'
            }, status=status.HTTP_403_FORBIDDEN)
        
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        quote = serializer.save(forwarder=request.user, status='draft')
        
        return Response({
            'message': 'Quote created successfully',
            'quote': QuoteSerializer(quote).data
        }, status=status.HTTP_201_CREATED)
    
    @action(detail=True, methods=['post'])
    def send_to_customer(self, request, pk=None):
        """Send quote to customer"""
        quote = self.get_object()
        
        # Only the forwarder who created it can send
        if quote.forwarder != request.user:
            return Response({
                'error': 'Only the quote creator can send it'
            }, status=status.HTTP_403_FORBIDDEN)
        
        if quote.status != 'draft':
            return Response({
                'error': 'Only draft quotes can be sent'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        quote.status = 'sent'
        quote.sent_at = timezone.now()
        quote.save()
        
        # Update quote request status
        quote_request = quote.quote_request
        if quote_request.status == 'pending':
            quote_request.status = 'quoted'
            quote_request.save()
        
        return Response({
            'message': 'Quote sent to customer',
            'quote': QuoteSerializer(quote).data
        })
    
    @action(detail=True, methods=['post'])
    def accept(self, request, pk=None):
        """Accept a quote (shipper only)"""
        quote = self.get_object()
        
        # Only the requester can accept
        if quote.quote_request.requester != request.user:
            return Response({
                'error': 'Only the requester can accept this quote'
            }, status=status.HTTP_403_FORBIDDEN)
        
        if quote.status != 'sent':
            return Response({
                'error': 'Only sent quotes can be accepted'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        if not quote.is_valid():
            return Response({
                'error': 'Quote has expired'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        # Accept this quote
        quote.status = 'accepted'
        quote.accepted_at = timezone.now()
        quote.save()
        
        # Reject other quotes for this request
        Quote.objects.filter(
            quote_request=quote.quote_request
        ).exclude(id=quote.id).update(status='rejected')
        
        # Update quote request
        quote_request = quote.quote_request
        quote_request.status = 'accepted'
        quote_request.save()
        
        return Response({
            'message': 'Quote accepted successfully',
            'quote': QuoteSerializer(quote).data
        })
    
    @action(detail=True, methods=['post'])
    def reject(self, request, pk=None):
        """Reject a quote"""
        quote = self.get_object()
        
        # Only the requester can reject
        if quote.quote_request.requester != request.user:
            return Response({
                'error': 'Only the requester can reject this quote'
            }, status=status.HTTP_403_FORBIDDEN)
        
        quote.status = 'rejected'
        quote.rejected_at = timezone.now()
        quote.save()
        
        return Response({
            'message': 'Quote rejected'
        })
    
    @action(detail=True, methods=['post'])
    def withdraw(self, request, pk=None):
        """Withdraw a quote (forwarder only)"""
        quote = self.get_object()
        
        # Only the forwarder can withdraw
        if quote.forwarder != request.user:
            return Response({
                'error': 'Only the quote creator can withdraw it'
            }, status=status.HTTP_403_FORBIDDEN)
        
        if quote.status == 'accepted':
            return Response({
                'error': 'Cannot withdraw accepted quote'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        quote.status = 'withdrawn'
        quote.save()
        
        return Response({
            'message': 'Quote withdrawn successfully'
        })