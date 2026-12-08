---
name: harmonyos-atomic-service
description: 鸿蒙元服务与桌面卡片开发。当需要开发服务卡片（Form Kit）、配置 FormExtensionAbility 生命周期、实现卡片定时/事件刷新、处理卡片点击跳转与数据传递、或开发免安装元服务并上架时使用。
---

# 元服务与卡片开发

## 先分清三个概念

| 概念 | 是什么 | 关键约束 |
|---|---|---|
| 元服务 | 免安装的轻量应用形态 | 包体积受限，不能一进来就要求下载主应用 |
| 服务卡片 | 桌面上的信息展示单元，属于某个应用/元服务 | **独立进程渲染**，不共享应用内存 |
| 应用卡片 | 普通应用也能提供卡片 | 同上，但宿主是完整应用 |

卡片不是"应用的缩略图"，它是一个独立运行的轻量 UI，只能拿到你主动推给它的数据。

## 卡片的两种形态

| | 静态卡片 | 动态卡片 |
|---|---|---|
| 渲染 | 系统侧受限渲染 | 应用侧渲染 |
| 组件 | 仅支持基础组件子集 | 支持更多组件与动效 |
| 性能 | 更好，内存占用低 | 更灵活，开销更高 |
| 适用 | 信息展示为主（天气、待办、步数） | 需要交互与动效 |

**默认选静态卡片**，只有确实需要复杂交互或动效时才用动态卡片——动态卡片会常驻占用资源，用户能感知到耗电。

## 工程结构

```
entry/src/main/
├── ets/
│   ├── entryformability/EntryFormAbility.ets    # 卡片生命周期
│   └── widget/pages/WidgetCard.ets              # 卡片 UI
├── resources/base/profile/form_config.json      # 卡片配置（尺寸、刷新、预览图）
└── module.json5                                 # 声明 extensionAbilities
```

`module.json5` 关键声明：

```json5
"extensionAbilities": [
  {
    "name": "EntryFormAbility",
    "srcEntry": "./ets/entryformability/EntryFormAbility.ets",
    "label": "$string:EntryFormAbility_label",
    "description": "$string:EntryFormAbility_desc",
    "type": "form",
    "metadata": [
      { "name": "ohos.extension.form", "resource": "$profile:form_config" }
    ]
  }
]
```

`type` 必须是 `form`，`metadata` 的 `name` 必须是 `ohos.extension.form`，这两处写错卡片不会被系统识别。

## FormExtensionAbility 生命周期

| 回调 | 触发时机 | 该做什么 |
|---|---|---|
| `onAddForm` | 用户把卡片添加到桌面 | 返回初始数据，**要快**，不要在这里发网络请求 |
| `onUpdateForm` | 定时刷新或主动请求刷新 | 更新数据 |
| `onFormEvent` | 卡片内 `message` 事件 | 处理轻量交互（如切换视图） |
| `onRemoveForm` | 卡片被移除 | 清理定时器、取消订阅 |
| `onAcquireFormState` | 系统询问卡片状态 | 返回可用/不可用，用于控制是否可添加 |

**关键限制**：`onAddForm` 有超时，超时会显示空白卡片。正确做法是返回缓存数据或占位数据，真实数据通过 `formProvider.updateForm` 异步补上。

## 数据更新

```typescript
import { formProvider } from '@kit.FormKit';
import { Want } from '@kit.AbilityKit';

const data = formBindingData.createFormBindingData({ title: '待办', count: 3 });
await formProvider.updateForm(formId, data);
```

要点：
- 数据必须是**可序列化的简单类型**（string / number / boolean / 简单对象），不能传对象实例、函数、图片对象。
- 图片要先落到本地再传路径，或传 `$r` 资源。
- 需要批量更新多张卡片时逐个调用，注意频率限制。
- 应用侧拿不到卡片实例，只能通过 `formId` 定向更新。

## 刷新策略

| 方式 | 适用 | 注意 |
|---|---|---|
| 定时刷新 | 周期性数据（天气、日程） | `form_config.json` 里配 `updateEnabled` 与周期；**有频率上限**，不是想多快就多快 |
| 事件触发 | 数据真正变化时（收到消息、完成任务） | 从应用侧主动 `updateForm`，最省电也最及时 |
| 卡片内交互 | 用户点击切换视图 | 走 `postCardAction` 的 `message`，由 `onFormEvent` 处理 |

**优先用事件触发**，定时刷新是兜底。大量卡片高频定时刷新会被系统限流，且用户能感觉到耗电。

## 点击与跳转

卡片内用 `postCardAction` 声明动作，三种：

| action | 作用 |
|---|---|
| `router` | 拉起应用并跳转到指定页面，可带参数 |
| `call` | 调用后台 Ability（不拉起 UI），适合"一键完成"类操作 |
| `message` | 卡片内部事件，交给 `onFormEvent`，不拉起应用 |

设计原则：**点击卡片主体 → 拉起应用详情页；卡片内小按钮 → 用 `call` 或 `message` 做轻量操作**，不要什么都拉起应用。

## 尺寸与布局

- 支持的尺寸在 `form_config.json` 里声明（如 2×2、2×4、4×4），**每个尺寸都要单独设计布局**，不能用一套布局硬套。
- 布局要用百分比/弹性，不要写死像素。
- 每个尺寸配一张预览图，且**预览图必须与真实效果一致**，审核会比对。
- 深色模式下卡片同样要适配，不能出现白底黑字。

## 元服务特有约束

| 约束 | 说明 |
|---|---|
| 免安装 | 首次打开不能要求下载主应用，功能要能独立完成 |
| 包体积 | 限制比应用严格，必须真裁剪 |
| 分发 | 通过服务中心、卡片、扫码、搜索等入口触达 |
| 上架 | 审核关注"免安装场景下功能是否完整" |
| 数据 | 轻量场景优先，重业务应引导到完整应用 |

## 调试

- 卡片不能像页面一样直接运行，需要**先安装应用再把卡片添加到桌面**看效果。
- 改卡片代码后要重新安装，桌面卡片可能需要**移除后重新添加**才更新。
- 用 `hilog` 打日志，`FormExtensionAbility` 的日志与主应用分开看。
- 卡片进程崩溃不会导致主应用崩溃，但会显示空白，注意区分。

## 交付检查

- [ ] `type: "form"` 与 `metadata` 的 `ohos.extension.form` 都写对
- [ ] `form_config.json` 里声明的尺寸都有对应布局与预览图
- [ ] `onAddForm` 里没有耗时操作
- [ ] 数据更新走事件触发，定时刷新只作兜底
- [ ] 点击动作区分了 `router` / `call` / `message` 的适用场景
- [ ] 深色模式、字体放大下布局不破
- [ ] 卡片移除后定时器与订阅已清理
- [ ] 元服务形态下首次打开不需要下载主应用

## 纪律

- 卡片支持的组件是**受限子集**，写 UI 前先确认该组件在卡片中可用，不要照搬页面代码。
- 具体配置字段、刷新频率上限、可用组件清单以官方文档（`docs-capabilities` 的 Form Kit、`docs-atomic-service`）为准，不同版本有差异。
- 元服务上架规则以 `docs-submission` 为准，不承诺审核结果。
