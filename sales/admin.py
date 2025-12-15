from django.contrib import admin

from .models import Sale, SaleItem


class SaleItemInline(admin.TabularInline):
    model = SaleItem
    extra = 0
    readonly_fields = ("line_total",)


@admin.register(Sale)
class SaleAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "invoice_number",
        "created_by",
        "customer",
        "grand_total",
        "created_at",
    )
    inlines = [SaleItemInline]
    search_fields = ("invoice_number",)
