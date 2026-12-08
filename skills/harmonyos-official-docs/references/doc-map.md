# 官方文档全量导航地图（doc-map）

来源：`https://developer.huawei.com/config/llms.txt` —— 华为官方为 AI 工具提供的文档索引，随官网发布滚动更新。

**当前收录：20,278 篇官方文档，分属 25 个文档集。** 索引快照：2026-12（各集具体日期见下表）。

## 一、文档集总览

| 一级分类 | 文档集 | 索引文件 | 篇数 | 快照 | 覆盖范围 |
|---|---|---|---:|---|---|
| 版本说明 | Release Notes | `references/index/docs-release-notes.txt` | 1330 | 2026-12-05 | 版本更新、兼容性变更、历史版本、API 版本分布 |
| 工具 | DevEco Studio | `references/index/docs-deveco-studio.txt` | 1285 | 2026-12-05 | IDE 安装配置、工程创建、调试、构建、测试、Profiler |
| 设计 | App Design | `references/index/docs-ux-design.txt` | 167 | 2026-12-06 | UX 设计规范、界面范式、交互原则、多设备设计、组件使用 |
| 指南与API参考 | API Reference | `references/index/docs-references.txt` | 4851 | 2026-12-05 | Kit API、接口定义、参数、返回值、示例 |
| 指南与API参考 | Guides | `references/index/docs-capabilities.txt` | 4157 | 2026-12-06 | 各 Kit 能力指南、权限、场景化 API 用法 |
| 开发与测试 | Games | `references/index/docs-games.txt` | 1314 | 2026-12-06 | 游戏引擎接入、渲染、性能、输入、分发 |
| 开发与测试 | Atomic Service | `references/index/docs-atomic-service.txt` | 568 | 2026-12-05 | 元服务创建、UI、生命周期、分发、最佳实践 |
| 开发与测试 | Celia | `references/index/docs-celia.txt` | 225 | 2026-12-05 | 小艺开放平台、智能助手能力接入 |
| 开发与测试 | Getting Started | `references/index/docs-getting-started.txt` | 198 | 2026-12-06 | 入门准备、环境配置、第一个工程、基础知识 |
| 开发与测试 | Architecture | `references/index/docs-architecture.txt` | 74 | 2026-12-06 | 架构设计、工程结构、生命周期设计、模块化 |
| 开发与测试 | Testing | `references/index/docs-testing.txt` | 61 | 2026-12-06 | 单元测试、UI 测试、自动化、调试、质量检查 |
| 上架分发与运营 | Distribution | `references/index/docs-distribution.txt` | 342 | 2026-12-06 | 发布管理、渠道、包与证书、分阶段发布、AGC 流程 |
| 上架分发与运营 | Submission | `references/index/docs-submission.txt` | 307 | 2026-12-06 | 应用准备、包上传、审核要求、合规、发布流程 |
| 上架分发与运营 | Operations | `references/index/docs-operations.txt` | 288 | 2026-12-05 | 用户增长、分析、服务管理、生命周期运营 |
| 问题处理与运维 | Dev & Test FAQ | `references/index/docs-dev-faq.txt` | 3900 | 2026-12-05 | 开发测试常见问题、调试、API 用法、兼容性 |
| 问题处理与运维 | Tools FAQ | `references/index/docs-tools-faq.txt` | 622 | 2026-12-06 | IDE 问题、构建错误、调试故障、工具流程 |
| 最佳实践 | App Quality | `references/index/docs-app-quality.txt` | 275 | 2026-12-05 | 性能、稳定性、兼容性、可靠性、发布质量 |
| 最佳实践 | Multi-Device | `references/index/docs-multi-device.txt` | 62 | 2026-12-06 | 分布式能力、多设备适配、协同、设备差异化设计 |
| 最佳实践 | Feature Development | `references/index/docs-feature-dev.txt` | 48 | 2026-12-06 | 常用模块、工作流、集成、示例驱动实践 |
| 最佳实践 | Advanced Features | `references/index/docs-advanced-features.txt` | 42 | 2026-12-06 | 创新特性、新场景、高级集成 |
| 最佳实践 | Scenario Practices | `references/index/docs-scenario.txt` | 35 | 2026-12-06 | 按业务场景组织的端到端实践 |
| 最佳实践 | UI Development | `references/index/docs-ui-dev.txt` | 10 | 2026-12-05 | ArkUI 开发、布局、组件、样式、交互、界面适配 |
| 最佳实践 | App Security | `references/index/docs-app-security.txt` | 4 | 2026-12-06 | 权限、隐私、数据保护、安全存储、认证、合规 |
| 最佳实践 | Engineering Tools | `references/index/docs-engineering-tools.txt` | 3 | 2026-12-07 | 效率工具、构建工具链、诊断、自动化 |
| 行业解决方案 | Industry Categories | `references/index/docs-industry-solutions.txt` | 110 | 2026-12-06 | 垂直行业解决方案、场景方案、集成模式 |

## 二、使用方式

1. **先定位文档集**：按问题性质选一级分类——写代码 → `capabilities`/`references`；报错 → `tools-faq`/`dev-faq`；性能 → `app-quality`；设计 → `ux-design`；上架 → `submission`/`distribution`。
2. **再在索引里检索标题**：每个索引文件是一行一篇文档，格式为 `- [层级-标题](URL.md):摘要`，可直接按中文关键词 grep。
3. **拿到 URL 即拿到全文**：在 URL 末尾加 `.md` 即为该文档的官方 Markdown 原文（含 YAML 元信息头），本目录 `core/` 下的文件正是这样取得的。

## 三、URL 规律

| 形态 | 示例 | 说明 |
|---|---|---|
| 现行文档 | `.../doc/doccenter-capabilities/http-request` | `doccenter-<文档集>` 前缀，现行版本，优先使用 |
| Markdown 原文 | `.../doc/doccenter-capabilities/http-request.md` | 末尾加 `.md`，返回纯 Markdown |
| 历史版本文档 | `.../doc/harmonyos-guides-V14/xxx-V14` | 旧链接形态，`-V<n>` 为历史 API 版本，仅用于维护老工程 |

> 命中 `harmonyos-guides-V*` 旧链接时，务必与现行 `doccenter-*` 文档交叉确认，避免用过期的 API 版本作答。

## 四、与 MCP 的分工

| 场景 | 首选通道 |
|---|---|
| 不确定文档叫什么、要语义检索 | 官方知识 MCP `searchDocuments` |
| 已知文档标识、要全文 | 官方知识 MCP `getDocumentsById` |
| MCP 不可用 / 要批量枚举某一目录 | 本目录 `index/*.txt` + grep |
| 要离线可查的高频核心内容 | 本目录 `core/*.md` |
