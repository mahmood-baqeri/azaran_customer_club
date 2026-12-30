from django.utils.timezone import now
from .models import RefreshToken,VerificationCode


def revoke(user):
    RefreshToken.objects.filter(user=user,revoked_at=None).update(revoked_at=now())
    if user.mobile:
        VerificationCode.objects.filter(identifier=user.mobile,is_used=False).update(is_used=True)
