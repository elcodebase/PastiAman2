from django.contrib.auth import get_user_model
from django.core.exceptions import PermissionDenied, ValidationError
from django.test import TestCase

from .models import Deal
from .services import approve, create_revision, is_agreed


class RevisionTests(TestCase):
    def setUp(self):
        User = get_user_model()
        self.seller = User.objects.create_user("seller")
        self.buyer = User.objects.create_user("buyer")
        self.outsider = User.objects.create_user("outsider")
        self.deal = Deal.objects.create(seller=self.seller, buyer=self.buyer, title="Sepatu")

    def revise(self, price="100000"):
        return create_revision(deal=self.deal, actor=self.seller, price=price, description="Bekas")

    def test_both_approvals_needed(self):
        revision = self.revise()
        approve(revision=revision, actor=self.seller)
        self.assertFalse(is_agreed(revision))
        approve(revision=revision, actor=self.buyer)
        self.assertTrue(is_agreed(revision))

    def test_new_revision_invalidates_old(self):
        old = self.revise()
        approve(revision=old, actor=self.seller)
        approve(revision=old, actor=self.buyer)
        self.revise("90000")
        self.assertFalse(is_agreed(old))
        with self.assertRaises(ValidationError):
            approve(revision=old, actor=self.buyer)

    def test_outsider_rejected(self):
        with self.assertRaises(PermissionDenied):
            approve(revision=self.revise(), actor=self.outsider)
