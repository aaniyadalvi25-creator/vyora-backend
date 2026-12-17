from django.urls import path, include
from rest_framework.routers import DefaultRouter

from .views import (
    ProductViewSet,
    CategoryViewSet,
    BrandViewSet,
)

from .customer_auth import (
    register,
    login,
    profile,
)

from .shopping import (
    wishlist_api,
    cart_api,
)

from .checkout import (
    checkout_api,
    orders_api,
    tracking_api,
)

from .order_actions import cancel_order_api

from .address_api import addresses_api
from .google_auth import google_login
from .google_challenge import google_challenge
router = DefaultRouter()

router.register(
    "products",
    ProductViewSet,
    basename="products"
)

router.register(
    "categories",
    CategoryViewSet,
    basename="categories"
)

router.register(
    "brands",
    BrandViewSet,
    basename="brands"
)

urlpatterns = [
    path("register/", register),
    path("login/", login),
    path("profile/", profile),
        path("auth/google/", google_login),
    path("auth/google/challenge/", google_challenge),
    path("wishlist/", wishlist_api),
    path("cart/", cart_api),
    path("addresses/", addresses_api),
    path("addresses/<int:address_id>/", addresses_api),


    path("checkout/", checkout_api),
    path("orders/", orders_api),
    path(
        "orders/<int:order_id>/cancel/",
        cancel_order_api
    ),
    path(
        "orders/<int:order_id>/tracking/",
        tracking_api
    ),

    path("", include(router.urls)),
]