from django.urls import path
from . import views_admin

app_name = "admin_plugins"

urlpatterns = [
    path(
        "",
        views_admin.announcement_list,
        name="announcement_list",
    ),
    path(
        "create/",
        views_admin.announcement_create,
        name="announcement_create",
    ),
]
