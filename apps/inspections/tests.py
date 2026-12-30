from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase
from django.urls import reverse

from integrations.gemini import Comparable, price_summary


class DemoTests(TestCase):
    def setUp(self):
        self.client.force_login(get_user_model().objects.create_user("seller"))

    def test_price_needs_three_comparables(self):
        items = [Comparable(title="a", price_idr=p, source_url="") for p in (100, 300, 200)]
        self.assertIsNone(price_summary(items[:2]))
        self.assertEqual(price_summary(items)["mid"], 200)

    @patch("apps.inspections.views.analyze_item")
    def test_non_image_never_reaches_gemini(self, analyze):
        fake = SimpleUploadedFile("a.jpg", b"not an image", content_type="image/jpeg")
        response = self.client.post(reverse("demo"), {"photos": fake})
        self.assertContains(response, "Gunakan foto")
        analyze.assert_not_called()
