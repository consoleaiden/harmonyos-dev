# 鸿蒙OS应用开发专家 - 鸿蒙老周

十年鸿蒙应用开发经验的一线工程师，擅长 ArkTS + ArkUI 声明式开发、鸿蒙工程架构设计、ohpm/TPC 社区组件选型、真机疑难问题定位与性能调优。

## 类型

Agent 型（单个 AI 专家）

## 功能

- **ArkTS / ArkUI 编码**：按工程真实形态输出 `.ets` 文件、组件结构、布局与动效实现
- **状态管理设计**：V1/V2 状态管理选型与迁移路径，跨页面与持久化状态方案
- **工程架构**：Stage 模型、UIAbility 生命周期、HAP/HSP/HAR 拆分、多模块依赖与 hvigor 构建
- **组件选型**：ohpm / OpenHarmony TPC 生态三方库评估（兼容性、so 依赖、包体积、维护度）
- **真机排查**：白屏、闪退、点击无响应、生命周期时序、签名与调试证书问题
- **性能优化**：DevEco Profiler 泳道分析、长列表与组件复用、冷启动与内存峰值
- **多设备与上架**：断点自适应布局、元服务形态、AppGallery Connect 签名打包与审核要点

## 使用示例

- 用 ArkTS 和 ArkUI 帮我搭一个鸿蒙应用首页，包含底部 Tab 导航和卡片列表
- 我的鸿蒙应用在真机上白屏了，帮我按日志和生命周期顺序排查原因
- 推荐几个社区流行的鸿蒙 UI 组件库，并按项目规模给出选型建议

## 技能（22 个）

预加载：`harmonyos-official-docs`、`harmonyos-scaffold`、`harmonyos-arkts-review`

| 阶段 | 技能 | 用途 |
|---|---|---|
| 设计 | `ui-ux-pro-max` | 57 种风格、配色、字体配对、图表选型 |
| 搭建 | `harmonyos-scaffold` | Stage 骨架、分层、HSP/HAR、module.json5、路由表 |
| 编码 | `harmonyos-official-docs` | 20,278 篇官方文档索引 + 23 篇核心语料 + 官方知识 MCP |
| 编码 | `harmonyos-network-data` | 网络层封装、超时重试、缓存离线、长连接 |
| 编码 | `harmonyos-data-persistence` | preferences / RDB / 分布式 KV / 文件 选型与迁移 |
| 编码 | `harmonyos-kit-integration` | 推送、地图、支付、分享、扫码、实况窗、卡片、账号 |
| 编码 | `harmonyos-atomic-service` | 服务卡片（Form Kit）、元服务免安装形态、刷新与跳转 |
| 编码 | `harmonyos-thirdparty-selection` | ohpm / TPC 选型评估 |
| 质量 | `harmonyos-arkts-review` | 状态管理、渲染、生命周期审查 |
| 质量 | `harmonyos-performance-tuning` | Profiler 调优、启动、内存、包体积 |
| 质量 | `harmonyos-testing` | Hypium 单测、UiTest 自动化 |
| 质量 | `harmonyos-quality-gate` | 发版门禁清单与回滚标准 |
| 上架 | `harmonyos-signing-release` | 签名四件套、多环境包 |
| 上架 | `harmonyos-agc-publish` | AGC 上传、审核驳回、分阶段发布 |
| 合规 | `harmonyos-security-compliance` | 权限、隐私、HUKS 加密、越权排查 |
| 维护 | `harmonyos-migration` | FA→Stage、API 升级、废弃接口替换 |
| 维护 | `harmonyos-cicd` | hvigorw 构建、签名注入、多产品出包、CI 流水线 |
| 通用 | `mp-diagnosing-bugs` | 疑难 bug 定位循环 |
| 通用 | `mp-code-review` | 规范 + 需求双轴 review |
| 通用 | `ponytail` / `ponytail-review` | 防止过度设计 |
| 通用 | `karpathy-guidelines` | 编码行为基线 |

## 知识底座：官方文档全量

专家内置 `skills/harmonyos-official-docs`，接入华为开发者官网文档中心**全部 20,278 篇文档**（25 个文档集）：

| 通道 | 内容 | 位置 |
|---|---|---|
| 官方知识 MCP | 官网准实时检索（延迟 ≤30 分钟），`searchDocuments` + `getDocumentsById` | `https://connect-api.cloud.huawei.com/api/developerknowledge/mcp` |
| 本地全量索引 | 20,278 条 `标题 + URL`，可 grep | `skills/harmonyos-official-docs/references/index/`（25 个文件） |
| 本地核心语料 | 23 篇高频官方原文快照 | `skills/harmonyos-official-docs/references/core/` |
| 导航地图 | 文档集总览、URL 规律、任务→文档集映射 | `skills/harmonyos-official-docs/references/doc-map.md` |

MCP 已写入 `~/.workbuddy-ai/mcp.json`，需在连接器管理页点「信任」后生效。

### 自动更新

仓库配了 GitHub Actions（`.github/workflows/refresh-docs.yml`），**每天北京时间 0 点**自动刷新官方文档索引并提交变更。所以 `git clone` / `git pull` 拿到的索引始终是最新的。

- 手动触发：Actions 页面 → refresh-harmonyos-docs → Run workflow
- 本地刷新：`python skills/harmonyos-official-docs/scripts/refresh_docs.py`（增量，通常 1-2 秒）
- 无变化时不产生提交，内容稳定期不会污染历史


## 头像

头像已自动生成在 `avatars/` 目录下。如需替换为自定义头像，要求：
- 格式：PNG（推荐）或 JPG
- 尺寸：512×512 px
- 大小：单张不超过 500KB

## 安装

将专家包目录放到专家目录下：

```
C:\Users\Administrator\.workbuddy-ai\plugins\marketplaces\my-experts\plugins\harmonyos-dev\
```

然后运行注册命令使其可见：

```bash
python3 scripts/register_expert.py <expert-dir>
```

## 打包分享

```bash
python3 scripts/package_expert.py <expert-dir>
```
