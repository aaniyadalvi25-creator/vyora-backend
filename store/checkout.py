import uuid
from decimal import Decimal

from django.db import connection, transaction
from django.utils import timezone

from rest_framework.decorators import (
    api_view,
    permission_classes,
)
from rest_framework.permissions import AllowAny
from rest_framework.response import Response

from .customer_auth import get_customer
from .coupon_service import calculate_coupon, CouponError


class CheckoutError(Exception):
    pass


PAYMENT_METHODS = [
    "UPI",
    "Credit Card",
    "Debit Card",
    "Net Banking",
    "Wallet",
    "Cash on Delivery",
]


def fetch_records(cursor):
    columns = [
        column[0] for column in cursor.description
    ]

    return [
        dict(zip(columns, row))
        for row in cursor.fetchall()
    ]


@api_view(["POST"])
@permission_classes([AllowAny])
def checkout_api(request):

    customer = get_customer(request)

    if customer is None:
        return Response(
            {"error": "Please log in before checkout."},
            status=401,
        )

    fields = {
        "full_name": 150,
        "phone": 20,
        "address": 500,
        "city": 100,
        "state": 100,
        "postal_code": 15,
    }

    shipping = {}

    for field, maximum in fields.items():

        value = str(
            request.data.get(field) or ""
        ).strip()

        if not value or len(value) > maximum:
            return Response(
                {"error": f"Invalid or missing {field}."},
                status=400,
            )

        shipping[field] = value

    payment_method = request.data.get(
        "payment_method",
        "Cash on Delivery",
    )

    if payment_method not in PAYMENT_METHODS:
        return Response(
            {"error": "Invalid payment method."},
            status=400,
        )

    try:
        with transaction.atomic():
            with connection.cursor() as cursor:

                # Lock customer's cart
                cursor.execute("""
                    SELECT cart_id
                    FROM carts
                    WHERE customer_id = %s
                    FOR UPDATE
                """, [customer.customer_id])

                cart = cursor.fetchone()

                if not cart:
                    raise CheckoutError("Your cart is empty.")

                cart_id = cart[0]

                # Retrieve and lock inventory
                cursor.execute("""
                    SELECT
                        ci.cart_item_id,
                        ci.product_id,
                        ci.variant_id,
                        ci.quantity,
                        p.product_name,
                        c.slug AS category_slug,
                        p.price,
                        p.is_active AS product_active,
                        v.variant_sku,
                        v.size,
                        v.color,
                        v.stock_quantity,
                        v.additional_price,
                        v.is_active AS variant_active
                    FROM cart_items ci
                    JOIN products p
                        ON ci.product_id = p.product_id
                    JOIN categories c ON c.category_id = p.category_id
                    JOIN product_variants v
                        ON ci.variant_id = v.variant_id
                        AND ci.product_id = v.product_id
                    WHERE ci.cart_id = %s
                    ORDER BY ci.variant_id
                    FOR UPDATE
                """, [cart_id])

                items = fetch_records(cursor)

                if not items:
                    raise CheckoutError("Your cart is empty.")

                subtotal = Decimal("0.00")

                for item in items:

                    if (
                        not item["product_active"]
                        or not item["variant_active"]
                    ):
                        raise CheckoutError(
                            "A product is no longer available."
                        )

                    if (
                        item["quantity"] < 1
                        or item["quantity"]
                        > item["stock_quantity"]
                    ):
                        raise CheckoutError(
                            "Insufficient stock for "
                            + item["product_name"]
                        )

                    unit_price = item["price"] + (
                        item["additional_price"]
                        or Decimal("0")
                    )

                    if unit_price < 0:
                        raise CheckoutError(
                            "Invalid product price."
                        )

                    item["unit_price"] = unit_price

                    subtotal += (
                        unit_price * item["quantity"]
                    )

                shipping_charge = (
                    Decimal("0")
                    if subtotal >= Decimal("1999")
                    else Decimal("149")
                )

                coupon = calculate_coupon(
                    cursor,
                    request.data.get("coupon_code"),
                    customer.customer_id,
                    subtotal,
                    shipping_charge,
                    items,
                )

                discount_amount = coupon["discount_amount"]
                shipping_charge -= coupon["shipping_discount"]

                total = subtotal - discount_amount + shipping_charge

                if total > Decimal("9999999999.99"):
                    raise CheckoutError(
                        "Order amount exceeds allowed limit."
                    )

                order_number = (
                    "VYR-"
                    + timezone.now().strftime("%Y%m%d")
                    + "-"
                    + uuid.uuid4().hex[:12].upper()
                )

                is_cod = (
                    payment_method == "Cash on Delivery"
                )

                payment_outcome = request.data.get(
                    "payment_outcome", "success"
                )

                if payment_outcome not in ("success", "pending"):
                    raise CheckoutError(
                        "Payment was declined or invalid."
                    )

                is_pending = (
                    is_cod or payment_outcome == "pending"
                )

                order_payment_status = (
                    "Pending" if is_pending else "Paid"
                )

                payment_status = (
                    "Pending" if is_pending else "Success"
                )

                # Reuse saved shipping address
                address_id = request.data.get("address_id")

                if not address_id:
                    raise CheckoutError(
                        "Please select a saved delivery address."
                    )

                cursor.execute("""
                    SELECT
                        address_id,
                        full_name,
                        phone,
                        address_line1,
                        address_line2,
                        landmark,
                        city,
                        state,
                        postal_code
                    FROM customer_addresses
                    WHERE address_id = %s
                    AND customer_id = %s
                    FOR UPDATE
                """, [
                    address_id,
                    customer.customer_id
                ])

                saved_address = cursor.fetchone()

                if not saved_address:
                    raise CheckoutError(
                        "Selected delivery address not found."
                    )

                address_id = saved_address[0]

                shipping["full_name"] = saved_address[1]
                shipping["phone"] = saved_address[2]

                shipping["address"] = ", ".join(
                    value for value in saved_address[3:6]
                    if value
                )

                shipping["city"] = saved_address[6]
                shipping["state"] = saved_address[7]
                shipping["postal_code"] = saved_address[8]

                # Create order
                cursor.execute("""
                    INSERT INTO orders
                    (
                        order_number,
                        customer_id,
                        address_id,
                        coupon_id,
                        shipping_name,
                        shipping_phone,
                        shipping_address,
                        shipping_city,
                        shipping_state,
                        shipping_postal_code,
                        shipping_country,
                        subtotal,
                        discount_amount,
                        shipping_charge,
                        tax_amount,
                        currency,
                        order_status,
                        payment_status
                    )
                    VALUES (
                        %s, %s, %s, %s, %s, %s,
                        %s, %s, %s, %s, 'India',
                        %s, %s, %s, 0, 'INR',
                        'Confirmed', %s
                    )
                """, [
                    order_number,
                    customer.customer_id,
                    address_id,
                    coupon["coupon_id"],
                    shipping["full_name"],
                    shipping["phone"],
                    shipping["address"],
                    shipping["city"],
                    shipping["state"],
                    shipping["postal_code"],
                    subtotal,
                    discount_amount,
                    shipping_charge,
                    order_payment_status,
                ])

                order_id = cursor.lastrowid

                # Save ordered products
                for item in items:

                    cursor.execute("""
                        INSERT INTO order_items
                        (
                            order_id,
                            product_id,
                            variant_id,
                            product_name,
                            sku,
                            size,
                            color,
                            quantity,
                            unit_price
                        )
                        VALUES (
                            %s, %s, %s, %s, %s,
                            %s, %s, %s, %s
                        )
                    """, [
                        order_id,
                        item["product_id"],
                        item["variant_id"],
                        item["product_name"],
                        item["variant_sku"],
                        item["size"],
                        item["color"],
                        item["quantity"],
                        item["unit_price"],
                    ])

                    # Deduct stock safely
                    cursor.execute("""
                        UPDATE product_variants
                        SET stock_quantity =
                            stock_quantity - %s
                        WHERE variant_id = %s
                        AND stock_quantity >= %s
                    """, [
                        item["quantity"],
                        item["variant_id"],
                        item["quantity"],
                    ])

                    if cursor.rowcount != 1:
                        raise CheckoutError(
                            "Stock changed during checkout."
                        )

                # Simulated payment
                transaction_id = (
                    "SIM-" + uuid.uuid4().hex.upper()
                )

                cursor.execute("""
                    INSERT INTO payments
                    (
                        order_id,
                        transaction_id,
                        payment_method,
                        amount,
                        currency,
                        payment_status,
                        is_simulated
                    )
                    VALUES (
                        %s, %s, %s, %s,
                        'INR', %s, 1
                    )
                """, [
                    order_id,
                    transaction_id,
                    payment_method,
                    total,
                    payment_status,
                ])

                # Create shipment
                tracking_number = (
                    "VYR-TRK-"
                    + uuid.uuid4().hex[:12].upper()
                )

                cursor.execute("""
                    INSERT INTO shipments
                    (
                        order_id,
                        tracking_number,
                        shipment_status,
                        courier_name,
                        estimated_delivery
                    )
                    VALUES (
                        %s,
                        %s,
                        'Pending',
                        'VYORA Logistics (Demo)',
                        DATE_ADD(CURRENT_DATE, INTERVAL 7 DAY)
                    )
                """, [
                    order_id,
                    tracking_number,
                ])

                shipment_id = cursor.lastrowid

                cursor.execute("""
                    INSERT INTO shipment_updates
                    (
                        shipment_id,
                        tracking_status,
                        description
                    )
                    VALUES (
                        %s,
                        'Order Confirmed',
                        'Your order has been received.'
                    )
                """, [shipment_id])

                # Customer notification
                cursor.execute("""
                    INSERT INTO notifications
                    (
                        customer_id,
                        title,
                        message,
                        notification_type
                    )
                    VALUES (
                        %s, %s, %s, %s
                    )
                """, [
                    customer.customer_id,
                    "Order Confirmed",
                    f"Your order {order_number} is confirmed.",
                    "Order",
                ])

                if coupon["coupon_id"] is not None:
                    cursor.execute(
                        "UPDATE coupons SET used_count = used_count + 1 WHERE coupon_id = %s",
                        [coupon["coupon_id"]],
                    )

                # Clear purchased cart items
                cursor.execute("""
                    DELETE FROM cart_items
                    WHERE cart_id = %s
                """, [cart_id])

        return Response({
            "message": "Order placed successfully.",
            "order_id": order_id,
            "order_number": order_number,
            "subtotal": str(subtotal),
            "discount_amount": str(discount_amount),
            "shipping_discount": str(coupon["shipping_discount"]),
            "shipping_charge": str(shipping_charge),
            "total_amount": str(total),
            "payment_method": payment_method,
            "payment_status": order_payment_status,
            "order_status": "Confirmed",
            "tracking_number": tracking_number,
            "is_simulated": True,
        }, status=201)

    except (CheckoutError, CouponError) as error:
        return Response(
            {"error": str(error)},
            status=400,
        )


