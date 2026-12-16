from django.contrib.auth.hashers import (
    make_password,
    check_password,
)
from django.core import signing
from django.core.validators import validate_email
from django.core.exceptions import ValidationError
from django.db import IntegrityError

from rest_framework.decorators import (
    api_view,
    permission_classes,
)
from rest_framework.permissions import AllowAny
from rest_framework.response import Response

from .models import Customers


TOKEN_SALT = "vyora.customer.authentication"
TOKEN_AGE = 60 * 60 * 24 * 7


def customer_data(customer):
    return {
        "customer_id": customer.customer_id,
        "first_name": customer.first_name,
        "last_name": customer.last_name,
        "email": customer.email,
        "phone": customer.phone,
    }


def create_token(customer):
    return signing.dumps(
        {"customer_id": customer.customer_id},
        salt=TOKEN_SALT,
    )


def get_customer(request):
    header = request.headers.get("Authorization", "")

    if not header.startswith("Bearer "):
        return None

    token = header[7:].strip()

    try:
        data = signing.loads(
            token,
            salt=TOKEN_SALT,
            max_age=TOKEN_AGE,
        )

        return Customers.objects.get(
            customer_id=data["customer_id"],
            status="Active",
        )

    except (
        signing.BadSignature,
        Customers.DoesNotExist,
        KeyError,
    ):
        return None


@api_view(["POST"])
@permission_classes([AllowAny])
def register(request):
    first_name = str(
        request.data.get("first_name") or ""
    ).strip()

    last_name = str(
        request.data.get("last_name") or ""
    ).strip()

    email = str(
        request.data.get("email") or ""
    ).strip().lower()

    password = request.data.get("password")
    phone = str(
        request.data.get("phone") or ""
    ).strip()

    if not first_name or not last_name or not email:
        return Response(
            {"error": "Name and email are required."},
            status=400,
        )

    if (
        len(first_name) > 80
        or len(last_name) > 80
        or len(email) > 150
        or len(phone) > 20
    ):
        return Response(
            {"error": "Input exceeds allowed length."},
            status=400,
        )

    try:
        validate_email(email)
    except ValidationError:
        return Response(
            {"error": "Enter a valid email address."},
            status=400,
        )

    if (
        not isinstance(password, str)
        or len(password) < 8
        or len(password) > 128
    ):
        return Response(
            {"error": "Password must contain 8–128 characters."},
            status=400,
        )

    if Customers.objects.filter(
        email__iexact=email
    ).exists():
        return Response(
            {"error": "Email is already registered."},
            status=409,
        )

    try:
        customer = Customers.objects.create(
            first_name=first_name,
            last_name=last_name,
            email=email,
            password_hash=make_password(password),
            phone=phone or None,
            status="Active",
        )

    except IntegrityError:
        return Response(
            {"error": "Unable to create account."},
            status=409,
        )

    return Response(
        {
            "message": "Registration successful.",
            "customer": customer_data(customer),
            "token": create_token(customer),
        },
        status=201,
    )


@api_view(["POST"])
@permission_classes([AllowAny])
def login(request):
    email = str(
        request.data.get("email") or ""
    ).strip().lower()

    password = request.data.get("password")

    if not isinstance(password, str):
        return Response(
            {"error": "Invalid email or password."},
            status=401,
        )

    customer = Customers.objects.filter(
        email__iexact=email,
        status="Active",
    ).first()

    if not customer or not check_password(
        password, customer.password_hash
    ):
        return Response(
            {"error": "Invalid email or password."},
            status=401,
        )

    return Response({
        "message": "Login successful.",
        "customer": customer_data(customer),
        "token": create_token(customer),
    })


@api_view(["GET"])
@permission_classes([AllowAny])
def profile(request):
    customer = get_customer(request)

    if customer is None:
        return Response(
            {"error": "Authentication required."},
            status=401,
        )

    return Response(customer_data(customer))