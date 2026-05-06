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
8. [注册与安装](#8-注册与安装)
9. [解耦规范](#9-解耦规范)
10. [预定义 UI 扩展点](#10-预定义-ui-扩展点)
11. [系统配置页集成规范](#11-系统配置页集成规范)
12. [可视化归属声明（LICENSE 强制要求）](#12-可视化归属声明license-强制要求)
13. [调试技巧](#13-调试技巧)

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
python manage.py check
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

***

## 3. 示例 1：最小可运行插件

**文件**：`plugins/sample_plugins/001_example_plugin/plugin.py`

这是最简插件——只实现 `PluginInterface`。它不提供任何服务、不注入 UI、不注册路由，但已经是一个合法的 ZASCA 插件。

**实践**：

1. 复制整个示例目录：`cp -r sample_plugins/001_example_plugin/ plugins/my_first_plugin/`
2. 修改 `plugin.py` 中的 `plugin_id` / `name` / `version` / `description`
3. 在 `plugins/plugins.toml` 中添加注册条目
4. 运行 `python manage.py check` 确认插件被加载

***

## 4. 示例 2：ServiceProvider — 注册可发现服务

**文件**：`plugins/sample_plugins/002_demo_auth_plugin/plugin.py`

当插件提供了一项能力（IP 查询、短信发送等），通过 `ServiceProvider` 注册到 `ServiceRegistry`，其他模块无需 import 插件代码即可消费。

### 关键步骤

**1. 定义抽象接口**

```python
class IPLookupInterface:
    def lookup(self, ip: str) -> dict:
        raise NotImplementedError
```

**2. 插件实现 ServiceProvider**

```python
class IPLookupPlugin(PluginInterface, ServiceProvider):
    def get_service_name(self) -> str:
        return "ip_lookup"

    def get_service_interface(self) -> Type:
        return IPLookupInterface

    def get_service(self) -> Any:
        return self
```

**3. 消费方通过 ServiceRegistry 查找**

```python
from plugins.core.plugin_manager import get_plugin_manager

pm = get_plugin_manager()

# 按名称查找
service = pm.service_registry.get("ip_lookup")
result = service.lookup("8.8.8.8")

# 按接口类型查找（推荐，更松耦合）
services = pm.service_registry.get_by_interface(IPLookupInterface)
```

> ⚠️ 系统在加载插件时，如果发现插件同时是 `ServiceProvider`，会自动调用 `service_registry.register(provider)` 注册服务。

***

## 5. 示例 3：EventHook — 响应系统事件

**文件**：`plugins/sample_plugins/003_email_notification_plugin/plugin.py`

插件通过 `PluginManager.register_hook()` 注册事件处理器，核心代码在特定时机调用 `trigger_hook()` 触发。

### 注册处理器

```python
def initialize(self) -> bool:
    pm = get_plugin_manager()
    pm.register_hook("user_login").register(self._on_user_login)
    return True

def shutdown(self) -> bool:
    pm = get_plugin_manager()
    hook = pm.get_hook("user_login")
    if hook:
        hook.unregister(self._on_user_login)
    return True
```

### 核心代码触发钩子

```python
pm = get_plugin_manager()
pm.trigger_hook("user_login", user=request.user)
```

> 💡 如果你的插件需要响应 Django ORM 信号（如 `post_save`），请直接使用 Django signals 框架，无需经过 PluginManager。

***

## 6. 示例 4：UIExtensionProvider — 注入页面内容

**文件**：`plugins/sample_plugins/004_ui_extension_plugin/plugin.py`

通过 `UIExtensionProvider`，插件可以在核心系统预定义的扩展点（slot）中注入内容，**无需修改核心模板**。

### UIExtension 属性

| 属性                 | 类型         | 说明                                                          |
| ------------------ | ---------- | ----------------------------------------------------------- |
| `extension_type`   | `str`      | `NAV_ITEM` / `SECTION` / `TEMPLATE` / `HTML` / `FORM_FIELD` |
| `slot`             | `str`      | 扩展点名称（由核心模板预定义）                                             |
| `html`             | `str`      | 内联 HTML（适合简单内容）                                             |
| `template_name`    | `str`      | Django 模板路径（适合复杂内容）                                         |
| `context_callback` | `callable` | 可选回调，为模板提供上下文数据                                             |
| `order`            | `int`      | 同 slot 内排序权重，越小越靠前                                          |

### 注入侧边栏导航

```python
def get_ui_extensions(self):
    from django.urls import reverse
    url = reverse("admin:admin_plugins:monitor")

    return [
        UIExtension(
            extension_type=UIExtension.NAV_ITEM,
            slot="admin_sidebar_plugins",
            html=f'<a href="{url}" class="...">监控</a>',
            order=20,
        ),
    ]
```

### 注入模板区块（带上下文）

```python
def _get_data(self):
    return {"cpu": 45, "memory": 72}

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

***

## 7. 示例 5：完整功能插件 — URLProvider + 独立 App + Django 信号

**目录**：`plugins/sample_plugins/005_full_featured_plugin/`

这是最完整的示例，展示拥有自己 URL 路由、视图、模板、模型的独立插件，并通过 Django 信号与系统配置页松耦合。**本目录已包含所有必要文件，`cp -r` 即可使用。**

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

### Django 信号集成

当插件需要将自己的配置字段注入到系统配置页面时，必须通过 Django 信号接收保存事件：

```python
# signals.py
from django.dispatch import receiver
from django.apps import apps
from apps.dashboard.signals import system_config_saved

@receiver(system_config_saved)
def on_system_config_saved(sender, request, **kwargs):
    if "my_plugin_field" not in request.POST:
        return
    # 从 request.POST 提取插件字段并保存
    ...
```

```python
# apps.py
class MyPluginAppConfig(AppConfig):
    def ready(self):
        import plugins.my_plugin.signals  # 注册信号处理器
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
python manage.py makemigrations announcement

# 5. 执行迁移
python manage.py migrate

# 6. 验证
python manage.py check
```

***

## 8. 注册与安装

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

### 方式二：CLI 命令

```bash
python manage.py plugin install my_plugin
python manage.py plugin list
python manage.py plugin info my_plugin
python manage.py plugin uninstall my_plugin
```

### 方式三：目录扫描

将插件放在 `plugins/` 目录下，系统启动时自动扫描继承 `PluginInterface` 的类。

***

## 9. 解耦规范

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
| 在系统配置页注入独立保存按钮                               | 应通过信号随主表单一起保存                   |

### 延迟导入模式

对于无法通过 `apps.get_model()` 获取的工具函数，使用延迟导入：

```python
# ❌ 直接导入
from apps.accounts.provider_decorators import admin_required

# ✅ 延迟导入
def _get_admin_required():
    from apps.accounts.provider_decators import admin_required
    return admin_required

@_get_admin_required()
def my_view(request):
    ...
```

***

## 10. 预定义 UI 扩展点

| Slot 名称                        | 位置              | 用途       |
| ------------------------------ | --------------- | -------- |
| `admin_sidebar_plugins`        | 后台侧边栏"插件与路由"分组  | 添加导航链接   |
| `host_form_after_auth`         | 主机编辑页 - 认证信息之后  | 添加主机配置字段 |
| `host_form_after_providers`    | 主机编辑页 - 提供商分配之后 | 添加主机扩展配置 |
| `system_config_after_sections` | 系统设置页 - 所有区块之后  | 添加插件配置区块 |

### 在新页面添加扩展点

在模板中添加：

```html
{% load plugin_extensions %}

<!-- 在需要扩展的位置 -->
{% plugin_extensions "my_custom_slot" %}
```

***

## 11. 系统配置页集成规范

当插件需要将自己的配置项添加到系统配置页面（`system_config_after_sections` slot）时，必须遵守以下规范：

### 核心原则

`system_config_after_sections` slot 位于主表单 `<form>` 内部，插件注入的内容随主表单一起提交。因此：

1. **禁止添加独立保存按钮** — 用户点击主表单的"保存配置"按钮即可同时保存插件数据
2. **表单字段必须带 `name` 属性** — 随主表单一起提交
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
          class="w-full bg-md-surface/50 border border-md-outline/50 rounded-md px-4 py-3 ...">
    </div>
    <!-- 敏感字段：type="password"，不回填，留空保持原值 -->
    <div>
      <label class="block text-sm font-medium text-white/70 mb-1.5">密钥</label>
      <input type="password" name="my_plugin_secret"
          placeholder="留空则保持原值不变"
          class="w-full bg-md-surface/50 border border-md-outline/50 rounded-md px-4 py-3 ...">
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

***

## 12. 可视化归属声明（LICENSE 强制要求）

> ⚠️ **这是 LICENSE Section 3(d) 的强制要求，违反此条款将导致插件失去 AGPLv3 豁免资格。**

### 为什么需要可视化归属？

ZASCA 使用 AGPLv3 许可证，通过 Plugin Exception 允许第三方插件使用其他许可证。作为交换条件，插件必须让用户清楚地知道哪些 UI 内容来自插件、哪些来自 ZASCA 核心。仅在源码注释或 HTML 注释中标注**不满足要求**——归属标识必须在正常使用条件下视觉可辨。

### 适用范围

| UI 元素类型 | 是否需要归属 | 归属方式 |
| --- | --- | --- |
| 侧边栏导航链接 | ✅ 需要 | 附带 "Plugin" 徽章 |
| 注入的面板/卡片/小组件 | ✅ 需要 | 标题标签或页脚注释 |
| 模态框/弹窗/浮层 | ✅ 需要 | 标题栏或页脚标注插件名称 |
| 通知/Toast/警告横幅 | ✅ 需要 | 消息文本中标识来源 |
| 插件提供的完整页面 | ✅ 需要 | 页脚或标题徽章声明 |
| 纯后台服务（无 UI） | ❌ 不需要 | 仅需源码声明 (Section 3a/3b) |
| 纯事件监听（无 UI） | ❌ 不需要 | 仅需源码声明 (Section 3a/3b) |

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
    data["plugin_attribution"] = (
        f"Provided by {self.name} (ZASCA Plugin)"
    )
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

## 13. 调试技巧

### 检查插件是否加载

```bash
python manage.py check 2>&1 | grep "插件"
```

### 检查注册的服务

```python
from plugins.core.plugin_manager import get_plugin_manager
pm = get_plugin_manager()
print(pm.service_registry.list_services())
```

### 检查 UI 扩展

```python
pm = get_plugin_manager()
for slot in pm.get_all_ui_slots():
    exts = pm.get_ui_extensions(slot)
    print(f"Slot '{slot}': {len(exts)} extensions")
```

### 检查 URL 模式

```python
from plugins.core.base import URLProvider
pm = get_plugin_manager()
admin_urls = pm.get_plugin_url_patterns(URLProvider.ADMIN)
print(admin_urls)
```

### 检查 URL 解析

```python
from django.urls import reverse
url = reverse("admin:admin_plugins:my_view")
print(url)
```

