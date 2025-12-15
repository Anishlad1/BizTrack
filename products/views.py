import json
from django.http import JsonResponse
from django.views.decorators.http import require_http_methods
from django.core.paginator import Paginator
from django.views.decorators.csrf import csrf_exempt
from django.shortcuts import get_object_or_404

from .models import Product


def _is_staff(user):
    return getattr(user, "is_staff", False) or getattr(user, "is_superuser", False)


@csrf_exempt
@require_http_methods(["GET"])
def list_products(request):
    """
    GET /api/products/?search=&category=&page=1&page_size=20
    """
    qs = Product.objects.all().order_by("-updated_at")
    q = request.GET.get("search")
    if q:
        qs = qs.filter(name__icontains=q)
    cat = request.GET.get("category")
    if cat:
        qs = qs.filter(category__iexact=cat)

    # Pagination
    try:
        page = int(request.GET.get("page", 1))
        page_size = int(request.GET.get("page_size", 20))
    except ValueError:
        page, page_size = 1, 20

    paginator = Paginator(qs, page_size)
    page_obj = paginator.get_page(page)

    items = []
    for p in page_obj.object_list:
        items.append(
            {
                "id": p.id,
                "sku": p.sku,
                "name": p.name,
                "category": p.category,
                "price": float(p.price),
                "stock": p.stock,
                "reorder_level": p.reorder_level,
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
def create_product(request):
    """
    POST /api/products/
    Body JSON: {name, price, stock, sku (optional), category (optional), reorder_level (optional)}
    Requires staff user.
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
    price = payload.get("price")
    stock = payload.get("stock", 0)
    sku = payload.get("sku")
    category = payload.get("category", "")
    reorder_level = payload.get("reorder_level", 10)

    if not name or price is None:
        return JsonResponse({"error": "name and price required"}, status=400)

    try:
        price = float(price)
        stock = int(stock)
        reorder_level = int(reorder_level)
    except ValueError:
        return JsonResponse(
            {"error": "invalid number format for price/stock/reorder_level"}, status=400
        )

    if price < 0 or stock < 0 or reorder_level < 0:
        return JsonResponse(
            {"error": "price/stock/reorder_level must be >= 0"}, status=400
        )

    # unique sku logic: if provided and duplicate -> conflict
    if sku:
        if Product.objects.filter(sku=sku).exists():
            return JsonResponse({"error": "sku already exists"}, status=409)

    p = Product.objects.create(
        name=name,
        price=price,
        stock=stock,
        sku=sku,
        category=category,
        reorder_level=reorder_level,
    )

    return JsonResponse(
        {
            "id": p.id,
            "name": p.name,
            "price": float(p.price),
            "stock": p.stock,
            "sku": p.sku,
        },
        status=201,
    )


@csrf_exempt
@require_http_methods(["GET", "PUT", "DELETE"])
def product_detail(request, pk):
    """
    Handles GET, PUT, DELETE on /api/products/<pk>/
    GET -> anyone authenticated
    PUT/DELETE -> staff only
    """
    p = get_object_or_404(Product, pk=pk)

    if request.method == "GET":
        return JsonResponse(
            {
                "id": p.id,
                "sku": p.sku,
                "name": p.name,
                "category": p.category,
                "description": p.description,
                "price": float(p.price),
                "stock": p.stock,
                "reorder_level": p.reorder_level,
            }
        )

    user = getattr(request, "user", None)
    if not user or not user.is_authenticated:
        return JsonResponse({"error": "authentication required"}, status=401)
    if not _is_staff(user):
        return JsonResponse({"error": "staff permissions required"}, status=403)

    if request.method == "PUT":
        try:
            payload = json.loads(request.body.decode("utf-8"))
        except Exception:
            return JsonResponse({"error": "invalid JSON"}, status=400)

        # update fields if present
        for field in ("name", "sku", "category", "description"):
            if field in payload:
                setattr(p, field, payload.get(field))
        if "price" in payload:
            try:
                p.price = float(payload.get("price"))
            except ValueError:
                return JsonResponse({"error": "invalid price"}, status=400)
        if "stock" in payload:
            try:
                p.stock = int(payload.get("stock"))
            except ValueError:
                return JsonResponse({"error": "invalid stock"}, status=400)
        if "reorder_level" in payload:
            try:
                p.reorder_level = int(payload.get("reorder_level"))
            except ValueError:
                return JsonResponse({"error": "invalid reorder_level"}, status=400)

        # SKU uniqueness check
        if p.sku:
            dup = Product.objects.filter(sku=p.sku).exclude(pk=p.pk).exists()
            if dup:
                return JsonResponse({"error": "sku conflict"}, status=409)

        p.save()
        return JsonResponse({"status": "ok", "id": p.id})

    # DELETE
    p.delete()
    return JsonResponse({"status": "deleted"})
