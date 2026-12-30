from datetime import timedelta

from django.contrib.auth import get_user_model
from django.core.exceptions import PermissionDenied, ValidationError
from django.test import TestCase
from django.utils import timezone

from .models import Deal, Invitation
from .services import accept_invitation, create_invitation


class InvitationTests(TestCase):
    def setUp(self):
        User = get_user_model()
        self.seller = User.objects.create_user("seller")
        self.buyer = User.objects.create_user("buyer")
        self.other = User.objects.create_user("other")
        self.deal = Deal.objects.create(seller=self.seller, title="Sepatu")
        self.token = create_invitation(deal=self.deal, actor=self.seller)

    def test_accept_once(self):
        deal = accept_invitation(token=self.token, actor=self.buyer)
        self.assertEqual(deal.buyer, self.buyer)
        with self.assertRaises(ValidationError):
            accept_invitation(token=self.token, actor=self.other)

    def test_expired(self):
        Invitation.objects.update(expires_at=timezone.now() - timedelta(seconds=1))
        with self.assertRaises(ValidationError):
            accept_invitation(token=self.token, actor=self.buyer)

    def test_seller_cannot_accept(self):
        with self.assertRaises(PermissionDenied):
            accept_invitation(token=self.token, actor=self.seller)

    def test_only_seller_invites(self):
        with self.assertRaises(PermissionDenied):
            create_invitation(deal=self.deal, actor=self.other)