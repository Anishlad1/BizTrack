from django.contrib import admin
from .models import Product

# Register your models here.


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "sku",
        "name",
        "price",
        "stock",
        "reorder_level",
        "updated_at",
    )
    search_fields = ("name", "sku")
    list_filter = ("category",)
