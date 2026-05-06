"""
示例 10：前台插件开发 — MD3 样式 + PUBLIC 路由

License: MIT License

This is a plugin example for the ZASCA program.
ZASCA is licensed under the GNU Affero General Public
License, Version 3 (AGPLv3). This plugin is NOT part
of ZASCA and is NOT licensed under the AGPLv3. The
AGPLv3 applies to ZASCA itself, not to this plugin.
This plugin uses the ZASCA Plugin Exception to the
AGPLv3 for its interaction with ZASCA.

本插件演示前台（用户端）插件开发，与后台插件的核心区别：
  1. 样式公式：使用 md: 命名空间（MD3 设计语言）
  2. 路由区域：使用 URLProvider.PUBLIC
  3. 命名空间：使用 public_plugins
  4. 图标颜色：使用 text-md-primary

⚠️ 前后台样式严禁混用：
  - 后台：slate/cyan 色系
  - 前台：md: 命名空间（MD3）

关键概念：
  - URLProvider.PUBLIC：前台路由区域
  - md: 命名空间样式：bg-md-surface, text-md-on-surface 等
  - MD3 圆角：按钮/输入框 rounded-md (12px)，卡片 rounded-md-lg (16px)

plugins.toml 配置：
  [builtin.front_feedback]
  name = "Front Feedback Plugin"
  module = "plugins.front_feedback"
  class = "FrontFeedbackPlugin"
  description = "用户反馈插件（前台）"
  version = "1.0.0"
  enabled = true

INSTALLED_APPS 添加：
  "plugins.front_feedback",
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


class FrontFeedbackPlugin(
    PluginInterface, UIExtensionProvider, URLProvider
):
    """用户反馈插件（前台）

    演示前台插件开发：
      - UIExtensionProvider：注入前台导航
      - URLProvider：注册前台路由（PUBLIC section）
      - MD3 样式公式
    """

    def __init__(self):
        super().__init__(
            plugin_id="front_feedback",
            name="Front Feedback Plugin",
            version="1.0.0",
            description="用户反馈插件（前台），演示 MD3 样式",
        )

    def initialize(self) -> bool:
        logger.info(f"初始化 {self.name}")
        return True

    def shutdown(self) -> bool:
        logger.info(f"关闭 {self.name}")
        return True

    # -- UIExtensionProvider 实现 --

    def _get_feedback_context(self):
        return {
            "feedback_count": 0,
            "plugin_name": self.name,
            "plugin_attribution": (
                f"Provided by {self.name} (ZASCA Plugin)"
            ),
        }

    def get_ui_extensions(self) -> List[UIExtension]:
        try:
            from django.urls import reverse
            feedback_url = reverse(
                "public:public_plugins:feedback_form"
            )
        except Exception:
            feedback_url = "#"

        return [
            UIExtension(
                extension_type=UIExtension.NAV_ITEM,
                slot="front_sidebar_plugins",
                html=(
                    f'<a href="{feedback_url}" '
                    f'class="flex items-center gap-3 px-4 py-2.5 '
                    f'rounded-md text-sm font-medium transition '
                    f'text-md-on-surface-variant '
                    f'hover:bg-md-surface-variant/20 '
                    f'hover:text-md-on-surface">'
                    f'<span class="material-symbols-rounded '
                    f'text-lg shrink-0 text-md-primary">'
                    f'feedback</span>'
                    f'<span>意见反馈</span>'
                    f'<span class="ml-auto text-[10px] '
                    f'px-1.5 py-0.5 rounded '
                    f'bg-md-primary/10 text-md-primary '
                    f'border border-md-primary/20 '
                    f'font-medium">Plugin</span></a>'
                ),
                order=10,
            ),
        ]

    # -- URLProvider 实现 --

    def get_url_patterns(self) -> List[dict]:
        return [
            {
                "prefix": "feedback/",
                "module": (
                    "plugins.front_feedback.urls_public"
                ),
                "namespace": "public_plugins",
                "section": URLProvider.PUBLIC,
            },
        ]
