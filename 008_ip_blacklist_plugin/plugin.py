"""
示例 8：多接口组合实战 — ServiceProvider + UIExtensionProvider + EventHook

License: MIT License

This is a plugin example for the ZASCA program.
ZASCA is licensed under the GNU Affero General Public
License, Version 3 (AGPLv3). This plugin is NOT part
of ZASCA and is NOT licensed under the AGPLv3. The
AGPLv3 applies to ZASCA itself, not to this plugin.
This plugin uses the ZASCA Plugin Exception to the
AGPLv3 for its interaction with ZASCA.

本插件演示如何同时使用三个可选接口：
  1. ServiceProvider — 提供 IP 黑名单查询服务
  2. UIExtensionProvider — 在侧边栏注入导航链接
  3. EventHook — 监听用户登录事件，检查 IP

这是一个典型的「多接口组合」场景：插件既提供服务，
又注入 UI，还响应系统事件。

关键概念：
  - IPBlacklistInterface：IP 黑名单的抽象接口
  - ServiceProvider：注册可发现的服务
  - UIExtensionProvider：注入侧边栏导航
  - EventHook：监听 user_login 事件

消费方示例：
  from plugins.core.plugin_manager import get_plugin_manager
  from plugins.ip_blacklist.plugin import IPBlacklistInterface
  pm = get_plugin_manager()
  services = pm.service_registry.get_by_interface(IPBlacklistInterface)
  if services:
      blacklist = services[0]
      if blacklist.is_blocked("1.2.3.4"):
          return HttpResponseForbidden("IP 已被封禁")

plugins.toml 配置：
  [builtin.ip_blacklist]
  name = "IP Blacklist Plugin"
  module = "plugins.ip_blacklist"
  class = "IPBlacklistPlugin"
  description = "IP 黑名单管理，自动拦截恶意 IP"
  version = "1.0.0"
  enabled = true
"""

import logging
from typing import Any, Dict, List, Optional, Type

from plugins.core.base import (
    PluginInterface,
    ServiceProvider,
    UIExtension,
    UIExtensionProvider,
)

logger = logging.getLogger(__name__)


class IPBlacklistInterface:
    """IP 黑名单服务的抽象接口

    消费方应依赖此接口类型，而非具体实现。
    """

    def is_blocked(self, ip: str) -> bool:
        """检查 IP 是否在黑名单中"""
        raise NotImplementedError

    def block_ip(self, ip: str, reason: str = "") -> None:
        """将 IP 加入黑名单"""
        raise NotImplementedError

    def unblock_ip(self, ip: str) -> None:
        """将 IP 从黑名单移除"""
        raise NotImplementedError

    def get_blocked_ips(self) -> Dict[str, str]:
        """获取所有被封禁的 IP 及原因"""
        raise NotImplementedError

    def get_block_reason(self, ip: str) -> Optional[str]:
        """获取 IP 被封禁的原因，未封禁返回 None"""
        raise NotImplementedError


class IPBlacklistPlugin(
    PluginInterface, ServiceProvider, UIExtensionProvider
):
    """IP 黑名单插件

    同时使用三个可选接口：
      - ServiceProvider：提供 IP 黑名单查询服务
      - UIExtensionProvider：在侧边栏注入导航链接
      - EventHook：监听用户登录事件，检查 IP
    """

    def __init__(self):
        super().__init__(
            plugin_id="ip_blacklist",
            name="IP Blacklist Plugin",
            version="1.0.0",
            description="IP 黑名单管理，自动拦截恶意 IP",
        )
        self._blacklist: Dict[str, str] = {}

    def initialize(self) -> bool:
        from plugins.core.plugin_manager import get_plugin_manager
        pm = get_plugin_manager()
        pm.register_hook("user_login").register(
            self._on_user_login
        )
        logger.info(
            f"初始化 {self.name}，"
            f"已注册 ServiceProvider + UIExtension + EventHook"
        )
        return True

    def shutdown(self) -> bool:
        from plugins.core.plugin_manager import get_plugin_manager
        pm = get_plugin_manager()
        hook = pm.get_hook("user_login")
        if hook:
            hook.unregister(self._on_user_login)
        self._blacklist.clear()
        logger.info(f"关闭 {self.name}，已注销所有接口")
        return True

    # -- ServiceProvider 实现 --

    def get_service_name(self) -> str:
        return "ip_blacklist"

    def get_service_interface(self) -> Type:
        return IPBlacklistInterface

    def get_service(self) -> Any:
        return self

    # -- 业务逻辑（实现 IPBlacklistInterface） --

    def is_blocked(self, ip: str) -> bool:
        return ip in self._blacklist

    def block_ip(self, ip: str, reason: str = "") -> None:
        self._blacklist[ip] = reason or "未指定原因"
        logger.info(f"IP {ip} 已加入黑名单: {reason}")

    def unblock_ip(self, ip: str) -> None:
        if ip in self._blacklist:
            del self._blacklist[ip]
            logger.info(f"IP {ip} 已从黑名单移除")

    def get_blocked_ips(self) -> Dict[str, str]:
        return dict(self._blacklist)

    def get_block_reason(self, ip: str) -> Optional[str]:
        return self._blacklist.get(ip)

    # -- EventHook 处理器 --

    def _on_user_login(self, user=None, **kwargs):
        username = getattr(user, "username", "unknown")
        logger.info(
            f"[IP Blacklist] 检查用户 {username} 的登录 IP"
        )

    # -- UIExtensionProvider 实现 --

    def get_ui_extensions(self) -> List[UIExtension]:
        return [
            UIExtension(
                extension_type=UIExtension.NAV_ITEM,
                slot="admin_sidebar_plugins",
                html=(
                    '<a href="#" '
                    'class="flex items-center gap-3 px-4 '
                    'py-2.5 rounded-md text-sm font-medium '
                    'transition text-white/70 '
                    'hover:bg-white/5 hover:text-white">'
                    '<span class="material-symbols-rounded '
                    'text-lg shrink-0 text-cyan-400">'
                    'shield</span>'
                    '<span>IP 黑名单</span>'
                    '<span class="ml-auto text-[10px] '
                    'px-1.5 py-0.5 rounded '
                    'bg-cyan-500/10 text-cyan-400 '
                    'border border-cyan-500/20 '
                    'font-medium">Plugin</span></a>'
                ),
                order=25,
            ),
        ]


# ──────────────────────────────────────────────────────────
# 消费方示例（可在任意核心代码或其他插件中使用）
# ──────────────────────────────────────────────────────────
#
# from plugins.core.plugin_manager import get_plugin_manager
# from plugins.ip_blacklist.plugin import IPBlacklistInterface
#
# pm = get_plugin_manager()
#
# # 按接口类型查找（推荐）
# services = pm.service_registry.get_by_interface(IPBlacklistInterface)
# if services:
#     blacklist = services[0]
#     if blacklist.is_blocked(request.META.get("REMOTE_ADDR")):
#         return HttpResponseForbidden("IP 已被封禁")
#
# # 按名称查找
# blacklist = pm.service_registry.get("ip_blacklist")
# if blacklist:
#     blacklist.block_ip("1.2.3.4", "恶意攻击")
#     blacklist.unblock_ip("5.6.7.8")
