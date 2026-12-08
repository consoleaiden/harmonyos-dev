---
name: harmonyos-official-docs
description: HarmonyOS 官方文档检索与知识库（20,278 篇官方文档索引 + 23 篇核心语料 + 官方知识 MCP 接入）。当需要查阅鸿蒙官方开发指南、API 参考、最佳实践、FAQ、设计规范、上架要求，或核对接口签名、参数、版本约束、兼容性变更时使用。
---

# 鸿蒙官方文档知识库

本 Skill 让鸿蒙相关回答建立在**官网原文**之上，而不是模型记忆。覆盖华为开发者官网（`developer.huawei.com`）文档中心当前全部 20,278 篇文档，由三个通道组成，按可靠性与时效性从高到低使用。

> 核心纪律：**凡是官网有明确写法的接口、参数、版本约束、上架要求，一律以官网原文为准**。记忆里的写法可能与当前 API 版本不符，尤其在鸿蒙这种版本迭代极快的平台上。

## 时效自检（每次被调用先做，30 秒内完成）

本地索引是**快照**，鸿蒙官方文档几乎每周都在改。开始回答前先做一次检查：

1. 读 `references/snapshot.json`，取 `snapshot_date`（本地索引抓取日期）与 `staleness_days`（默认 30）。
2. 用当前日期减去 `snapshot_date`，得到已过天数。
3. **已过天数 > `staleness_days` 时，必须在回复的最开头给出提示**，不要藏在结尾：

```markdown
> ⚠️ 官方文档快照已过期
> 本地索引抓取于 2026-12-08，距今 45 天，超过 30 天阈值。鸿蒙 API 迭代很快，
> 以下结论可能已不适用于当前版本。建议先更新：
> `python skills/harmonyos-official-docs/scripts/refresh_docs.py`
> 若不便更新，我将优先用官方知识 MCP 实时检索，本地索引仅作导航。
```

4. 提示之后**照常继续回答**，不要停下来等用户确认。同时自动降级：本地 `core/` 语料视为不可靠，改为优先走通道 A（MCP 实时检索）。

**没有过期就不要提这件事**，不要在回复里加"文档新鲜度正常"之类的噪音。

快速检查命令（不想读文件时）：

```bash
python skills/harmonyos-official-docs/scripts/refresh_docs.py --check
```

## 通道 A：官方知识 MCP（首选，准实时）

华为官方「鸿蒙开发者知识 MCP」，与官网文档准实时同步（发布后 ≤30 分钟），无需鉴权。

- 端点：`https://connect-api.cloud.huawei.com/api/developerknowledge/mcp`
- 传输：streamable HTTP（`type: http`）
- 工具：
  - `searchDocuments({query, topK})` — 语义检索，返回 `resultList[].parent`（文档标识）+ `content`（命中片段）
  - `getDocumentsById({names: [...]})` — 取全文，`names` 来自上一步的 `parent`，**单次最多 10 个**

**标准调用顺序（不要跳步）：**

1. `searchDocuments` 用**官方术语**提问，不要用口语。例如问"白屏"要检索"页面渲染 白屏 启动"，问"列表卡"要检索"长列表 LazyForEach 丢帧"。
2. 看返回片段是否够答。够答就直接引用；不够就取 `parent`。
3. `getDocumentsById` 取全文（一次最多 10 个 `parent`），拿到 `content`（Markdown）与 `uri`（官方链接）。
4. 回答时带上 `uri` 作为出处。

**MCP 工具在当前会话不可用时的降级调用**（HTTP JSON-RPC，实测可用）：

```bash
# 检索
curl -sS 'https://connect-api.cloud.huawei.com/api/developerknowledge/mcp' \
  -H 'content-type: application/json' \
  -H 'accept: application/json, text/event-stream' \
  --data '{"method":"tools/call","jsonrpc":"2.0","id":1,"params":{"name":"searchDocuments","arguments":{"SearchDocumentsReq":{"query":"LazyForEach 长列表 性能优化","topK":5}}}}' \
  -o /tmp/hos-search.json

# 取全文（names 填上一步返回的 parent）
curl -sS 'https://connect-api.cloud.huawei.com/api/developerknowledge/mcp' \
  -H 'content-type: application/json' \
  -H 'accept: application/json, text/event-stream' \
  --data '{"method":"tools/call","jsonrpc":"2.0","id":2,"params":{"name":"getDocumentsById","arguments":{"GetDocumentsByIdRequest":{"names":["alliance/document/cn/harmonyos-guides/arkts-layout-optimization-guidance"]}}}}' \
  -o /tmp/hos-doc.json
```

