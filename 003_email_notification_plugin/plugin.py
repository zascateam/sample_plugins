"""
示例 3：EventHook —— 通过钩子系统响应事件

License: MIT License

This is a plugin example for the ZASCA program.
ZASCA is licensed under the GNU Affero General Public
License, Version 3 (AGPLv3). This plugin is NOT part
of ZASCA and is NOT licensed under the AGPLv3. The
AGPLv3 applies to ZASCA itself, not to this plugin.
This plugin uses the ZASCA Plugin Exception to the
AGPLv3 for its interaction with ZASCA.

ZASCA 插件系统内置了 EventHook 机制，允许插件注册
事件处理器来响应系统事件。核心代码在特定时机触发
钩子，所有注册了该钩子的处理器都会被调用。

关键概念：
  - PluginManager.register_hook(name)
    → 创建/获取 EventHook，再调用 .register(handler)
  - EventHook.unregister(handler)
    → 注销已注册的处理器
  - PluginManager.trigger_hook(name, *args, **kwargs)
    → 触发事件，返回所有处理器的结果列表

实践步骤：
  1. 复制本目录并重命名：
     cp -r sample_plugins/003_email_notification_plugin/ \
         plugins/my_hook_plugin/
  2. 在 initialize() 中注册钩子处理器
  3. 在 shutdown() 中注销处理器
  4. 在核心代码中调用 trigger_hook() 触发事件

注意：此示例仅演示 Hook 机制。如果你的插件需要在
Django 信号（如 post_save）上响应，请直接使用
Django 的 signals 框架，无需经过 PluginManager。
"""

import logging
from typing import Dict, List

from plugins.core.base import PluginInterface

logger = logging.getLogger(__name__)


class AuditLogPlugin(PluginInterface):
    """审计日志插件

    监听系统事件并记录审计日志。
    演示如何使用 EventHook 机制。
    """

    def __init__(self):
        super().__init__(
            plugin_id="audit_log",
            name="Audit Log Plugin",
            version="1.0.0",
            description="记录系统关键操作的审计日志",
        )
        self._log_entries: List[Dict] = []

    def initialize(self) -> bool:
        from plugins.core.plugin_manager import (
            get_plugin_manager,
        )
        pm = get_plugin_manager()

        pm.register_hook("user_login").register(
            self._on_user_login
        )
        pm.register_hook("product_created").register(
            self._on_product_created
        )
        pm.register_hook(
            "host_status_changed"
        ).register(self._on_host_status_changed)

        logger.info(f"初始化 {self.name}，已注册 3 个钩子")
        return True

    def shutdown(self) -> bool:
        from plugins.core.plugin_manager import (
            get_plugin_manager,
        )
        pm = get_plugin_manager()

        hook = pm.get_hook("user_login")
        if hook:
            hook.unregister(self._on_user_login)
        hook = pm.get_hook("product_created")
        if hook:
            hook.unregister(self._on_product_created)
        hook = pm.get_hook("host_status_changed")
        if hook:
            hook.unregister(self._on_host_status_changed)

        logger.info(f"关闭 {self.name}，已注销所有钩子")
        return True

    # -- 钩子处理器 --

    def _on_user_login(self, user=None, **kwargs):
        entry = {
            "event": "user_login",
            "user_id": getattr(user, "id", None),
            "username": getattr(user, "username", ""),
        }
        self._log_entries.append(entry)
        logger.info(
            f"审计: 用户 {entry['username']} 登录"
        )

    def _on_product_created(
        self, product=None, user=None, **kwargs
    ):
        entry = {
            "event": "product_created",
            "product_id": getattr(product, "id", None),
            "product_name": getattr(
                product, "display_name", ""
            ),
            "operator": getattr(user, "username", ""),
        }
        self._log_entries.append(entry)
        logger.info(
            f"审计: 产品 {entry['product_name']} "
            f"由 {entry['operator']} 创建"
        )

    def _on_host_status_changed(
        self, host=None, old_status=None,
        new_status=None, **kwargs
    ):
        entry = {
            "event": "host_status_changed",
            "host_id": getattr(host, "id", None),
            "host_name": getattr(host, "name", ""),
            "old_status": old_status,
            "new_status": new_status,
        }
        self._log_entries.append(entry)
        logger.info(
            f"审计: 主机 {entry['host_name']} "
            f"状态 {old_status} → {new_status}"
        )

    # -- 插件自有 API --

    def get_recent_logs(
        self, limit: int = 50
    ) -> List[Dict]:
        return self._log_entries[-limit:]


# ──────────────────────────────────────────────────────────
# 核心代码触发钩子示例
# ──────────────────────────────────────────────────────────
#
# from plugins.core.plugin_manager import get_plugin_manager
#
# pm = get_plugin_manager()
#
# # 用户登录时
# pm.trigger_hook("user_login", user=request.user)
#
# # 产品创建时
# pm.trigger_hook(
#     "product_created",
#     product=product_instance,
#     user=request.user,
# )
#
# # 主机状态变更时
# pm.trigger_hook(
#     "host_status_changed",
#     host=host_instance,
#     old_status="offline",
#     new_status="online",
# )
