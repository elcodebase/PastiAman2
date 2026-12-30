from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from .models import Deal


class DealViewTests(TestCase):
    def setUp(self):
        User = get_user_model()
        self.seller = User.objects.create_user("seller")
        self.buyer = User.objects.create_user("buyer")
        self.deal = Deal.objects.create(seller=self.seller, title="Sepatu")

    def test_outsider_gets_404(self):
        self.client.force_login(self.buyer)
        response = self.client.get(reverse("deals:detail", args=[self.deal.pk]))
        self.assertEqual(response.status_code, 404)

    def test_invite_then_accept(self):
        self.client.force_login(self.seller)
        response = self.client.post(reverse("deals:invite", args=[self.deal.pk]))
        link = response.context["link"]
        self.client.force_login(self.buyer)
        self.assertEqual(self.client.get(link).status_code, 200)
        self.client.post(link)
        self.deal.refresh_from_db()
        self.assertEqual(self.deal.buyer, self.buyer)

    def test_register_ignores_external_next(self):
        data = {"username": "baru", "password1": "Kata-sandi-kuat-91",
                "password2": "Kata-sandi-kuat-91", "next": "https://evil.example/"}
        response = self.client.post(reverse("register"), data)
        self.assertRedirects(response, reverse("deals:list"))