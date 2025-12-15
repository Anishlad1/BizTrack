from django.urls import path
from .views import daily_sales_view, low_stock_view, monthly_sales_view

app_name = "reports"

urlpatterns = [
    path("daily/", daily_sales_view, name="daily_sales"),
    path("monthly/", monthly_sales_view, name="monthly_sales"),
    path("low-stock/", low_stock_view, name="low_stock"),
]