**响应是嵌套的，必须解两层**：外层是 JSON-RPC，真实结果在 `result.content[0].text` 里，而且 `text` 本身是**一个 JSON 字符串**，需要再 `json.loads` 一次：

```python
import json
env = json.load(open('/tmp/hos-search.json', encoding='utf-8'))
payload = json.loads(env['result']['content'][0]['text'])   # 第二次解码，关键
assert payload['code'] == 0
for item in payload['resultList']:
    print(item['parent'], item['content'][:100])             # searchDocuments
    # getDocumentsById 返回的是 title / uri / content
```

> 直接用 `curl` 在 Windows 终端看输出会因编码显示成乱码，务必重定向到文件再用 UTF-8 读取，不要凭终端显示判断内容对不对。

## 通道 B：本地全量索引（导航与批量枚举）

`references/index/` 下是官网为 AI 工具发布的官方索引（`developer.huawei.com/config/llms.txt` 逐级展开所得），一行一篇文档，格式：

```
- [层级-标题](https://developer.huawei.com/consumer/cn/doc/<文档集>/<文档>.md):一句话摘要
```

25 个文档集、20,278 篇，全部集的总览表与各集篇数见 **`references/doc-map.md`**。

**用法：按关键词 grep 标题，拿到 URL，再取全文。**

```bash
R=<本 skill 目录>/references

# 1) 找某能力的指南（在指定文档集里搜）
grep -i "分布式数据对象" $R/index/docs-capabilities.txt | head -20

# 2) 全库搜（慢一点，但不会漏）
grep -ril "ArkWeb 白屏" $R/index/ | head

# 3) 找 API 参考条目
grep -i "promptAction" $R/index/docs-references.txt | head -20
```

拿到 URL 后取全文：**在 URL 末尾加 `.md`**，即返回官方 Markdown 原文（带 YAML 元信息头：`description`/`keywords`/`kits`/`doctype`/`updateTime`）。

```bash
curl -sSL "https://developer.huawei.com/consumer/cn/doc/doccenter-capabilities/http-request.md"
```

## 通道 C：本地核心语料（离线可查，最高频）

`references/core/` 是从官网 `.md` 端点抓取的**官方原文**（未经改写，含元信息头），覆盖日常 80% 的问题：

| 文件 | 内容 |
|---|---|
| `01-arkts-language-basics.md` | 初识 ArkTS：定位、与 TS 的差异、学习路线 |
| `02-state-management-overview.md` | 状态管理概述：V1/V2 全景与选型 |
| `03-observedv2-and-trace.md` | `@ObservedV2` / `@Trace`：类属性变化观测 |
| `22-appstoragev2.md` | `AppStorageV2`：应用全局 UI 状态存储 |
| `23-binding-syntax.md` | `!!` 语法：双向绑定 |
| `04-layout-overview.md` | 布局概述：线性/层叠/弹性/相对/栅格/媒体查询 |
| `05-navigation-routing.md` | 组件导航 Navigation（官方推荐的页面路由方案） |
| `06-reusable-decorator.md` | `@Reusable`：组件复用 |
| `07-arkui-overview.md` | ArkUI 简介：声明式范式与框架定位 |
| `08-ability-kit-overview.md` | Ability Kit 简介：应用模型与组件 |
| `09-uiability-lifecycle.md` | UIAbility 生命周期：状态与时序 |
| `10-application-package-overview.md` | 应用程序包概述：HAP/HSP/HAR 与分包 |
| `11-module-configuration-file.md` | `module.json5` 配置项全量说明 |
| `12-arkts-high-performance.md` | ArkTS 高性能编程实践 |
| `13-dark-mode-adaptation.md` | 深色模式适配：资源、媒体、状态栏 |
| `14-permission-application.md` | 应用权限申请实践 |
| `15-http-request.md` | 使用 HTTP 访问网络（Network Kit） |
| `16-data-persistence-preferences.md` | 用户首选项数据持久化 |
| `17-multi-device-adaptive-layout.md` | 多设备自适应布局 |
| `18-release-app-guide.md` | 发布 HarmonyOS 应用指引 |
| `19-long-list-render-optimization.md` | 长列表加载丢帧优化 |
| `20-concurrency-capability.md` | 并发能力使用 |
| `21-render-range-control.md` | 渲染范围控制 |

