import logging

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import ValidationError
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect
from django.views.decorators.http import require_POST

from apps.deals.models import Deal

from .services import create_report

logger = logging.getLogger(__name__)


@login_required
@require_POST
def report(request, pk):
    deal = get_object_or_404(Deal, Q(seller=request.user) | Q(buyer=request.user), pk=pk)
    try:
        create_report(deal=deal, actor=request.user, complaint=request.POST.get("complaint", ""))
        messages.success(request, "Draf laporan dibuat. Menunggu ditinjau mediator.")
    except ValidationError as error:
        messages.error(request, error.messages[0])
    except Exception:
        logger.exception("Report draft failed")
        messages.error(request, "Draf gagal dibuat. Cek GEMINI_API_KEY dan terminal server.")
    return redirect("deals:detail", pk=deal.pk)
