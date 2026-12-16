import re
import secrets
from decimal import Decimal

from django.db import transaction
from rest_framework.decorators import (
    api_view,
    permission_classes,
)
from rest_framework.permissions import AllowAny
from rest_framework.response import Response

from .customer_auth import get_customer

from .models import (
    Products,
    ProductVariants,
    ProductImages,
    Carts,
    CartItems,
    Wishlists,
    WishlistItems,
)


FREE_SHIPPING = Decimal("1999")
SHIPPING_FEE = Decimal("149")


class ShoppingError(Exception):
    pass


def owner(request):
    authorization = request.headers.get(
        "Authorization", ""
    )

    if authorization:
        customer = get_customer(request)

        if customer is None:
            raise ShoppingError(
                "Invalid or expired login token."
            )

        return {"customer_id": customer.customer_id}

    token = request.headers.get("X-Guest-Token")

    if not token:
        token = secrets.token_urlsafe(32)

    if not re.fullmatch(
        r"[A-Za-z0-9_-]{32,128}", token
    ):
        raise ShoppingError("Invalid guest token.")

    return {"guest_token": token}


def positive_integer(value, field):
    if isinstance(value, bool):
        raise ShoppingError(f"Invalid {field}.")

    if not re.fullmatch(r"[0-9]+", str(value)):
        raise ShoppingError(f"Invalid {field}.")

    if len(str(value)) > 10:
        raise ShoppingError(f"Invalid {field}.")

    number = int(value)

    if number < 1 or number > 2147483647:
        raise ShoppingError(f"Invalid {field}.")

    return number


def product_image(product_id):
    image = ProductImages.objects.filter(
        product_id=product_id
    ).order_by(
        "display_order", "image_id"
    ).first()

    return image.image_url if image else None


# PERFORMANCE OPTIMIZATION
# Retrieve product images in one database query.
def product_images_map(product_ids):
    images = {}

    if not product_ids:
        return images

    records = ProductImages.objects.filter(
        product_id__in=product_ids
    ).order_by(
        "product_id", "display_order", "image_id"
    ).values_list(
        "product_id", "image_url"
    )

    for product_id, image_url in records:
        images.setdefault(product_id, image_url)

    return images


def wishlist_data(wishlist):
    items = []

    records = WishlistItems.objects.filter(
        wishlist=wishlist
    ).select_related("product")

    records = list(records)

    images = product_images_map(
        [item.product_id for item in records]
    )

    for item in records:
        product = item.product

        items.append({
            "wishlist_item_id": item.wishlist_item_id,
            "product_id": product.product_id,
            "name": product.product_name,
            "price": str(product.price),
            "image": images.get(product.product_id),
        })

    return {
        "wishlist_id": wishlist.wishlist_id,
        "guest_token": wishlist.guest_token,
        "items": items,
        "count": len(items),
    }


@api_view(["GET", "POST", "DELETE"])
@permission_classes([AllowAny])
def wishlist_api(request):
    try:
        identity = owner(request)

        with transaction.atomic():
            wishlist, _ = Wishlists.objects.get_or_create(
                **identity
            )

            wishlist = Wishlists.objects.select_for_update().get(
                pk=wishlist.pk
            )

            if request.method != "GET":
                product_id = positive_integer(
                    request.data.get("product_id"),
                    "product_id",
                )

                if request.method == "POST":
                    product = Products.objects.filter(
                        product_id=product_id,
                        is_active=1,
                    ).first()

                    if not product:
                        raise ShoppingError(
                            "Product not available."
                        )

                    WishlistItems.objects.get_or_create(
                        wishlist=wishlist,
                        product=product,
                    )

                elif request.method == "DELETE":
                    WishlistItems.objects.filter(
                        wishlist=wishlist,
                        product_id=product_id,
                    ).delete()

            return Response(wishlist_data(wishlist))

    except ShoppingError as error:
        return Response(
            {"error": str(error)},
            status=400,
        )


