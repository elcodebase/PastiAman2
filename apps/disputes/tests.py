from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from apps.deals.models import Deal
from integrations.report import Draft

from .models import Report


@patch("apps.disputes.services.draft_report",
       return_value=Draft(summary="Ringkasan rahasia", mismatches=[], missing_evidence=[]))
class ReportTests(TestCase):
    def setUp(self):
        User = get_user_model()
        self.seller = User.objects.create_user("seller")
        self.buyer = User.objects.create_user("buyer")
        self.outsider = User.objects.create_user("outsider")
        self.deal = Deal.objects.create(seller=self.seller, buyer=self.buyer, title="Sepatu")

    def post(self, user):
        self.client.force_login(user)
        return self.client.post(reverse("report", args=[self.deal.pk]), {"complaint": "Sol lepas"})

    def test_draft_hidden_until_approved(self, draft):
        self.post(self.buyer)
        url = reverse("deals:detail", args=[self.deal.pk])
        self.assertNotContains(self.client.get(url), "Ringkasan rahasia")
        Report.objects.update(approved=True)
        self.assertContains(self.client.get(url), "Ringkasan rahasia")

    def test_outsider_rejected(self, draft):
        self.assertEqual(self.post(self.outsider).status_code, 404)
        draft.assert_not_called()
