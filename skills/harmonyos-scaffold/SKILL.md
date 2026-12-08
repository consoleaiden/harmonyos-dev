---
name: harmonyos-scaffold
description: 生成 HarmonyOS Stage 模型工程骨架。当需要新建鸿蒙工程、规划模块分层（entry/feature/common）、决定 HSP 还是 HAR、生成 module.json5 / app.json5 / build-profile.json5 配置、搭建 Navigation 路由表或 ohpm 依赖结构时使用。
---

# HarmonyOS 工程脚手架

按 Stage 模型生成可直接跑起来的工程结构，而不是一段"示例代码"。输出的是**文件树 + 每个文件的完整内容 + 创建命令**。

## 生成前必须确认的四件事

| 问题 | 影响什么 | 缺省假设 |
|---|---|---|
| 应用形态：App / 元服务 | `module.json5` 的 `type`、是否分包、卡片入口 | App |
| 目标设备：手机 / 平板 / PC(2in1) / 穿戴 / 智慧屏 | `deviceTypes`、断点策略、布局基线 | 手机 + 平板 |
| 是否多模块 | 是否拆 feature/common、HSP/HAR 选择 | 单 entry（模块超过 3 个业务域才拆） |
| 路由方案 | Navigation + 路由表 / 系统 router | Navigation（官方推荐） |

假设要在输出开头一行说明，例如"按 App + 手机/平板 + 单 entry + Navigation 路由生成"。

## 分层原则

```
entry/          应用入口，只放 UIAbility、首页、全局配置。不写业务逻辑。
feature/<域>/   业务域模块（订单、消息、我的）。一个域一个模块，可独立编译。
common/         基础库：网络、存储、工具、通用组件、常量。被 feature 依赖，不反向依赖。
```

**HSP 还是 HAR**：

| | HAR（静态共享库） | HSP（动态共享包） |
|---|---|---|
| 打包 | 编译进使用方，每处一份 | 独立包，运行时共享 |
| 适用 | 工具函数、模型定义、通用组件 | 多模块共用的大资源、多 entry 共用 |
| 代价 | 包体积随使用方增加 | 需要 `shared` 依赖配置，启动需加载 |

判断口诀：**代码共享用 HAR，资源与体积共享用 HSP**。单 entry 工程不要拆 HSP，收益为负。

## 标准目录树

```
MyApp/
├── AppScope/
│   ├── app.json5
│   └── resources/base/{element,media}/
├── entry/
│   ├── src/main/
│   │   ├── ets/
│   │   │   ├── entryability/EntryAbility.ets
│   │   │   ├── pages/Index.ets
│   │   │   ├── router/RouterMap.ets
│   │   │   └── view/Home.ets
│   │   ├── resources/
│   │   │   ├── base/{element,media,profile}/
│   │   │   ├── zh_CN/element/
│   │   │   └── dark/element/
│   │   └── module.json5
│   ├── build-profile.json5
│   ├── hvigorfile.ts
│   └── oh-package.json5
├── common/                     # HAR
│   ├── src/main/ets/{utils,net,store,components}/
│   ├── Index.ets               # 对外导出
│   ├── build-profile.json5
│   ├── hvigorfile.ts
│   └── oh-package.json5
├── build-profile.json5         # 工程级
├── hvigorfile.ts
├── oh-package.json5
└── .gitignore
```

## 关键配置要点

**AppScope/app.json5** — 全局身份，改这里不涉及业务：

```json5
{
  "app": {
    "bundleName": "com.example.myapp",
    "vendor": "example",
    "versionCode": 1000000,
    "versionName": "1.0.0",
    "icon": "$media:app_icon",
    "label": "$string:app_name"
  }
}
```

**entry/src/main/module.json5** — 模块能力声明，最容易出错的文件：

```json5
{
  "module": {
    "name": "entry",
    "type": "entry",
    "description": "$string:module_desc",
    "mainElement": "EntryAbility",
    "deviceTypes": ["phone", "tablet"],
    "deliveryWithInstall": true,
    "installationFree": false,
    "pages": "$profile:main_pages",
    "abilities": [
      {
        "name": "EntryAbility",
        "srcEntry": "./ets/entryability/EntryAbility.ets",
        "description": "$string:EntryAbility_desc",
        "icon": "$media:layered_image",
        "label": "$string:EntryAbility_label",
        "startWindowIcon": "$media:startIcon",
        "startWindowBackground": "$color:start_window_background",
        "exported": true,
        "skills": [{ "entities": ["entity.system.home"], "actions": ["action.system.home"] }]
      }
    ]
  }
}
```

三条高频坑：
- `srcEntry` 必须以 `./ets/` 开头，写 `ets/entryability/...` 会构建失败。
- `pages` 指向 `resources/base/profile/main_pages.json`，新增页面要同步登记，否则 `router`/`Navigation` 找不到。
- 模块间依赖写在使用方 `oh-package.json5` 的 `dependencies`，不是 `module.json5`。

**Navigation 路由表**（`ets/router/RouterMap.ets`）：

```typescript
export class RouterMap {
  static readonly HOME = 'HomePage';
  static readonly DETAIL = 'DetailPage';
}

@Builder
export function RouterMapBuilder(name: string, param: object) {
  if (name === RouterMap.HOME) {
    HomePage()
  } else if (name === RouterMap.DETAIL) {
    DetailPage()
  }
}
```

在入口页挂载：`Navigation(this.pathStack) { ... }.navDestination(RouterMapBuilder)`。`pathStack` 用 `NavPathStack`，跳转 `this.pathStack.pushPathByName(RouterMap.DETAIL, param)`。

> 配置字段的确切语义以 `harmonyos-official-docs` 里的 `module.json5 配置文件` 与 `组件导航(Navigation)` 原文为准，不要凭记忆补字段。

## 生成流程

1. **确认四件事**（见上表），缺失就按缺省假设并声明。
2. **输出文件树**，标注哪些是新建、哪些是修改。
3. **逐个给完整文件内容**，路径写在代码块上方，用 `entry/src/main/ets/pages/Index.ets` 这种相对路径。
4. **给创建与初始化命令**：`ohpm install`、需要在 DevEco Studio 里点的操作（如 Sync）。
5. **给自检清单**：编译能过吗、首页能起吗、路由能跳吗、深色模式下资源能取到吗。

## 自检清单（每次交付前逐条确认）

- [ ] `bundleName` 全小写、至少两段，且与签名证书匹配
- [ ] 每个 `$string:` / `$media:` / `$color:` 引用都在 `resources/base` 下有对应定义
- [ ] 新增页面已登记进 `main_pages.json`
- [ ] `deviceTypes` 覆盖用户声明的设备，否则该设备装不上
- [ ] HAR 模块的对外接口都从 `Index.ets` 导出，没有直接引用内部路径
- [ ] 没有把业务逻辑写进 `EntryAbility`
