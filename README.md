# ZASCA 插件开发指南

本指南将带你从零开始编写 ZASCA 插件。每个章节对应 `plugins/sample_plugins/` 中的一个示例目录，建议边看边实践。

***

## 目录

1. [快速开始](#1-快速开始)
2. [插件接口体系](#2-插件接口体系)
3. [示例 1：最小可运行插件](#3-示例-1最小可运行插件)
4. [示例 2：ServiceProvider — 注册可发现服务](#4-示例-2serviceprovider--注册可发现服务)
5. [示例 3：EventHook — 响应系统事件](#5-示例-3eventhook--响应系统事件)
6. [示例 4：UIExtensionProvider — 注入页面内容](#6-示例-4uiextensionprovider--注入页面内容)
7. [示例 5：完整功能插件 — URLProvider + 独立 App + Django 信号](#7-示例-5完整功能插件--urlprovider--独立-app--django-信号)
8. [示例 6：最简插件实用场景 — 维护模式](#8-示例-6最简插件实用场景--维护模式)
9. [示例 7：ServiceProvider 短信服务](#9-示例-7serviceprovider-短信服务)
10. [示例 8：多接口组合实战 — IP 黑名单](#10-示例-8多接口组合实战--ip-黑名单)
11. [示例 9：插件间通信 — 库存管理](#11-示例-9插件间通信--库存管理)
12. [示例 10：前台插件 — 用户反馈](#12-示例-10前台插件--用户反馈)
13. [进阶教程：从零构建一个完整插件](#13-进阶教程从零构建一个完整插件)
14. [进阶教程：多接口组合实战](#14-进阶教程多接口组合实战)
15. [进阶教程：插件间通信](#15-进阶教程插件间通信)
16. [进阶教程：自定义 UI 扩展点](#16-进阶教程自定义-ui-扩展点)
17. [进阶教程：前台插件开发](#17-进阶教程前台插件开发)
18. [注册与安装](#18-注册与安装)
19. [解耦规范](#19-解耦规范)
20. [预定义 UI 扩展点](#20-预定义-ui-扩展点)
21. [系统配置页集成规范](#21-系统配置页集成规范)
22. [可视化归属声明（LICENSE 强制要求）](#22-可视化归属声明license-强制要求)
23. [插件生命周期详解](#23-插件生命周期详解)
24. [ServiceRegistry 深入理解](#24-serviceregistry-深入理解)
25. [EventHook 深入理解](#25-eventhook-深入理解)
26. [UIExtension 渲染机制](#26-uiextension-渲染机制)
27. [URLProvider 路由机制](#27-urlprovider-路由机制)
28. [插件配置持久化](#28-插件配置持久化)
29. [调试技巧](#29-调试技巧)
30. [常见问题与排错](#30-常见问题与排错)
31. [插件开发检查清单](#31-插件开发检查清单)

***

## 1. 快速开始

### 创建插件目录

最简方式——复制示例目录并重命名：

```bash
cp -r plugins/sample_plugins/001_example_plugin/ plugins/my_plugin/
```

目录结构：

```
plugins/my_plugin/
├── __init__.py          # 可为空
└── plugin.py            # 插件主类
```

### 最小插件代码

```python
# plugins/my_plugin/plugin.py
from plugins.core.base import PluginInterface

class MyPlugin(PluginInterface):
    def __init__(self):
        super().__init__(
            plugin_id="my_plugin",
            name="My Plugin",
            version="0.1.0",
            description="我的插件",
        )

    def initialize(self) -> bool:
        return True

    def shutdown(self) -> bool:
        return True
```

### 注册到系统

在 `plugins/plugins.toml` 中添加：

```toml
[builtin.my_plugin]
name = "My Plugin"
module = "plugins.my_plugin"
class = "MyPlugin"
description = "我的插件"
version = "0.1.0"
enabled = true
```

验证：

```bash
uv run python manage.py check
# 应看到: 插件 My Plugin (ID: my_plugin) 初始化成功
```

> 📖 对应示例：`plugins/sample_plugins/001_example_plugin/`

***

## 2. 插件接口体系

ZASCA 插件系统提供四个核心接口，全部定义在 `plugins/core/base.py`：

```
PluginInterface          ← 必须实现（生命周期）
  ├── ServiceProvider    ← 可选（注册服务）
  ├── UIExtensionProvider ← 可选（注入 UI）
  └── URLProvider         ← 可选（注册路由）
```

| 接口                    | 必须实现的方法                                         | 用途                     |
| --------------------- | ----------------------------------------------- | ---------------------- |
| `PluginInterface`     | `initialize()`, `shutdown()`                    | 生命周期管理                 |
| `ServiceProvider`     | `get_service_name()`, `get_service_interface()` | 向 ServiceRegistry 注册服务 |
| `UIExtensionProvider` | `get_ui_extensions()`                           | 向页面模板注入内容              |
| `URLProvider`         | `get_url_patterns()`                            | 动态注册 URL 路由            |

多继承示例：

```python
class MyPlugin(
    PluginInterface,
    UIExtensionProvider,
    URLProvider,
):
    ...
```

### 接口组合速查表

| 你想要做什么                    | 需要实现的接口                                    |
| ------------------------- | ------------------------------------------ |
| 只想在系统启动/关闭时做些事情           | `PluginInterface`                          |
| 想提供一个可被其他模块发现的服务（如 IP 查询） | `PluginInterface + ServiceProvider`        |
| 想在页面上添加导航链接或配置面板          | `PluginInterface + UIExtensionProvider`    |
| 想拥有独立的页面和路由              | `PluginInterface + URLProvider`            |
| 想在页面上添加内容 + 有独立页面         | `PluginInterface + UIExtensionProvider + URLProvider` |
| 想提供可发现的服务 + 有独立页面         | `PluginInterface + ServiceProvider + URLProvider` |
| 全都要                       | `PluginInterface + ServiceProvider + UIExtensionProvider + URLProvider` |

***

## 3. 示例 1：最小可运行插件

**文件**：`plugins/sample_plugins/001_example_plugin/plugin.py`

这是最简插件——只实现 `PluginInterface`。它不提供任何服务、不注入 UI、不注册路由，但已经是一个合法的 ZASCA 插件。

### 完整代码解读

```python
import logging
from plugins.core.base import PluginInterface

logger = logging.getLogger(__name__)

class MyFirstPlugin(PluginInterface):

    def __init__(self):
        super().__init__(
            plugin_id="my_first_plugin",   # 唯一标识，必须与目录名一致
            name="My First Plugin",         # 显示名称
            version="0.1.0",                # 语义化版本号
            description="最小可运行插件示例",     # 插件描述
        )

    def initialize(self) -> bool:
        # 插件初始化逻辑，返回 True 表示成功
        # 这里可以做：读取配置、建立连接、注册钩子等
        logger.info(f"插件 {self.name} v{self.version} 初始化完成")
        return True

    def shutdown(self) -> bool:
        # 插件关闭逻辑，返回 True 表示成功
        # 这里可以做：断开连接、清理缓存、注销钩子等
        logger.info(f"插件 {self.name} 已关闭")
        return True
```

### 关键点详解

**`plugin_id` 的作用**：
- 它是插件在整个系统中的唯一标识
- 必须与插件目录名保持一致（如目录名 `my_first_plugin` → `plugin_id="my_first_plugin"`）
- 用于 `plugins.toml` 注册、`PluginRecord` 数据库记录、`ServiceRegistry` 服务查找

**`initialize()` 的调用时机**：
- 系统启动时，`PluginManager.load_all_builtin_plugins()` 会依次加载所有插件
- 加载成功后调用 `plugin.initialize()`
- 如果返回 `False`，系统会记录警告日志但不会阻止其他插件加载

**`shutdown()` 的调用时机**：
- 系统关闭时，`PluginManager.stop_all_plugins()` 按逆序调用所有插件的 `shutdown()`
- 应在此方法中释放资源、注销钩子、清理缓存

**`metadata` 属性**：
- `PluginInterface` 自动提供 `metadata` 只读属性，返回包含 id/name/version/description/enabled 的字典
- 可通过 `plugin.metadata` 访问

### 实践

1. 复制整个示例目录：`cp -r sample_plugins/001_example_plugin/ plugins/my_first_plugin/`
2. 修改 `plugin.py` 中的 `plugin_id` / `name` / `version` / `description`
3. 在 `plugins/plugins.toml` 中添加注册条目
4. 运行 `uv run python manage.py check` 确认插件被加载

### 常见用途

即使是最简插件，也有实际用途：

```python
class MaintenancePlugin(PluginInterface):
    """维护模式插件：初始化时设置系统为维护状态"""

    def __init__(self):
        super().__init__(
            plugin_id="maintenance",
            name="Maintenance Mode",
            version="1.0.0",
            description="系统维护模式开关",
        )

    def initialize(self) -> bool:
        import os
        os.environ["ZASCA_MAINTENANCE"] = "1"
        logger.info("系统已进入维护模式")
        return True

    def shutdown(self) -> bool:
        import os
        os.environ.pop("ZASCA_MAINTENANCE", None)
        logger.info("系统已退出维护模式")
        return True
```

***

## 4. 示例 2：ServiceProvider — 注册可发现服务

**文件**：`plugins/sample_plugins/002_demo_auth_plugin/plugin.py`

当插件提供了一项能力（IP 查询、短信发送等），通过 `ServiceProvider` 注册到 `ServiceRegistry`，其他模块无需 import 插件代码即可消费。

### 核心概念

```
┌─────────────────┐     注册      ┌─────────────────┐     查找      ┌─────────────────┐
│  插件（提供方）    │ ──────────→ │  ServiceRegistry │ ←────────── │  核心代码/其他插件  │
│  ServiceProvider │             │  (服务注册表)      │             │  (消费方)        │
└─────────────────┘             └─────────────────┘             └─────────────────┘
```

### 关键步骤

**1. 定义抽象接口**

```python
class IPLookupInterface:
    """IP 查询服务的抽象接口

    消费方应依赖此接口类型，而非具体实现。
    这样即使换了实现（比如从 ip-api.com 换到 ipinfo.io），
    消费方代码无需修改。
    """
    def lookup(self, ip: str) -> dict:
        raise NotImplementedError
```

**2. 插件实现 ServiceProvider**

```python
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
        self._cache.clear()  # 清理缓存
        return True

    # -- ServiceProvider 三个必须实现的方法 --

    def get_service_name(self) -> str:
        return "ip_lookup"

    def get_service_interface(self) -> Type:
        return IPLookupInterface

    def get_service(self) -> Any:
        return self  # 返回自身，因为本类实现了 IPLookupInterface

    # -- 业务逻辑（实现 IPLookupInterface） --

    def lookup(self, ip: str) -> Dict[str, Any]:
        if ip in self._cache:
            return self._cache[ip]
        result = self._do_lookup(ip)
        self._cache[ip] = result
        return result
```

**3. 消费方通过 ServiceRegistry 查找**

```python
from plugins.core.plugin_manager import get_plugin_manager

pm = get_plugin_manager()

# 方式一：按名称查找
service = pm.service_registry.get("ip_lookup")
if service:
    result = service.lookup("8.8.8.8")

# 方式二：按接口类型查找（推荐，更松耦合）
services = pm.service_registry.get_by_interface(IPLookupInterface)
for svc in services:
    result = svc.lookup("8.8.8.8")
```

### 自动注册机制

> ⚠️ 系统在加载插件时，如果发现插件同时是 `ServiceProvider`，会自动调用 `service_registry.register(provider)` 注册服务。你不需要手动注册。

源码位置：[plugin_manager.py](file:///home/supercmd/python/zascateam/ZASCA/plugins/core/plugin_manager.py#L55-L56)

```python
if isinstance(plugin_instance, ServiceProvider):
    self.service_registry.register(plugin_instance)
```

### 为什么要定义抽象接口？

抽象接口（如 `IPLookupInterface`）是解耦的关键：

```
❌ 不好的做法：消费方直接依赖具体实现
   from plugins.ip_lookup import IPLookupPlugin
   plugin = IPLookupPlugin()
   result = plugin.lookup("8.8.8.8")

✅ 好的做法：消费方依赖抽象接口
   services = pm.service_registry.get_by_interface(IPLookupInterface)
   result = services[0].lookup("8.8.8.8")
```

好处：
1. **可替换**：换一个实现，消费方代码无需修改
2. **可测试**：可以注册 Mock 实现进行单元测试
3. **松耦合**：消费方不需要 import 插件代码

### 实践

1. 复制示例目录：`cp -r sample_plugins/002_demo_auth_plugin/ plugins/my_service/`
2. 定义一个抽象接口类（如 `SmsSenderInterface`）
3. 让插件同时继承 `PluginInterface` 和 `ServiceProvider`
4. 在 `plugins.toml` 中注册插件
5. 在其他代码中通过 `ServiceRegistry` 消费服务

### 更多 ServiceProvider 示例

**短信发送服务**：

```python
class SmsSenderInterface:
    def send(self, phone: str, message: str) -> bool:
        raise NotImplementedError

class AliyunSmsPlugin(PluginInterface, ServiceProvider):
    def __init__(self):
        super().__init__(
            plugin_id="aliyun_sms",
            name="Aliyun SMS Plugin",
            version="1.0.0",
            description="通过阿里云发送短信",
        )

    def get_service_name(self) -> str:
        return "sms_sender"

    def get_service_interface(self) -> Type:
        return SmsSenderInterface

    def get_service(self) -> Any:
        return self

    def send(self, phone: str, message: str) -> bool:
        # 调用阿里云 SMS API
        ...
        return True
```

**存储服务**：

```python
class StorageInterface:
    def upload(self, key: str, data: bytes) -> str:
        raise NotImplementedError
    def download(self, key: str) -> bytes:
        raise NotImplementedError

class S3StoragePlugin(PluginInterface, ServiceProvider):
    def get_service_name(self) -> str:
        return "storage"

    def get_service_interface(self) -> Type:
        return StorageInterface

    def get_service(self) -> Any:
        return self
```

***

## 5. 示例 3：EventHook — 响应系统事件

**文件**：`plugins/sample_plugins/003_email_notification_plugin/plugin.py`

插件通过 `PluginManager.register_hook()` 注册事件处理器，核心代码在特定时机调用 `trigger_hook()` 触发。

### 核心概念

```
┌─────────────────┐   register_hook    ┌─────────────────┐
│  插件（监听方）    │ ────────────────→ │  PluginManager   │
│  _on_user_login  │                    │  hooks: {        │
│  _on_host_change │                    │    "user_login":  │
└─────────────────┘                    │      [handler1,  │
                                       │       handler2],  │
┌─────────────────┐   trigger_hook     │    "host_change": │
│  核心代码（触发方） │ ────────────────→ │      [handler3]   │
│  用户登录后触发    │                    │  }               │
└─────────────────┘                    └─────────────────┘
```

### 注册处理器

```python
class AuditLogPlugin(PluginInterface):
    def __init__(self):
        super().__init__(
            plugin_id="audit_log",
            name="Audit Log Plugin",
            version="1.0.0",
            description="记录系统关键操作的审计日志",
        )
        self._log_entries: List[Dict] = []

    def initialize(self) -> bool:
        from plugins.core.plugin_manager import get_plugin_manager
        pm = get_plugin_manager()

        # 注册多个钩子处理器
        pm.register_hook("user_login").register(self._on_user_login)
        pm.register_hook("product_created").register(self._on_product_created)
        pm.register_hook("host_status_changed").register(self._on_host_status_changed)

        logger.info(f"初始化 {self.name}，已注册 3 个钩子")
        return True

    def shutdown(self) -> bool:
        from plugins.core.plugin_manager import get_plugin_manager
        pm = get_plugin_manager()

        # 注销所有钩子处理器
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
```

### 核心代码触发钩子

```python
from plugins.core.plugin_manager import get_plugin_manager

pm = get_plugin_manager()

# 用户登录时
pm.trigger_hook("user_login", user=request.user)

# 产品创建时
pm.trigger_hook("product_created", product=product_instance, user=request.user)

# 主机状态变更时
pm.trigger_hook("host_status_changed", host=host_instance, old_status="offline", new_status="online")
```

### EventHook 执行流程

1. `register_hook("event_name")` — 创建或获取 `EventHook` 对象
2. `hook.register(handler)` — 将处理器函数添加到 `EventHook.handlers` 列表
3. `trigger_hook("event_name", **kwargs)` — 依次调用所有处理器，返回结果列表
4. `hook.unregister(handler)` — 从列表中移除处理器

### 处理器签名

处理器函数接收关键字参数，参数由触发方决定：

```python
# 触发方
pm.trigger_hook("user_login", user=request.user, ip="1.2.3.4")

# 处理方
def _on_user_login(self, user=None, ip=None, **kwargs):
    # 使用 **kwargs 接收额外参数，保证前向兼容
    logger.info(f"用户 {user.username} 从 {ip} 登录")
```

> 💡 建议处理器始终使用 `**kwargs`，这样触发方新增参数时不会导致处理器报错。

### EventHook vs Django Signals

| 特性       | EventHook（插件系统）          | Django Signals          |
| -------- | -------------------------- | ----------------------- |
| 触发方式     | `pm.trigger_hook()`        | `signal.send()`         |
| 注册方式     | `pm.register_hook().register()` | `@receiver(signal)`   |
| 适用场景     | 插件间通信、业务事件               | ORM 事件（post_save 等）     |
| 耦合度      | 通过 PluginManager 解耦       | 通过 Django dispatch 解耦   |
| 返回值      | 收集所有处理器返回值               | 无返回值收集                  |
| 推荐使用时机   | 业务逻辑事件（用户登录、产品创建等）       | 数据变更事件（模型保存、删除等）        |

> 💡 如果你的插件需要响应 Django ORM 信号（如 `post_save`），请直接使用 Django signals 框架，无需经过 PluginManager。参考 `plugins/signals.py` 中的实际用法。

### 实践

1. 复制示例目录：`cp -r sample_plugins/003_email_notification_plugin/ plugins/my_hook_plugin/`
2. 在 `initialize()` 中注册钩子处理器
3. 在 `shutdown()` 中注销处理器
4. 在核心代码中调用 `trigger_hook()` 触发事件

***

## 6. 示例 4：UIExtensionProvider — 注入页面内容

**文件**：`plugins/sample_plugins/004_ui_extension_plugin/plugin.py`

通过 `UIExtensionProvider`，插件可以在核心系统预定义的扩展点（slot）中注入内容，**无需修改核心模板**。

### 核心概念

```
┌─────────────────┐  get_ui_extensions()  ┌─────────────────┐  {% plugin_extensions %}  ┌─────────────────┐
│  插件             │ ───────────────────→ │  PluginManager   │ ────────────────────────→ │  页面模板         │
│  UIExtension     │                       │  _ui_extensions  │                          │  渲染扩展内容      │
│  Provider        │                       │  {slot: [ext]}   │                          │                 │
└─────────────────┘                       └─────────────────┘                          └─────────────────┘
```

### UIExtension 属性详解

| 属性                 | 类型         | 必填 | 说明                                                          |
| ------------------ | ---------- | -- | ----------------------------------------------------------- |
| `extension_type`   | `str`      | ✅  | `NAV_ITEM` / `SECTION` / `TEMPLATE` / `HTML` / `FORM_FIELD` |
| `slot`             | `str`      | ✅  | 扩展点名称（由核心模板预定义）                                             |
| `html`             | `str`      | 否  | 内联 HTML（适合简单内容）                                             |
| `template_name`    | `str`      | 否  | Django 模板路径（适合复杂内容）                                         |
| `context_callback` | `callable` | 否  | 可选回调，为模板提供上下文数据                                             |
| `order`            | `int`      | 否  | 同 slot 内排序权重，越小越靠前（默认 0）                                    |
| `label`            | `str`      | 否  | 扩展的标签文本                                                     |
| `field_name`       | `str`      | 否  | FORM_FIELD 类型的字段名                                            |
| `field_config`     | `dict`     | 否  | FORM_FIELD 类型的字段配置                                           |

### extension_type 详解

| 类型           | 常量值           | 用途                | 示例                    |
| ------------ | ------------- | ----------------- | --------------------- |
| `NAV_ITEM`   | `"nav_item"`  | 侧边栏导航链接           | 添加"系统监控"导航项           |
| `SECTION`    | `"section"`   | 页面区块              | 添加一个面板区块              |
| `TEMPLATE`   | `"template"`  | Django 模板渲染       | 渲染一个完整的模板文件           |
| `HTML`       | `"html"`      | 内联 HTML           | 插入一段 HTML 代码          |
| `FORM_FIELD` | `"form_field"` | 表单字段              | 在表单中添加一个输入框           |

### 注入侧边栏导航

```python
def get_ui_extensions(self):
    from django.urls import reverse
    url = reverse("admin:admin_plugins:monitor")

    return [
        UIExtension(
            extension_type=UIExtension.NAV_ITEM,
            slot="admin_sidebar_plugins",
            html=(
                f'<a href="{url}" '
                f'class="flex items-center gap-3 px-4 '
                f'py-2.5 rounded-md text-sm font-medium '
                f'transition text-white/70 '
                f'hover:bg-white/5 hover:text-white">'
                f'<span class="material-symbols-rounded '
                f'text-lg shrink-0 text-cyan-400">'
                f'monitoring</span>'
                f'<span>系统监控</span>'
                # ↓ 归属徽章（LICENSE 强制要求）
                f'<span class="ml-auto text-[10px] '
                f'px-1.5 py-0.5 rounded '
                f'bg-cyan-500/10 text-cyan-400 '
                f'border border-cyan-500/20 '
                f'font-medium">Plugin</span></a>'
            ),
            order=20,
        ),
    ]
```

### 注入模板区块（带上下文）

```python
def _get_data(self):
    """context_callback：为模板提供上下文数据

    注意：返回的上下文中必须包含 plugin_name 和
    plugin_attribution 字段，这是 LICENSE 强制要求。
    """
    data = {"cpu": 45, "memory": 72}
    data["plugin_name"] = self.name
    data["plugin_attribution"] = f"Provided by {self.name} (ZASCA Plugin)"
    return data

def get_ui_extensions(self):
    return [
        UIExtension(
            extension_type=UIExtension.TEMPLATE,
            slot="system_config_after_sections",
            template_name="my_plugin/_section.html",
            context_callback=self._get_data,
            order=20,
        ),
    ]
```

### 模板中的渲染标签

```html
{% load plugin_extensions %}

<!-- 渲染指定 slot 的所有扩展 -->
{% plugin_extensions "system_config_after_sections" %}

<!-- 渲染侧边栏导航 -->
{% plugin_nav_items %}

<!-- 条件判断 -->
{% plugin_has_extensions "host_form_after_auth" as has_ext %}
{% if has_ext %}
  <div class="plugin-sections">
    {% plugin_extensions "host_form_after_auth" %}
  </div>
{% endif %}
```

### UIExtension.render() 渲染逻辑

源码位置：[base.py](file:///home/supercmd/python/zascateam/ZASCA/plugins/core/base.py#L168-L188)

```python
def render(self, request=None) -> str:
    if self.html:
        return mark_safe(self.html)  # 优先使用内联 HTML

    if self.template_name:
        render_ctx = {}
        if self.context_callback:
            extra = self.context_callback()
            if extra:
                render_ctx.update(extra)
        return mark_safe(
            render_to_string(
                self.template_name, render_ctx,
                request=request,
            )
        )

    return ''
```

渲染优先级：`html` > `template_name` > 空字符串

### 同一 Slot 多个扩展的排序

当多个插件向同一 slot 注入扩展时，按 `order` 值升序排列：

```python
# 插件 A
UIExtension(slot="admin_sidebar_plugins", order=10, ...)  # 排第一

# 插件 B
UIExtension(slot="admin_sidebar_plugins", order=20, ...)  # 排第二

# 插件 C
UIExtension(slot="admin_sidebar_plugins", order=5, ...)   # 排最前
```

排序逻辑源码：

```python
self._ui_extensions[slot].sort(key=lambda e: e.order)
```

***

## 7. 示例 5：完整功能插件 — URLProvider + 独立 App + Django 信号

**目录**：`plugins/sample_plugins/005_full_featured_plugin/`

这是最完整的示例，展示拥有自己 URL 路由、视图、模板、模型的独立插件，并通过 Django 信号与系统配置页松耦合。**本目录已包含所有必要文件，`cp -r`** **即可使用。**

### 快速起步

```bash
# 复制整个示例目录，改个名字就能用
cp -r plugins/sample_plugins/005_full_featured_plugin/ plugins/announcement/
```

### 目录结构

```
005_full_featured_plugin/        ← 复制此目录即可
├── __init__.py
├── plugin.py                    ← 插件主类（三接口）
├── apps.py                      ← Django AppConfig（含信号注册）
├── signals.py                   ← Django 信号处理器
├── models.py                    ← 数据模型
├── views_admin.py               ← 管理视图
├── urls_admin.py                ← 管理路由
├── migrations/
│   └── __init__.py
└── templates/announcement/
    ├── list.html                ← 公告列表页
    ├── form.html                ← 新建公告页
    └── _config_section.html     ← UI 扩展模板（无独立保存按钮）
```

### plugin.py — 插件主类

```python
class AnnouncementPlugin(
    PluginInterface, UIExtensionProvider, URLProvider
):
    def __init__(self):
        super().__init__(
            plugin_id="announcement",
            name="Announcement Plugin",
            version="1.0.0",
            description="站点公告管理，支持在系统设置中配置",
        )

    # -- UIExtensionProvider 实现 --

    def _get_config_context(self):
        """为系统设置区块提供模板上下文"""
        try:
            from django.apps import apps
            PluginConfiguration = apps.get_model("plugins", "PluginConfiguration")
            PluginRecord = apps.get_model("plugins", "PluginRecord")
            record = PluginRecord.objects.get(plugin_id="announcement")
            enabled = PluginConfiguration.objects.filter(
                plugin=record, key="enabled"
            ).first()
            return {
                "announcement_enabled": enabled.value == "true" if enabled else False,
                "plugin_name": self.name,
                "plugin_attribution": f"Provided by {self.name} (ZASCA Plugin)",
            }
        except Exception:
            return {
                "announcement_enabled": False,
                "plugin_name": self.name,
                "plugin_attribution": f"Provided by {self.name} (ZASCA Plugin)",
            }

    def get_ui_extensions(self) -> List[UIExtension]:
        return [
            UIExtension(
                extension_type=UIExtension.NAV_ITEM,
                slot="admin_sidebar_plugins",
                html=...,  # 侧边栏导航 + Plugin 徽章
                order=30,
            ),
            UIExtension(
                extension_type=UIExtension.TEMPLATE,
                slot="system_config_after_sections",
                template_name="announcement/_config_section.html",
                context_callback=self._get_config_context,
                order=30,
            ),
        ]

    # -- URLProvider 实现 --

    def get_url_patterns(self) -> List[dict]:
        return [
            {
                "prefix": "announcement/",
                "module": "plugins.announcement.urls_admin",
                "namespace": "admin_plugins",
                "section": URLProvider.ADMIN,
            },
        ]
```

### apps.py — Django AppConfig

```python
class AnnouncementAppConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "plugins.announcement"
    label = "announcement"
    verbose_name = "公告管理插件"

    def ready(self):
        import plugins.announcement.signals  # 注册信号处理器
```

> ⚠️ `ready()` 中导入 `signals` 模块是必须的，否则 `@receiver` 装饰器不会生效。

### models.py — 数据模型

```python
class Announcement(models.Model):
    title = models.CharField(max_length=200)
    content = models.TextField()
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        app_label = "announcement"  # 必须设置，与 AppConfig.label 一致
        ordering = ["-created_at"]
```

> ⚠️ `app_label` 必须设置，且与 `apps.py` 中的 `label` 一致。

### signals.py — Django 信号处理器

```python
from django.dispatch import receiver
from django.apps import apps
from apps.dashboard.signals import system_config_saved

@receiver(system_config_saved)
def on_system_config_saved(sender, request, **kwargs):
    if "announcement_enabled" not in request.POST:
        return  # 不是本插件的表单提交，跳过

    try:
        PluginRecord = apps.get_model("plugins", "PluginRecord")
        PluginConfiguration = apps.get_model("plugins", "PluginConfiguration")
        record, _ = PluginRecord.objects.get_or_create(
            plugin_id="announcement",
            defaults={...},
        )

        # 保存普通字段
        enabled = request.POST.get("announcement_enabled") == "on"
        PluginConfiguration.objects.update_or_create(
            plugin=record, key="enabled",
            defaults={"value": "true" if enabled else "false"},
        )

        # 保存敏感字段（仅在有值时更新）
        api_key = request.POST.get("announcement_api_key", "")
        if api_key:
            PluginConfiguration.objects.update_or_create(
                plugin=record, key="api_key",
                defaults={"value": api_key},
            )
    except Exception:
        logger.warning("保存公告插件配置失败")
```

### views_admin.py — 管理视图

```python
from django.apps import apps
from django.contrib import messages
from django.shortcuts import redirect, render

# ✅ 延迟导入核心装饰器
def _get_admin_required():
    from apps.accounts.provider_decorators import admin_required
    return admin_required

@_get_admin_required()
def announcement_list(request):
    Announcement = apps.get_model("announcement", "Announcement")  # ✅ 通过 apps.get_model
    announcements = Announcement.objects.all()
    return render(request, "announcement/list.html", {
        "announcements": announcements,
        "plugin_name": "Announcement Plugin",
        "plugin_attribution": "Provided by Announcement Plugin (ZASCA Plugin)",
    })
```

### urls_admin.py — 管理路由

```python
from django.urls import path
from . import views_admin

app_name = "admin_plugins"

urlpatterns = [
    path("", views_admin.announcement_list, name="announcement_list"),
    path("create/", views_admin.announcement_create, name="announcement_create"),
]
```

### 安装步骤

```bash
# 1. 复制示例目录
cp -r plugins/sample_plugins/005_full_featured_plugin/ plugins/announcement/

# 2. 在 config/settings.py 的 INSTALLED_APPS 中添加：
#    "plugins.announcement",

# 3. 在 plugins/plugins.toml 中添加：
#    [builtin.announcement]
#    name = "Announcement Plugin"
#    module = "plugins.announcement"
#    class = "AnnouncementPlugin"
#    description = "站点公告管理"
#    version = "1.0.0"
#    enabled = true

# 4. 创建迁移
uv run python manage.py makemigrations announcement

# 5. 执行迁移
uv run python manage.py migrate

# 6. 验证
uv run python manage.py check
```

***

## 8. 示例 6：最简插件实用场景 — 维护模式

**目录**：`plugins/sample_plugins/006_maintenance_mode_plugin/`

即使是最简插件（只实现 PluginInterface），也有实际用途。本示例演示如何通过 `initialize()`/`shutdown()` 控制系统维护状态。

### 完整代码

```python
# plugins/sample_plugins/006_maintenance_mode_plugin/plugin.py

import logging
from plugins.core.base import PluginInterface

logger = logging.getLogger(__name__)

class MaintenanceModePlugin(PluginInterface):
    """维护模式插件：初始化时设置系统为维护状态"""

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
```

### 其他模块检查维护状态

```python
# 方式一：通过环境变量
import os
if os.environ.get("ZASCA_MAINTENANCE") == "1":
    return HttpResponse("系统维护中", status=503)

# 方式二：通过插件管理器
from plugins.core.plugin_manager import get_plugin_manager
pm = get_plugin_manager()
plugin = pm.get_plugin("maintenance_mode")
if plugin and plugin.is_active:
    return HttpResponse("系统维护中", status=503)
```

### 安装

```bash
cp -r plugins/sample_plugins/006_maintenance_mode_plugin/ plugins/maintenance_mode/
```

```toml
# plugins/plugins.toml
[builtin.maintenance_mode]
name = "Maintenance Mode Plugin"
module = "plugins.maintenance_mode"
class = "MaintenanceModePlugin"
description = "系统维护模式开关"
version = "1.0.0"
enabled = true   # 设为 false 退出维护模式
```

***

## 9. 示例 7：ServiceProvider 短信服务

**目录**：`plugins/sample_plugins/007_sms_service_plugin/`

本示例演示如何通过 ServiceProvider 注册一个短信发送服务，其他模块可以通过 ServiceRegistry 发现并消费。

### 完整代码

```python
# plugins/sample_plugins/007_sms_service_plugin/plugin.py

import logging
from typing import Any, Dict, List, Type
from plugins.core.base import PluginInterface, ServiceProvider

logger = logging.getLogger(__name__)

class SmsSenderInterface:
    """短信发送服务的抽象接口"""
    def send(self, phone: str, message: str) -> bool:
        raise NotImplementedError
    def send_batch(self, phones: List[str], message: str) -> Dict[str, bool]:
        raise NotImplementedError
    def get_balance(self) -> int:
        raise NotImplementedError

class SmsServicePlugin(PluginInterface, ServiceProvider):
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
        logger.info(f"关闭 {self.name}，本次运行发送: {self._sent_count} 条")
        return True

    # -- ServiceProvider 实现 --
    def get_service_name(self) -> str:
        return "sms_sender"
    def get_service_interface(self) -> Type:
        return SmsSenderInterface
    def get_service(self) -> Any:
        return self

    # -- 业务逻辑 --
    def send(self, phone: str, message: str) -> bool:
        if self._balance <= 0:
            logger.warning(f"短信余额不足，无法发送至 {phone}")
            return False
        success = self._do_send(phone, message)
        if success:
            self._balance -= 1
            self._sent_count += 1
        return success

    def send_batch(self, phones: List[str], message: str) -> Dict[str, bool]:
        return {phone: self.send(phone, message) for phone in phones}

    def get_balance(self) -> int:
        return self._balance

    def _do_send(self, phone: str, message: str) -> bool:
        logger.info(f"[模拟发送] {phone}: {message}")
        return True
```

### 消费方使用

```python
from plugins.core.plugin_manager import get_plugin_manager
from plugins.sms_service.plugin import SmsSenderInterface

pm = get_plugin_manager()

# 按名称查找
sms = pm.service_registry.get("sms_sender")
if sms:
    sms.send("13800138000", "您的验证码是 123456")

# 按接口类型查找（推荐）
services = pm.service_registry.get_by_interface(SmsSenderInterface)
for svc in services:
    balance = svc.get_balance()
    svc.send("13800138000", "您的验证码是 123456")
```

### 安装

```bash
cp -r plugins/sample_plugins/007_sms_service_plugin/ plugins/sms_service/
```

```toml
# plugins/plugins.toml
[builtin.sms_service]
name = "SMS Service Plugin"
module = "plugins.sms_service"
class = "SmsServicePlugin"
description = "短信发送服务"
version = "1.0.0"
enabled = true
```

***

## 10. 示例 8：多接口组合实战 — IP 黑名单

**目录**：`plugins/sample_plugins/008_ip_blacklist_plugin/`

本示例同时使用三个可选接口：ServiceProvider + UIExtensionProvider + EventHook，演示典型的多接口组合场景。

### 接口组合

```
IPBlacklistPlugin
  ├── PluginInterface       ← 生命周期管理
  ├── ServiceProvider       ← 提供 IP 黑名单查询服务
  ├── UIExtensionProvider   ← 侧边栏注入导航链接
  └── EventHook             ← 监听 user_login 事件
```

### 核心代码

```python
# plugins/sample_plugins/008_ip_blacklist_plugin/plugin.py

class IPBlacklistInterface:
    def is_blocked(self, ip: str) -> bool:
        raise NotImplementedError
    def block_ip(self, ip: str, reason: str = "") -> None:
        raise NotImplementedError
    def unblock_ip(self, ip: str) -> None:
        raise NotImplementedError
    def get_blocked_ips(self) -> Dict[str, str]:
        raise NotImplementedError
    def get_block_reason(self, ip: str) -> Optional[str]:
        raise NotImplementedError

class IPBlacklistPlugin(PluginInterface, ServiceProvider, UIExtensionProvider):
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
        pm.register_hook("user_login").register(self._on_user_login)
        return True

    def shutdown(self) -> bool:
        from plugins.core.plugin_manager import get_plugin_manager
        pm = get_plugin_manager()
        hook = pm.get_hook("user_login")
        if hook:
            hook.unregister(self._on_user_login)
        self._blacklist.clear()
        return True

    # ServiceProvider
    def get_service_name(self) -> str:
        return "ip_blacklist"
    def get_service_interface(self) -> Type:
        return IPBlacklistInterface
    def get_service(self) -> Any:
        return self

    # 业务逻辑
    def is_blocked(self, ip: str) -> bool:
        return ip in self._blacklist
    def block_ip(self, ip: str, reason: str = "") -> None:
        self._blacklist[ip] = reason or "未指定原因"
    def unblock_ip(self, ip: str) -> None:
        self._blacklist.pop(ip, None)
    def get_blocked_ips(self) -> Dict[str, str]:
        return dict(self._blacklist)
    def get_block_reason(self, ip: str) -> Optional[str]:
        return self._blacklist.get(ip)

    # EventHook 处理器
    def _on_user_login(self, user=None, **kwargs):
        logger.info(f"[IP Blacklist] 检查用户 {getattr(user, 'username', '')} 的登录 IP")

    # UIExtensionProvider
    def get_ui_extensions(self) -> List[UIExtension]:
        return [
            UIExtension(
                extension_type=UIExtension.NAV_ITEM,
                slot="admin_sidebar_plugins",
                html=...,  # 侧边栏导航 + Plugin 徽章
                order=25,
            ),
        ]
```

### 消费方使用

```python
from plugins.core.plugin_manager import get_plugin_manager
from plugins.ip_blacklist.plugin import IPBlacklistInterface

pm = get_plugin_manager()
services = pm.service_registry.get_by_interface(IPBlacklistInterface)
if services:
    blacklist = services[0]
    if blacklist.is_blocked(request.META.get("REMOTE_ADDR")):
        return HttpResponseForbidden("IP 已被封禁")
```

### 安装

```bash
cp -r plugins/sample_plugins/008_ip_blacklist_plugin/ plugins/ip_blacklist/
```

```toml
# plugins/plugins.toml
[builtin.ip_blacklist]
name = "IP Blacklist Plugin"
module = "plugins.ip_blacklist"
class = "IPBlacklistPlugin"
description = "IP 黑名单管理"
version = "1.0.0"
enabled = true
```

***

## 11. 示例 9：插件间通信 — 库存管理

**目录**：`plugins/sample_plugins/009_inventory_plugin/`

本示例演示两种插件间通信方式：
1. **EventHook**：监听 `product_created` 事件，自动扣减库存
2. **ServiceRegistry**：提供库存查询服务 + 消费短信服务

### 通信流程

```
核心代码触发 product_created 事件
  → InventoryPlugin._on_product_created() 扣减库存
    → 库存不足时，通过 ServiceRegistry 查找 sms_sender 服务
      → 如果短信服务可用，发送库存告警短信
```

### 核心代码

```python
# plugins/sample_plugins/009_inventory_plugin/plugin.py

class InventoryInterface:
    def get_stock(self, product_id: str) -> int:
        raise NotImplementedError
    def set_stock(self, product_id: str, quantity: int) -> None:
        raise NotImplementedError
    def get_low_stock_products(self) -> Dict[str, int]:
        raise NotImplementedError

class InventoryPlugin(PluginInterface, ServiceProvider, UIExtensionProvider):
    LOW_STOCK_THRESHOLD = 10

    def initialize(self) -> bool:
        from plugins.core.plugin_manager import get_plugin_manager
        pm = get_plugin_manager()
        pm.register_hook("product_created").register(self._on_product_created)
        pm.register_hook("host_status_changed").register(self._on_host_status_changed)
        return True

    # EventHook 处理器
    def _on_product_created(self, product=None, user=None, **kwargs):
        product_id = str(getattr(product, "id", "unknown"))
        self._stock[product_id] = self._stock.get(product_id, 0)
        logger.info(f"[库存] 产品 {product_id} 创建")

    # 插件间通信：消费其他插件的服务
    def _send_low_stock_alert(self, product_id: str, quantity: int):
        logger.warning(f"[库存告警] 产品 {product_id} 库存不足: {quantity}")
        try:
            from plugins.core.plugin_manager import get_plugin_manager
            pm = get_plugin_manager()
            sms_service = pm.service_registry.get("sms_sender")
            if sms_service and hasattr(sms_service, "send"):
                sms_service.send("13800138000", f"库存告警: 产品 {product_id} 库存仅剩 {quantity}")
        except Exception as e:
            logger.error(f"[库存告警] 发送告警失败: {e}")
```

### 安装

```bash
cp -r plugins/sample_plugins/009_inventory_plugin/ plugins/inventory/
```

```toml
# plugins/plugins.toml
[builtin.inventory]
name = "Inventory Plugin"
module = "plugins.inventory"
class = "InventoryPlugin"
description = "库存管理，监听产品创建事件并扣减库存"
version = "1.0.0"
enabled = true
```

***

## 12. 示例 10：前台插件 — 用户反馈

**目录**：`plugins/sample_plugins/010_front_feedback_plugin/`

本示例演示前台（用户端）插件开发，与后台插件的核心区别在于**样式公式**和**路由区域**。

### 目录结构

```
010_front_feedback_plugin/
├── __init__.py
├── plugin.py              ← 插件主类（MD3 样式 + PUBLIC 路由）
├── apps.py                ← Django AppConfig
├── views_public.py        ← 前台视图
├── urls_public.py         ← 前台路由
└── templates/front_feedback/
    └── form.html          ← 反馈表单（MD3 样式）
```

### 前台 vs 后台关键区别

| 项目   | 后台                     | 前台                          |
| ---- | ---------------------- | --------------------------- |
| 样式   | `slate/cyan` 色系        | `md:` 命名空间（MD3）             |
| 路由区域 | `URLProvider.ADMIN`     | `URLProvider.PUBLIC`        |
| 命名空间 | `admin_plugins`         | `public_plugins`            |
| 视图文件 | `views_admin.py`        | `views_public.py`           |
| 路由文件 | `urls_admin.py`         | `urls_public.py`            |
| 图标颜色 | `text-cyan-400`         | `text-md-primary`           |
| 卡片样式 | `bg-slate-950/70 ...`   | `bg-md-surface-container/70 ...` |
| 输入框  | `bg-slate-900/50 ...`   | `bg-md-surface/50 ...`      |
| 按钮   | `bg-cyan-600 ...`       | `bg-md-primary ...`         |

### 核心代码

```python
# plugins/sample_plugins/010_front_feedback_plugin/plugin.py

class FrontFeedbackPlugin(PluginInterface, UIExtensionProvider, URLProvider):
    def __init__(self):
        super().__init__(
            plugin_id="front_feedback",
            name="Front Feedback Plugin",
            version="1.0.0",
            description="用户反馈插件（前台），演示 MD3 样式",
        )

    # UIExtensionProvider — 前台导航（MD3 样式）
    def get_ui_extensions(self) -> List[UIExtension]:
        return [
            UIExtension(
                extension_type=UIExtension.NAV_ITEM,
                slot="front_sidebar_plugins",
                html=(
                    f'<a href="{url}" '
                    f'class="flex items-center gap-3 px-4 py-2.5 '
                    f'rounded-md text-sm font-medium transition '
                    f'text-md-on-surface-variant ...">'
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

    # URLProvider — 前台路由
    def get_url_patterns(self) -> List[dict]:
        return [
            {
                "prefix": "feedback/",
                "module": "plugins.front_feedback.urls_public",
                "namespace": "public_plugins",      # 前台命名空间
                "section": URLProvider.PUBLIC,       # 前台路由区域
            },
        ]
```

### 安装

```bash
cp -r plugins/sample_plugins/010_front_feedback_plugin/ plugins/front_feedback/
```

```python
# config/settings.py → INSTALLED_APPS
INSTALLED_APPS = [
    # ...
    "plugins.front_feedback",
]
```

```toml
# plugins/plugins.toml
[builtin.front_feedback]
name = "Front Feedback Plugin"
module = "plugins.front_feedback"
class = "FrontFeedbackPlugin"
description = "用户反馈插件（前台）"
version = "1.0.0"
enabled = true
```

***

## 13. 进阶教程：从零构建一个完整插件

本节将手把手带你从零构建一个「系统监控」插件，涵盖从需求分析到最终验证的全流程。

### 第一步：需求分析

| 问题                 | 回答             |
| ------------------ | -------------- |
| 插件的核心功能是什么？        | 在后台显示 CPU/内存/磁盘监控面板 |
| 是否需要向系统注册可发现的服务？   | 否              |
| 是否需要向前端页面注入 UI 内容？ | 是 — 侧边栏导航 + 系统设置区块 |
| 是否需要注册独立的 URL 路由？  | 是 — 独立监控面板页面    |
| 是否需要自有数据模型？        | 否 — 只读取系统实时数据   |
| 是否需要响应系统事件？        | 否              |
| 是否需要注入系统配置页？       | 是 — 刷新间隔配置      |
| UI 内容属于前台还是后台？     | 后台              |

### 第二步：接口选型

根据需求分析，选择：`PluginInterface + UIExtensionProvider + URLProvider`

### 第三步：创建目录结构

```bash
mkdir -p plugins/system_monitor/templates/system_monitor
touch plugins/system_monitor/__init__.py
touch plugins/system_monitor/plugin.py
touch plugins/system_monitor/urls_admin.py
touch plugins/system_monitor/views_admin.py
touch plugins/system_monitor/apps.py
touch plugins/system_monitor/signals.py
```

### 第四步：编写插件主类

```python
# plugins/system_monitor/plugin.py
import logging
from typing import List

from plugins.core.base import (
    PluginInterface,
    UIExtension,
    UIExtensionProvider,
    URLProvider,
)

logger = logging.getLogger(__name__)


class SystemMonitorPlugin(PluginInterface, UIExtensionProvider, URLProvider):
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

    def _get_monitor_data(self):
        import psutil
        try:
            data = {
                "cpu_percent": psutil.cpu_percent(),
                "memory_percent": psutil.virtual_memory().percent,
                "disk_percent": psutil.disk_usage("/").percent,
            }
        except ImportError:
            data = {
                "cpu_percent": 0,
                "memory_percent": 0,
                "disk_percent": 0,
            }
        data["plugin_name"] = self.name
        data["plugin_attribution"] = f"Provided by {self.name} (ZASCA Plugin)"
        return data

    def _get_config_context(self):
        try:
            from django.apps import apps
            PluginConfiguration = apps.get_model("plugins", "PluginConfiguration")
            PluginRecord = apps.get_model("plugins", "PluginRecord")
            record = PluginRecord.objects.get(plugin_id="system_monitor")
            interval = PluginConfiguration.objects.filter(
                plugin=record, key="refresh_interval"
            ).first()
            return {
                "refresh_interval": interval.value if interval else "30",
                "plugin_name": self.name,
                "plugin_attribution": f"Provided by {self.name} (ZASCA Plugin)",
            }
        except Exception:
            return {
                "refresh_interval": "30",
                "plugin_name": self.name,
                "plugin_attribution": f"Provided by {self.name} (ZASCA Plugin)",
            }

    def get_ui_extensions(self) -> List[UIExtension]:
        try:
            from django.urls import reverse
            monitor_url = reverse("admin:admin_plugins:monitor_dashboard")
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
                template_name="system_monitor/_config_section.html",
                context_callback=self._get_config_context,
                order=20,
            ),
        ]

    def get_url_patterns(self) -> List[dict]:
        return [
            {
                "prefix": "monitor/",
                "module": "plugins.system_monitor.urls_admin",
                "namespace": "admin_plugins",
                "section": URLProvider.ADMIN,
            },
        ]
```

### 第五步：编写视图和路由

```python
# plugins/system_monitor/views_admin.py
from django.apps import apps
from django.shortcuts import render


def _get_admin_required():
    from apps.accounts.provider_decorators import admin_required
    return admin_required


@_get_admin_required()
def monitor_dashboard(request):
    return render(request, "system_monitor/dashboard.html", {
        "plugin_name": "System Monitor Plugin",
        "plugin_attribution": "Provided by System Monitor Plugin (ZASCA Plugin)",
    })
```

```python
# plugins/system_monitor/urls_admin.py
from django.urls import path
from . import views_admin

app_name = "admin_plugins"

urlpatterns = [
    path("", views_admin.monitor_dashboard, name="monitor_dashboard"),
]
```

### 第六步：编写 AppConfig 和信号

```python
# plugins/system_monitor/apps.py
from django.apps import AppConfig


class SystemMonitorAppConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "plugins.system_monitor"
    label = "system_monitor"
    verbose_name = "系统监控插件"

    def ready(self):
        import plugins.system_monitor.signals
```

```python
# plugins/system_monitor/signals.py
import logging
from django.dispatch import receiver
from django.apps import apps
from apps.dashboard.signals import system_config_saved

logger = logging.getLogger(__name__)


@receiver(system_config_saved)
def on_system_config_saved(sender, request, **kwargs):
    if "system_monitor_refresh_interval" not in request.POST:
        return
    try:
        PluginRecord = apps.get_model("plugins", "PluginRecord")
        PluginConfiguration = apps.get_model("plugins", "PluginConfiguration")
        record, _ = PluginRecord.objects.get_or_create(
            plugin_id="system_monitor",
            defaults={
                "name": "System Monitor Plugin",
                "version": "1.0.0",
                "description": "系统监控插件",
                "is_active": True,
            },
        )
        interval = request.POST.get("system_monitor_refresh_interval", "30")
        PluginConfiguration.objects.update_or_create(
            plugin=record, key="refresh_interval",
            defaults={"value": interval},
        )
    except Exception:
        logger.warning("保存系统监控插件配置失败")
```

### 第七步：编写模板

```html
<!-- plugins/system_monitor/templates/system_monitor/_config_section.html -->
{% load plugin_extensions %}
<div>
  <h3 class="text-lg font-medium text-white mb-4 flex items-center gap-2">
    <span class="material-symbols-rounded text-cyan-400">monitoring</span>
    系统监控
    <span class="ml-auto text-xs font-normal text-white/40 border border-white/20 rounded px-1.5 py-0.5">
      Plugin: {{ plugin_name }}
    </span>
  </h3>
  <div class="grid grid-cols-1 lg:grid-cols-2 gap-6">
    <div>
      <label class="block text-sm font-medium text-white/70 mb-1.5">刷新间隔（秒）</label>
      <input type="number" name="system_monitor_refresh_interval"
          value="{{ refresh_interval|default:'30' }}"
          min="5" max="300"
          class="w-full bg-slate-900/50 backdrop-blur-sm border border-slate-700/50
                 rounded px-3 py-2 text-slate-200 placeholder-slate-500
                 focus:outline-none focus:ring-1 focus:ring-cyan-500/50
                 focus:border-cyan-500 transition"
          placeholder="30">
    </div>
  </div>
</div>
```

### 第八步：注册和验证

```toml
# plugins/plugins.toml
[builtin.system_monitor]
name = "System Monitor Plugin"
module = "plugins.system_monitor"
class = "SystemMonitorPlugin"
description = "在管理后台显示系统监控面板"
version = "1.0.0"
enabled = true
```

```python
# config/settings.py → INSTALLED_APPS
INSTALLED_APPS = [
    # ...
    "plugins.system_monitor",
]
```

```bash
uv run python manage.py check
```

***

## 9. 进阶教程：多接口组合实战

### 场景：构建一个 IP 黑名单插件

该插件需要：
1. 提供 IP 查询服务（ServiceProvider）
2. 在主机编辑页注入 IP 黑名单配置（UIExtensionProvider）
3. 监听用户登录事件检查 IP（EventHook）

```python
# plugins/ip_blacklist/plugin.py
import logging
from typing import Any, Dict, List, Type

from plugins.core.base import (
    PluginInterface,
    ServiceProvider,
    UIExtension,
    UIExtensionProvider,
)

logger = logging.getLogger(__name__)


class IPBlacklistInterface:
    """IP 黑名单服务的抽象接口"""
    def is_blocked(self, ip: str) -> bool:
        raise NotImplementedError

    def block_ip(self, ip: str, reason: str = "") -> None:
        raise NotImplementedError

    def unblock_ip(self, ip: str) -> None:
        raise NotImplementedError


class IPBlacklistPlugin(PluginInterface, ServiceProvider, UIExtensionProvider):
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
        pm.register_hook("user_login").register(self._on_user_login)
        logger.info(f"初始化 {self.name}")
        return True

    def shutdown(self) -> bool:
        from plugins.core.plugin_manager import get_plugin_manager
        pm = get_plugin_manager()
        hook = pm.get_hook("user_login")
        if hook:
            hook.unregister(self._on_user_login)
        logger.info(f"关闭 {self.name}")
        return True

    # -- ServiceProvider 实现 --

    def get_service_name(self) -> str:
        return "ip_blacklist"

    def get_service_interface(self) -> Type:
        return IPBlacklistInterface

    def get_service(self) -> Any:
        return self

    # -- 业务逻辑 --

    def is_blocked(self, ip: str) -> bool:
        return ip in self._blacklist

    def block_ip(self, ip: str, reason: str = "") -> None:
        self._blacklist[ip] = reason
        logger.info(f"IP {ip} 已加入黑名单: {reason}")

    def unblock_ip(self, ip: str) -> None:
        self._blacklist.pop(ip, None)
        logger.info(f"IP {ip} 已从黑名单移除")

    # -- EventHook 处理器 --

    def _on_user_login(self, user=None, **kwargs):
        # 可以在此检查用户 IP 是否在黑名单中
        logger.info(f"检查用户 {getattr(user, 'username', '')} 的登录 IP")

    # -- UIExtensionProvider 实现 --

    def get_ui_extensions(self) -> List[UIExtension]:
        return [
            UIExtension(
                extension_type=UIExtension.NAV_ITEM,
                slot="admin_sidebar_plugins",
                html=(
                    f'<a href="#" '
                    f'class="flex items-center gap-3 px-4 '
                    f'py-2.5 rounded-md text-sm font-medium '
                    f'transition text-white/70 '
                    f'hover:bg-white/5 hover:text-white">'
                    f'<span class="material-symbols-rounded '
                    f'text-lg shrink-0 text-cyan-400">'
                    f'shield</span>'
                    f'<span>IP 黑名单</span>'
                    f'<span class="ml-auto text-[10px] '
                    f'px-1.5 py-0.5 rounded '
                    f'bg-cyan-500/10 text-cyan-400 '
                    f'border border-cyan-500/20 '
                    f'font-medium">Plugin</span></a>'
                ),
                order=25,
            ),
        ]
```

消费方使用：

```python
from plugins.core.plugin_manager import get_plugin_manager
from plugins.ip_blacklist.plugin import IPBlacklistInterface

pm = get_plugin_manager()

# 按接口类型查找（推荐）
services = pm.service_registry.get_by_interface(IPBlacklistInterface)
if services:
    blacklist = services[0]
    if blacklist.is_blocked(request.META.get("REMOTE_ADDR")):
        return HttpResponseForbidden("IP 已被封禁")
```

***

## 10. 进阶教程：插件间通信

### 通过 ServiceRegistry 通信

插件 A 提供服务，插件 B 消费服务：

```python
# 插件 A：短信发送服务
class SmsSenderInterface:
    def send(self, phone: str, message: str) -> bool:
        raise NotImplementedError

class AliyunSmsPlugin(PluginInterface, ServiceProvider):
    def get_service_name(self) -> str:
        return "sms_sender"
    def get_service_interface(self) -> Type:
        return SmsSenderInterface
    def get_service(self) -> Any:
        return self
    def send(self, phone: str, message: str) -> bool:
        # 实际发送逻辑
        return True
```

```python
# 插件 B：用户通知插件（消费短信服务）
class UserNotifyPlugin(PluginInterface):
    def notify_user(self, phone: str, message: str) -> bool:
        from plugins.core.plugin_manager import get_plugin_manager
        pm = get_plugin_manager()
        sms_service = pm.service_registry.get("sms_sender")
        if sms_service:
            return sms_service.send(phone, message)
        logger.warning("短信服务不可用")
        return False
```

### 通过 EventHook 通信

插件 A 触发事件，插件 B 响应事件：

```python
# 插件 A（触发方）：订单插件
class OrderPlugin(PluginInterface):
    def create_order(self, order_data):
        # 创建订单...
        from plugins.core.plugin_manager import get_plugin_manager
        pm = get_plugin_manager()
        pm.trigger_hook("order_created", order=order_data, user=request.user)
```

```python
# 插件 B（响应方）：库存插件
class InventoryPlugin(PluginInterface):
    def initialize(self) -> bool:
        from plugins.core.plugin_manager import get_plugin_manager
        pm = get_plugin_manager()
        pm.register_hook("order_created").register(self._on_order_created)
        return True

    def _on_order_created(self, order=None, user=None, **kwargs):
        # 扣减库存
        logger.info(f"订单 {order.id} 创建，扣减库存")
```

### 通信方式选择

| 场景              | 推荐方式          | 原因                   |
| --------------- | ------------- | -------------------- |
| 插件 A 需要调用插件 B 的功能 | ServiceRegistry | 同步调用，有返回值            |
| 插件 A 需要通知插件 B 某事发生 | EventHook     | 异步通知，一对多             |
| 插件需要响应数据库变更      | Django Signals | 直接与 ORM 集成           |
| 插件需要读取另一个插件的配置   | PluginConfiguration | 通过 apps.get_model 解耦 |

***

## 11. 进阶教程：自定义 UI 扩展点

如果你在核心代码中开发新页面，想让插件能注入内容，可以自定义扩展点。

### 在模板中添加扩展点

```html
<!-- apps/my_app/templates/my_app/detail.html -->
{% load plugin_extensions %}

<div class="space-y-6">
  <!-- 核心内容 -->
  <section>
    <h2>基本信息</h2>
    ...
  </section>

  <!-- 扩展点：基本信息之后 -->
  {% plugin_extensions "my_app_detail_after_basic" %}

  <!-- 核心内容 -->
  <section>
    <h2>高级配置</h2>
    ...
  </section>

  <!-- 扩展点：高级配置之后 -->
  {% plugin_extensions "my_app_detail_after_advanced" %}
</div>
```

### 插件使用自定义扩展点

```python
class MyPlugin(PluginInterface, UIExtensionProvider):
    def get_ui_extensions(self):
        return [
            UIExtension(
                extension_type=UIExtension.HTML,
                slot="my_app_detail_after_basic",
                html='<div class="bg-slate-950/70 ...">插件注入的内容</div>',
                order=10,
            ),
        ]
```

### 扩展点命名规范

| 命名模式                           | 示例                                    |
| ------------------------------ | ------------------------------------- |
| `{app}_{page}_after_{section}` | `host_form_after_auth`                |
| `{app}_{page}_before_{section}` | `host_form_before_providers`          |
| `{app}_{page}_sidebar`         | `admin_sidebar_plugins`               |
| `{app}_{page}_footer`          | `order_detail_footer`                 |

### 条件渲染扩展点

当某个 slot 没有插件注册时，不渲染空容器：

```html
{% load plugin_extensions %}

{% plugin_has_extensions "my_app_detail_after_basic" as has_ext %}
{% if has_ext %}
  <div class="plugin-sections space-y-4">
    {% plugin_extensions "my_app_detail_after_basic" %}
  </div>
{% endif %}
```

***

## 12. 进阶教程：前台插件开发

前台（用户端）插件与后台插件的核心区别在于**样式公式**。

### 前台 vs 后台样式对比

| 元素   | 后台（slate/cyan）                                                                                              | 前台（MD3）                                                                                                            |
| ---- | ----------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------ |
| 卡片   | `bg-slate-950/70 backdrop-blur-xl border border-slate-700/50 rounded-md shadow-none`                        | `bg-md-surface-container/70 backdrop-blur-xl border border-white/10 rounded-md-lg shadow-2xl`                      |
| 输入框  | `w-full bg-slate-900/50 backdrop-blur-sm border border-slate-700/50 rounded px-3 py-2 text-slate-200 ...`    | `w-full bg-md-surface/50 border border-md-outline/50 rounded-md px-4 py-3 text-md-on-surface ...`                  |
| 主按钮  | `bg-cyan-600 hover:bg-cyan-500 text-white px-4 py-2 rounded-md font-medium shadow-[0_0_15px_...] transition` | `bg-md-primary hover:bg-md-primary/90 text-md-on-primary px-6 py-2.5 rounded-md font-medium transition`            |
| 图标颜色 | `text-cyan-400` 或 `text-slate-400`                                                                          | `text-md-primary` 或 `text-md-on-surface-variant`                                                                   |
| 圆角   | `rounded-md` (6px) / `rounded-lg` (8px)                                                                     | 按钮/输入框 `rounded-md` (12px)，卡片 `rounded-md-lg` (16px)，弹窗 `rounded-md-xl` (28px)                                   |

### 前台 UI 扩展示例

```python
def get_ui_extensions(self):
    return [
        UIExtension(
            extension_type=UIExtension.NAV_ITEM,
            slot="front_sidebar_plugins",
            html=(
                f'<a href="{url}" '
                f'class="flex items-center gap-3 px-4 py-2.5 '
                f'rounded-md text-sm font-medium transition '
                f'text-md-on-surface-variant '
                f'hover:bg-md-surface-variant/20 '
                f'hover:text-md-on-surface">'
                f'<span class="material-symbols-rounded '
                f'text-lg shrink-0 text-md-primary">'
                f'icon_name</span>'
                f'<span>功能名称</span>'
                f'<span class="ml-auto text-[10px] '
                f'px-1.5 py-0.5 rounded '
                f'bg-md-primary/10 text-md-primary '
                f'border border-md-primary/20 '
                f'font-medium">Plugin</span></a>'
            ),
            order=20,
        ),
    ]
```

### 前台 URLProvider section

```python
def get_url_patterns(self):
    return [
        {
            "prefix": "my_plugin/",
            "module": "plugins.my_plugin.urls_public",
            "namespace": "public_plugins",  # 注意：前台用 public_plugins
            "section": URLProvider.PUBLIC,  # 注意：前台用 PUBLIC
        },
    ]
```

***

## 13. 注册与安装

### 方式一：plugins.toml（推荐）

```toml
[builtin.my_plugin]
name = "My Plugin"
module = "plugins.my_plugin"
class = "MyPlugin"
description = "我的插件"
version = "1.0.0"
enabled = true
```

字段说明：

| 字段            | 必填 | 说明                                    |
| ------------- | -- | ------------------------------------- |
| `name`        | ✅  | 插件显示名称                                |
| `module`      | ✅  | 插件主类所在的 Python 模块路径                   |
| `class`       | ✅  | 插件主类的类名                               |
| `description` | ✅  | 插件描述                                  |
| `version`     | ✅  | 语义化版本号                                |
| `enabled`     | ✅  | 是否启用，`false` 可跳过加载                    |
| `django_app`  | 否  | 是否为独立 Django App（有 apps.py），默认 `false` |

### 第三方插件注册

```toml
[third_party.some_plugin]
name = "Some Third Party Plugin"
module = "plugins.some_plugin"
class = "SomePlugin"
description = "第三方插件"
version = "1.0.0"
enabled = true
```

### 方式二：CLI 命令

```bash
uv run python manage.py plugin install my_plugin
uv run python manage.py plugin list
uv run python manage.py plugin info my_plugin
uv run python manage.py plugin uninstall my_plugin
```

### 方式三：目录扫描

将插件放在 `plugins/` 目录下，系统启动时自动扫描继承 `PluginInterface` 的类。

### 加载流程

```
系统启动
  → plugins/apps.py: PluginsAppConfig.ready()
    → PluginManager.load_all_builtin_plugins()
      → available_plugins.py: 读取 plugins.toml
      → 遍历所有插件配置
        → importlib.import_module(module_path)
        → getattr(module, class_name)
        → 实例化插件类
        → 如果是 ServiceProvider → 自动注册到 ServiceRegistry
        → 调用 plugin.initialize()
```

***

## 14. 解耦规范

### ✅ 允许的操作

| 操作            | 方式                                        |
| ------------- | ----------------------------------------- |
| 访问核心模型        | `apps.get_model("operations", "Product")` |
| 读取插件配置        | `PluginConfiguration` + `PluginRecord`    |
| 注入 UI 内容      | `UIExtensionProvider` + 预定义 slot          |
| 注册 URL 路由     | `URLProvider` + `dynamic_urls`            |
| 注册服务          | `ServiceProvider` + `ServiceRegistry`     |
| 响应事件          | `EventHook` / Django signals              |
| 注册 Django App | `apps.py` + `INSTALLED_APPS`              |
| 响应系统配置保存      | `system_config_saved` 信号                  |

### ❌ 禁止的操作

| 操作                                           | 原因                             |
| -------------------------------------------- | ------------------------------ |
| `from apps.operations.models import Product` | 直接 import 紧耦合                  |
| 修改核心模板文件                                     | 应使用 UI 扩展点                     |
| 修改核心 URL 配置                                  | 应使用 URLProvider                |
| 为核心模型创建迁移                                    | 只能操作自有模型                       |
| monkey-patch 核心代码                            | 违反 LICENSE 附加条款（不能豁免AGPL3.0继承） |
| 在系统配置页注入独立保存按钮                               | 应通过信号随主表单一起保存                  |

### 延迟导入模式

对于无法通过 `apps.get_model()` 获取的工具函数，使用延迟导入：

```python
# ❌ 直接导入
from apps.accounts.provider_decorators import admin_required

# ✅ 延迟导入
def _get_admin_required():
    from apps.accounts.provider_decorators import admin_required
    return admin_required

@_get_admin_required()
def my_view(request):
    ...
```

### 访问核心模型

```python
# ✅ 通过 apps.get_model（推荐）
from django.apps import apps
Product = apps.get_model("operations", "Product")

# ✅ 通过 PluginConfiguration 读取配置
PluginRecord = apps.get_model("plugins", "PluginRecord")
PluginConfiguration = apps.get_model("plugins", "PluginConfiguration")
```

### 访问自有模型

```python
# ✅ 在视图/信号中通过 apps.get_model
Announcement = apps.get_model("announcement", "Announcement")

# ✅ 在模型文件中直接定义（模型文件本身就是定义处）
class Announcement(models.Model):
    class Meta:
        app_label = "announcement"
```

***

## 15. 预定义 UI 扩展点

| Slot 名称                        | 位置              | 用途       | extension_type 建议  |
| ------------------------------ | --------------- | -------- | ------------------ |
| `admin_sidebar_plugins`        | 后台侧边栏"插件与路由"分组  | 添加导航链接   | `NAV_ITEM`         |
| `host_form_after_auth`         | 主机编辑页 - 认证信息之后  | 添加主机配置字段 | `FORM_FIELD` / `HTML` |
| `host_form_after_providers`    | 主机编辑页 - 提供商分配之后 | 添加主机扩展配置 | `FORM_FIELD` / `HTML` |
| `system_config_after_sections` | 系统设置页 - 所有区块之后  | 添加插件配置区块 | `TEMPLATE` / `HTML` |

### 在新页面添加扩展点

在模板中添加：

```html
{% load plugin_extensions %}

<!-- 在需要扩展的位置 -->
{% plugin_extensions "my_custom_slot" %}
```

### 扩展点命名建议

- 使用 `{app}_{page}_{position}` 格式
- 位置词推荐：`after_`, `before_`, `sidebar`, `footer`, `header`
- 示例：`order_detail_after_items`, `user_profile_sidebar`, `dashboard_footer`

***

## 16. 系统配置页集成规范

当插件需要将自己的配置项添加到系统配置页面（`system_config_after_sections` slot）时，必须遵守以下规范：

### 核心原则

`system_config_after_sections` slot 位于主表单 `<form>` 内部，插件注入的内容随主表单一起提交。因此：

1. **禁止添加独立保存按钮** — 用户点击主表单的"保存配置"按钮即可同时保存插件数据
2. **表单字段必须带** **`name`** **属性** — 随主表单一起提交
3. **敏感字段不回填** — 密码/密钥使用 `type="password"`，不设置 `value`，placeholder 设为"留空则保持原值不变"
4. **通过 Django 信号处理保存** — 监听 `system_config_saved` 信号，自行处理插件数据

### 实现步骤

**1. 在 plugin.py 中注册 UI 扩展**

```python
def get_ui_extensions(self):
    return [
        UIExtension(
            extension_type=UIExtension.TEMPLATE,
            slot="system_config_after_sections",
            template_name="my_plugin/_config_section.html",
            context_callback=self._get_config_context,
            order=30,
        ),
    ]
```

**2. 创建模板（无独立保存按钮）**

```html
<!-- templates/my_plugin/_config_section.html -->
<div>
  <h3 class="text-lg font-medium text-white mb-4 flex items-center gap-2">
    <span class="material-symbols-rounded text-cyan-400">icon</span>
    插件配置标题
    <span class="ml-auto text-xs font-normal text-white/40 border border-white/20 rounded px-1.5 py-0.5">
      Plugin: {{ plugin_name }}
    </span>
  </h3>
  <div class="grid grid-cols-1 lg:grid-cols-2 gap-6">
    <!-- 普通字段：带 name 属性 -->
    <div>
      <label class="block text-sm font-medium text-white/70 mb-1.5">配置项</label>
      <input type="text" name="my_plugin_setting"
          value="{{ my_setting|default:'' }}"
          placeholder="配置项说明"
          class="w-full bg-slate-900/50 backdrop-blur-sm border border-slate-700/50
                 rounded px-3 py-2 text-slate-200 placeholder-slate-500
                 focus:outline-none focus:ring-1 focus:ring-cyan-500/50
                 focus:border-cyan-500 transition">
    </div>
    <!-- 敏感字段：type="password"，不回填，留空保持原值 -->
    <div>
      <label class="block text-sm font-medium text-white/70 mb-1.5">密钥</label>
      <input type="password" name="my_plugin_secret"
          placeholder="留空则保持原值不变"
          class="w-full bg-slate-900/50 backdrop-blur-sm border border-slate-700/50
                 rounded px-3 py-2 text-slate-200 placeholder-slate-500
                 focus:outline-none focus:ring-1 focus:ring-cyan-500/50
                 focus:border-cyan-500 transition">
      {% if my_secret %}
      <p class="mt-1 text-xs text-white/50">已配置密钥</p>
      {% endif %}
    </div>
  </div>
</div>
```

**3. 创建 signals.py 监听保存事件**

```python
# signals.py
import logging
from django.dispatch import receiver
from django.apps import apps
from apps.dashboard.signals import system_config_saved

logger = logging.getLogger(__name__)

@receiver(system_config_saved)
def on_system_config_saved(sender, request, **kwargs):
    if "my_plugin_setting" not in request.POST:
        return
    try:
        PluginRecord = apps.get_model("plugins", "PluginRecord")
        PluginConfiguration = apps.get_model("plugins", "PluginConfiguration")
        record, _ = PluginRecord.objects.get_or_create(
            plugin_id="my_plugin",
            defaults={...},
        )
        # 保存普通字段
        PluginConfiguration.objects.update_or_create(
            plugin=record, key="setting",
            defaults={"value": request.POST.get("my_plugin_setting", "")},
        )
        # 保存敏感字段（仅在有值时更新）
        secret = request.POST.get("my_plugin_secret", "")
        if secret:
            PluginConfiguration.objects.update_or_create(
                plugin=record, key="secret",
                defaults={"value": secret},
            )
    except Exception:
        logger.warning("保存插件配置失败")
```

**4. 在 apps.py 中注册信号**

```python
# apps.py
class MyPluginAppConfig(AppConfig):
    def ready(self):
        import plugins.my_plugin.signals
```

### ❌ 禁止的做法

```html
<!-- ❌ 添加独立保存按钮 -->
<button type="button" @click="savePluginConfig()">保存插件配置</button>

<!-- ❌ 使用 AJAX 独立提交 -->
<script>
fetch('/api/plugin/save', { method: 'POST', body: ... });
</script>

<!-- ❌ 敏感字段回填值 -->
<input type="password" name="secret" value="{{ existing_secret }}">
```

### 信号处理器的判断逻辑

```python
@receiver(system_config_saved)
def on_system_config_saved(sender, request, **kwargs):
    # 通过检查 POST 数据中是否存在插件字段来判断是否需要处理
    # 而非检查插件是否启用
    if "my_plugin_field" not in request.POST:
        return  # 不是本插件的表单提交，跳过
```

这种设计的好处：
- 多个插件可以同时监听同一个信号
- 每个插件只处理自己的字段
- 不需要知道其他插件的存在

***

## 17. 可视化归属声明（LICENSE 强制要求）

> ⚠️ **这是 LICENSE Section 3(d) 的强制要求，违反此条款将导致插件失去 AGPLv3 豁免资格。**

### 为什么需要可视化归属？

ZASCA 使用 AGPLv3 许可证，通过 Plugin Exception 允许第三方插件使用其他许可证。作为交换条件，插件必须让用户清楚地知道哪些 UI 内容来自插件、哪些来自 ZASCA 核心。仅在源码注释或 HTML 注释中标注**不满足要求**——归属标识必须在正常使用条件下视觉可辨。

### 适用范围

| UI 元素类型       | 是否需要归属 | 归属方式                   |
| ------------- | ------ | ---------------------- |
| 侧边栏导航链接       | ✅ 需要   | 附带 "Plugin" 徽章         |
| 注入的面板/卡片/小组件  | ✅ 需要   | 标题标签或页脚注释              |
| 模态框/弹窗/浮层     | ✅ 需要   | 标题栏或页脚标注插件名称           |
| 通知/Toast/警告横幅 | ✅ 需要   | 消息文本中标识来源              |
| 插件提供的完整页面     | ✅ 需要   | 页脚或标题徽章声明              |
| 纯后台服务（无 UI）   | ❌ 不需要  | 仅需源码声明 (Section 3a/3b) |
| 纯事件监听（无 UI）   | ❌ 不需要  | 仅需源码声明 (Section 3a/3b) |

### 实现方式

#### 1. 侧边栏导航 — "Plugin" 徽章

在 `get_ui_extensions()` 返回的 `NAV_ITEM` HTML 中，为链接添加右侧徽章：

```python
UIExtension(
    extension_type=UIExtension.NAV_ITEM,
    slot="admin_sidebar_plugins",
    html=(
        f'<a href="{url}" class="flex items-center gap-3 ...">'
        f'<span class="material-symbols-rounded ...">icon</span>'
        f'<span>插件功能名</span>'
        # ↓ 归属徽章（必须添加）
        f'<span class="ml-auto text-[10px] '
        f'px-1.5 py-0.5 rounded '
        f'bg-cyan-500/10 text-cyan-400 '
        f'border border-cyan-500/20 '
        f'font-medium">Plugin</span></a>'
    ),
    order=20,
),
```

#### 2. 注入面板/卡片 — 标题归属标签

在 `SECTION` 或 `HTML` 类型的扩展中，在内容顶部或底部添加归属行：

```python
UIExtension(
    extension_type=UIExtension.HTML,
    slot="system_config_after_sections",
    html=(
        f'<div class="...">'
        # ↓ 归属标签（必须添加）
        f'<div class="flex items-center justify-between mb-3">'
        f'<h3 class="text-sm font-medium text-slate-200">'
        f'插件功能标题</h3>'
        f'<span class="text-[10px] px-1.5 py-0.5 rounded '
        f'bg-cyan-500/10 text-cyan-400 '
        f'border border-cyan-500/20 font-medium">'
        f'Plugin: 插件名称</span></div>'
        f'<!-- 面板内容 -->'
        f'</div>'
    ),
),
```

#### 3. 模板渲染 — context_callback 传递归属信息

使用 `TEMPLATE` 类型扩展时，在 `context_callback` 中提供归属字段：

```python
def _get_data(self):
    data = {"key": "value"}
    # ↓ 必须添加的归属字段
    data["plugin_name"] = self.name
    data["plugin_attribution"] = f"Provided by {self.name} (ZASCA Plugin)"
    return data
```

然后在 Django 模板中渲染：

```html
<!-- 模板顶部或底部的归属声明 -->
<div class="flex items-center justify-between mb-3">
  <h3 class="text-sm font-medium text-slate-200">{{ section_title }}</h3>
  <span class="text-[10px] px-1.5 py-0.5 rounded
               bg-cyan-500/10 text-cyan-400
               border border-cyan-500/20 font-medium">
    Plugin: {{ plugin_name }}
  </span>
</div>
```

#### 4. 模态框/弹窗 — 标题栏归属

在弹窗的标题区域添加归属标识：

```html
<div class="bg-slate-950/80 backdrop-blur-2xl ...">
  <div class="flex items-center justify-between p-4 border-b border-slate-700/50">
    <h2 class="text-lg font-medium text-slate-200">弹窗标题</h2>
    <!-- 归属标识 -->
    <span class="text-[10px] px-1.5 py-0.5 rounded
                 bg-cyan-500/10 text-cyan-400
                 border border-cyan-500/20 font-medium">
      Plugin: 插件名称
    </span>
  </div>
  <!-- 弹窗内容 -->
</div>
```

#### 5. 独立页面 — 页脚归属声明

通过 `URLProvider` 提供的完整页面，在页脚添加归属声明：

```python
def announcement_list(request):
    return render(request, "announcement/list.html", {
        "announcements": announcements,
        # ↓ 必须添加的归属字段
        "plugin_name": "Announcement Plugin",
        "plugin_attribution": "Provided by Announcement Plugin (ZASCA Plugin)",
    })
```

模板页脚：

```html
<footer class="mt-6 pt-4 border-t border-slate-700/50 text-center">
  <p class="text-xs text-slate-500">{{ plugin_attribution }}</p>
</footer>
```

#### 6. 通知/Toast — 消息内标识来源

```python
messages.success(request, "公告创建成功 — Announcement Plugin (ZASCA Plugin)")
```

### ❌ 不合规的做法

以下做法**不满足** LICENSE Section 3(d) 的要求：

```html
<!-- ❌ 仅在 HTML 注释中标注 -->
<!-- Provided by My Plugin -->

<!-- ❌ 隐藏在 tooltip 中 -->
<span title="Provided by My Plugin">功能名</span>

<!-- ❌ 极小/极浅的文字 -->
<span class="text-[6px] text-slate-800">Plugin</span>

<!-- ❌ 需要展开才能看到 -->
<details><summary>功能</summary><span>Plugin: 名称</span></details>
```

### ✅ 合规检查清单

发布插件前，请逐项确认：

- [ ] 所有 `NAV_ITEM` 类型的 UI 扩展都附带可见的 "Plugin" 徽章
- [ ] 所有 `SECTION` / `HTML` / `TEMPLATE` 类型的 UI 扩展都包含归属标签
- [ ] 所有模态框/弹窗的标题栏或页脚都标注了插件名称
- [ ] 所有通知/Toast 消息都标识了插件来源
- [ ] 所有通过 `URLProvider` 提供的页面都包含页脚归属声明
- [ ] 归属标识在正常使用条件下视觉可辨（无需 hover、展开或查看源码）
- [ ] `context_callback` 返回的数据中包含 `plugin_name` 和 `plugin_attribution` 字段

***

## 18. 插件生命周期详解

### 完整生命周期

```
系统启动
  ↓
PluginsAppConfig.ready()
  ↓
PluginManager.load_all_builtin_plugins()
  ↓
  遍历 plugins.toml 中的每个插件
    ↓
    importlib.import_module(module_path)     ← 动态导入模块
    ↓
    getattr(module, class_name)              ← 获取插件类
    ↓
    plugin_class()                           ← 实例化
    ↓
    PluginManager.plugins[plugin_id] = 实例    ← 注册到管理器
    ↓
    isinstance(plugin, ServiceProvider)?      ← 自动注册服务
      → service_registry.register(plugin)
    ↓
    plugin.initialize()                       ← 初始化
      → 返回 False 则记录警告
      ↓
系统运行中
  ↓
  UI 扩展收集（首次访问时延迟执行）
  ↓
  URL 模式收集（启动时执行）
  ↓
  EventHook 触发（按需执行）
  ↓
系统关闭
  ↓
PluginManager.stop_all_plugins()
  ↓
  按逆序遍历所有插件
    ↓
    isinstance(plugin, ServiceProvider)?      ← 自动注销服务
      → service_registry.unregister(name)
    ↓
    plugin.shutdown()                         ← 关闭
```

### initialize() 最佳实践

```python
def initialize(self) -> bool:
    # 1. 读取配置
    try:
        from django.apps import apps
        PluginConfiguration = apps.get_model("plugins", "PluginConfiguration")
        PluginRecord = apps.get_model("plugins", "PluginRecord")
        record = PluginRecord.objects.get(plugin_id=self.plugin_id)
        config = PluginConfiguration.objects.filter(plugin=record)
        self._config = {c.key: c.value for c in config}
    except Exception:
        self._config = {}

    # 2. 注册钩子
    from plugins.core.plugin_manager import get_plugin_manager
    pm = get_plugin_manager()
    pm.register_hook("user_login").register(self._on_user_login)

    # 3. 初始化内部状态
    self._cache = {}

    logger.info(f"初始化 {self.name}")
    return True
```

### shutdown() 最佳实践

```python
def shutdown(self) -> bool:
    # 1. 注销钩子
    from plugins.core.plugin_manager import get_plugin_manager
    pm = get_plugin_manager()
    hook = pm.get_hook("user_login")
    if hook:
        hook.unregister(self._on_user_login)

    # 2. 清理资源
    self._cache.clear()

    # 3. 断开连接
    if hasattr(self, '_connection') and self._connection:
        self._connection.close()

    logger.info(f"关闭 {self.name}")
    return True
```

***

## 19. ServiceRegistry 深入理解

### 数据结构

```python
class ServiceRegistry:
    def __init__(self):
        self._services: Dict[str, Any] = {}          # name → service_instance
        self._interfaces: Dict[Type, List[str]] = {}  # interface → [service_names]
```

### 注册流程

```python
def register(self, provider: ServiceProvider) -> None:
    name = provider.get_service_name()           # "ip_lookup"
    interface = provider.get_service_interface()  # IPLookupInterface
    service = provider.get_service()              # 插件实例自身

    self._services["ip_lookup"] = service_instance
    self._interfaces[IPLookupInterface] = ["ip_lookup"]
```

### 查找方式

```python
# 按名称查找（O(1)）
service = registry.get("ip_lookup")

# 按接口类型查找（O(n)）
services = registry.get_by_interface(IPLookupInterface)

# 列出所有服务
all_services = registry.list_services()
```

### 多实现支持

同一接口可以有多个实现：

```python
# 插件 A
class AliyunSmsPlugin(PluginInterface, ServiceProvider):
    def get_service_name(self) -> str:
        return "aliyun_sms"
    def get_service_interface(self) -> Type:
        return SmsSenderInterface

# 插件 B
class TencentSmsPlugin(PluginInterface, ServiceProvider):
    def get_service_name(self) -> str:
        return "tencent_sms"
    def get_service_interface(self) -> Type:
        return SmsSenderInterface

# 消费方
services = pm.service_registry.get_by_interface(SmsSenderInterface)
# services = [AliyunSmsPlugin 实例, TencentSmsPlugin 实例]
```

### 注销流程

```python
# 卸载插件时自动调用
def unload_plugin(self, plugin_id: str) -> bool:
    plugin = self.plugins[plugin_id]
    if isinstance(plugin, ServiceProvider):
        self.service_registry.unregister(plugin.get_service_name())
```

***

## 20. EventHook 深入理解

### EventHook 类

```python
class EventHook(HookInterface):
    def __init__(self, name: str):
        self.name = name
        self.handlers: List[callable] = []

    def register(self, handler: callable):
        if handler not in self.handlers:
            self.handlers.append(handler)

    def unregister(self, handler: callable):
        if handler in self.handlers:
            self.handlers.remove(handler)

    def execute(self, *args, **kwargs) -> List[Any]:
        results = []
        for handler in self.handlers:
            try:
                result = handler(*args, **kwargs)
                results.append(result)
            except Exception as e:
                logger.error(f"Error executing handler {handler.__name__}: {str(e)}")
                results.append(None)
        return results
```

### 关键特性

1. **一个钩子可以有多个处理器**：按注册顺序执行
2. **处理器异常不会中断执行**：异常被捕获，返回 None
3. **返回值收集**：`trigger_hook()` 返回所有处理器的返回值列表
4. **防止重复注册**：同一处理器不会被注册两次

### trigger_hook 返回值

```python
results = pm.trigger_hook("user_login", user=request.user)
# results = [handler1_result, handler2_result, ...]
# 如果某个处理器抛出异常，对应位置为 None
```

### 钩子命名建议

| 命名模式             | 示例                          |
| ---------------- | --------------------------- |
| `{object}_{action}` | `user_login`, `host_created` |
| `{object}_{change}` | `host_status_changed`        |
| `{object}_before_{action}` | `order_before_submit`  |
| `{object}_after_{action}` | `order_after_payment`  |

***

## 21. UIExtension 渲染机制

### 渲染流程

```
模板标签 {% plugin_extensions "slot_name" %}
  ↓
plugin_extensions(context, slot)
  ↓
pm.get_ui_extensions(slot)
  ↓
  首次调用时触发 _collect_ui_extensions()
    ↓
    遍历所有插件
      ↓
      isinstance(plugin, UIExtensionProvider)?
        ↓
        plugin.get_ui_extensions()
        ↓
        按 slot 分组，按 order 排序
  ↓
遍历 slot 对应的扩展列表
  ↓
  ext.render(request=request)
    ↓
    有 html? → mark_safe(html)
    有 template_name? → render_to_string(template_name, context_callback())
    都没有? → ''
  ↓
拼接所有渲染结果
  ↓
mark_safe(拼接结果)
```

### context_callback 详解

`context_callback` 是一个无参函数，返回一个字典，作为模板渲染的上下文：

```python
def _get_data(self):
    # 可以在这里做任何计算
    data = {"cpu": 45, "memory": 72}
    # 必须包含归属字段
    data["plugin_name"] = self.name
    data["plugin_attribution"] = f"Provided by {self.name} (ZASCA Plugin)"
    return data

UIExtension(
    extension_type=UIExtension.TEMPLATE,
    slot="system_config_after_sections",
    template_name="my_plugin/_section.html",
    context_callback=self._get_data,  # 传入函数引用，不要加括号调用
    order=20,
)
```

> ⚠️ 注意：`context_callback` 传入的是函数引用，不要加括号调用。系统会在渲染时调用它。

### mark_safe 说明

`UIExtension.render()` 返回的结果经过 `mark_safe()` 处理，Django 不会对其进行 HTML 转义。这意味着：

1. 你可以安全地使用 HTML 标签
2. 但也要注意 XSS 风险——不要直接渲染用户输入

***

## 22. URLProvider 路由机制

### 路由收集流程

```
系统启动
  ↓
plugins/dynamic_urls.py: get_plugin_admin_urls()
  ↓
pm.get_plugin_url_patterns(URLProvider.ADMIN)
  ↓
遍历所有插件
  ↓
isinstance(plugin, URLProvider)?
  ↓
plugin.get_url_patterns()
  ↓
过滤 section == ADMIN
  ↓
返回 patterns 列表
  ↓
每个 pattern 创建 path(prefix, include(module))
  ↓
挂载到核心 URL 配置
```

### URL 模式字典

```python
def get_url_patterns(self) -> List[dict]:
    return [
        {
            "prefix": "announcement/",           # URL 前缀
            "module": "plugins.announcement.urls_admin",  # 路由模块路径
            "namespace": "admin_plugins",        # 命名空间
            "section": URLProvider.ADMIN,        # 路由区域
        },
    ]
```

### section 取值

| section              | 常量值       | 用途    | 对应函数                          |
| -------------------- | --------- | ----- | ----------------------------- |
| `URLProvider.ADMIN`  | `"admin"` | 管理后台  | `get_plugin_admin_urls()`     |
| `URLProvider.PROVIDER` | `"provider"` | 提供商后台 | `get_plugin_provider_urls()`  |
| `URLProvider.PUBLIC` | `"public"` | 前台（公开） | 需自行实现                         |

### URL 反向解析

```python
from django.urls import reverse

# 管理后台路由
url = reverse("admin:admin_plugins:announcement_list")
# → /admin/plugins/announcement/

# 提供商后台路由
url = reverse("provider:provider_plugins:my_view")
```

### namespace 规范

| 路由区域   | namespace          | app_name          |
| ------ | ------------------ | ----------------- |
| 管理后台   | `admin_plugins`    | `admin_plugins`   |
| 提供商后台  | `provider_plugins` | `provider_plugins` |
| 前台（公开） | `public_plugins`   | `public_plugins`  |

***

## 23. 插件配置持久化

### 数据模型

ZASCA 提供了两个核心模型用于插件配置持久化：

```python
# plugins/models.py

class PluginRecord(models.Model):
    plugin_id = models.CharField(max_length=100, unique=True)
    name = models.CharField(max_length=200)
    version = models.CharField(max_length=50)
    description = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

class PluginConfiguration(models.Model):
    plugin = models.ForeignKey(PluginRecord, on_delete=models.CASCADE)
    key = models.CharField(max_length=200)
    value = models.TextField()
    description = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = [['plugin', 'key']]
```

### 读取配置

```python
from django.apps import apps

PluginRecord = apps.get_model("plugins", "PluginRecord")
PluginConfiguration = apps.get_model("plugins", "PluginConfiguration")

# 获取插件记录
record = PluginRecord.objects.get(plugin_id="my_plugin")

# 读取单个配置
config = PluginConfiguration.objects.filter(plugin=record, key="api_key").first()
api_key = config.value if config else ""

# 读取所有配置
configs = PluginConfiguration.objects.filter(plugin=record)
config_dict = {c.key: c.value for c in configs}
```

### 写入配置

```python
# 创建或更新
PluginConfiguration.objects.update_or_create(
    plugin=record,
    key="api_key",
    defaults={"value": "new_key_value"},
)
```

### 在 context_callback 中读取配置

```python
def _get_config_context(self):
    try:
        from django.apps import apps
        PluginConfiguration = apps.get_model("plugins", "PluginConfiguration")
        PluginRecord = apps.get_model("plugins", "PluginRecord")
        record = PluginRecord.objects.get(plugin_id=self.plugin_id)
        configs = PluginConfiguration.objects.filter(plugin=record)
        config_dict = {c.key: c.value for c in configs}
        return {
            "api_key": config_dict.get("api_key", ""),
            "enabled": config_dict.get("enabled", "false") == "true",
            "plugin_name": self.name,
            "plugin_attribution": f"Provided by {self.name} (ZASCA Plugin)",
        }
    except Exception:
        return {
            "api_key": "",
            "enabled": False,
            "plugin_name": self.name,
            "plugin_attribution": f"Provided by {self.name} (ZASCA Plugin)",
        }
```

### 在信号处理器中保存配置

```python
@receiver(system_config_saved)
def on_system_config_saved(sender, request, **kwargs):
    if "my_plugin_api_key" not in request.POST:
        return
    try:
        PluginRecord = apps.get_model("plugins", "PluginRecord")
        PluginConfiguration = apps.get_model("plugins", "PluginConfiguration")
        record, _ = PluginRecord.objects.get_or_create(
            plugin_id="my_plugin",
            defaults={
                "name": "My Plugin",
                "version": "1.0.0",
                "description": "我的插件",
                "is_active": True,
            },
        )
        # 普通字段
        PluginConfiguration.objects.update_or_create(
            plugin=record, key="api_key",
            defaults={"value": request.POST.get("my_plugin_api_key", "")},
        )
        # 敏感字段（仅在有值时更新）
        secret = request.POST.get("my_plugin_secret", "")
        if secret:
            PluginConfiguration.objects.update_or_create(
                plugin=record, key="secret",
                defaults={"value": secret},
            )
    except Exception:
        logger.warning("保存插件配置失败")
```

***

## 24. 调试技巧

### 检查插件是否加载

```bash
uv run python manage.py check 2>&1 | grep "插件"
```

### 检查注册的服务

```python
from plugins.core.plugin_manager import get_plugin_manager
pm = get_plugin_manager()
print(pm.service_registry.list_services())
# 输出: {'ip_lookup': <IPLookupPlugin object>, 'gateway': <GatewayPlugin object>}
```

### 检查 UI 扩展

```python
pm = get_plugin_manager()
for slot in pm.get_all_ui_slots():
    exts = pm.get_ui_extensions(slot)
    print(f"Slot '{slot}': {len(exts)} extensions")
    for ext in exts:
        print(f"  - type={ext.extension_type}, order={ext.order}")
```

### 检查 URL 模式

```python
from plugins.core.base import URLProvider
pm = get_plugin_manager()
admin_urls = pm.get_plugin_url_patterns(URLProvider.ADMIN)
print(admin_urls)
# 输出: [{'prefix': 'announcement/', 'module': 'plugins.announcement.urls_admin', ...}]
```

### 检查 URL 解析

```python
from django.urls import reverse
url = reverse("admin:admin_plugins:my_view")
print(url)
```

### 检查钩子注册

```python
pm = get_plugin_manager()
for name, hook in pm.hooks.items():
    print(f"Hook '{name}': {len(hook.handlers)} handlers")
    for handler in hook.handlers:
        print(f"  - {handler.__name__}")
```

### Django Shell 调试

```bash
uv run python manage.py shell
```

```python
from plugins.core.plugin_manager import get_plugin_manager
pm = get_plugin_manager()

# 列出所有已加载插件
for pid, plugin in pm.get_all_plugins().items():
    print(f"  {pid}: {plugin.name} v{plugin.version}")

# 触发一个钩子测试
results = pm.trigger_hook("user_login", user=None)
print(f"Hook results: {results}")
```

***

## 25. 常见问题与排错

### Q: 插件没有被加载

**排查步骤**：

1. 检查 `plugins/plugins.toml` 中是否已注册
2. 检查 `enabled` 是否为 `true`
3. 检查 `module` 路径是否正确（如 `plugins.my_plugin` 对应 `plugins/my_plugin/` 目录）
4. 检查 `class` 名称是否与 `plugin.py` 中的类名一致
5. 检查 `plugin.py` 中的类是否继承了 `PluginInterface`
6. 检查 `__init__.py` 是否存在
7. 运行 `uv run python manage.py check` 查看错误日志

### Q: ServiceProvider 注册了但找不到

**排查步骤**：

1. 确认插件类同时继承了 `ServiceProvider`
2. 确认 `get_service_name()` 返回了正确的名称
3. 确认插件已成功加载（`initialize()` 返回了 `True`）
4. 使用 `pm.service_registry.list_services()` 检查注册表

### Q: UI 扩展没有渲染

**排查步骤**：

1. 确认插件类继承了 `UIExtensionProvider`
2. 确认 `get_ui_extensions()` 返回了非空列表
3. 确认 `slot` 名称与模板中的扩展点名称一致
4. 确认模板中使用了 `{% load plugin_extensions %}`
5. 确认模板中使用了 `{% plugin_extensions "slot_name" %}`
6. 检查 `html` 或 `template_name` 是否正确
7. 如果使用 `template_name`，确认模板文件存在于 `templates/` 目录

### Q: URL 路由 404

**排查步骤**：

1. 确认插件类继承了 `URLProvider`
2. 确认 `get_url_patterns()` 返回了正确的字典
3. 确认 `section` 与路由区域匹配（`ADMIN` / `PROVIDER` / `PUBLIC`）
4. 确认 `module` 路径正确指向 `urls_admin.py`
5. 确认 `urls_admin.py` 中的 `app_name` 与 `namespace` 一致
6. 确认核心 URL 配置中包含了 `dynamic_urls`

### Q: 信号处理器不生效

**排查步骤**：

1. 确认 `apps.py` 的 `ready()` 中导入了 `signals` 模块
2. 确认 `INSTALLED_APPS` 中添加了插件 AppConfig
3. 确认信号来源正确（`system_config_saved` 来自 `apps.dashboard.signals`）
4. 确认 `@receiver` 装饰器参数正确
5. 确认信号触发方确实发送了信号

### Q: 模板找不到

**排查步骤**：

1. 确认模板文件位于 `plugins/<plugin_name>/templates/<plugin_name>/` 目录
2. 确认 `INSTALLED_APPS` 中添加了插件（Django 通过 `INSTALLED_APPS` 发现模板）
3. 确认 `template_name` 路径正确（如 `announcement/_config_section.html`）

### Q: makemigrations 没有检测到模型

**排查步骤**：

1. 确认 `INSTALLED_APPS` 中添加了插件 AppConfig
2. 确认模型类中设置了 `app_label`（如 `app_label = "announcement"`）
3. 确认 `migrations/` 目录下有 `__init__.py`
4. 运行 `uv run python manage.py makemigrations <app_label>`

### Q: initialize() 中访问数据库报错

**原因**：`initialize()` 在 `AppConfig.ready()` 阶段调用，此时数据库可能还未完全就绪。

**解决方案**：

```python
def initialize(self) -> bool:
    # 延迟读取配置，不在 initialize 中直接查询数据库
    self._config_loaded = False
    return True

def _ensure_config(self):
    if not self._config_loaded:
        from django.apps import apps
        PluginConfiguration = apps.get_model("plugins", "PluginConfiguration")
        # ... 读取配置
        self._config_loaded = True
```

***

## 26. 插件开发检查清单

### 代码结构

- [ ] 插件目录位于 `plugins/` 下
- [ ] `__init__.py` 存在
- [ ] 插件主类继承 `PluginInterface`
- [ ] `initialize()` 和 `shutdown()` 已实现
- [ ] `plugin_id` 与目录名一致
- [ ] 类名使用 PascalCase + Plugin 后缀

### 注册配置

- [ ] `plugins/plugins.toml` 中已注册
- [ ] `module` 路径正确指向插件主类所在模块
- [ ] `class` 名称与实际类名一致
- [ ] 如有独立 Django App，已添加到 `INSTALLED_APPS`
- [ ] 如有模型，已执行 `makemigrations` 和 `migrate`

### 解耦合规

- [ ] 无直接 import 核心模型（使用 `apps.get_model()`）
- [ ] 无修改核心模板文件（使用 UI 扩展点）
- [ ] 无修改核心 URL 配置（使用 URLProvider）
- [ ] 无为核心模型创建迁移
- [ ] 无 monkey-patch 核心代码
- [ ] 工具函数使用延迟导入

### 系统配置集成合规

- [ ] 注入到 `system_config_after_sections` 的模板无独立保存按钮
- [ ] 表单字段带 `name` 属性，随主表单一起提交
- [ ] 敏感字段（密码/密钥）使用 `type="password"` 且不回填值
- [ ] 敏感字段 placeholder 设为"留空则保持原值不变"
- [ ] 已创建 `signals.py` 监听 `system_config_saved` 信号
- [ ] `apps.py` 的 `ready()` 中导入了 `signals` 模块
- [ ] 信号处理器中敏感字段仅在有值时更新

### 样式合规

- [ ] 后台 UI 使用 `slate/cyan` 色系，无 `md:` 命名空间
- [ ] 前台 UI 使用 `md:` 命名空间
- [ ] 无原生 `<style>` 或内联样式
- [ ] 无 Bootstrap 组件
- [ ] 无 CDN 引用
- [ ] 图标使用 `material-symbols-rounded`

### 归属声明

- [ ] 所有 `NAV_ITEM` 附带可见 "Plugin" 徽章
- [ ] 所有 `SECTION` / `HTML` / `TEMPLATE` 包含归属标签
- [ ] 所有模态框/弹窗标注插件名称
- [ ] 所有通知/Toast 标识插件来源
- [ ] 所有 `URLProvider` 页面包含页脚归属声明
- [ ] `context_callback` 返回 `plugin_name` 和 `plugin_attribution`
- [ ] 归属标识在正常使用条件下视觉可辨

### 运行验证

```bash
uv run python manage.py check
```

***

## 参考文件索引

| 文件                                                    | 用途                                                                                                                 |
| ----------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------ |
| `plugins/core/base.py`                                | 所有接口定义：PluginInterface, ServiceProvider, UIExtensionProvider, URLProvider, EventHook, UIExtension, ServiceRegistry |
| `plugins/core/plugin_manager.py`                      | 插件管理器：加载、卸载、钩子、UI 扩展收集、URL 模式收集                                                                                    |
| `plugins/available_plugins.py`                        | 从 plugins.toml 加载插件配置                                                                                              |
| `plugins/models.py`                                   | PluginRecord, PluginConfiguration 数据模型                                                                             |
| `plugins/signals.py`                                  | Django 信号处理器示例                                                                                                     |
| `plugins/apps.py`                                     | Django AppConfig，启动时自动加载所有插件                                                                                       |
| `plugins/dynamic_urls.py`                             | 动态 URL 路由收集                                                                                                        |
| `plugins/templatetags/plugin_extensions.py`           | 模板标签：plugin_extensions, plugin_nav_items, plugin_has_extensions                                                   |
| `plugins/sample_plugins/001_example_plugin/plugin.py` | 最小可运行插件示例                                                                                                          |
| `plugins/sample_plugins/002_demo_auth_plugin/plugin.py` | ServiceProvider 示例                                                                                                 |
| `plugins/sample_plugins/003_email_notification_plugin/plugin.py` | EventHook 示例                                                                                                       |
| `plugins/sample_plugins/004_ui_extension_plugin/plugin.py` | UIExtensionProvider 示例                                                                                              |
| `plugins/sample_plugins/005_full_featured_plugin/plugin.py` | 完整功能插件示例（URLProvider + 独立 App + Django 信号）                                                                        |
| `plugins/sample_plugins/005_full_featured_plugin/signals.py` | 系统配置页信号集成示例                                                                                                        |
| `plugins/sample_plugins/006_maintenance_mode_plugin/plugin.py` | 最简插件实用场景（维护模式开关）                                                                                                   |
| `plugins/sample_plugins/007_sms_service_plugin/plugin.py` | ServiceProvider 短信服务示例（SmsSenderInterface）                                                                       |
| `plugins/sample_plugins/008_ip_blacklist_plugin/plugin.py` | 多接口组合实战（ServiceProvider + UIExtensionProvider + EventHook）                                                        |
| `plugins/sample_plugins/009_inventory_plugin/plugin.py` | 插件间通信示例（EventHook + ServiceRegistry 消费短信服务）                                                                       |
| `plugins/sample_plugins/010_front_feedback_plugin/plugin.py` | 前台插件示例（MD3 样式 + URLProvider.PUBLIC）                                                                               |
| `plugins/sample_plugins/010_front_feedback_plugin/views_public.py` | 前台视图示例                                                                                                             |
| `plugins/sample_plugins/010_front_feedback_plugin/urls_public.py` | 前台路由示例                                                                                                             |
| `plugins/sample_plugins/010_front_feedback_plugin/templates/front_feedback/form.html` | 前台 MD3 样式模板示例                                                                                                      |
| `apps/dashboard/signals.py`                           | `system_config_saved` 信号定义                                                                                         |
| `plugins/gateway/`                                    | 生产级插件参考（ServiceProvider + 独立接口定义）                                                                                  |