def cart_data(cart):
    items = []
    subtotal = Decimal("0")

    records = CartItems.objects.filter(
        cart=cart
    ).select_related("product", "variant")

    records = list(records)

    images = product_images_map(
        [item.product_id for item in records]
    )

    for item in records:
        product = item.product
        variant = item.variant

        price = product.price + (
            variant.additional_price or Decimal("0")
        )

        total = price * item.quantity
        subtotal += total

        items.append({
            "cart_item_id": item.cart_item_id,
            "product_id": product.product_id,
            "variant_id": variant.variant_id,
            "variant_sku": variant.variant_sku,
            "name": product.product_name,
            "size": variant.size,
            "color": variant.color,
            "quantity": item.quantity,
            "available_stock": variant.stock_quantity,
            "unit_price": str(price),
            "total_price": str(total),
            "image": images.get(product.product_id),
        })

    shipping = Decimal("0")

    if items and subtotal < FREE_SHIPPING:
        shipping = SHIPPING_FEE

    return {
        "cart_id": cart.cart_id,
        "guest_token": cart.guest_token,
        "items": items,
        "item_count": sum(
            item["quantity"] for item in items
        ),
        "subtotal": str(subtotal),
        "shipping_charge": str(shipping),
        "total_amount": str(subtotal + shipping),
        "currency": "INR",
    }


@api_view(["GET", "POST", "PATCH", "DELETE"])
@permission_classes([AllowAny])
def cart_api(request):
    try:
        identity = owner(request)

        with transaction.atomic():
            cart, _ = Carts.objects.get_or_create(
                **identity
            )

            cart = Carts.objects.select_for_update().get(
                pk=cart.pk
            )

            if request.method == "POST":
                variant_id = positive_integer(
                    request.data.get("variant_id"),
                    "variant_id",
                )

                quantity = positive_integer(
                    request.data.get("quantity", 1),
                    "quantity",
                )

                variant = ProductVariants.objects.filter(
                    variant_id=variant_id,
                    is_active=1,
                    product__is_active=1,
                ).select_related("product").first()

                if not variant:
                    raise ShoppingError(
                        "Product variant not available."
                    )

                item = CartItems.objects.filter(
                    cart=cart,
                    variant=variant,
                ).first()

                new_quantity = quantity

                if item:
                    new_quantity += item.quantity

                if new_quantity > variant.stock_quantity:
                    raise ShoppingError(
                        "Insufficient stock."
                    )

                if item:
                    item.quantity = new_quantity
                    item.save(update_fields=["quantity"])

                else:
                    CartItems.objects.create(
                        cart=cart,
                        product=variant.product,
                        variant=variant,
                        quantity=quantity,
                    )

            elif request.method == "PATCH":
                item_id = positive_integer(
                    request.data.get("cart_item_id"),
                    "cart_item_id",
                )

                quantity = positive_integer(
                    request.data.get("quantity"),
                    "quantity",
                )

                item = CartItems.objects.filter(
                    cart=cart,
                    cart_item_id=item_id,
                ).select_related(
                    "variant", "product"
                ).first()

                if not item:
                    raise ShoppingError(
                        "Cart item not found."
                    )

                if (
                    not item.variant.is_active
                    or not item.product.is_active
                ):
                    raise ShoppingError(
                        "Product no longer available."
                    )

                if quantity > item.variant.stock_quantity:
                    raise ShoppingError(
                        "Insufficient stock."
                    )

                item.quantity = quantity
                item.save(update_fields=["quantity"])

            elif request.method == "DELETE":
                item_id = positive_integer(
                    request.data.get("cart_item_id"),
                    "cart_item_id",
                )

                CartItems.objects.filter(
                    cart=cart,
                    cart_item_id=item_id,
                ).delete()

            return Response(cart_data(cart))

    except ShoppingError as error:
        return Response(
            {"error": str(error)},
            status=400,
        )
