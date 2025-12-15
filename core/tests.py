from django.test import TestCase, Client
from django.contrib.auth import get_user_model
from django.urls import reverse
import json

User = get_user_model()


class JWTAuthTests(TestCase):
    def setUp(self):
        self.username = "testuser"
        self.password = "pass1234"
        self.user = User.objects.create_user(
            username=self.username, password=self.password
        )
        self.client = Client()

    def test_token_obtain_success(self):
        url = reverse("token_obtain")
        data = {"username": self.username, "password": self.password}
        resp = self.client.post(
            url, data=json.dumps(data), content_type="application/json"
        )
        self.assertEqual(resp.status_code, 200)
        body = resp.json()
        self.assertIn("access", body)
        self.assertIsInstance(body["access"], str)
        self.assertTrue(len(body["access"]) > 0)

    def test_token_obtain_invalid_credentials(self):
        url = reverse("token_obtain")
        data = {"username": self.username, "password": "wrong"}
        resp = self.client.post(
            url, data=json.dumps(data), content_type="application/json"
        )
        self.assertEqual(resp.status_code, 401)
        body = resp.json()
        self.assertIn("error", body)
