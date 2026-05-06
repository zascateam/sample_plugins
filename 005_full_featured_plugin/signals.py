"""
示例 5：Django 信号处理器 —— 松耦合响应系统配置保存

当插件需要将自己的配置字段注入到系统配置页面时，
必须通过 Django 信号接收保存事件，自行处理数据。

核心思路：
  1. 在 _config_section.html 中添加带 name 属性的表单字段
  2. 在 signals.py 中监听 system_config_saved 信号
  3. 从 request.POST 中提取插件字段并保存
  4. 敏感字段（密码/密钥）留空时保留原值

信号来源：
  apps/dashboard/signals.py 定义了 system_config_saved 信号
  apps/dashboard/views_admin.py 在保存系统配置后发送此信号

⚠️ 必须在 apps.py 的 ready() 中导入此模块，
  否则 @receiver 装饰器不会生效。
"""

import logging

from django.dispatch import receiver
from django.apps import apps

from apps.dashboard.signals import system_config_saved

logger = logging.getLogger(__name__)


@receiver(system_config_saved)
def on_system_config_saved(sender, request, **kwargs):
    """响应系统配置保存事件，保存公告插件配置

    此函数在系统配置表单保存后被调用。
    它从 request.POST 中提取公告插件相关的字段，
    并保存到 PluginConfiguration 中。

    关键设计：
      - 通过检查 POST 数据中是否存在插件字段来判断
        是否需要处理（而非检查插件是否启用）
      - 敏感字段（如 api_key）留空时保留原值
      - 使用 apps.get_model() 解耦对核心模型的依赖
    """
    if "announcement_enabled" not in request.POST:
        return

    try:
        PluginRecord = apps.get_model(
            "plugins", "PluginRecord"
        )
        PluginConfiguration = apps.get_model(
            "plugins", "PluginConfiguration",
        )
        record, _ = PluginRecord.objects.get_or_create(
            plugin_id="announcement",
            defaults={
                "name": "Announcement Plugin",
                "version": "1.0.0",
                "description": "公告管理插件",
                "is_active": True,
            },
        )

        enabled = (
            request.POST.get("announcement_enabled")
            == "on"
        )
        PluginConfiguration.objects.update_or_create(
            plugin=record,
            key="enabled",
            defaults={
                "value": "true" if enabled else "false",
            },
        )

        api_key = request.POST.get(
            "announcement_api_key", ""
        )
        if api_key:
            PluginConfiguration.objects.update_or_create(
                plugin=record,
                key="api_key",
                defaults={"value": api_key},
            )

    except Exception:
        logger.warning("保存公告插件配置失败")
