import logging
import uuid
from decimal import Decimal
from django.utils import timezone
from django.db import transaction
from django.db.models import F
from django.core.cache import cache
from datetime import date

from products.models import Product
from customers.models import Customer
from .models import Sale, SaleItem
from django.contrib.auth import get_user_model

logger = logging.getLogger(__name__)
User = get_user_model()


class InsufficientStockError(Exception):
    pass


def _generate_invoice_number():
    """
    Generate a concise, unique invoice number.
    Uses date + UUID4 short segment to avoid collisions.
    Example: INV20251128-4f3a
    """
    ts = timezone.now().strftime("%Y%m%d")
    suffix = uuid.uuid4().hex[:4]
    return f"INV{ts}-{suffix}"


@transaction.atomic
def create_sale(created_by, customer_id, items_payload,client_reference=None):
    """
    Create a sale atomically.

    Params:
      - created_by: User instance (must be saved)
      - customer_id: int or None
      - items_payload: list of dicts: [{"product_id":1,"quantity":2}, ...]

    Returns:
      - sale instance (saved) with related items
    Raises:
      - ValueError for validation errors
      - InsufficientStockError if any product is short
    """

    if not created_by or not created_by.pk:
        raise ValueError("created_by must be a saved User instance.")

    if not isinstance(items_payload, (list, tuple)) or len(items_payload) == 0:
        raise ValueError("items list required and cannot be empty.")
    if client_reference:
        existing = Sale.objects.filter(client_reference=client_reference).first()
        if existing:
            return existing
    # collect product ids
    product_ids = [int(item["product_id"]) for item in items_payload]

    # Lock product rows to avoid race conditions in concurrent sales
    products_qs = Product.objects.select_for_update().filter(id__in=product_ids)
    products = {p.id: p for p in products_qs}

    # Validate all product ids exist
    missing = set(product_ids) - set(products.keys())
    if missing:
        raise ValueError(f"Products not found: {sorted(missing)}")

    # Validate quantities and availability
    # Calculate line totals and accumulate grand total
    line_records = []
    grand_total = Decimal("0.00")

    for item in items_payload:
        pid = int(item["product_id"])
        qty = int(item.get("quantity", 0))
        if qty <= 0:
            raise ValueError(f"Quantity must be > 0 for product {pid}")

        product = products[pid]
        if product.stock < qty:
            raise InsufficientStockError(
                f"Insufficient stock for product {product.id} ({product.name}). "
                f"Available={product.stock}, Requested={qty}"
            )

        line_total = (product.price or Decimal("0.00")) * qty
        grand_total += line_total
        line_records.append(
            {"product": product, "quantity": qty, "line_total": line_total}
        )

    # Create Sale
    invoice_number = _generate_invoice_number()
    customer = None
    if customer_id:
        try:
            customer = Customer.objects.get(pk=customer_id)
        except Customer.DoesNotExist:
            raise ValueError("Customer not found")

    sale = Sale.objects.create(
        created_by=created_by,
        customer=customer,
        grand_total=grand_total,
        invoice_number=invoice_number,
    )

    # Create SaleItems and decrement stock
    for rec in line_records:
        SaleItem.objects.create(
            sale=sale,
            product=rec["product"],
            quantity=rec["quantity"],
            line_total=rec["line_total"],
        )

        # Use F() update to be safe - but we have select_for_update row lock already
        Product.objects.filter(pk=rec["product"].pk).update(
            stock=F("stock") - rec["quantity"]
        )

    # Refresh sale to get any DB-triggered updates
    sale.refresh_from_db()
    logger.info("Created sale %s by user %s", sale.invoice_number, created_by.pk)


    try: 
        from .tasks import generate_invoice_pdf
        generate_invoice_pdf.delay(sale.id)
    except:
        logger.exception("Invoice generation Task trigger failed.Failed to enque.")


    sale_date = sale.created_at.date()
    cache.delete(f"reports:daily:{sale_date.isoformat()}")

    # monthly key in format YYYY-MM
    cache.delete(f"reports:monthly:{sale.created_at.strftime('%Y-%m')}")
    # low-stock caches (we keep it simple: delete a conservative set)
    # if stock changed for many products it's expensive; here we delete default threshold key and a few common thresholds
    for t in (5, 10, 20):
        cache.delete(f"reports:low_stock:{t}")
    return sale
