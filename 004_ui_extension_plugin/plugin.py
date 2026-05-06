"""
示例 4：UIExtensionProvider —— 向页面注入 UI 内容

License: MIT License

This is a plugin example for the ZASCA program.
ZASCA is licensed under the GNU Affero General Public
License, Version 3 (AGPLv3). This plugin is NOT part
of ZASCA and is NOT licensed under the AGPLv3. The
AGPLv3 applies to ZASCA itself, not to this plugin.
This plugin uses the ZASCA Plugin Exception to the
AGPLv3 for its interaction with ZASCA.

通过 UIExtensionProvider 接口，插件可以在核心系统
预定义的扩展点（slot）中注入 HTML 片段或 Django
模板，无需修改核心模板文件。

关键概念：
  - UIExtension.extension_type
    → NAV_ITEM / SECTION / TEMPLATE / HTML / FORM_FIELD
  - UIExtension.slot
    → 扩展点名称，由核心模板预定义
  - UIExtension.html
    → 内联 HTML 字符串（适合简单内容）
  - UIExtension.template_name
    → Django 模板路径（适合复杂内容）
  - UIExtension.context_callback
    → 可选回调函数，为模板渲染提供上下文数据
  - UIExtension.order
    → 同一 slot 内的排序权重，数值越小越靠前

系统预定义的 slot：
  - admin_sidebar_plugins     → 后台侧边栏"插件与路由"分组
  - host_form_after_auth      → 主机编辑页 - 认证信息之后
  - host_form_after_providers → 主机编辑页 - 提供商分配之后
  - system_config_after_sections → 系统设置页 - 所有区块之后

⚠️ system_config_after_sections 的重要规则：
  注入到此 slot 的模板会被渲染在主表单 <form> 内部，
  因此必须遵守以下规则：
  1. 禁止添加独立保存按钮——用户点击主表单的"保存配置"
     按钮即可同时保存插件数据
  2. 表单字段必须带 name 属性，随主表单一起提交
  3. 敏感字段（密码/密钥）使用 type="password" 且不回填
     值，placeholder 设为"留空则保持原值不变"
  4. 通过 Django 信号 system_config_saved 接收保存事件，
     自行处理插件数据（参见示例 5）

模板标签用法（在模板中）：
  {% load plugin_extensions %}
  {% plugin_extensions "slot_name" %}
  {% plugin_nav_items %}
  {% plugin_has_extensions "slot" as has_ext %}

⚠️ 可视化归属声明（LICENSE Section 3(d)）：
  所有注入到用户界面的 UI 内容必须包含可见的归属标识，
  让用户能区分插件内容与 ZASCA 核心界面。具体要求：
  - 模态框/弹窗：标题栏或页脚标注插件名称
  - 面板/卡片/小组件：标题标签或页脚注释
  - 通知/Toast：消息中标识插件来源
  - 导航链接：附带 "Plugin" 徽章
  - 独立页面：页脚或标题徽章声明非核心功能
  归属标识必须在正常使用条件下视觉可辨，不得仅存在于
  HTML 注释、源码或开发者工具中。

实践步骤：
  1. 复制本目录并重命名：
     cp -r sample_plugins/004_ui_extension_plugin/ plugins/my_ui_plugin/
  2. 让插件类同时继承 UIExtensionProvider
  3. 实现 get_ui_extensions() 方法
  4. 返回 UIExtension 列表
  5. 在注入的 HTML/模板中添加可视化归属标识
  6. 如需模板渲染，将模板放在插件自己的 templates/ 目录
  7. 如注入到 system_config_after_sections，创建 signals.py
     监听 system_config_saved 信号处理数据保存
"""

import logging
from typing import Any, Dict, List

from plugins.core.base import (
    PluginInterface,
    UIExtension,
    UIExtensionProvider,
)

logger = logging.getLogger(__name__)


class SystemMonitorPlugin(
    PluginInterface, UIExtensionProvider
):
    """系统监控插件

    在系统设置页面注入一个监控面板区块，
    在侧边栏注入一个导航链接。
    """

    def __init__(self):
        super().__init__(
            plugin_id="system_monitor",
            name="System Monitor Plugin",
            version="1.0.0",
            description="在管理后台显示系统监控面板",
        )

    def initialize(self) -> bool:
        logger.info(f"初始化 {self.name}")
        return True

    def shutdown(self) -> bool:
        logger.info(f"关闭 {self.name}")
        return True

    # -- UIExtensionProvider 实现 --

    def _get_monitor_data(self):
        """context_callback 示例：为模板提供数据

        注意：返回的上下文中必须包含 plugin_name 和
        plugin_attribution 字段，供模板渲染归属声明，
        这是 LICENSE Section 3(d) 的强制要求。
        """
        import psutil
        try:
            data: Dict[str, Any] = {
                "cpu_percent": psutil.cpu_percent(),
                "memory_percent": psutil.virtual_memory().percent,
                "disk_percent": psutil.disk_usage("/").percent,
            }
        except ImportError:
            data: Dict[str, Any] = {
                "cpu_percent": 0,
                "memory_percent": 0,
                "disk_percent": 0,
            }
        data["plugin_name"] = self.name
        data["plugin_attribution"] = (
            "Provided by System Monitor Plugin (ZASCA Plugin)"
        )
        return data

    def get_ui_extensions(self) -> List[UIExtension]:
        try:
            from django.urls import reverse
            monitor_url = reverse(
                "admin:admin_plugins:monitor_dashboard"
            )
        except Exception:
            monitor_url = "#"

        return [
            UIExtension(
                extension_type=UIExtension.NAV_ITEM,
                slot="admin_sidebar_plugins",
                html=(
                    f'<a href="{monitor_url}" '
                    f'class="flex items-center gap-3 px-4 '
                    f'py-2.5 rounded-md text-sm font-medium '
                    f'transition text-white/70 '
                    f'hover:bg-white/5 hover:text-white">'
                    f'<span class="material-symbols-rounded '
                    f'text-lg shrink-0 text-cyan-400">'
                    f'monitoring</span>'
                    f'<span>系统监控</span>'
                    f'<span class="ml-auto text-[10px] '
                    f'px-1.5 py-0.5 rounded '
                    f'bg-cyan-500/10 text-cyan-400 '
                    f'border border-cyan-500/20 '
                    f'font-medium">Plugin</span></a>'
                ),
                order=20,
            ),
            UIExtension(
                extension_type=UIExtension.TEMPLATE,
                slot="system_config_after_sections",
                template_name=(
                    "system_monitor/"
                    "_monitor_section.html"
                ),
                context_callback=self._get_monitor_data,
                order=20,
            ),
        ]
