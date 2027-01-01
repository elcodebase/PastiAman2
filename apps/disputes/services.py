from django.core.exceptions import PermissionDenied, ValidationError

from apps.payments.models import Payment
from integrations.report import draft_report

from .models import Report


def build_facts(deal, complaint, author):
    """Facts come from the database, not from the model."""
    role = lambda user_id: "penjual" if user_id == deal.seller_id else "pembeli"
    revisions = [{
        "versi": r.number, "harga": str(r.price), "deskripsi": r.description,
        "cacat_disebutkan": r.known_defects, "dibuat": r.created_at.isoformat(),
        "disetujui_oleh": [role(a.user_id) for a in r.approvals.all()],
    } for r in deal.revisions.order_by("number")]
    payment = Payment.objects.filter(deal=deal).first()
    events = []
    if payment:
        events = [{"waktu": e.created_at.isoformat(), "oleh": role(e.actor_id), "aksi": e.action}
                  for e in payment.events.all()]
    return {
        "barang": deal.title,
        "revisi": revisions,
        "versi_yang_dibayar": payment.revision.number if payment else None,
        "status_pembayaran": payment.status if payment else None,
        "riwayat_pembayaran": events,
        "keluhan": {"dari": role(author.pk), "isi": complaint},
    }


def create_report(*, deal, actor, complaint):
    if actor.pk not in (deal.seller_id, deal.buyer_id):
        raise PermissionDenied("You are not part of this deal.")
    complaint = complaint.strip()[:1000]
    if not complaint:
        raise ValidationError("Tulis apa yang tidak sesuai.")
    if Report.objects.filter(deal=deal, author=actor, approved=False).exists():
        raise ValidationError("Laporanmu masih menunggu ditinjau.")
    facts = build_facts(deal, complaint, actor)
    draft = draft_report(facts)
    return Report.objects.create(
        deal=deal, author=actor, complaint=complaint, facts=facts, **draft.model_dump()
    )
