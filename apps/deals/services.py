from django.core.exceptions import PermissionDenied, ValidationError
from django.db import transaction
from django.db.models import Max

from .models import Approval, ConditionRevision, Deal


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