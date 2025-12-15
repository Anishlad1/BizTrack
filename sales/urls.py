from django.urls import path
from .views import create_sale_view, list_sales_view, sale_detail_view

app_name = "sales"

urlpatterns = [
    path("create/", create_sale_view, name="create_sale"),
    path("", list_sales_view, name="list_sales"),
    path("<int:pk>/", sale_detail_view, name="sale_detail"),
]
