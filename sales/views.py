from django.shortcuts import render

# Create your views here.
import json
import logging
from django.http import JsonResponse
from django.views.decorators.http import require_POST
from django.views.decorators.csrf import csrf_exempt
from django.contrib.auth.decorators import login_required
from django.utils.decorators import method_decorator
from django.views.decorators.http import require_GET
from django.core.paginator import Paginator
from django.shortcuts import get_object_or_404

from .models import Sale

from .services import create_sale, InsufficientStockError

logger = logging.getLogger(__name__)


@method_decorator(csrf_exempt, name="dispatch")
@require_POST
def create_sale_view(request):
    """
    POST /sales/create/
    Body (JSON):
    {
      "customer_id": 1,          # optional (can be null)
      "items": [
        {"product_id": 1, "quantity": 2},
        {"product_id": 3, "quantity": 1}
      ]
    }

    Requires authentication (session auth) — we will read request.user
    """
    # Authentication: require logged-in user
    user = request.user if request.user.is_authenticated else None
    if not user:
        return JsonResponse({"error": "authentication required"}, status=401)

    try:
        payload = json.loads(request.body.decode("utf-8"))
    except Exception:
        return JsonResponse({"error": "invalid JSON body"}, status=400)

    customer_id = payload.get("customer_id")
    items = payload.get("items")
    client_refrence = payload.get("client_reference", None)
    try:
        sale = create_sale(
            created_by=user, customer_id=customer_id, items_payload=items, client_reference= client_refrence
        )
    except InsufficientStockError as ise:
        logger.warning(f"Insufficient stock: {str(ise)}")
        return JsonResponse({"error": str(ise)}, status=409)
    except ValueError as ve:
        logger.warning("Validation error: %s", str(ve))
        return JsonResponse({"error": str(ve)}, status=400)
    except Exception as exc:
        logger.exception("Unexpected error creating sale")
        return JsonResponse({"error": "internal server error"}, status=500)

    # Build response
    items_list = []
    for it in sale.items.select_related("product").all():
        items_list.append(
            {
                "product_id": it.product_id,
                "product_name": it.product.name,
                "quantity": it.quantity,
                "line_total": float(it.line_total),
            }
        )

    resp = {
        "sale_id": sale.pk,
        "invoice_number": sale.invoice_number,
        "grand_total": float(sale.grand_total),
        "items": items_list,
    }
    return JsonResponse(resp, status=201)


@require_GET
def list_sales_view(request):
    """
    GET /api/sales/?page=&page_size=
    Staff only (admin/staff)
    """
    user = getattr(request, "user", None)
    if not user or not user.is_authenticated:
        return JsonResponse({"error": "authentication required"}, status=401)
    if not (user.is_staff or user.is_superuser):
        return JsonResponse({"error": "staff permissions required"}, status=403)

    qs = Sale.objects.all().order_by("-created_at")
    try:
        page = int(request.GET.get("page", 1))
        page_size = int(request.GET.get("page_size", 20))
    except ValueError:
        page, page_size = 1, 20

    paginator = Paginator(qs, page_size)
    page_obj = paginator.get_page(page)
    results = []
    for s in page_obj.object_list:
        results.append(
            {
                "id": s.id,
                "invoice_number": s.invoice_number,
                "grand_total": float(s.grand_total),
                "created_at": s.created_at.isoformat(),
                "created_by": s.created_by.username if s.created_by else None,
                "customer": s.customer.name if s.customer else None,
                "invoice_file": s.invoice_file.url if s.invoice_file else None,
            }
        )
    return JsonResponse(
        {
            "count": paginator.count,
            "num_pages": paginator.num_pages,
            "page": page_obj.number,
            "results": results,
        }
    )


@require_GET
def sale_detail_view(request, pk):
    """
    GET /api/sales/<pk>/
    Staff only
    """
    user = getattr(request, "user", None)
    if not user or not user.is_authenticated:
        return JsonResponse({"error": "authentication required"}, status=401)
    if not (user.is_staff or user.is_superuser):
        return JsonResponse({"error": "staff permissions required"}, status=403)

    s = get_object_or_404(Sale, pk=pk)
    items = []
    for it in s.items.select_related("product").all():
        items.append(
            {
                "product_id": it.product_id,
                "product_name": it.product.name,
                "quantity": it.quantity,
                "line_total": float(it.line_total),
            }
        )
    return JsonResponse(
        {
            "id": s.id,
            "invoice_number": s.invoice_number,
            "grand_total": float(s.grand_total),
            "created_at": s.created_at.isoformat(),
            "created_by": s.created_by.username if s.created_by else None,
            "customer": (
                {"id": s.customer.id, "name": s.customer.name} if s.customer else None
            ),
            "items": items,
            "invoice_file": s.invoice_file.url if s.invoice_file else None,
        }
    )
