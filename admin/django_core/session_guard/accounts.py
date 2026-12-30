from django.conf import settings
from django.contrib.auth import get_user_model
from django.utils.module_loading import import_string
from django.utils.timezone import now
from .models import AccountEpoch, Visit
from .engine import active


def version(uid):
    return AccountEpoch.objects.filter(account=str(uid)).values_list("generation",flat=True).first() or 0


def banned(uid):
    return active().filter(target="uid:"+str(uid)).exists()


def invalid(uid, generation):
    return banned(uid) or version(uid)!=generation


def invalidate(user):
    uid = str(user.pk)
    row,_ = AccountEpoch.objects.select_for_update().get_or_create(account=uid)
    row.generation += 1
    row.save(update_fields=["generation"])
    Visit.objects.filter(account__in=[uid,user.get_username()],ended=None).update(ended=now())
    adapter = getattr(settings,"GUARD_REVOKE",None)
    if adapter:
        import_string(adapter)(user)


def resolve_subject(subject):
    user = get_user_model()
    return user.objects.filter(**{user.USERNAME_FIELD:subject}).values_list("pk",flat=True).first()


def on_login(sender, request, user, **kwargs):
    if request is None:
        return
    from django.core.exceptions import PermissionDenied
    generation = version(user.pk)
    if banned(user.pk):
        request.session.flush()
        raise PermissionDenied
    request.session["guard_generation"] = generation
