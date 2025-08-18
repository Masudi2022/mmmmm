from rest_framework import serializers
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer
from rest_framework_simplejwt.exceptions import AuthenticationFailed
from .models import *


class UserSerializer(serializers.ModelSerializer):
    """For returning user details (used in /user/me/)"""

    class Meta:
        model = User
        fields = ["id", "email", "first_name", "last_name", "phone_number", "role", "is_verified", "is_active"]


class RegisterSerializer(serializers.ModelSerializer):
    """For new user registration"""

    password = serializers.CharField(write_only=True)

    class Meta:
        model = User
        fields = ["email", "password", "first_name", "last_name", "phone_number", "role"]

    def create(self, validated_data):
        user = User.objects.create_user(
            email=validated_data["email"],
            password=validated_data["password"],
            first_name=validated_data.get("first_name", ""),
            last_name=validated_data.get("last_name", ""),
            phone_number=validated_data.get("phone_number", ""),
            role=validated_data.get("role", "Buyer"),
        )
        return user


class CustomTokenObtainPairSerializer(TokenObtainPairSerializer):
    """Custom login serializer that checks if user is verified."""

    def validate(self, attrs):
        data = super().validate(attrs)

        if self.user.role == "Seller" and not self.user.is_verified:
            raise AuthenticationFailed(
                "You are not verified by admin. Please contact Admin for verification.",
                code="user_not_verified"
            )

        return data
    


from rest_framework import serializers
from .models import Listing, ListingImage
from django.contrib.auth import get_user_model

User = get_user_model()

class ListingImageSerializer(serializers.ModelSerializer):
    """Serializer for ListingImage model supporting all operations"""
    
    class Meta:
        model = ListingImage
        fields = ['id', 'image', 'created_at', 'updated_at']
        read_only_fields = ['id', 'created_at', 'updated_at']
    
    def validate(self, attrs):
        # Ensure the image field is present for POST requests
        if self.context['request'].method == 'POST' and 'image' not in attrs:
            raise serializers.ValidationError({"image": "This field is required."})
        return attrs


class ListingSerializer(serializers.ModelSerializer):
    """Serializer for Listing model supporting all operations"""
    
    images = ListingImageSerializer(many=True, required=False)
    owner = serializers.PrimaryKeyRelatedField(
        queryset=User.objects.filter(role='Seller', is_verified=True),
        default=serializers.CurrentUserDefault()
    )
    owner_fullname = serializers.SerializerMethodField()
    
    def get_owner_fullname(self, obj):
        """Return full name of owner"""
        return f"{obj.owner.first_name} {obj.owner.last_name}"
    
    class Meta:
        model = Listing
        fields = [
            'id', 'owner', 'owner_fullname', 'title', 'description', 'category',
            'price', 'location', 'availability_status', 
            'created_at', 'updated_at', 'images'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at', 'owner']
    
    def validate_price(self, value):
        """Ensure price is positive"""
        if value <= 0:
            raise serializers.ValidationError("Price must be greater than zero.")
        return value
    
    def create(self, validated_data):
        """Handle creation of listing with nested images"""
        images_data = validated_data.pop('images', [])
        listing = Listing.objects.create(**validated_data)
        
        for image_data in images_data:
            ListingImage.objects.create(listing=listing, **image_data)
        
        return listing
    
    def update(self, instance, validated_data):
        """Handle updating listing and its images"""
        images_data = validated_data.pop('images', None)
        
        # Update listing fields
        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        instance.save()
        
        # Handle images if provided in update
        if images_data is not None:
            # Clear existing images if needed (or implement more sophisticated update logic)
            # instance.images.all().delete()
            # for image_data in images_data:
            #     ListingImage.objects.create(listing=instance, **image_data)
            
            # Alternatively, you might want to keep existing images and just add new ones
            for image_data in images_data:
                ListingImage.objects.create(listing=instance, **image_data)
        
        return instance


class ListingDetailSerializer(ListingSerializer):
    """Extended serializer for detailed view with owner details"""
    owner = serializers.StringRelatedField(read_only=True)
    
    class Meta(ListingSerializer.Meta):
        fields = ListingSerializer.Meta.fields + ['owner']





# Booking serializer
class BookingSerializer(serializers.ModelSerializer):
    """Serializer for Booking model with booking_type-based validation."""
    
    # Read-only fields
    booking_date = serializers.DateField(read_only=True)
    created_at = serializers.DateTimeField(read_only=True)
    updated_at = serializers.DateTimeField(read_only=True)

    buyer_fullname = serializers.SerializerMethodField()
    listing_title = serializers.SerializerMethodField()

    def get_buyer_fullname(self, obj):
        return f"{obj.buyer.first_name} {obj.buyer.last_name}"

    def get_listing_title(self, obj):
        return f"{obj.listing.title} ({obj.listing.category})"

    class Meta:
        model = Booking
        fields = [
            "id",
            "listing",
            'listing_title',
            "buyer",
            'buyer_fullname',
            "status",
            "booking_type",
            "booking_date",
            "start_date",
            "end_date",
            "created_at",
            "updated_at",
        ]
        extra_kwargs = {
            "status": {"required": False},  # Defaults to PENDING
            "start_date": {"required": False},
            "end_date": {"required": False},
        }

    def validate(self, data):
        """Validate based on booking_type (RENTAL or BUYING)."""
        booking_type = data.get("booking_type", 
                              self.instance.booking_type if self.instance else None)
        
        # Rental validation
        if booking_type == BookingTypeChoices.RENTAL:
            if not data.get("start_date") or not data.get("end_date"):
                raise serializers.ValidationError(
                    {"dates": "start_date and end_date are required for rentals."}
                )
            if data["start_date"] > data["end_date"]:
                raise serializers.ValidationError(
                    {"dates": "End date must be after start date."}
                )
        
        # Purchase validation
        elif booking_type == BookingTypeChoices.BUYING:
            # Remove dates if provided
            data.pop("start_date", None)
            data.pop("end_date", None)
        
        return data

    def to_representation(self, instance):
        """Customize output based on booking_type."""
        ret = super().to_representation(instance)
        
        # Remove dates for purchase bookings
        if instance.booking_type == BookingTypeChoices.BUYING:
            ret.pop("start_date", None)
            ret.pop("end_date", None)
        
        return ret




# list message serializer
class MessageSerializer(serializers.ModelSerializer):
    """Serializer for reading messages (conversation)."""

    sender = UserSerializer(read_only=True)
    receiver = UserSerializer(read_only=True)

    class Meta:
        model = Message
        fields = [
            "id",
            "sender",
            "receiver",
            "listing",
            "booking",
            "message_text",
            "sent_at",
            "is_read",
        ]



# create message serializer
class MessageCreateSerializer(serializers.ModelSerializer):
    """Serializer for creating new messages."""

    class Meta:
        model = Message
        fields = [
            "receiver",
            "listing",
            "booking",
            "message_text",
        ]

    def create(self, validated_data):
        """Automatically set the sender from request.user"""
        request = self.context.get("request")
        if request and hasattr(request, "user"):
            validated_data["sender"] = request.user
        return super().create(validated_data)

    def validate(self, attrs):
        """Custom validation rules"""
        sender = self.context["request"].user
        receiver = attrs.get("receiver")

        # Prevent sending messages to self
        if receiver == sender:
            raise serializers.ValidationError("You cannot send a message to yourself.")

        # Ensure either listing OR booking is provided (optional)
        if not attrs.get("listing") and not attrs.get("booking"):
            raise serializers.ValidationError("Message must be linked to a listing or a booking.")

        return attrs
