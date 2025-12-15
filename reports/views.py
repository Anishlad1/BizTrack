from django.http import JsonResponse
from django.views.decorators.http import require_GET
from django.db.models import Sum, Count
from django.utils.dateparse import parse_date
from django.core.cache import cache
from django.utils import timezone
from sales.models import Sale
from products.models import Product

CACHE_TTL_SHORT = 60 * 2   # 2 minutes for demo
CACHE_TTL_MED = 60 * 60    # 1 hour for monthly
CACHE_TTL_LONG = 60 * 60 * 24  # 24 hours for low-stock (adjustable)


def _cache_key_daily(d):
    return f"reports:daily:{d.isoformat()}"


def _cache_key_monthly(year_month):
    return f"reports:monthly:{year_month}"


def _cache_key_low_stock(threshold):
    return f"reports:low_stock:{threshold}"


@require_GET
def daily_sales_view(request):
    """
    GET /api/reports/daily/?date=YYYY-MM-DD
    Returns: { date, total_revenue, sales_count, top_products: [{product_id, name, qty_sold}] }
    """
    date_str = request.GET.get("date")
    if date_str:
        d = parse_date(date_str)
        if d is None:
            return JsonResponse({"error": "invalid date"}, status=400)
    else:
        d = timezone.localdate()

    key = _cache_key_daily(d)
    cached = cache.get(key)
    if cached is not None:
        return JsonResponse(cached)

    # aggregate totals and top products
    qs = Sale.objects.filter(created_at__date=d)
    total = qs.aggregate(total=Sum("grand_total"))["total"] or 0
    count = qs.aggregate(c=Count("id"))["c"] or 0

    # top products by quantity sold
    # We need to go through SaleItem to aggregate; use ORM joins
    from sales.models import SaleItem
    top_qs = (
        SaleItem.objects.filter(sale__created_at__date=d)
        .values("product_id", "product__name")
        .annotate(qty_sold=Sum("quantity"))
        .order_by("-qty_sold")[:10]
    )
    top_products = [
        {"product_id": r["product_id"], "name": r["product__name"], "qty_sold": int(r["qty_sold"])}
        for r in top_qs
    ]

    resp = {
        "date": str(d),
        "total_revenue": float(total),
        "sales_count": int(count),
        "top_products": top_products,
    }
    # cache short time
    cache.set(key, resp, timeout=CACHE_TTL_SHORT)
    return JsonResponse(resp)


@require_GET
def monthly_sales_view(request):
    """
    GET /api/reports/monthly/?month=YYYY-MM
    Returns: { month, total_revenue, daily_breakdown: [{day, revenue, sales_count}] }
    """
    month = request.GET.get("month")
    if not month:
        # default to current month
        now = timezone.now()
        month = now.strftime("%Y-%m")

    key = _cache_key_monthly(month)
    cached = cache.get(key)
    if cached is not None:
        return JsonResponse(cached)

    try:
        year, mon = month.split("-")
        year = int(year); mon = int(mon)
    except Exception:
        return JsonResponse({"error": "invalid month format, expected YYYY-MM"}, status=400)

    # filter by year & month
    qs = Sale.objects.filter(created_at__year=year, created_at__month=mon)
    total = qs.aggregate(total=Sum("grand_total"))["total"] or 0

    # daily breakdown
    from django.db.models.functions import TruncDate
    daily_qs = (
        qs.annotate(day=TruncDate("created_at"))
        .values("day")
        .annotate(day_revenue=Sum("grand_total"), day_count=Count("id"))
        .order_by("day")
    )
    breakdown = [
        {"day": str(r["day"]), "revenue": float(r["day_revenue"] or 0), "sales_count": int(r["day_count"])}
        for r in daily_qs
    ]

    resp = {"month": month, "total_revenue": float(total), "daily_breakdown": breakdown}
    cache.set(key, resp, timeout=CACHE_TTL_MED)
    return JsonResponse(resp)


@require_GET
def low_stock_view(request):
    """
    GET /api/reports/low-stock/?threshold=10
    Returns products with stock <= threshold
    """
    try:
        threshold = int(request.GET.get("threshold", 10))
    except (ValueError, TypeError):
        threshold = 10

    key = _cache_key_low_stock(threshold)
    cached = cache.get(key)
    if cached is not None:
        return JsonResponse(cached)

    qs = Product.objects.filter(stock__lte=threshold).values("id", "name", "stock", "reorder_level")
    items = list(qs)
    resp = {"threshold": threshold, "items": items}
    cache.set(key, resp, timeout=CACHE_TTL_LONG)
    return JsonResponse(resp)