"""
示例 5：完整功能插件 —— URLProvider + 独立 Django App + Django 信号

License: MIT License

This is a plugin example for the ZASCA program.
ZASCA is licensed under the GNU Affero General Public
License, Version 3 (AGPLv3). This plugin is NOT part
of ZASCA and is NOT licensed under the AGPLv3. The
AGPLv3 applies to ZASCA itself, not to this plugin.
This plugin uses the ZASCA Plugin Exception to the
AGPLv3 for its interaction with ZASCA.

这是最完整的示例，展示如何创建一个拥有自己
的 URL 路由、视图、模板、模型的独立插件，
并通过 Django 信号与系统配置页松耦合。

关键概念：
  - URLProvider.get_url_patterns()
    → 返回路由描述列表，系统自动 include
  - 独立 Django App（apps.py + INSTALLED_APPS）
    → 支持 model discovery、template discovery、migrations
  - apps.get_model() 替代直接 import
    → 解耦对核心模型的依赖
  - 延迟导入替代直接 import
    → 解耦对核心工具函数的依赖
  - Django 信号 system_config_saved
    → 松耦合地响应系统配置保存事件

⚠️ system_config_after_sections 的重要规则：
  注入到此 slot 的模板会被渲染在主表单 <form> 内部，
  因此必须遵守以下规则：
  1. 禁止添加独立保存按钮——用户点击主表单的"保存配置"
     按钮即可同时保存插件数据
  2. 表单字段必须带 name 属性，随主表单一起提交
  3. 敏感字段（密码/密钥）使用 type="password" 且不回填
     值，placeholder 设为"留空则保持原值不变"
  4. 通过 Django 信号 system_config_saved 接收保存事件，
     在 signals.py 中自行处理插件数据

⚠️ 可视化归属声明（LICENSE Section 3(d)）：
  本插件同时使用了 UIExtensionProvider 和 URLProvider，
  因此必须在以下位置添加可视化归属标识：
  - 侧边栏导航链接：附带 "Plugin" 徽章
  - 独立页面/视图：页脚或标题栏声明插件来源
  - 系统设置区块：标题栏标注插件名称
  归属标识必须在正常使用条件下视觉可辨。

本目录包含的文件：
  ├── __init__.py
  ├── plugin.py                  ← 插件主类（本文件）
  ├── apps.py                    ← Django AppConfig（含信号注册）
  ├── signals.py                 ← Django 信号处理器
  ├── models.py                  ← 数据模型
  ├── views_admin.py             ← 管理视图
  ├── urls_admin.py              ← 管理路由
  ├── migrations/
  │   └── __init__.py
  └── templates/announcement/
      ├── list.html              ← 公告列表页
      ├── form.html              ← 新建公告页
      └── _config_section.html   ← UI 扩展模板（无独立保存按钮）

实践步骤：
  1. 复制本目录并重命名：
     cp -r sample_plugins/005_full_featured_plugin/ plugins/announcement/
  2. 修改各文件中的插件名称、ID 等标识信息
  3. 在 config/settings.py 的 INSTALLED_APPS 中添加
     'plugins.announcement'
  4. 在 plugins/plugins.toml 中注册
  5. 运行 python manage.py makemigrations announcement
  6. 运行 python manage.py migrate
"""

import logging
from typing import List

from plugins.core.base import (
    PluginInterface,
    UIExtension,
    UIExtensionProvider,
    URLProvider,
)

logger = logging.getLogger(__name__)


class AnnouncementPlugin(
    PluginInterface, UIExtensionProvider, URLProvider
):
    """公告管理插件

    完整演示：
      - PluginInterface     → 生命周期管理
      - UIExtensionProvider → 侧边栏导航 + 系统设置区块
      - URLProvider         → 动态注册管理路由
      - 独立 Django App     → 自有模型、模板、迁移
      - Django 信号         → 松耦合响应系统配置保存
    """

    def __init__(self):
        super().__init__(
            plugin_id="announcement",
            name="Announcement Plugin",
            version="1.0.0",
            description="站点公告管理，支持在系统设置中配置",
        )

    def initialize(self) -> bool:
        logger.info(f"初始化 {self.name}")
        return True

    def shutdown(self) -> bool:
        logger.info(f"关闭 {self.name}")
        return True

    # -- UIExtensionProvider 实现 --

    def _get_config_context(self):
        """为系统设置区块提供模板上下文"""
        try:
            from django.apps import apps
            PluginConfiguration = apps.get_model(
                "plugins", "PluginConfiguration"
            )
            PluginRecord = apps.get_model(
                "plugins", "PluginRecord"
            )
            record = PluginRecord.objects.get(
                plugin_id="announcement"
            )
            enabled = PluginConfiguration.objects.filter(
                plugin=record, key="enabled"
            ).first()
            api_key_config = PluginConfiguration.objects.filter(
                plugin=record, key="api_key"
            ).first()
            return {
                "announcement_enabled": (
                    enabled.value == "true"
                    if enabled else False
                ),
                "announcement_api_key": (
                    api_key_config.value
                    if api_key_config else ""
                ),
                "plugin_name": self.name,
                "plugin_attribution": (
                    f"Provided by {self.name} "
                    f"(ZASCA Plugin)"
                ),
            }
        except Exception:
            return {
                "announcement_enabled": False,
                "announcement_api_key": "",
                "plugin_name": self.name,
                "plugin_attribution": (
                    f"Provided by {self.name} "
                    f"(ZASCA Plugin)"
                ),
            }

    def get_ui_extensions(self) -> List[UIExtension]:
        try:
            from django.urls import reverse
            list_url = reverse(
                "admin:admin_plugins:announcement_list"
            )
        except Exception:
            list_url = "#"

        return [
            UIExtension(
                extension_type=UIExtension.NAV_ITEM,
                slot="admin_sidebar_plugins",
                html=(
                    f'<a href="{list_url}" '
                    f'class="flex items-center gap-3 px-4 '
                    f'py-2.5 rounded-md text-sm font-medium '
                    f'transition text-white/70 '
                    f'hover:bg-white/5 hover:text-white">'
                    f'<span class="material-symbols-rounded '
                    f'text-lg shrink-0 text-cyan-400">'
                    f'campaign</span>'
                    f'<span>公告管理</span>'
                    f'<span class="ml-auto text-[10px] '
                    f'px-1.5 py-0.5 rounded '
                    f'bg-cyan-500/10 text-cyan-400 '
                    f'border border-cyan-500/20 '
                    f'font-medium">Plugin</span></a>'
                ),
                order=30,
            ),
            UIExtension(
                extension_type=UIExtension.TEMPLATE,
                slot="system_config_after_sections",
                template_name=(
                    "announcement/_config_section.html"
                ),
                context_callback=self._get_config_context,
                order=30,
            ),
        ]

    # -- URLProvider 实现 --

    def get_url_patterns(self) -> List[dict]:
        return [
            {
                "prefix": "announcement/",
                "module": (
                    "plugins.005_full_featured_plugin"
                    ".urls_admin"
                ),
                "namespace": "admin_plugins",
                "section": URLProvider.ADMIN,
            },
        ]
