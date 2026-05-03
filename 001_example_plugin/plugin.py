"""
示例 1：最小可运行插件

License: MIT License

This is a plugin example for the ZASCA program.
ZASCA is licensed under the GNU Affero General Public
License, Version 3 (AGPLv3). This plugin is NOT part
of ZASCA and is NOT licensed under the AGPLv3. The
AGPLv3 applies to ZASCA itself, not to this plugin.
This plugin uses the ZASCA Plugin Exception to the
AGPLv3 for its interaction with ZASCA.

这是你能写出的最简插件——只实现 PluginInterface
要求的两个抽象方法。它不提供任何服务、不注入 UI、
不注册路由，但已经是一个合法的 ZASCA 插件。

实践步骤：
  1. 复制本目录并重命名：
     cp -r sample_plugins/001_example_plugin/ plugins/my_first_plugin/
  2. 修改 plugin.py 中的 plugin_id / name / version / description
  3. 在 plugins/plugins.toml 中添加：
     [builtin.my_first_plugin]
     name = "My First Plugin"
     module = "plugins.my_first_plugin"
     class = "MyFirstPlugin"
     description = "我的第一个插件"
     version = "0.1.0"
     enabled = true
  4. 运行 python manage.py check 确认插件被加载
"""

import logging

from plugins.core.base import PluginInterface

logger = logging.getLogger(__name__)


class MyFirstPlugin(PluginInterface):

    def __init__(self):
        super().__init__(
            plugin_id="my_first_plugin",
            name="My First Plugin",
            version="0.1.0",
            description="最小可运行插件示例",
        )

    def initialize(self) -> bool:
        logger.info(
            f"插件 {self.name} v{self.version} 初始化完成"
        )
        return True

    def shutdown(self) -> bool:
        logger.info(f"插件 {self.name} 已关闭")
        return True