> `core/` 是**快照**。涉及具体 API 签名、参数默认值、版本号时，若距快照日期已较久，必须用通道 A/B 复核最新原文。

## 检索决策树

```
问题来了
├─ 要确认"官方怎么写"（API 签名/参数/约束/版本）
│   └─ 通道 A：searchDocuments → getDocumentsById（拿 uri 引用）
├─ 不知道文档叫什么，只知道功能关键词
│   └─ 通道 A 语义检索；不理想则通道 B grep 标题
├─ 要枚举某个目录下有哪些文档 / MCP 不可用
│   └─ 通道 B：grep references/index/docs-<集>.txt
├─ 高频基础问题（布局/状态/生命周期/包结构/权限/上架）
│   └─ 通道 C：直接读 references/core/<文件>.md
└─ 官网确实没写（业务设计、团队规范、主观取舍）
    └─ 基于官方能力边界给建议，并明确标注这是工程判断而非官方结论
```

## 任务 → 文档集 映射

| 任务 | 先看哪个集 |
|---|---|
| 写 ArkTS / ArkUI 代码、查组件属性 | `docs-capabilities`（指南）→ `docs-references`（API） |
| 查接口签名、参数、返回值、错误码 | `docs-references` |
| 性能、卡顿、内存、包体积、稳定性 | `docs-app-quality` |
| 编译报错、IDE 异常、hvigor 失败、调试断点 | `docs-tools-faq` |
| 运行时异常、白屏、闪退、API 用法疑问 | `docs-dev-faq` |
| 权限、隐私合规、数据安全 | `docs-app-security` + `docs-capabilities`（Security Kit） |
| 上架、审核驳回、签名证书、分阶段发布 | `docs-submission` → `docs-distribution` |
| 多设备 / 折叠屏 / 平板 / PC 适配 | `docs-multi-device` |
| 元服务（卡片、免安装） | `docs-atomic-service` |
| 版本差异、API 变更、兼容性适配 | `docs-release-notes` |
| 界面设计规范、交互、视觉 | `docs-ux-design` |
| 测试框架、自动化、UI 测试 | `docs-testing` |
| 游戏引擎接入与适配 | `docs-games` |
| 某个行业怎么做 | `docs-industry-solutions` |

## 版本与时效规则

1. **现行文档优先**：`doccenter-*` 前缀为现行版本；命中 `harmonyos-guides-V14/xxx-V14` 这类旧链接时，视为历史版本，必须与现行文档交叉确认后再用。
2. **文档自带时间戳**：`.md` 原文的 YAML 头里有 `updateTime`，引用版本敏感结论时以它为准。
3. **API 版本要落到具体数字**：涉及"某接口从哪个版本开始支持"时，从 `docs-references` 的接口说明或 `docs-release-notes` 取，**不要凭印象写版本号**；取不到就写"以你当前 SDK 的 API 参考为准"。
4. **废弃与替代**：看到 `deprecated` 标记必须同时给出替代方案，不能只说过时了。

## 作答纪律

- **给链接**：引用官方结论时附 `uri` 或 `https://developer.huawei.com/consumer/cn/doc/...` 原文链接，便于用户核对。
- **区分文档性质**：`doctype: guide` 是推荐做法，`API Reference` 是接口契约，`最佳实践（bpta-*）` 是经验方案不是强制规范，`FAQ` 是特定场景的结论。不要把最佳实践当规范说成"必须"。
- **代码与原文对齐**：示例代码的 import 路径、模块名、装饰器必须与原文一致；原文用 `@kit.NetworkKit` 就不要写成旧路径 `@ohos.net.http`（除非原文如此）。
- **查不到就说查不到**：三个通道都没找到时，明确说"官网未检索到该写法"，再给工程判断，禁止用记忆拼一个看起来合理的 API。
- **不整段搬运**：引用控制在必要范围，长文档提炼要点 + 给链接，不把整篇原文倒给用户。

