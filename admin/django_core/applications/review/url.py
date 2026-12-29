# Path: applications/review/url.py

# applications/review/url.py

from django.urls import path

from . import views

app_name = "app_review"

from .views import topics, panel

urlpatterns = [
    path("reports/", panel.reports, name="reports"),
    path("settings/", panel.schedule, name="schedule"),
    path("topics/<int:id>/move/", panel.move, name="move"),
    path("topics/<int:id>/preview/", panel.preview, name="preview"),
    path("topics/", panel.index, name="topic_index"),
    path("topics/create/", topics.topic_edit, name="topic_create"),
    path("topics/<int:id>/", topics.topic_edit, name="topic_edit"),
    path("topics/<int:topic_id>/questions/create/", topics.question_edit, name="question_topic_create"),
    path("topics/<int:topic_id>/questions/<int:id>/", topics.question_edit, name="question_topic_edit"),
    path("topics/<int:topic_id>/questions/<int:id>/switch/", topics.question_switch, name="question_topic_switch"),
    path("answers/<int:id>/note/", topics.answer_note, name="answer_note"),
    # Questions
    path("questions/", views.question_index, name="question_index"),
    path("questions/export/", views.question_export, name="question_export"),
    path("questions/create/", topics.legacy_create, name="question_create"),
    path("questions/<int:id>/", views.question_detail, name="question_detail"),
    path("questions/<int:id>/update/", topics.legacy_update, name="question_update"),
    path("questions/<int:id>/delete/", views.question_delete, name="question_delete"),
    path("questions/<int:id>/toggle-active/", views.question_toggle_active, name="question_toggle_active"),

    # Answers
    path("answers/", views.answer_index, name="answer_index"),
    path("answers/export/", views.answer_export, name="answer_export"),
    path("answers/<int:id>/delete/", views.answer_delete, name="answer_delete"),
]
