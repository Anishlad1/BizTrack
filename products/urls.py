from django.urls import path
from . import views

app_name = "products"

urlpatterns = [
    path("", views.list_products, name="list_products"),  # /api/products/2
    path("", views.create_product, name="create_product"),  # POST on same URL
    path("<int:pk>/", views.product_detail, name="product_detail"),
]
