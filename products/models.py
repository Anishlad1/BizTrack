from django.db import models

# Create your models here.


class Product(models.Model):

    sku = models.CharField(max_length=64, unique=True, null=True, blank=True)
    name = models.CharField(max_length=200)
    category = models.CharField(max_length=100, blank=True)
    description = models.TextField(blank=True)
    price = models.DecimalField(max_digits=12, decimal_places=2)
    stock = models.PositiveIntegerField(default=0)
    reorder_level = models.PositiveIntegerField(default=10)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-updated_at"]

        indexes = [models.Index(fields=["name"]), models.Index(fields=["sku"])]

    # __repr__
    def __str__(self):
        return f"{self.name} ({self.sku or 'no-sku'})"
