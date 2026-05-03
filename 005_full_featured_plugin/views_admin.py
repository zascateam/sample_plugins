from django.apps import apps
from django.contrib import messages
from django.shortcuts import redirect, render


def _get_admin_required():
    from apps.accounts.provider_decorators import (
        admin_required,
    )
    return admin_required


@_get_admin_required()
def announcement_list(request):
    Announcement = apps.get_model(
        "announcement", "Announcement"
    )
    announcements = Announcement.objects.all()
    return render(
        request,
        "announcement/list.html",
        {
            "announcements": announcements,
            "plugin_name": "Announcement Plugin",
            "plugin_attribution": (
                "Provided by Announcement Plugin "
                "(ZASCA Plugin)"
            ),
        },
    )


@_get_admin_required()
def announcement_create(request):
    if request.method == "POST":
        Announcement = apps.get_model(
            "announcement", "Announcement"
        )
        Announcement.objects.create(
            title=request.POST.get("title", ""),
            content=request.POST.get("content", ""),
            is_active=request.POST.get(
                "is_active"
            ) == "on",
        )
        messages.success(
            request,
            "公告创建成功 — Announcement Plugin (ZASCA Plugin)",
        )
        return redirect(
            "admin:admin_plugins:announcement_list"
        )
    return render(
        request,
        "announcement/form.html",
        {
            "plugin_name": "Announcement Plugin",
            "plugin_attribution": (
                "Provided by Announcement Plugin "
                "(ZASCA Plugin)"
            ),
        },
    )
