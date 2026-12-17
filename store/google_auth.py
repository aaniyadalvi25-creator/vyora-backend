import os

from google.oauth2 import id_token
from google.auth.transport import requests as google_requests
from google.auth.exceptions import GoogleAuthError

from django.contrib.auth.hashers import make_password
from django.core.validators import validate_email
from django.core.exceptions import ValidationError
from django.db import transaction, IntegrityError

from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response

from .models import Customers, GoogleIdentities, GoogleLoginChallenges
from django.utils import timezone
from .customer_auth import customer_data, create_token


@api_view(["POST"])
@permission_classes([AllowAny])
def google_login(request):

    credential = request.data.get("credential")
    client_id = os.environ.get("GOOGLE_CLIENT_ID")

    if not client_id:
        return Response(
            {"error": "Google authentication is not configured."},
            status=503,
        )

    if (
        not isinstance(credential, str)
        or not credential
        or len(credential) > 10000
    ):
        return Response(
            {"error": "Google credential is required."},
            status=400,
        )

    try:
        google_user = id_token.verify_oauth2_token(
            credential,
            google_requests.Request(),
            client_id,
        )

    except ValueError:
        return Response(
            {"error": "Invalid or expired Google credential."},
            status=401,
        )

    except GoogleAuthError:
        return Response(
            {"error": "Google authentication unavailable. Try again."},
            status=503,
        )

    nonce = google_user.get("nonce")

    if (
        not isinstance(nonce, str)
        or len(nonce) != 64
        or not nonce.isascii()
    ):
        return Response(
            {"error": "Invalid Google login challenge."},
            status=401,
        )

    now = timezone.now()

    consumed = GoogleLoginChallenges.objects.filter(
        nonce=nonce,
        expires_at__gt=now,
        used_at__isnull=True,
    ).update(used_at=now)

    if consumed != 1:
        return Response(
            {"error": "Google login expired or already used. Please try again."},
            status=401,
        )

    google_sub = google_user.get("sub")

    email = str(
        google_user.get("email") or ""
    ).strip().lower()

    if (
        not isinstance(google_sub, str)
        or not google_sub
        or len(google_sub) > 255
        or not google_sub.isascii()
        or not email
        or len(email) > 150
        or google_user.get("email_verified") is not True
    ):
        return Response(
            {"error": "A verified Google account is required."},
            status=401,
        )

    try:
        validate_email(email)
    except ValidationError:
        return Response(
            {"error": "Invalid Google email address."},
            status=400,
        )

    first_name = str(
        google_user.get("given_name") or "Google"
    ).strip()[:80] or "Google"

    last_name = str(
        google_user.get("family_name") or "User"
    ).strip()[:80] or "User"

    try:
        with transaction.atomic():

            identity = (
                GoogleIdentities.objects
                .select_related("customer")
                .filter(google_sub=google_sub)
                .first()
            )

            if identity:
                customer = identity.customer

                if customer.status != "Active":
                    return Response(
                        {"error": "This account is inactive."},
                        status=403,
                    )

            else:

                if Customers.objects.filter(
                    email__iexact=email
                ).exists():
                    return Response(
                        {
                            "error": (
                                "This email is already registered. "
                                "Please use your existing email login."
                            )
                        },
                        status=409,
                    )

                customer = Customers.objects.create(
                    first_name=first_name,
                    last_name=last_name,
                    email=email,
                    password_hash=make_password(None),
                    phone=None,
                    status="Active",
                )

                GoogleIdentities.objects.create(
                    customer=customer,
                    google_sub=google_sub,
                )

    except IntegrityError:
        return Response(
            {"error": "Account conflict. Please try signing in again."},
            status=409,
        )

    return Response({
        "message": "Google login successful.",
        "customer": customer_data(customer),
        "token": create_token(customer),
    })