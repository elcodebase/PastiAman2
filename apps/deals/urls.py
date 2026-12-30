from django.urls import path

from . import views

app_name = "deals"

urlpatterns = [
    path("", views.deal_list, name="list"),
    path("<uuid:pk>/", views.deal_detail, name="detail"),
    path("<uuid:pk>/invite/", views.invite, name="invite"),
    path("join/<str:token>/", views.accept, name="accept"),
]