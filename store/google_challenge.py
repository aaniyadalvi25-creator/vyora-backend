import secrets
from datetime import timedelta

from django.utils import timezone
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response

from .models import GoogleLoginChallenges


@api_view(["POST"])
@permission_classes([AllowAny])
def google_challenge(request):
    now = timezone.now()

    GoogleLoginChallenges.objects.filter(
        expires_at__lte=now
    ).delete()

    nonce = secrets.token_hex(32)

    GoogleLoginChallenges.objects.create(
        nonce=nonce,
        created_at=now,
        expires_at=now + timedelta(minutes=5),
    )

    response = Response({"nonce": nonce})
    response["Cache-Control"] = "no-store"
    return response
