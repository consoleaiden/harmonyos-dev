---
name: harmonyos-arkts-review
description: ArkTS / ArkUI 代码审查。当需要检查鸿蒙代码质量、排查状态不刷新或渲染卡顿的代码根因、review 生命周期与资源释放、发现 V1/V2 状态管理混用、或按清单给出带定位和修复代码的审查报告时使用。
---

# ArkTS / ArkUI 代码审查

审查目标不是"代码风格"，而是**会不会在真机上出问题**：状态不刷新、滑动丢帧、内存涨、后台被杀、上架被拒。

## 审查维度与优先级

| 优先级 | 维度 | 典型后果 |
|---|---|---|
| P0 | 状态管理正确性 | 改了数据 UI 不动，或全量刷新卡顿 |
| P0 | 生命周期与资源释放 | 监听泄漏、重复注册、退出后仍在跑 |
| P1 | 渲染性能 | 长列表丢帧、组件频繁重建 |
| P1 | 并发与线程 | UI 线程阻塞、数据竞争 |
| P2 | 安全与权限 | 上架驳回、越权访问 |
| P2 | 可维护性 | 巨型组件、魔法值、复制粘贴 |

## P0：状态管理

**V1 与 V2 不能混用**。`@Component` 与 `@ComponentV2` 不可互相嵌套传状态；同一组件树内混用会出现"某一层永远不刷新"。

| 症状 | 根因 | 修法 |
|---|---|---|
| 改了对象属性，UI 不刷新 | `@State` 只观察一层，嵌套对象属性变化不触发 | 用 `@Observed` + `@ObjectLink`（V1），或迁移到 `@ObservedV2` + `@Trace`（V2） |
| 数组 push 后列表不变 | 部分变更未触发更新 | 用 `@Observed` 数组或整体重新赋值；V2 下 `@Trace` 标记数组 |
| 页面 A 改的值，页面 B 不更新 | 状态作用域错了 | 跨页面用 `AppStorage` / `AppStorageV2`，不要用 `@State` 硬传 |
| 应用重启后状态丢失 | 只用了内存态 | 需要持久化用 `PersistentStorage` / `PersistenceV2` |
| 一处变更引发整页重绘 | 状态粒度过粗 | 拆细状态、用 `@Computed`（V2）缓存派生值 |

快速定位：

```bash
grep -rn "@State\|@Prop\|@Link\|@Provide\|@Consume" --include=*.ets src/ | wc -l   # 状态量级
grep -rn "@ComponentV2" --include=*.ets src/                                        # 是否有 V2
grep -rn "@Observed\b\|@ObjectLink" --include=*.ets src/                            # V1 深层观察
```

同时出现 `@ComponentV2` 与 `@Observed`/`@ObjectLink`，就要逐个确认边界。

## P0：生命周期与资源

- `aboutToAppear` 里做同步耗时操作（读文件、解析大 JSON、同步网络）→ 首帧延迟。改为异步 + 骨架屏。
- `aboutToDisappear` 没有反注册：`emitter` 监听、`setInterval`/`setTimeout`、传感器订阅、`AppStorage` 订阅、`preferences` 回调。
- `UIAbility` 的 `onCreate` 里做重活 → 冷启动变慢，移到 `onWindowStageCreate` 之后或 `StartupTask`。
- `onForeground`/`onBackground` 没有对应暂停/恢复音视频、定位，导致后台耗电被系统限制。

```bash
grep -rn "setInterval\|setTimeout" --include=*.ets src/        # 逐个确认有 clear
grep -rn "emitter.on\|emitter.off" --include=*.ets src/        # 数量应成对
```

## P1：渲染性能

| 症状 | 根因 | 修法 |
|---|---|---|
| 长列表滑动丢帧 | `ForEach` 一次性构建全部子组件 | 换 `LazyForEach` + `cachedCount`，数据源实现 `IDataSource` |
| 列表项复用后显示错乱 | 复用键不稳定 | `keyGenerator` 用业务唯一 ID，不用 index |
| 滑动时反复重建 | 未开启组件复用 | `@Reusable` + `reuseId`，配合 `aboutToReuse` 重置状态 |
| 首屏白屏时间长 | 首帧布局层级过深 | 减少嵌套，用 `RelativeContainer` 扁平化；`Stack` 不要套娃 |
| 频繁 setState 抖动 | 在滚动/手势回调里改状态 | 节流，或用 `animateTo` 批量提交 |

```bash
grep -rn "ForEach" --include=*.ets src/ | grep -v "LazyForEach"   # 长列表候选
grep -rn "\.\.\.\|new " --include=*.ets src/ | grep -n "build"     # build 里做重计算/展开
```

`build()` 内禁止：`new` 对象、复杂计算、`console.log`、网络请求、`await`。

## P1：并发

- 主线程做 >5ms 的同步计算 → 丢帧。用 `TaskPool`（无状态、轻量）或 `Worker`（长驻、有状态）。
- `TaskPool` 任务函数必须标 `@Concurrent`，且**不能捕获外部闭包变量**，参数必须可序列化。
- 多线程写同一份持久化数据 → 加锁或串行化，不要靠"应该不会同时"。

## P2：安全与权限

- 敏感权限（位置、相册、通讯录、通知）必须在 `module.json5` 的 `requestPermissions` 声明，**并且**运行时申请；只声明不申请，功能静默失败。
- `reason` 与 `usedScene` 不能省，上架审核会查。
- 用户拒绝权限后要有降级路径，不能直接卡死。
- 不要把 token、设备标识明文写进 `preferences`，用 `huks` 或加密存储。

## 审查输出格式

按严重级别分组，每条必须包含**定位 + 根因 + 修复代码**，不给"建议优化"这种空话：

```markdown
### P0 · 状态不刷新
`entry/src/main/ets/view/UserCard.ets:42`
现象：修改 user.name 后卡片不更新
根因：@State 只观察一层，user 是嵌套对象，属性变更不触发重绘
修复：
  @Observed class User { @Trace name: string = '' }
  @ComponentV2 struct UserCard { @Param user: User = new User() }
```

结尾给一个**修复优先级清单**（先改哪三条收益最大），不要罗列二十条让用户自己排。

## 纪律

- 只报能在代码里指出行号的问题，不猜"可能存在的隐患"。
- 涉及具体 API 行为（如 `@Trace` 的生效范围、`@Reusable` 的复用条件）时，用 `harmonyos-official-docs` 核对官方原文，不凭记忆断言。
- 修复代码要能直接粘贴，含必要的 import；改多处时说明改动顺序。
