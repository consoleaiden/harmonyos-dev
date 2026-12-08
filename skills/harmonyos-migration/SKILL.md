---
name: harmonyos-migration
description: 鸿蒙应用升级与迁移。当需要从 FA 模型迁移到 Stage 模型、升级目标 API 版本、替换废弃接口、处理兼容性变更、或评估升级成本与风险时使用。
---

# 升级与迁移

## 迁移前先评估，别急着改

| 问题 | 影响 |
|---|---|
| 当前是 FA 还是 Stage | FA 需整体重构，不是改配置 |
| 目标 API 版本 | 决定多少废弃接口要换 |
| 是否依赖原生 so | 有 so 的库可能没有新版本 |
| 三方库覆盖率 | 找不到替代库的功能要自己写 |
| 存量设备占比 | 决定最低兼容版本能否提高 |

评估结论要给出：**改造点数量、必须重写的模块、无法自动迁移的部分、预计回归范围**。不要给"大概几天"。

## FA → Stage 的映射关系

| FA 模型 | Stage 模型 |
|---|---|
| `Ability` / `AbilityStage` | `UIAbility` / `AbilityStage` |
| `config.json` | `module.json5` + `app.json5` |
| `pages/xxx/xxx.hml + .css + .js` | `pages/Xxx.ets`（声明式） |
| `Page` 生命周期 | 组件生命周期 + `UIAbility` 生命周期 |
| `featureAbility` / `@ohos.router` | `Navigation` + `NavPathStack` |
| `want` 传参 | `Want` + `onCreate`/`onNewWant` |

**关键认知**：FA 的页面是 hml/css/js 三件套，Stage 是 ArkTS 声明式。这部分不是"迁移"而是"重写"，工作量占整个迁移的 70% 以上。如果原项目 UI 简单、逻辑集中在 service 层，成本可控；如果 UI 复杂且逻辑散在页面里，考虑重写而非迁移。

## 迁移顺序（按依赖倒序）

1. **基础库先行**：网络、存储、工具函数先改成 Stage 可用，它们是所有模块的地基。
2. **配置迁移**：`config.json` → `module.json5`，`abilities` 的 `srcEntry` 指向新的 `.ets`。
3. **Ability 层**：`Ability` 改 `UIAbility`，`onCreate` / `onWindowStageCreate` / `onForeground` 逐一对照重写。
4. **页面逐个重写**：从无依赖的叶子页开始，最后到首页。
5. **路由切换**：`router.pushUrl` → `Navigation` 的 `pushPathByName`，路由表统一注册。
6. **回归**：按 `harmonyos-quality-gate` 全量过一遍。

## API 版本升级

| 步骤 | 动作 |
|---|---|
| 1 | 查 `docs-release-notes` 里目标版本的**兼容性变更**（不是功能新增，是行为变化） |
| 2 | 全局搜废弃接口：编译告警里的 `deprecated` 全部列出来 |
| 3 | 逐个替换，替换后确认行为一致（不是编译过就算完） |
| 4 | 检查权限变更：新版本可能新增/收紧权限 |
| 5 | 检查签名与包结构要求变化 |

```bash
# 找废弃用法
grep -rn "@deprecated" --include=*.d.ts $(ohpm config get registry 2>/dev/null) 2>/dev/null | head
# 编译告警是更可靠的来源，构建后看 hvigor 输出
hvigorw assembleHap 2>&1 | grep -i "deprecat"
```

## 常见陷阱

- **行为变化比接口变化更危险**：接口没变但默认值变了、时序变了，编译不报错，运行才出问题。这类必须看兼容性变更说明。
- **状态管理升级**：V1 → V2 不是简单替换装饰器，`@State` → `@Local`、`@Prop` → `@Param`、`@Link` → `@Event` + `@Param`，语义有差异，需要逐个确认。
- **`@Component` 与 `@ComponentV2` 不能互相嵌套传状态**，混用会导致不刷新。迁移要整块改，不要一半一半。
- **so 依赖**：原生库没有对应 ABI 版本时，只能找替代或自己重编。

## 输出规范

迁移方案按这个结构给：

```markdown
## 现状
- 模型：FA / Stage，API 版本 x
- 模块：N 个，其中依赖原生 so 的 M 个

## 改造点
| 类型 | 数量 | 必须重写 | 可自动迁移 |
|---|---|---|---|
| 页面 | 32 | 32 | 0 |
| Ability | 3 | 3 | 0 |
| 工具函数 | 48 | 0 | 48 |

## 风险
1. xxx 库无 Stage 版本，需自研（工作量最大项）
2. 旧版 `@ohos.router` 参数结构不兼容，涉及 12 处调用

## 回归范围
按 harmonyos-quality-gate 全量，重点：登录态、支付链路、离线缓存
```

## 纪律

- 迁移类问题必须先确认"当前是什么、目标是什么"，不要直接给 Stage 的代码让用户自己对照。
- 具体接口的替代关系以官方文档（`docs-release-notes`、`docs-capabilities`）为准，不同版本替代方案不同。
- 不确定某功能在目标版本是否存在时，先查 `docs-references`，不要假设"应该还在"。
