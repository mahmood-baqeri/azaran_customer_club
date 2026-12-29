from django.urls import path

from . import views

app_name = "app_challenge"

urlpatterns = [
    path("", views.index, name="index"),
    path("create/", views.edit, name="create"),
    path("<int:pk>/bank-action/", views.bank_item_action, name="bank_item_action"),
    path("<int:pk>/edit/", views.edit, name="edit"),
    path("<int:pk>/cycle/", views.cycle, name="cycle"),
    path("<int:pk>/bulk/", views.bulk, name="bulk"),
    path("reward/", views.reward, name="reward"),
    path("attempts/", views.attempts, name="attempts"),
]
