from pathlib import Path
from django.conf import settings
from django.core import signing
from django.core.files.storage import FileSystemStorage
from django.http import FileResponse, Http404
from django.utils.http import content_disposition_header
from django.views.decorators.http import require_safe
from urllib.parse import urlencode


class ProtectedURL:
    @property
    def url(self):
        grant = signing.dumps(str(self.name),salt="club.private.file")
        return super().url+"?"+urlencode({"grant":grant})


def fields():
    from applications.user.models import JobCertificate
    from applications.support.models import SupportMessage
    from applications.factor.models import Factor
    from applications.project.models import Attachment
    return [(JobCertificate,"file"),(SupportMessage,"file"),(Factor,"photo"),(Attachment,"file")]


def configure():
    for model,name in fields():
        field = model._meta.get_field(name)
        if not issubclass(field.attr_class,ProtectedURL):
            field.attr_class = type("PrivateFile",(ProtectedURL,field.attr_class),{})


@require_safe
def media(request,path):
    root = Path(settings.MEDIA_ROOT).resolve()
    if not path or "\\" in path or ":" in path or any(x in ("",".","..") or x.endswith((" ",".")) for x in path.split("/")):
        raise Http404
    file = (root/path).resolve()
    if not file.is_relative_to(root) or not file.is_file():
        raise Http404
    grant = request.GET.get("grant")
    if grant:
        try:
            if signing.loads(grant,salt="club.private.file",max_age=900)!=path:
                raise Http404
        except signing.BadSignature:
            raise Http404
    elif path.lower().startswith(("certificates/","supports/attachments/","projects/attachments/","factors/")) or any(
        model._base_manager.filter(**{field+"__iexact":path}).exists() for model,field in fields()
    ):
        raise Http404
    response = FileResponse(file.open("rb"))
    if response["Content-Type"] not in ("image/png","image/jpeg","image/gif","image/webp","video/mp4","video/webm","application/pdf","image/x-icon"):
        response["Content-Disposition"]=content_disposition_header(True,file.name)
    response["X-Content-Type-Options"]="nosniff"
    response["Content-Security-Policy"]="sandbox; default-src 'none'"
    response["Cache-Control"]="private, no-store" if grant else "private, max-age=300"
    return response
