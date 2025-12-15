from django.db import models
from products.models import Product
from customers.models import Customer
from django.conf import settings

# Create your models here.
# redis-server

class Sale(models.Model):
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    customer = models.ForeignKey(
        Customer, on_delete=models.PROTECT, null=True, blank=True
    )
    created_at = models.DateTimeField(auto_now_add=True)
    grand_total = models.DecimalField(max_digits=14, decimal_places=2, default=0)
    invoice_number = models.CharField(max_length=64, unique=True)

    client_reference = models.CharField(max_length=128, unique=True, null=True, blank=True)
    invoice_file = models.FileField(upload_to="invoices/", null=True, blank=True)

    def __str__(self):
        return f"Sale {self.invoice_number} - {self.grand_total}"


class SaleItem(models.Model):
    sale = models.ForeignKey(Sale, related_name="items", on_delete=models.CASCADE)
    product = models.ForeignKey(Product, on_delete=models.PROTECT)
    quantity = models.PositiveIntegerField()
    line_total = models.DecimalField(max_digits=14, decimal_places=2)

    class Meta:
        indexes = [models.Index(fields=["product"]), models.Index(fields=["sale"])]
