from django.apps import AppConfig


class AnnouncementAppConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "plugins.announcement"
    label = "announcement"
    verbose_name = "公告管理插件"

    def ready(self):
        import plugins.announcement.signals