@api_view(["GET"])
@permission_classes([AllowAny])
def orders_api(request):

    customer = get_customer(request)

    if customer is None:
        return Response(
            {"error": "Authentication required."},
            status=401,
        )

    with connection.cursor() as cursor:

        cursor.execute("""
            SELECT *
            FROM orders
            WHERE customer_id = %s
            ORDER BY order_date DESC, order_id DESC
        """, [customer.customer_id])

        orders = fetch_records(cursor)

        for order in orders:

            cursor.execute("""
                SELECT *
                FROM order_items
                WHERE order_id = %s
            """, [order["order_id"]])

            order["items"] = fetch_records(cursor)

            cursor.execute("""
                SELECT
                    payment_method,
                    payment_status,
                    amount,
                    is_simulated
                FROM payments
                WHERE order_id = %s
            """, [order["order_id"]])

            order["payments"] = fetch_records(cursor)

            cursor.execute("""
                SELECT *
                FROM shipments
                WHERE order_id = %s
            """, [order["order_id"]])

            order["shipments"] = fetch_records(cursor)

    return Response(orders)


@api_view(["GET"])
@permission_classes([AllowAny])
def tracking_api(request, order_id):

    customer = get_customer(request)

    if customer is None:
        return Response(
            {"error": "Authentication required."},
            status=401,
        )

    with connection.cursor() as cursor:

        cursor.execute("""
            SELECT
                order_id,
                order_number,
                order_status,
                payment_status,
                order_date
            FROM orders
            WHERE order_id = %s
            AND customer_id = %s
        """, [
            order_id,
            customer.customer_id,
        ])

        orders = fetch_records(cursor)

        if not orders:
            return Response(
                {"error": "Order not found."},
                status=404,
            )

        order = orders[0]

        cursor.execute("""
            SELECT *
            FROM shipments
            WHERE order_id = %s
        """, [order_id])

        shipments = fetch_records(cursor)

        for shipment in shipments:

            cursor.execute("""
                SELECT *
                FROM shipment_updates
                WHERE shipment_id = %s
                ORDER BY updated_at, update_id
            """, [shipment["shipment_id"]])

            shipment["updates"] = fetch_records(cursor)

        order["shipments"] = shipments

    return Response(order)