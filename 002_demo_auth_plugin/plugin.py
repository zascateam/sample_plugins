"""
示例 2：ServiceProvider —— 向系统注册可发现的服务

License: MIT License

This is a plugin example for the ZASCA program.
ZASCA is licensed under the GNU Affero General Public
License, Version 3 (AGPLv3). This plugin is NOT part
of ZASCA and is NOT licensed under the AGPLv3. The
AGPLv3 applies to ZASCA itself, not to this plugin.
This plugin uses the ZASCA Plugin Exception to the
AGPLv3 for its interaction with ZASCA.

当你的插件提供了一项能力（如短信发送、IP 查询、
外部 API 调用等），可以通过 ServiceProvider 接口
将其注册到 ServiceRegistry。其他模块不需要 import
你的插件代码，只需通过 ServiceRegistry 按名称或
接口类型查找即可。

关键概念：
  - ServiceProvider.get_service_name()   → 服务的唯一名称
  - ServiceProvider.get_service_interface() → 服务的抽象接口类型
  - ServiceProvider.get_service()         → 返回 self，即插件实例本身

消费方用法（在核心代码或其他插件中）：
  pm = get_plugin_manager()
  service = pm.service_registry.get("ip_lookup")
  result = service.lookup("8.8.8.8")

实践步骤：
  1. 复制本目录并重命名：
     cp -r sample_plugins/002_demo_auth_plugin/ plugins/my_service/
  2. 定义一个抽象接口类（如 IPLookupInterface）
  3. 让插件同时继承 PluginInterface 和 ServiceProvider
  4. 在 plugins.toml 中注册插件
  5. 在其他代码中通过 ServiceRegistry 消费服务
"""

import logging
from typing import Any, Dict, List, Optional, Type

from plugins.core.base import (
    PluginInterface,
    ServiceProvider,
)

logger = logging.getLogger(__name__)


class IPLookupInterface:
    """IP 查询服务的抽象接口

    消费方应依赖此接口类型，而非具体实现。
    ServiceProvider.get_service_interface() 返回此类型，
    消费方通过 ServiceRegistry.get_by_interface() 查找。
    """

    def lookup(self, ip: str) -> Dict[str, Any]:
        raise NotImplementedError


class IPLookupPlugin(PluginInterface, ServiceProvider):

    def __init__(self):
        super().__init__(
            plugin_id="ip_lookup",
            name="IP Lookup Plugin",
            version="1.0.0",
            description="通过外部 API 查询 IP 地理位置信息",
        )
        self._cache: Dict[str, Dict] = {}

    def initialize(self) -> bool:
        logger.info(f"初始化 {self.name}")
        return True

    def shutdown(self) -> bool:
        logger.info(f"关闭 {self.name}")
        self._cache.clear()
        return True

    # -- ServiceProvider 实现 --

    def get_service_name(self) -> str:
        return "ip_lookup"

    def get_service_interface(self) -> Type:
        return IPLookupInterface

    def get_service(self) -> Any:
        return self

    # -- 业务逻辑（实现 IPLookupInterface） --

    def lookup(self, ip: str) -> Dict[str, Any]:
        if ip in self._cache:
            return self._cache[ip]

        result = self._do_lookup(ip)
        self._cache[ip] = result
        return result

    def _do_lookup(self, ip: str) -> Dict[str, Any]:
        import urllib.request
        import json

        try:
            url = f"http://ip-api.com/json/{ip}"
            req = urllib.request.Request(url, method="GET")
            with urllib.request.urlopen(
                req, timeout=5
            ) as resp:
                data = json.loads(resp.read().decode())
            return {
                "ip": ip,
                "country": data.get("country", ""),
                "region": data.get("regionName", ""),
                "city": data.get("city", ""),
                "isp": data.get("isp", ""),
            }
        except Exception as e:
            logger.error(f"IP 查询失败: {e}")
            return {"ip": ip, "error": str(e)}


# ──────────────────────────────────────────────────────────
# 消费方示例（可在任意核心代码或其他插件中使用）
# ──────────────────────────────────────────────────────────
#
# from plugins.core.plugin_manager import get_plugin_manager
#
# pm = get_plugin_manager()
#
# # 按名称查找
# service = pm.service_registry.get("ip_lookup")
# if service:
#     result = service.lookup("8.8.8.8")
#
# # 按接口类型查找（推荐，更松耦合）
# services = pm.service_registry.get_by_interface(
#     IPLookupInterface
# )
# for svc in services:
#     result = svc.lookup("8.8.8.8")
