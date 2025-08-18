from rest_framework import generics, permissions
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.views import TokenObtainPairView
from .serializers import *
from rest_framework import viewsets, permissions
from .models import *

class RegisterView(generics.CreateAPIView):
    queryset = User.objects.all()
    serializer_class = RegisterSerializer
    permission_classes = [permissions.AllowAny]  # anyone can register


class MeView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        serializer = UserSerializer(request.user)
        return Response(serializer.data)


class CustomTokenObtainPairView(TokenObtainPairView):
    serializer_class = CustomTokenObtainPairSerializer




class IsOwnerOrReadOnly(permissions.BasePermission):
    """
    Custom permission: Only owners can update/delete their own listings.
    """
    def has_object_permission(self, request, view, obj):
        # SAFE_METHODS = GET, HEAD, OPTIONS
        if request.method in permissions.SAFE_METHODS:
            return True
        return obj.owner == request.user

# LISTINGS
class ListingViewSet(viewsets.ModelViewSet):
    """
    ViewSet for handling CRUD operations on Listings.
    Supports list, retrieve, create, update, and delete.
    """
    queryset = Listing.objects.all().select_related("owner").prefetch_related("images")
    serializer_class = ListingSerializer
    permission_classes = [permissions.IsAuthenticatedOrReadOnly, IsOwnerOrReadOnly]

    def get_serializer_class(self):
        """Use detailed serializer for retrieve, default otherwise"""
        if self.action == "retrieve":
            return ListingDetailSerializer
        return ListingSerializer

    def perform_create(self, serializer):
        """Set the owner to the current user automatically"""
        serializer.save(owner=self.request.user)

# listings images
class ListingImageViewSet(viewsets.ModelViewSet):
    """
    ViewSet for managing images independently if needed.
    """
    queryset = ListingImage.objects.all()
    serializer_class = ListingImageSerializer
    permission_classes = [permissions.IsAuthenticated]

    def perform_create(self, serializer):
        # Ensure that the user is the owner of the related listing
        listing = serializer.validated_data.get("listing")
        if listing.owner != self.request.user:
            raise permissions.PermissionDenied("You can only add images to your own listings.")
        serializer.save()



# booking viewsets
class BookingViewSet(viewsets.ModelViewSet):
    queryset = Booking.objects.all()
    serializer_class = BookingSerializer
    
    def get_queryset(self):
        """Optionally filter by booking_type."""
        queryset = super().get_queryset()
        booking_type = self.request.query_params.get('type')
        if booking_type:
            return queryset.filter(booking_type=booking_type)
        return queryset
    




# message views
from rest_framework import generics, permissions
from rest_framework.response import Response
from rest_framework.views import APIView
from django.db.models import Q

from .models import Message
from .serializers import MessageSerializer, MessageCreateSerializer


class SendMessageView(generics.CreateAPIView):
    """Send a new message"""
    serializer_class = MessageCreateSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_serializer_context(self):
        context = super().get_serializer_context()
        context["request"] = self.request  # needed to auto-assign sender
        return context


class InboxView(generics.ListAPIView):
    """List all messages received by the logged-in user"""
    serializer_class = MessageSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return Message.objects.filter(receiver=self.request.user)


class ConversationView(generics.ListAPIView):
    """List all messages in a conversation between the logged-in user and another user"""
    serializer_class = MessageSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        other_user_id = self.kwargs["user_id"]
        return Message.objects.filter(
            Q(sender=self.request.user, receiver_id=other_user_id)
            | Q(sender_id=other_user_id, receiver=self.request.user)
        ).order_by("sent_at")  # ascending order for chat history


class MarkMessageReadView(APIView):
    """Mark a message as read"""

    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, pk):
        try:
            message = Message.objects.get(pk=pk, receiver=request.user)
            message.is_read = True
            message.save()
            return Response({"status": "Message marked as read"})
        except Message.DoesNotExist:
            return Response({"error": "Message not found or not yours"}, status=404)
