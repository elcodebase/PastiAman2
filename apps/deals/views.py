from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied, ValidationError
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views.decorators.http import require_POST

from apps.inspections.services import run_agent
from apps.payments.models import Payment

from .forms import DealForm, RevisionForm
from .models import Deal
from .services import accept_invitation, approve, create_invitation, create_revision, is_agreed


def _my_deals(user):
    return Deal.objects.filter(Q(seller=user) | Q(buyer=user))


@login_required
def deal_list(request):
    form = DealForm(request.POST or None)
    if form.is_valid():
        form.instance.seller = request.user
        return redirect("deals:detail", pk=form.save().pk)
    deals = _my_deals(request.user).order_by("-created_at")
    return render(request, "deals/list.html", {"form": form, "deals": deals})


def _render_detail(request, deal, status=200, **extra):
    revision = deal.revisions.order_by("-number").first()
    context = {
        "deal": deal,
        "revision": revision,
        "reports": deal.reports.filter(approved=True),
        "payment": Payment.objects.filter(deal=deal).first(),
        "agreed": revision is not None and is_agreed(revision),
        "approved": revision is not None and revision.approvals.filter(user=request.user).exists(),
        **extra,
    }
    return render(request, "deals/detail.html", context, status=status)


@login_required
def deal_detail(request, pk):
    deal = get_object_or_404(_my_deals(request.user), pk=pk)
    return _render_detail(request, deal)


def _draft_from(result):
    """Turn agent output into form defaults. The seller still has to save."""
    report = result["report"]
    draft = {"description": report.item_name, "known_defects": "\n".join(report.visible_defects)}
    if result["price"]:
        draft["price"] = result["price"]["mid"]
    return draft


@login_required
def revise(request, pk):
    deal = get_object_or_404(Deal, pk=pk, seller=request.user)
    if Payment.objects.filter(deal=deal).exists():
        return redirect("deals:detail", pk=deal.pk)
    last = deal.revisions.order_by("-number").first()
    initial = {}
    if last:
        initial = {name: getattr(last, name) for name in RevisionForm.Meta.fields}
    agent = {}
    if request.method == "POST" and "analyze" in request.POST:
        agent = run_agent(request.FILES.getlist("photos"), f"Barang: {deal.title}")
        if "report" in agent:
            initial.update(_draft_from(agent))
        form = RevisionForm(initial=initial)
    else:
        form = RevisionForm(request.POST or None, initial=initial)
        if form.is_valid():
            create_revision(deal=deal, actor=request.user, **form.cleaned_data)
            return redirect("deals:detail", pk=deal.pk)
    return render(request, "deals/revise.html", {"deal": deal, "form": form, **agent})


@login_required
@require_POST
def approve_revision(request, pk, number):
    deal = get_object_or_404(_my_deals(request.user), pk=pk)
    revision = get_object_or_404(deal.revisions, number=number)
    try:
        approve(revision=revision, actor=request.user)
    except ValidationError:
        error = "Kondisi sudah diperbarui. Periksa versi terbaru."
        return _render_detail(request, deal, status=400, error=error)
    return redirect("deals:detail", pk=deal.pk)


@login_required
@require_POST
def invite(request, pk):
    deal = get_object_or_404(Deal, pk=pk, seller=request.user)
    try:
        token = create_invitation(deal=deal, actor=request.user)
    except ValidationError as error:
        return _render_detail(request, deal, status=400, error=error.messages[0])
    link = request.build_absolute_uri(reverse("deals:accept", args=[token]))
    return _render_detail(request, deal, link=link)


@login_required
def accept(request, token):
    error = None
    if request.method == "POST":
        try:
            deal = accept_invitation(token=token, actor=request.user)
            return redirect("deals:detail", pk=deal.pk)
        except (ValidationError, PermissionDenied):
            error = "Undangan tidak dapat digunakan."
    return render(request, "deals/accept.html", {"error": error}, status=400 if error else 200)