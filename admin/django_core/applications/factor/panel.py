from django.db import transaction
from django.shortcuts import get_object_or_404

from applications.core.review_panel import normalize, selected_owner, validate_upload
from .clean_data import factor__clean__data
from .models import Factor
from .repositories import factor__store
from .services import FactorError


@transaction.atomic
def save_factor(request, item):
    values = normalize(request.POST, "invoice_issue_at")
    if not values.get("amount"):
        raise FactorError("مبلغ فاکتور را وارد کنید.")
    if item:
        item = get_object_or_404(Factor.objects.select_for_update(), pk=item.pk, status="pending")
        owner = item.user
    else:
        owner = selected_owner(values, False)
        if not owner:
            raise FactorError("فروشنده فعال را انتخاب کنید.")
    if "photo" in request.FILES:
        validate_upload(request.FILES["photo"], pdf=True)
    clean, errors = factor__clean__data(values, request.FILES, current_factor=item)
    if errors:
        raise FactorError("، ".join(errors))
    return factor__store(request, clean, user=owner, item=item)
