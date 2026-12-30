from django.conf import settings
from django.http import JsonResponse
from .engine import Guard, address, fingerprint

class AccountGate:
    def __init__(self,get_response):
        self.get_response = get_response

    def __call__(self,request):
        from django.contrib.auth import SESSION_KEY
        from .accounts import invalid
        uid = request.session.get(SESSION_KEY)
        if uid and invalid(uid, request.session.get("guard_generation",0)):
            request.session.flush()
            return JsonResponse(DENIED,status=403)
        return self.get_response(request)


DENIED = {"error_code":"SESSION_REVOKED","status":"Error","message":"دسترسی این نشست یا آدرس مسدود شده است."}


class SessionGate:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        meta = request.META
        guard = request.session_guard = Guard(address(meta.get("REMOTE_ADDR") or "127.0.0.1",
            meta.get("HTTP_X_FORWARDED_FOR","")),meta.get("HTTP_USER_AGENT",""))
        raw = request.COOKIES.get(settings.SESSION_COOKIE_NAME)
        key = fingerprint("django",raw) if raw else None
        if guard.blocked([key] if key else []):
            response = JsonResponse(DENIED,status=403)
            if key:
                response.delete_cookie(settings.SESSION_COOKIE_NAME,path=settings.SESSION_COOKIE_PATH,domain=settings.SESSION_COOKIE_DOMAIN)
            return response
        if request.path.startswith(tuple(x for x in (settings.STATIC_URL,settings.MEDIA_URL) if x and x!="/")):
            return self.get_response(request)
        guard.count()
        response = self.get_response(request)
        user = getattr(request,"user",None)
        session = getattr(request,"session",None)
        current = getattr(session,"session_key",None)
        if current and user and user.is_authenticated:
            guard.touch("Django",fingerprint("django",current),str(user.pk))
        elif current and session.accessed:
            guard.touch("Django",fingerprint("django",current))
        elif key and not current:
            from .models import Visit
            guard.visit = Visit.objects.filter(key=key).first()
        failed = request.method=="POST" and request.path in getattr(settings,"GUARD_LOGIN_PATHS",()) and not (
            user and user.is_authenticated)
        guard.finish(response.status_code,failed,bool(key and not current and session is not None))
        return response
