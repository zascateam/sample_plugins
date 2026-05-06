from django.shortcuts import render


def feedback_form(request):
    return render(
        request,
        "front_feedback/form.html",
        {
            "plugin_name": "Front Feedback Plugin",
            "plugin_attribution": (
                "Provided by Front Feedback Plugin "
                "(ZASCA Plugin)"
            ),
        },
    )


def feedback_submit(request):
    if request.method == "POST":
        subject = request.POST.get("subject", "")
        content = request.POST.get("content", "")
        # 实际项目中保存到数据库
        # 这里仅记录日志
        import logging
        logging.getLogger(__name__).info(
            f"收到反馈: {subject}"
        )
    from django.contrib import messages
    messages.success(
        request,
        "反馈提交成功 — Front Feedback Plugin (ZASCA Plugin)",
    )
    from django.shortcuts import redirect
    return redirect(
        "public:public_plugins:feedback_form"
    )
