from django.apps import AppConfig


class FrontFeedbackAppConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "plugins.front_feedback"
    label = "front_feedback"
    verbose_name = "用户反馈插件（前台）"
