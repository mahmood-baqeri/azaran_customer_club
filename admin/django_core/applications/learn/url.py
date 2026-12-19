# Path: applications/learn/url.py

# applications/learn/url.py

from django.urls import path

from . import views
from .views import video_views

app_name = "app_learn"

urlpatterns = [
    path("categories/", video_views.category_index, name="category_index"),
    path("categories/create/", video_views.category_edit, name="category_create"),
    path("categories/<int:id>/update/", video_views.category_edit, name="category_update"),

    # List
    path("learn/", video_views.learn_index, name="learn_index"),
    path("learn/export/", views.learn_export, name="learn_export"),

    # CRUD
    path("learn/create/", video_views.learn_create, name="learn_create"),
    path("learn/<int:id>/", video_views.learn_detail, name="learn_detail"),
    path("learn/<int:id>/update/", video_views.learn_update, name="learn_update"),
    path("learn/<int:id>/delete/", views.learn_delete, name="learn_delete"),

    # Action
    path("learn/<int:id>/toggle-active/", views.learn_toggle_active, name="learn_toggle_active"),
]