## 覆盖边界（哪些"官方信息"在里面，哪些不在）

| 内容 | 是否覆盖 | 说明 |
|---|---|---|
| 文档中心全部指南、API 参考、最佳实践、设计规范 | ✅ | 20,278 篇全量索引 + MCP 全文 |
| 官方 FAQ（`docs-dev-faq` 3,900 篇、`docs-tools-faq` 622 篇） | ✅ | 开发/工具问题的官方答复，排查时优先查这里 |
| 版本说明、兼容性变更、历史版本 | ✅ | `docs-release-notes` 1,330 篇 |
| 上架审核规范、分发运营 | ✅ | `docs-submission` / `docs-distribution` / `docs-operations` |
| 官方示例代码库（`/samples/`）、学堂视频 | ❌ | 不在索引内；需要时用 WebFetch 直接访问对应页面 |
| 开发者论坛（`/forum/`）用户帖 | ❌ | 用户生成内容，未纳入官方索引；需要时用 WebSearch/WebFetch 定向检索，且必须标注"来自社区帖，非官方结论" |
| 华为开发者联盟的账号、资质、审核结果 | ❌ | 平台侧业务，只给流程不给承诺 |

> 社区帖的价值在于"别人踩过的坑"，权威性低于文档。引用社区结论时必须显式标注来源性质，且不能覆盖官方文档中的明确写法。

## 维护：刷新索引

官网索引是滚动的。**不要手工 curl 覆盖**，用脚本，它会一并更新 `snapshot.json` 的日期：

```bash
cd skills/harmonyos-official-docs

python scripts/refresh_docs.py --check              # 只看是否过期，不联网
python scripts/refresh_docs.py --dry-run            # 联网探测，一个字节都不写
python scripts/refresh_docs.py                      # 增量刷新索引 + 快照日期
python scripts/refresh_docs.py --force              # 忽略缓存强制重下
python scripts/refresh_docs.py --core               # 同时重抓 23 篇核心原文
python scripts/refresh_docs.py --core --core-limit 5  # 只抓前 5 篇，试跑用
```

**三项优化**（每次刷新都受益）：

| 优化 | 效果 |
|---|---|
| 条件请求（ETag / Last-Modified） | 官网没变就返回 304，不下载 5.2MB 正文；实测二次刷新 1 秒 |
| 6 线程并发下载 | 25 个文档集并行，串行约 30 秒 → 约 2 秒 |
| 内容比对后再落盘 | 字节一致就不写文件，git 里不会出现"只改 mtime"的空 diff |

脚本会打印 `变更 N 个 / 未变 M 个`，并**给出建议的 commit message**。全无变化时明确告诉你"无需提交"。

**四个保护**：

- 任何一步失败都**不写 `snapshot.json`**，避免"日期更新了但内容没更新"。
- 单个文档集失败只跳过它并保留旧文件，其余照常更新；全部失败才中止。
- **防版本回退**：官网 CDN 不同边缘节点会短时返回不同版本，若线上某集的 `update_time` 比本地旧，跳过写入并告警，避免把索引"降级"。
- 总索引里解析不出链接时直接中止——官网结构变了，需要人工看。

**日期策略**（避免每天产生空提交）：

- 内容有变化 → 更新 `snapshot_date`
- 内容无变化但快照已过 `staleness_days - 5` 天 → 重新打时间戳，保证不会旧到误报"过期"
- 两者都不满足 → **完全不写文件**，git 里零 diff

仓库里配了 GitHub Actions（`.github/workflows/refresh-docs.yml`），每天北京时间 0 点自动跑一次并提交变更，所以 `git pull` 拿到的就是最新索引。注意 cron 按 UTC 解释：`0 16 * * *` = 北京时间次日 00:00。


`.cache/http-cache.json` 是本地 ETag 缓存，已在 `.gitignore` 里排除。刷新后若某集篇数变化超过 10%，顺手看一眼 `doc-map.md` 的覆盖范围描述是否还准确。

`references/llms-master.txt` 是总索引留档，列出全部 25 个文档集及各自定位说明。


