from django.test import TestCase, Client
from django.contrib.auth import get_user_model
from products.models import Product
from customers.models import Customer
from django.urls import reverse
from decimal import Decimal

User = get_user_model()


class SaleCreationTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="tester", password="pass123")
        self.client = Client()
        self.client.force_login(self.user)

        # create products
        self.prod1 = Product.objects.create(
            name="Prod A", price=Decimal("100.00"), stock=5
        )
        self.prod2 = Product.objects.create(
            name="Prod B", price=Decimal("50.00"), stock=1
        )

        self.customer = Customer.objects.create(name="John Doe", phone="9999999999")

    def test_create_sale_success(self):
        url = reverse("sales:create_sale")
        payload = {
            "customer_id": self.customer.id,
            "items": [
                {"product_id": self.prod1.id, "quantity": 2},
                {"product_id": self.prod2.id, "quantity": 1},
            ],
        }
        response = self.client.post(url, data=payload, content_type="application/json")
        self.assertEqual(response.status_code, 201)
        data = response.json()
        self.assertIn("invoice_number", data)
        self.assertEqual(
            data["grand_total"],
            2 * float(self.prod1.price) + 1 * float(self.prod2.price),
        )

        # reload products to verify stock decreased
        self.prod1.refresh_from_db()
        self.prod2.refresh_from_db()
        self.assertEqual(self.prod1.stock, 3)
        self.assertEqual(self.prod2.stock, 0)

    def test_create_sale_insufficient_stock(self):
        url = reverse("sales:create_sale")
        payload = {
            "customer_id": self.customer.id,
            "items": [
                {"product_id": self.prod1.id, "quantity": 100},  # more than available
            ],
        }
        response = self.client.post(url, data=payload, content_type="application/json")
        self.assertEqual(response.status_code, 409)
        data = response.json()
        self.assertIn("error", data)
