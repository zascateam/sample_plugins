"""
示例 9：插件间通信 — 通过 EventHook 和 ServiceRegistry 通信

License: MIT License

This is a plugin example for the ZASCA program.
ZASCA is licensed under the GNU Affero General Public
License, Version 3 (AGPLv3). This plugin is NOT part
of ZASCA and is NOT licensed under the AGPLv3. The
AGPLv3 applies to ZASCA itself, not to this plugin.
This plugin uses the ZASCA Plugin Exception to the
AGPLv3 for its interaction with ZASCA.

本插件演示两种插件间通信方式：
  1. EventHook：监听 product_created 事件，自动扣减库存
  2. ServiceRegistry：提供库存查询服务，其他插件可发现

同时演示如何通过 ServiceRegistry 消费其他插件的服务
（如 007_sms_service_plugin 提供的短信服务）。

关键概念：
  - EventHook 通信：监听事件 + 触发事件
  - ServiceRegistry 通信：提供服务 + 消费服务
  - 插件间松耦合：不直接 import 其他插件代码

通信场景：
  - 核心代码触发 product_created 事件
  - 本插件监听事件，扣减库存
  - 库存不足时，通过 ServiceRegistry 查找短信服务
  - 如果短信服务可用，发送库存告警短信

plugins.toml 配置：
  [builtin.inventory]
  name = "Inventory Plugin"
  module = "plugins.inventory"
  class = "InventoryPlugin"
  description = "库存管理，监听产品创建事件并扣减库存"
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


class InventoryInterface:
    """库存查询服务的抽象接口"""

    def get_stock(self, product_id: str) -> int:
        """查询产品库存"""
        raise NotImplementedError

    def set_stock(self, product_id: str, quantity: int) -> None:
        """设置产品库存"""
        raise NotImplementedError

    def get_low_stock_products(self) -> Dict[str, int]:
        """获取库存不足的产品"""
        raise NotImplementedError


class InventoryPlugin(
    PluginInterface, ServiceProvider, UIExtensionProvider
):
    """库存管理插件

    演示插件间通信：
      - 通过 EventHook 监听 product_created 事件
      - 通过 ServiceProvider 提供库存查询服务
      - 通过 ServiceRegistry 消费短信服务
      - 通过 UIExtensionProvider 注入侧边栏导航
    """

    LOW_STOCK_THRESHOLD = 10

    def __init__(self):
        super().__init__(
            plugin_id="inventory",
            name="Inventory Plugin",
            version="1.0.0",
            description="库存管理，监听产品创建事件并扣减库存",
        )
        self._stock: Dict[str, int] = {}

    def initialize(self) -> bool:
        from plugins.core.plugin_manager import get_plugin_manager
        pm = get_plugin_manager()

        pm.register_hook("product_created").register(
            self._on_product_created
        )
        pm.register_hook("host_status_changed").register(
            self._on_host_status_changed
        )

        logger.info(
            f"初始化 {self.name}，"
            f"已注册 ServiceProvider + EventHook + UIExtension"
        )
        return True

    def shutdown(self) -> bool:
        from plugins.core.plugin_manager import get_plugin_manager
        pm = get_plugin_manager()

        hook = pm.get_hook("product_created")
        if hook:
            hook.unregister(self._on_product_created)
        hook = pm.get_hook("host_status_changed")
        if hook:
            hook.unregister(self._on_host_status_changed)

        self._stock.clear()
        logger.info(f"关闭 {self.name}")
        return True

    # -- ServiceProvider 实现 --

    def get_service_name(self) -> str:
        return "inventory"

    def get_service_interface(self) -> Type:
        return InventoryInterface

    def get_service(self) -> Any:
        return self

    # -- 业务逻辑（实现 InventoryInterface） --

    def get_stock(self, product_id: str) -> int:
        return self._stock.get(product_id, 0)

    def set_stock(self, product_id: str, quantity: int) -> None:
        self._stock[product_id] = quantity
        logger.info(f"库存更新: {product_id} = {quantity}")

        if quantity < self.LOW_STOCK_THRESHOLD:
            self._send_low_stock_alert(product_id, quantity)

    def get_low_stock_products(self) -> Dict[str, int]:
        return {
            pid: qty
            for pid, qty in self._stock.items()
            if qty < self.LOW_STOCK_THRESHOLD
        }

    # -- EventHook 处理器 --

    def _on_product_created(
        self, product=None, user=None, **kwargs
    ):
        product_id = str(getattr(product, "id", "unknown"))
        product_name = getattr(product, "display_name", "")

        current = self._stock.get(product_id, 0)
        self._stock[product_id] = current

        logger.info(
            f"[库存] 产品 {product_name}({product_id}) 创建，"
            f"当前库存: {self._stock[product_id]}"
        )

    def _on_host_status_changed(
        self, host=None, old_status=None, new_status=None, **kwargs
    ):
        host_id = str(getattr(host, "id", "unknown"))
        host_name = getattr(host, "name", "")

        if new_status == "online":
            current = self._stock.get(host_id, 0)
            self._stock[host_id] = max(0, current - 1)
            logger.info(
                f"[库存] 主机 {host_name}({host_id}) 上线，"
                f"库存: {self._stock[host_id]}"
            )

            if self._stock[host_id] < self.LOW_STOCK_THRESHOLD:
                self._send_low_stock_alert(
                    host_id, self._stock[host_id]
                )

    # -- 插件间通信：消费其他插件的服务 --

    def _send_low_stock_alert(
        self, product_id: str, quantity: int
    ):
        """库存不足告警

        通过 ServiceRegistry 查找短信服务，
        如果可用则发送告警短信。
        这演示了插件间通过 ServiceRegistry 通信。
        """
        logger.warning(
            f"[库存告警] 产品 {product_id} 库存不足: {quantity}"
        )

        try:
            from plugins.core.plugin_manager import (
                get_plugin_manager,
            )
            pm = get_plugin_manager()

            sms_service = pm.service_registry.get("sms_sender")
            if sms_service and hasattr(sms_service, "send"):
                sms_service.send(
                    "13800138000",
                    f"库存告警: 产品 {product_id} 库存仅剩 {quantity}",
                )
                logger.info("[库存告警] 已通过短信服务发送告警")
            else:
                logger.info(
                    "[库存告警] 短信服务不可用，仅记录日志"
                )
        except Exception as e:
            logger.error(f"[库存告警] 发送告警失败: {e}")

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
                    'inventory_2</span>'
                    '<span>库存管理</span>'
                    '<span class="ml-auto text-[10px] '
                    'px-1.5 py-0.5 rounded '
                    'bg-cyan-500/10 text-cyan-400 '
                    'border border-cyan-500/20 '
                    'font-medium">Plugin</span></a>'
                ),
                order=35,
            ),
        ]


# ──────────────────────────────────────────────────────────
# 核心代码触发事件示例
# ──────────────────────────────────────────────────────────
#
# from plugins.core.plugin_manager import get_plugin_manager
#
# pm = get_plugin_manager()
#
# # 产品创建时触发
# pm.trigger_hook("product_created", product=product_instance, user=request.user)
#
# # 主机状态变更时触发
# pm.trigger_hook("host_status_changed", host=host_instance, old_status="offline", new_status="online")
#
#
# ──────────────────────────────────────────────────────────
# 消费方使用库存服务示例
# ──────────────────────────────────────────────────────────
#
# from plugins.core.plugin_manager import get_plugin_manager
# from plugins.inventory.plugin import InventoryInterface
#
# pm = get_plugin_manager()
# services = pm.service_registry.get_by_interface(InventoryInterface)
# if services:
#     inventory = services[0]
#     stock = inventory.get_stock("product_123")
#     low_stock = inventory.get_low_stock_products()
