import json
from decimal import Decimal, ROUND_HALF_UP
from django.utils import timezone


class CouponError(Exception):
    pass


def calculate_coupon(
    cursor,
    code,
    customer_id,
    subtotal,
    shipping_charge,
    items,
):
    code = str(code or "").strip().upper()

    result = {
        "coupon_id": None,
        "discount_amount": Decimal("0.00"),
        "shipping_discount": Decimal("0.00"),
    }

    if not code:
        return result

    cursor.execute("""
        SELECT *
        FROM coupons
        WHERE coupon_code = %s
        FOR UPDATE
    """, [code])

    row = cursor.fetchone()

    if not row:
        raise CouponError("Invalid coupon code.")

    columns = [col[0] for col in cursor.description]
    coupon = dict(zip(columns, row))

    if not coupon["is_active"]:
        raise CouponError("This coupon is inactive.")

    now = timezone.localtime().replace(tzinfo=None)

    if coupon["valid_from"] and now < coupon["valid_from"]:
        raise CouponError("This coupon is not yet available.")

    if coupon["valid_until"] and now > coupon["valid_until"]:
        raise CouponError("This coupon has expired.")

    if (
        coupon["usage_limit"] is not None
        and coupon["used_count"] >= coupon["usage_limit"]
    ):
        raise CouponError("Coupon usage limit reached.")

    if subtotal < coupon["minimum_order_amount"]:
        raise CouponError(
            f"Minimum purchase is ₹{coupon['minimum_order_amount']}."
        )

    if coupon["first_order_only"]:
        cursor.execute("""
            SELECT COUNT(*)
            FROM orders
            WHERE customer_id = %s
        """, [customer_id])

        if cursor.fetchone()[0] > 0:
            raise CouponError(
                "This coupon is valid only on your first order."
            )

    eligible_subtotal = subtotal
    categories = coupon["eligible_categories"]

    if isinstance(categories, (str, bytes)):
        categories = json.loads(categories)

    if categories:
        eligible_subtotal = Decimal("0.00")

        for item in items:
            if item["category_slug"] in categories:
                eligible_subtotal += (
                    item["unit_price"] * item["quantity"]
                )

        if eligible_subtotal <= 0:
            raise CouponError(
                "No eligible products for this coupon."
            )

    discount_type = coupon["discount_type"]

    if discount_type == "Shipping":
        result["shipping_discount"] = shipping_charge

    elif discount_type == "Percentage":
        discount = (
            eligible_subtotal
            * coupon["discount_value"]
            / Decimal("100")
        ).quantize(
            Decimal("1"),
            rounding=ROUND_HALF_UP,
        )

        if coupon["maximum_discount"] is not None:
            discount = min(
                discount,
                coupon["maximum_discount"],
            )

        result["discount_amount"] = min(
            discount, eligible_subtotal
        )

    elif discount_type == "Fixed":
        result["discount_amount"] = min(
            coupon["discount_value"],
            eligible_subtotal,
        )

    else:
        raise CouponError("Unsupported coupon type.")

    result["coupon_id"] = coupon["coupon_id"]

    return result