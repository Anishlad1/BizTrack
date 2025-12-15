import json
from django.http import JsonResponse
from django.views.decorators.http import require_http_methods
from django.views.decorators.csrf import csrf_exempt
from django.shortcuts import get_object_or_404
from django.core.paginator import Paginator

from .models import Customer


def _is_staff(user):
    return getattr(user, "is_staff", False) or getattr(user, "is_superuser", False)


@csrf_exempt
@require_http_methods(["GET"])
def list_customers(request):
    """
    GET /api/customers/?search=&page=&page_size=
    Requires authentication.
    """
    user = getattr(request, "user", None)
    if not user or not user.is_authenticated:
        return JsonResponse({"error": "authentication required"}, status=401)

    qs = Customer.objects.all().order_by("-created_at")
    q = request.GET.get("search")
    if q:
        qs = qs.filter(name__icontains=q)

    try:
        page = int(request.GET.get("page", 1))
        page_size = int(request.GET.get("page_size", 20))
    except ValueError:
        page, page_size = 1, 20

    paginator = Paginator(qs, page_size)
    page_obj = paginator.get_page(page)
    items = []
    for c in page_obj.object_list:
        items.append(
            {
                "id": c.id,
                "name": c.name,
                "email": c.email,
                "phone": c.phone,
            }
        )
    return JsonResponse(
        {
            "count": paginator.count,
            "num_pages": paginator.num_pages,
            "page": page_obj.number,
            "results": items,
        }
    )


@csrf_exempt
@require_http_methods(["POST"])
def create_customer(request):
    """
    POST /api/customers/create/
    Body: {name, email(optional), phone(optional), address(optional)}
    Staff required.
    """
    user = getattr(request, "user", None)
    if not user or not user.is_authenticated:
        return JsonResponse({"error": "authentication required"}, status=401)
    if not _is_staff(user):
        return JsonResponse({"error": "staff permissions required"}, status=403)

    try:
        payload = json.loads(request.body.decode("utf-8"))
    except Exception:
        return JsonResponse({"error": "invalid JSON"}, status=400)

    name = payload.get("name")
    email = payload.get("email")
    phone = payload.get("phone")
    address = payload.get("address", "")

    if not name:
        return JsonResponse({"error": "name required"}, status=400)

    if email:
        from django.core.validators import validate_email
        from django.core.exceptions import ValidationError

        try:
            validate_email(email)
        except ValidationError:
            return JsonResponse({"error": "invalid email"}, status=400)
        if Customer.objects.filter(email=email).exists():
            return JsonResponse({"error": "email already exists"}, status=409)

    if phone and Customer.objects.filter(phone=phone).exists():
        return JsonResponse({"error": "phone already exists"}, status=409)

    c = Customer.objects.create(name=name, email=email, phone=phone, address=address)
    return JsonResponse({"id": c.id, "name": c.name}, status=201)


@csrf_exempt
@require_http_methods(["GET", "PUT", "DELETE"])
def customer_detail(request, pk):
    user = getattr(request, "user", None)
    if not user or not user.is_authenticated:
        return JsonResponse({"error": "authentication required"}, status=401)
    if not _is_staff(user):
        return JsonResponse({"error": "staff permissions required"}, status=403)

    c = get_object_or_404(Customer, pk=pk)

    if request.method == "GET":
        return JsonResponse(
            {
                "id": c.id,
                "name": c.name,
                "email": c.email,
                "phone": c.phone,
                "address": c.address,
            }
        )

    if request.method == "PUT":
        try:
            payload = json.loads(request.body.decode("utf-8"))
        except Exception:
            return JsonResponse({"error": "invalid JSON"}, status=400)

        if "name" in payload:
            c.name = payload.get("name")
        if "email" in payload:
            from django.core.validators import validate_email
            from django.core.exceptions import ValidationError

            try:
                validate_email(payload.get("email"))
            except ValidationError:
                return JsonResponse({"error": "invalid email"}, status=400)
            # uniqueness check
            if (
                Customer.objects.filter(email=payload.get("email"))
                .exclude(pk=c.pk)
                .exists()
            ):
                return JsonResponse({"error": "email conflict"}, status=409)
            c.email = payload.get("email")
        if "phone" in payload:
            if (
                Customer.objects.filter(phone=payload.get("phone"))
                .exclude(pk=c.pk)
                .exists()
            ):
                return JsonResponse({"error": "phone conflict"}, status=409)
            c.phone = payload.get("phone")
        if "address" in payload:
            c.address = payload.get("address")
        c.save()
        return JsonResponse({"status": "ok"})
    # DELETE
    c.delete()
    return JsonResponse({"status": "deleted"})
