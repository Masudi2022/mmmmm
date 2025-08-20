from rest_framework import generics, permissions, status
from rest_framework.response import Response
from .serializers import *
from .models import User
from rest_framework_simplejwt.views import TokenObtainPairView
from rest_framework.views import APIView
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView
from rest_framework import viewsets, permissions
from rest_framework.exceptions import ValidationError, PermissionDenied


class RegisterView(generics.CreateAPIView):
    queryset = User.objects.all()
    serializer_class = RegisterSerializer
    permission_classes = [permissions.AllowAny]  # anyone can register

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()

        # Determine registration message based on role
        if user.role == "Seller":
            message = "Seller registered successfully. Please wait for admin verification."
        else:
            message = "Buyer registered successfully. You can now login."

        return Response(
            {
                "status": "success",
                "message": message,
                "user": {
                    "id": user.id,
                    "email": user.email,
                    "first_name": user.first_name,
                    "last_name": user.last_name,
                    "role": user.role,
                    "is_verified": user.is_verified,
                },
            },
            status=status.HTTP_201_CREATED,
        )
    
class UpdateProfileView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        serializer = UpdateUserSerializer(request.user)
        return Response(serializer.data)

    def patch(self, request):
        serializer = UpdateUserSerializer(request.user, data=request.data, partial=True)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
 # anyone can register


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
    



class SellerListingViewSet(viewsets.ModelViewSet):
    """
    ViewSet for sellers to manage their own listings.
    Only authenticated users with role 'Seller' can access this.
    """
    serializer_class = ListingSerializer
    permission_classes = [permissions.IsAuthenticated, IsOwnerOrReadOnly]

    def get_queryset(self):
        """Return listings owned by the current authenticated user"""
        user = self.request.user
        return Listing.objects.filter(owner=user).order_by('-created_at')

    def get_serializer_class(self):
        """Use detailed serializer for retrieve, default for list/create/update"""
        if self.action == "retrieve":
            return ListingDetailSerializer
        return ListingSerializer

    def perform_create(self, serializer):
        """Automatically set the owner to the current user"""
        if self.request.user.role != "Seller":
            raise PermissionDenied("Only sellers can create listings.")
        serializer.save(owner=self.request.user)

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
    queryset = ListingImage.objects.all()
    serializer_class = ListingImageSerializer

    def perform_create(self, serializer):
        listing_id = self.request.data.get("listing")
        try:
            listing = Listing.objects.get(id=listing_id)
        except Listing.DoesNotExist:
            raise ValidationError({"listing": "Invalid listing ID"})

        if listing.owner != self.request.user:
            raise PermissionDenied("You don't own this listing")

        serializer.save(listing=listing)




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



class OwnerBookingViewSet(viewsets.ModelViewSet):
    queryset = Booking.objects.all()
    serializer_class = BookingSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        """Filter by owner."""
        user = self.request.user
        return Booking.objects.filter(listing__owner=user).order_by('-created_at')
  

class OwnerBookingByIdViewSet(viewsets.ModelViewSet):
    queryset = Booking.objects.all()
    serializer_class = BookingSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        """Filter by owner."""
        user = self.request.user
        listing_id = self.kwargs["listing_id"]
        return Booking.objects.filter(listing__owner=user, listing=listing_id)
  

# message views
from rest_framework import generics, permissions
from rest_framework.response import Response
from rest_framework.views import APIView
from django.db.models import Q

from .models import Message
from .serializers import MessageSerializer, MessageCreateSerializer


class SendMessageView(generics.CreateAPIView):
    serializer_class = MessageCreateSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_serializer_context(self):
        context = super().get_serializer_context()
        context["request"] = self.request
        return context

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        instance = serializer.save()
        # Return full message details using MessageSerializer
        return Response(MessageSerializer(instance).data, status=status.HTTP_201_CREATED)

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






# views.py
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework import status

from .models import Booking
from .serializers import BookingSerializer


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def user_listing_bookings(request, listing_id):
    """
    Fetch bookings for a given listing that belong to the authenticated user.
    """
    try:
        # Filter bookings by listing and user
        bookings = Booking.objects.filter(
            listing_id=listing_id,
            buyer = request.user
        )

        serializer = BookingSerializer(bookings, many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)

    except Exception as e:
        return Response(
            {"error": str(e)},
            status=status.HTTP_400_BAD_REQUEST
        )
