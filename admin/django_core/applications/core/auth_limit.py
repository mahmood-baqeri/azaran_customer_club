from django.db import transaction
from django.utils.crypto import salted_hmac
from session_guard.engine import threshold

def limit(kind, identity, seconds, count):
    key = salted_hmac("auth.throttle",str(identity),algorithm="sha256").hexdigest()
    from session_guard.models import Counter
    with transaction.atomic():
        name = kind+":"+key
        threshold(name,seconds,count)
        return Counter.objects.get(key=name).hits > count


