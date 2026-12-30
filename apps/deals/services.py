import hashlib
import secrets
from datetime import timedelta
from django.core.exceptions import PermissionDenied, ValidationError
from django.db import transaction
from django.db.models import Max
from django.utils import timezone

from .models import Approval, ConditionRevision, Deal, Invitation


@transaction.atomic
def create_revision(*, deal, actor, price, description, known_defects=""):
    deal = Deal.objects.select_for_update().get(pk=deal.pk)
    if actor.pk != deal.seller_id:
        raise PermissionDenied("Only the seller can create a revision.")
    last = deal.revisions.aggregate(n=Max("number"))["n"] or 0
    revision = ConditionRevision(
        deal=deal, number=last + 1, price=price,
        description=description, known_defects=known_defects,
    )
    revision.full_clean()
    revision.save()
    return revision


@transaction.atomic
def approve(*, revision, actor):
    deal = Deal.objects.select_for_update().get(pk=revision.deal_id)
    if actor.pk not in (deal.seller_id, deal.buyer_id):
        raise PermissionDenied("You are not part of this deal.")
    if deal.revisions.filter(number__gt=revision.number).exists():
        raise ValidationError("This revision is outdated.")
    approval, _ = Approval.objects.get_or_create(revision=revision, user=actor)
    return approval


def is_agreed(revision):
    deal = revision.deal
    latest = not deal.revisions.filter(number__gt=revision.number).exists()
    parties = {deal.seller_id, deal.buyer_id} - {None}
    approved = set(revision.approvals.values_list("user_id", flat=True))
    return latest and len(parties) == 2 and parties <= approved

def _hash(token):
    return hashlib.sha256(token.encode()).hexdigest()


@transaction.atomic
def create_invitation(*, deal, actor):
    deal = Deal.objects.select_for_update().get(pk=deal.pk)
    if actor.pk != deal.seller_id:
        raise PermissionDenied("Only the seller can invite a buyer.")
    if deal.buyer_id:
        raise ValidationError("This deal already has a buyer.")
    token = secrets.token_urlsafe(32)
    Invitation.objects.create(
        deal=deal, token_hash=_hash(token),
        expires_at=timezone.now() + timedelta(days=3),
    )
    return token


@transaction.atomic
def accept_invitation(*, token, actor):
    invitation = Invitation.objects.filter(token_hash=_hash(token)).first()
    if invitation is None:
        raise ValidationError("Invalid invitation.")
    deal = Deal.objects.select_for_update().get(pk=invitation.deal_id)
    invitation.refresh_from_db()
    if invitation.used_at or invitation.expires_at <= timezone.now():
        raise ValidationError("This invitation is no longer valid.")
    if actor.pk == deal.seller_id or deal.buyer_id:
        raise PermissionDenied("You cannot accept this invitation.")
    deal.buyer = actor
    deal.save(update_fields=["buyer"])
    invitation.used_at = timezone.now()
    invitation.save(update_fields=["used_at"])
    return deal