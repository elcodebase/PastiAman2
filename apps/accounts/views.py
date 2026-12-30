from django.contrib.auth import login
from django.contrib.auth.forms import UserCreationForm
from django.shortcuts import redirect, render
from django.utils.http import url_has_allowed_host_and_scheme


def register(request):
    form = UserCreationForm(request.POST or None)
    next_url = request.POST.get("next") or request.GET.get("next", "")
    if form.is_valid():
        login(request, form.save())
        safe = url_has_allowed_host_and_scheme(
            next_url, allowed_hosts={request.get_host()}, require_https=request.is_secure()
        )
        return redirect(next_url if safe else "deals:list")
    return render(request, "registration/register.html", {"form": form, "next": next_url})