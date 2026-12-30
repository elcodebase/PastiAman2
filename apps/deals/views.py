from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied, ValidationError
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views.decorators.http import require_POST

from .forms import DealForm
from .models import Deal
from .services import accept_invitation, create_invitation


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


@login_required
def deal_detail(request, pk):
    deal = get_object_or_404(_my_deals(request.user), pk=pk)
    return render(request, "deals/detail.html", {"deal": deal})


@login_required
@require_POST
def invite(request, pk):
    deal = get_object_or_404(Deal, pk=pk, seller=request.user)
    try:
        token = create_invitation(deal=deal, actor=request.user)
    except ValidationError as error:
        return render(request, "deals/detail.html", {"deal": deal, "error": error.messages[0]}, status=400)
    link = request.build_absolute_uri(reverse("deals:accept", args=[token]))
    return render(request, "deals/detail.html", {"deal": deal, "link": link})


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