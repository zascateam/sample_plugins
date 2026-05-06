"""
示例 6：最简插件的实用场景 — 维护模式

License: MIT License

This is a plugin example for the ZASCA program.
ZASCA is licensed under the GNU Affero General Public
License, Version 3 (AGPLv3). This plugin is NOT part
of ZASCA and is NOT licensed under the AGPLv3. The
AGPLv3 applies to ZASCA itself, not to this plugin.
This plugin uses the ZASCA Plugin Exception to the
AGPLv3 for its interaction with ZASCA.

即使是最简插件（只实现 PluginInterface），也有实际用途。
本插件演示如何通过 initialize/shutdown 控制系统维护状态。

关键概念：
  - initialize() 中设置环境变量/状态
  - shutdown() 中清理环境变量/状态
  - 不需要 ServiceProvider / UIExtensionProvider / URLProvider

使用方式：
  1. 复制本目录到 plugins/maintenance_mode/
  2. 在 plugins.toml 中注册
  3. 设置 enabled = true 进入维护模式
  4. 设置 enabled = false 退出维护模式

plugins.toml 配置：
  [builtin.maintenance_mode]
  name = "Maintenance Mode Plugin"
  module = "plugins.maintenance_mode"
  class = "MaintenanceModePlugin"
  description = "系统维护模式开关"
  version = "1.0.0"
  enabled = true
"""

import logging

from plugins.core.base import PluginInterface

logger = logging.getLogger(__name__)


class MaintenanceModePlugin(PluginInterface):
    """维护模式插件

    初始化时设置系统为维护状态，关闭时退出维护状态。
    其他模块可以通过 os.environ 或此插件的属性检查维护状态。
    """

    def __init__(self):
        super().__init__(
            plugin_id="maintenance_mode",
            name="Maintenance Mode Plugin",
            version="1.0.0",
            description="系统维护模式开关，启用后系统进入维护状态",
        )
        self._active = False

    def initialize(self) -> bool:
        import os
        os.environ["ZASCA_MAINTENANCE"] = "1"
        self._active = True
        logger.info("系统已进入维护模式")
        return True

    def shutdown(self) -> bool:
        import os
        os.environ.pop("ZASCA_MAINTENANCE", None)
        self._active = False
        logger.info("系统已退出维护模式")
        return True

    @property
    def is_active(self) -> bool:
        return self._active


# ──────────────────────────────────────────────────────────
# 其他模块检查维护状态的方式
# ──────────────────────────────────────────────────────────
#
# 方式一：通过环境变量
#   import os
#   if os.environ.get("ZASCA_MAINTENANCE") == "1":
#       return HttpResponse("系统维护中", status=503)
#
# 方式二：通过插件管理器
#   from plugins.core.plugin_manager import get_plugin_manager
#   pm = get_plugin_manager()
#   plugin = pm.get_plugin("maintenance_mode")
#   if plugin and plugin.is_active:
#       return HttpResponse("系统维护中", status=503)
