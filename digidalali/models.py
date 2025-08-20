from django.db import models
from django.contrib.auth.models import AbstractUser, BaseUserManager
from django.utils.translation import gettext_lazy as _

# Roles choices
class UserRoles(models.TextChoices):
    ADMIN = "Admin", _("Admin") 
    SELLER = "Seller", _("Seller")
    BUYER = "Buyer", _("Buyer")

# category choices
class Category(models.TextChoices):
    House = "House", _("House")
    Office = "Office", _("Office")
    Car = "Car", _("Car")
    Motorcycle = "Motorcycle", _("Motorcycle")
    Land = "Land", _("Land")
    Apartment = "Apartment", _("Apartment")
    Machine = "Machine", _("Machine")
    Other = "Other", _("Other")

# availability choices
class Availability(models.TextChoices):
    Available = "Available", _("Available")
    Rented = "Rented", _("Rented")
    Sold = "Sold", _("Sold")
    Reserved = "Reserved", _("Reserved")


class BookingStatus(models.TextChoices):
    PENDING = "Pending", _("Pending")
    CONFIRMED = "Confirmed", _("Confirmed")
    CANCELLED = "Cancelled", _("Cancelled")


class BookingTypeChoices(models.TextChoices):
    RENTAL = "RENTAL", _("Rental")
    BUYING = "BUYING", _("Buying")
    


# User table
class UserManager(BaseUserManager):
    """Custom User Manager with email as the primary identifier (instead of username)."""

    def create_user(self, email, password=None, **extra_fields):
        """Creates and saves a User with the given email and password."""
        if not email:
            raise ValueError(_("Users must have an email address"))
        
        email = self.normalize_email(email)
        user = self.model(email=email, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, email, password=None, **extra_fields):
        """Creates and saves a superuser with the given email and password."""
        extra_fields.setdefault("is_staff", True)
        extra_fields.setdefault("is_superuser", True)
        extra_fields.setdefault("is_active", True)

        if extra_fields.get("is_staff") is not True:
            raise ValueError(_("Superuser must have is_staff=True."))
        if extra_fields.get("is_superuser") is not True:
            raise ValueError(_("Superuser must have is_superuser=True."))

        return self.create_user(email, password, **extra_fields)


class User(AbstractUser):
    """Custom User model with email as the primary identifier (instead of username)."""

    username = None  # Remove username
    email = models.EmailField( unique=True)
    phone_number = models.CharField( max_length=20, blank=True)
    nida = models.CharField(max_length=20, blank=True, unique=True, null=True)
    role = models.CharField(max_length=20, choices=UserRoles.choices, default=UserRoles.BUYER)
    is_verified = models.BooleanField(default=False)  # Admin approval

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = []

    objects = UserManager()

    def __str__(self):
        return f"{self.email} ({self.role})"
    


# Listing table
class Listing(models.Model):
    """Model representing a property or vehicle for sale/rent."""

    owner = models.ForeignKey(User, on_delete=models.CASCADE, related_name="listings", limit_choices_to={"role": "Seller", "is_verified": True})
    title = models.CharField(max_length=255)
    description = models.TextField()
    category = models.CharField(max_length=20, choices=Category.choices, default=Category.House)
    price = models.DecimalField(max_digits=12, decimal_places=2)
    location = models.CharField(max_length=255)
    availability_status = models.CharField(max_length=20, choices=Availability.choices, default=Availability.Available)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.title} ({self.category}) - {self.availability_status}"
    


# Listing images table
class ListingImage(models.Model):
    """Model representing a listing image."""

    listing = models.ForeignKey(Listing, on_delete=models.CASCADE, related_name="images")
    is_cover = models.BooleanField(default=False)
    image = models.ImageField(upload_to="listing_images/")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.listing.title} - {self.image}"


class Booking(models.Model):
    """Model representing reservations or rental agreements."""

    listing = models.ForeignKey(Listing, on_delete=models.CASCADE, related_name="bookings")
    buyer = models.ForeignKey(User, on_delete=models.CASCADE, related_name="bookings", limit_choices_to={"role": "Buyer"})
    status = models.CharField(max_length=20, choices=BookingStatus.choices, default=BookingStatus.PENDING)
    booking_type = models.CharField(max_length=20, choices=BookingTypeChoices.choices, default=BookingTypeChoices.BUYING)
    booking_date = models.DateField(auto_now_add=True)
    start_date = models.DateField(null=True, blank=True)  # for rentals
    end_date = models.DateField(null=True, blank=True)    # for rentals
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"Booking #{self.id} - {self.listing.title} by {self.buyer.email} ({self.status})"

    



# messages table
class Message(models.Model):
    sender = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="sent_messages"
    )
    receiver = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="received_messages"
    )
    listing = models.ForeignKey(
        Listing,
        on_delete=models.CASCADE,
        null=True, blank=True,
        related_name="messages"
    )
    booking = models.ForeignKey(
        Booking,
        on_delete=models.CASCADE,
        null=True, blank=True,
        related_name="messages"
    )
    message_text = models.TextField()
    sent_at = models.DateTimeField(auto_now_add=True)
    is_read = models.BooleanField(default=False)

    class Meta:
        ordering = ["-sent_at"]

    def __str__(self):
        return f"From {self.sender.email} to {self.receiver.email} - {self.message_text[:30]}"
