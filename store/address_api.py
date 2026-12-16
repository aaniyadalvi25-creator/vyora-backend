
import re

from django.db import connection, transaction
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response

from .customer_auth import get_customer


class AddressError(Exception):
    pass


def get_addresses(cursor, customer):

    cursor.execute("""
        SELECT *
        FROM customer_addresses
        WHERE customer_id = %s
        ORDER BY is_default DESC, address_id DESC
    """, [customer.customer_id])

    columns = [col[0] for col in cursor.description]
    rows = [
        dict(zip(columns, row))
        for row in cursor.fetchall()
    ]

    return [
        {
            "address_id": row["address_id"],
            "full_name": row["full_name"],
            "mobile": row["phone"],
            "email": customer.email,
            "house_no": row["address_line1"],
            "street": row["address_line2"] or "",
            "landmark": row["landmark"] or "",
            "city": row["city"],
            "state": row["state"],
            "pincode": row["postal_code"],
            "country": row["country"],
            "address_type": row["address_type"],
            "is_default": bool(row["is_default"])
        }
        for row in rows
    ]


def validate_address(data):

    fields = [
        "full_name",
        "mobile",
        "house_no",
        "street",
        "landmark",
        "city",
        "state",
        "pincode"
    ]

    values = {
        field: str(data.get(field) or "").strip()
        for field in fields
    }

    required = [
        "full_name",
        "mobile",
        "house_no",
        "city",
        "state",
        "pincode"
    ]

    for field in required:
        if not values[field]:
            raise AddressError(
                field.replace("_", " ").title()
                + " is required."
            )

    if not re.fullmatch(r"[0-9]{6}", values["pincode"]):
        raise AddressError("Enter a valid 6-digit PIN code.")

    phone = re.sub(r"[\s+()-]", "", values["mobile"])

    if not re.fullmatch(r"[0-9]{10,13}", phone):
        raise AddressError("Enter a valid phone number.")

    limits = {
        "full_name": 150,
        "mobile": 20,
        "house_no": 255,
        "street": 255,
        "landmark": 100,
        "city": 100,
        "state": 100
    }

    for field, limit in limits.items():
        if len(values[field]) > limit:
            raise AddressError(
                field.replace("_", " ").title()
                + " is too long."
            )

    values["address_type"] = str(
        data.get("address_type") or "Home"
    )

    if values["address_type"] not in (
        "Home", "Office", "Work", "Other"
    ):
        raise AddressError("Invalid address type.")

    values["is_default"] = (
        data.get("is_default") is True
    )

    return values


@api_view(["GET", "POST", "PATCH", "DELETE"])
@permission_classes([AllowAny])
def addresses_api(request, address_id=None):

    customer = get_customer(request)

    if customer is None:
        return Response(
            {"error": "Authentication required."},
            status=401
        )

    customer_id = customer.customer_id

    try:
        with transaction.atomic():
            with connection.cursor() as cursor:

                cursor.execute("""
                    SELECT customer_id
                    FROM customers
                    WHERE customer_id = %s
                    FOR UPDATE
                """, [customer_id])

                if request.method == "GET":
                    return Response(
                        get_addresses(cursor, customer)
                    )

                if request.method in ("PATCH", "DELETE"):

                    cursor.execute("""
                        SELECT address_id
                        FROM customer_addresses
                        WHERE address_id = %s
                        AND customer_id = %s
                        FOR UPDATE
                    """, [address_id, customer_id])

                    if not cursor.fetchone():
                        return Response(
                            {"error": "Address not found."},
                            status=404
                        )

                if request.method == "DELETE":

                    cursor.execute("""
                        DELETE FROM customer_addresses
                        WHERE address_id = %s
                        AND customer_id = %s
                    """, [address_id, customer_id])

                elif (
                    request.method == "PATCH"
                    and request.data.get("set_default") is True
                ):

                    cursor.execute("""
                        UPDATE customer_addresses
                        SET is_default = 0
                        WHERE customer_id = %s
                    """, [customer_id])

                    cursor.execute("""
                        UPDATE customer_addresses
                        SET is_default = 1
                        WHERE address_id = %s
                        AND customer_id = %s
                    """, [address_id, customer_id])

                else:

                    data = validate_address(request.data)

                    if data["is_default"]:
                        cursor.execute("""
                            UPDATE customer_addresses
                            SET is_default = 0
                            WHERE customer_id = %s
                        """, [customer_id])

                    params = [
                        data["full_name"],
                        data["mobile"],
                        data["house_no"],
                        data["street"] or None,
                        data["landmark"] or None,
                        data["city"],
                        data["state"],
                        data["pincode"],
                        data["address_type"],
                        data["is_default"]
                    ]

                    if request.method == "POST":

                        cursor.execute("""
                            INSERT INTO customer_addresses
                            (
                                full_name,
                                phone,
                                address_line1,
                                address_line2,
                                landmark,
                                city,
                                state,
                                postal_code,
                                address_type,
                                is_default,
                                customer_id
                            )
                            VALUES (
                                %s,%s,%s,%s,%s,%s,
                                %s,%s,%s,%s,%s
                            )
                        """, params + [customer_id])

                        address_id = cursor.lastrowid

                    else:

                        cursor.execute("""
                            UPDATE customer_addresses
                            SET full_name = %s,
                                phone = %s,
                                address_line1 = %s,
                                address_line2 = %s,
                                landmark = %s,
                                city = %s,
                                state = %s,
                                postal_code = %s,
                                address_type = %s,
                                is_default = %s
                            WHERE address_id = %s
                            AND customer_id = %s
                        """, params + [
                            address_id, customer_id
                        ])

                cursor.execute("""
                    SELECT address_id
                    FROM customer_addresses
                    WHERE customer_id = %s
                    AND is_default = 1
                """, [customer_id])

                if not cursor.fetchone():

                    cursor.execute("""
                        UPDATE customer_addresses
                        SET is_default = 1
                        WHERE customer_id = %s
                        ORDER BY address_id
                        LIMIT 1
                    """, [customer_id])

                return Response({
                    "message": "Address updated successfully.",
                    "address_id": address_id,
                    "addresses": get_addresses(cursor, customer)
                })

    except AddressError as error:
        return Response(
            {"error": str(error)},
            status=400
        )
