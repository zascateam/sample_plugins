from django.urls import path
from . import views_public

app_name = "public_plugins"

urlpatterns = [
    path(
        "",
        views_public.feedback_form,
        name="feedback_form",
    ),
    path(
        "submit/",
        views_public.feedback_submit,
        name="feedback_submit",
    ),
]
