---
name: harmonyos-performance-tuning
description: HarmonyOS 应用性能分析与调优。当出现滑动卡顿、启动慢、内存持续增长、包体积过大、耗电异常，或需要用 DevEco Profiler 解读帧率/耗时/内存泳道并给出优化方案时使用。
---

# 鸿蒙性能调优

## 先量化，再优化

没有数据的优化都是猜。动手前必须先拿到一个数字，改完再测一次对比。

| 指标 | 怎么测 | 合格线（参考） |
|---|---|---|
| 帧率 | DevEco Profiler → Frame 泳道，看 jank 帧与丢帧数 | 滑动场景稳定 60fps，无连续 jank |
| 冷启动 | Profiler → Launch 泳道，或 `hdc shell aa start` 配合日志打点 | 首帧 < 800ms（视业务而定） |
| 内存峰值 | Profiler → Memory 泳道 + 快照对比 | 稳定不随操作次数增长 |
| 包体积 | 构建产物 `.hap` 大小 + 资源占比 | 按渠道要求，通常单 HAP < 20MB |
| 耗电 | Profiler → Energy 泳道 | 后台无持续唤醒 |

## 卡顿：按这个顺序查

1. **列表是不是 `ForEach`**。长列表（>50 项）必须 `LazyForEach` + `cachedCount`，数据源实现 `IDataSource`。这是鸿蒙卡顿的第一大来源。
2. **有没有开组件复用**。列表项用 `@Reusable` + 稳定的 `reuseId`，在 `aboutToReuse` 里重置状态。没开复用，每次滑动都在创建和销毁组件。
3. **`build()` 里有没有重活**。`new` 对象、复杂计算、`console.log`、同步 IO 全部要挪出去。`build()` 会被高频调用。
4. **布局层级深不深**。`Stack` 套 `Stack` 套 `Column` 会让每帧的 measure/layout 成本翻倍。用 `RelativeContainer` 扁平化。
5. **状态粒度粗不粗**。一个 `@State` 数组变化导致整页重绘。拆细状态，V2 下用 `@Computed` 缓存派生值。
6. **滚动回调里有没有改状态**。`onScroll` 里 `setState` 会引发每帧重排，改为节流或用 `animateTo` 批量提交。

## 启动慢：拆成四段看

| 段 | 内容 | 优化手段 |
|---|---|---|
| 进程创建 | 加载 so、初始化运行时 | 减少启动期依赖的 so |
| Ability 初始化 | `onCreate` 里的同步逻辑 | 只做必要初始化，其余延后 |
| 首帧渲染 | 首页组件树构建 + 数据就绪 | 骨架屏先出，数据后到 |
| 数据就绪 | 网络/本地读取 | 缓存优先，首屏不阻塞等网络 |

- `onCreate` 里禁止：同步读大文件、解析大 JSON、同步网络。
- 非首屏必需的初始化用 `StartupTask` 编排或 `setTimeout` 延后到首帧之后。
- 首页组件树控制在一屏内可渲染完，其余用 `LazyForEach` 或按需加载。

## 内存：看趋势不看单点

- 反复进出同一页面 10 次，看内存是否单调上升。上升 = 泄漏。
- 常见泄漏源：`emitter` 监听未反注册、`setInterval` 未 clear、闭包持有大对象、`AppStorage` 只写不删、图片未释放。
- 用 Memory 泳道抓两次快照做对比，看哪类对象数量异常增长。
- 大图必须按显示尺寸解码，不要原图直出。

## 包体积

```bash
# 看构建产物构成
unzip -l entry/build/default/outputs/default/entry-default-signed.hap | sort -k1 -n -r | head -20
```

- 资源占大头时：图片转 WebP、按需裁切、`resources/rawfile` 里的静态资源考虑放云端。
- 代码占大头时：检查是否把只在某个 feature 用的库打进了 entry；用 HAR 拆分 + 按需加载。
- 多语言资源只保留目标市场的限定词目录。

## 输出规范

优化建议必须写成这个结构，否则用户没法验证：

```markdown
问题：首页列表滑动掉帧，Profiler 显示 jank 帧占比 18%
定位：entry/src/main/ets/view/FeedList.ets:31 使用 ForEach 构建 200 项
改动：改 LazyForEach + cachedCount(5)，数据源实现 IDataSource
预期：jank 帧降至 3% 以下
验证：同一段滑动路径重跑 Profiler Frame 泳道
```

## 纪律

- 一次只改一个变量，改完立刻复测。同时改五处，测出提升也不知道是哪处起作用。
- 不报"可能存在的性能问题"，只报 Profiler 或代码里能指认的问题。
- 具体泳道名称、Profiler 操作路径以官方文档（`docs-deveco-studio`、`docs-app-quality`）为准。
