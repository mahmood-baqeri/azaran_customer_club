from django.shortcuts import render

from applications.core.decorators import is_admin_required
from applications.core.processors import adminAccess
from ..overview import overview


@is_admin_required
def dashboard(request):
    access = adminAccess(request)["adminAccess"]
    data = overview(request.GET, access)
    return render(request, "pages/dashboard/index.html", {"data": data})
