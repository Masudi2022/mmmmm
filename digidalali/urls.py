from django.urls import path, include
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView
from .views import *


from rest_framework.routers import DefaultRouter
from .views import ListingViewSet, ListingImageViewSet

router = DefaultRouter()
router.register("listings", ListingViewSet, basename="listing")
router.register("seller-listings", SellerListingViewSet, basename="seller-listing")
router.register("listing-images", ListingImageViewSet, basename="listing-image")
router.register("bookings", BookingViewSet, basename="booking")
router.register("owner-bookings", OwnerBookingViewSet, basename="owner-booking")



urlpatterns = [

    path("", include(router.urls)),

    path("auth/register/", RegisterView.as_view(), name="register"),
    path("auth/login/", CustomTokenObtainPairView.as_view(), name="token_obtain_pair"),
    path("auth/refresh/", TokenRefreshView.as_view(), name="token_refresh"),
    path("user/me/", MeView.as_view(), name="me"),
    path('user/update/', UpdateProfileView.as_view(), name='update_profile'),


    path('listings/<int:listing_id>/bookings/', user_listing_bookings, name='user-listing-bookings'),

    


    path("messages/send/", SendMessageView.as_view(), name="send_message"),
    path("messages/inbox/", InboxView.as_view(), name="inbox"),
    path("messages/conversation/<int:user_id>/", ConversationView.as_view(), name="conversation"),
    path("messages/<int:pk>/read/", MarkMessageReadView.as_view(), name="mark_message_read"),
]
