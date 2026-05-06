"""
示例 7：ServiceProvider 短信服务 — 可被其他模块发现和消费

License: MIT License

This is a plugin example for the ZASCA program.
ZASCA is licensed under the GNU Affero General Public
License, Version 3 (AGPLv3). This plugin is NOT part
of ZASCA and is NOT licensed under the AGPLv3. The
AGPLv3 applies to ZASCA itself, not to this plugin.
This plugin uses the ZASCA Plugin Exception to the
AGPLv3 for its interaction with ZASCA.

本插件演示如何通过 ServiceProvider 注册一个短信发送服务，
其他模块（核心代码或其他插件）可以通过 ServiceRegistry
发现并消费此服务，无需 import 插件代码。

关键概念：
  - SmsSenderInterface：短信发送的抽象接口
  - ServiceProvider.get_service_name() → "sms_sender"
  - ServiceProvider.get_service_interface() → SmsSenderInterface
  - ServiceProvider.get_service() → self（插件实例本身）
  - 消费方通过 ServiceRegistry.get("sms_sender") 或
    ServiceRegistry.get_by_interface(SmsSenderInterface) 查找

消费方示例：
  from plugins.core.plugin_manager import get_plugin_manager
  pm = get_plugin_manager()
  sms = pm.service_registry.get("sms_sender")
  if sms:
      sms.send("13800138000", "您的验证码是 123456")

plugins.toml 配置：
  [builtin.sms_service]
  name = "SMS Service Plugin"
  module = "plugins.sms_service"
  class = "SmsServicePlugin"
  description = "短信发送服务，可被其他模块发现和消费"
  version = "1.0.0"
  enabled = true
"""

import logging
from typing import Any, Dict, List, Type

from plugins.core.base import (
    PluginInterface,
    ServiceProvider,
)

logger = logging.getLogger(__name__)


class SmsSenderInterface:
    """短信发送服务的抽象接口

    消费方应依赖此接口类型，而非具体实现。
    这样即使换了短信提供商（如从阿里云换到腾讯云），
    消费方代码无需修改。
    """

    def send(self, phone: str, message: str) -> bool:
        """发送短信

        Args:
            phone: 手机号码
            message: 短信内容

        Returns:
            是否发送成功
        """
        raise NotImplementedError

    def send_batch(self, phones: List[str], message: str) -> Dict[str, bool]:
        """批量发送短信

        Args:
            phones: 手机号码列表
            message: 短信内容

        Returns:
            每个号码的发送结果 {phone: success}
        """
        raise NotImplementedError

    def get_balance(self) -> int:
        """查询短信余额

        Returns:
            剩余短信条数
        """
        raise NotImplementedError


class SmsServicePlugin(PluginInterface, ServiceProvider):
    """短信服务插件

    通过 ServiceProvider 注册到 ServiceRegistry，
    其他模块可以通过 ServiceRegistry 发现并消费。
    """

    def __init__(self):
        super().__init__(
            plugin_id="sms_service",
            name="SMS Service Plugin",
            version="1.0.0",
            description="短信发送服务，可被其他模块发现和消费",
        )
        self._balance = 1000
        self._sent_count = 0

    def initialize(self) -> bool:
        logger.info(f"初始化 {self.name}，短信余额: {self._balance}")
        return True

    def shutdown(self) -> bool:
        logger.info(
            f"关闭 {self.name}，"
            f"本次运行发送: {self._sent_count} 条"
        )
        return True

    # -- ServiceProvider 实现 --

    def get_service_name(self) -> str:
        return "sms_sender"

    def get_service_interface(self) -> Type:
        return SmsSenderInterface

    def get_service(self) -> Any:
        return self

    # -- 业务逻辑（实现 SmsSenderInterface） --

    def send(self, phone: str, message: str) -> bool:
        if self._balance <= 0:
            logger.warning(f"短信余额不足，无法发送至 {phone}")
            return False

        success = self._do_send(phone, message)
        if success:
            self._balance -= 1
            self._sent_count += 1
            logger.info(f"短信发送成功: {phone}")
        else:
            logger.error(f"短信发送失败: {phone}")

        return success

    def send_batch(self, phones: List[str], message: str) -> Dict[str, bool]:
        results = {}
        for phone in phones:
            results[phone] = self.send(phone, message)
        return results

    def get_balance(self) -> int:
        return self._balance

    def _do_send(self, phone: str, message: str) -> bool:
        # 实际项目中，这里调用短信提供商 API
        # 示例中仅模拟发送
        logger.info(f"[模拟发送] {phone}: {message}")
        return True


# ──────────────────────────────────────────────────────────
# 消费方示例（可在任意核心代码或其他插件中使用）
# ──────────────────────────────────────────────────────────
#
# from plugins.core.plugin_manager import get_plugin_manager
# from plugins.sms_service.plugin import SmsSenderInterface
#
# pm = get_plugin_manager()
#
# # 按名称查找
# sms = pm.service_registry.get("sms_sender")
# if sms:
#     sms.send("13800138000", "您的验证码是 123456")
#
# # 按接口类型查找（推荐，更松耦合）
# services = pm.service_registry.get_by_interface(SmsSenderInterface)
# for svc in services:
#     balance = svc.get_balance()
#     svc.send("13800138000", "您的验证码是 123456")
