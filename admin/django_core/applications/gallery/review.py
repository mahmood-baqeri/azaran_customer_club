"""Manager publication decisions and their signed score changes."""
from django.db import transaction

from applications.score.models import ScoreRule, UserScoreLog
from applications.score.services import record_score_transaction, ScoreError
from .models import Gallery, GalleryReview

CODE = UserScoreLog.TransactionCode.GALLERY_PUBLISH


def reward():
    rule = ScoreRule.objects.filter(code=CODE).first()
    if not rule or not rule.is_currently_valid():
        return 0
    return rule.default_amount


@transaction.atomic
def decide(pk, reviewer, status, reason, version, updated=None):
    item = Gallery.objects.select_for_update().get(pk=pk)
    previous = item.reviews.first()
    if version != str(previous.pk if previous else 0) or (updated and updated != item.updated_at.isoformat()):
        raise ValueError("وضعیت عکس تغییر کرده است. تصمیم جدید را بررسی کنید.")
    if status not in Gallery.Status.values or status == item.status:
        raise ValueError("وضعیت جدیدی برای عکس انتخاب کنید.")
    reason = reason.strip()
    if status == Gallery.Status.REJECTED and not reason:
        raise ValueError("برای رد عکس، علت را بنویسید.")
    if len(reason) > 2000:
        raise ValueError("توضیحات حداکثر ۲۰۰۰ کاراکتر است.")
    if status == Gallery.Status.APPROVED and item.user.deleted_at:
        raise ValueError("عضو حذف شده است.")
    if status == Gallery.Status.APPROVED and not item.photo:
        raise ValueError("عکس برای انتشار موجود نیست.")
    before = previous.points if previous else 0
    points = reward() if status == Gallery.Status.APPROVED else 0
    review = GalleryReview.objects.create(
        gallery=item, reviewer=reviewer, status=status, reason=reason, points=points
    )
    delta = points - before
    if delta:
        try:
            _, created = record_score_transaction(
                user_id=item.user_id, code=CODE, amount_override=abs(delta),
                direction="earned" if delta > 0 else "spent",
                reference_type="gallery_review", reference_id=str(review.pk),
                created_by_id=reviewer.pk, source=UserScoreLog.Source.ADMIN,
                reason=f"{review.get_status_display()} · عکس گالری شماره {item.pk}",
                extra={"gallery_id": item.pk, "previous_points": before},
            )
        except ScoreError as exc:
            raise ValueError(str(exc)) from exc
        if not created:
            raise ValueError("تراکنش قبلاً ثبت شده است.")
    item.status = status
    item.save(update_fields=["status", "updated_at"])
