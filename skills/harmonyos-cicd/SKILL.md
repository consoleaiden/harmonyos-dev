---
name: harmonyos-cicd
description: 鸿蒙应用持续集成与构建自动化。当需要写 hvigorw 命令行构建脚本、在 CI（GitLab CI / Jenkins / GitHub Actions）里构建鸿蒙包、用环境变量注入签名密码、自定义 hvigor 插件、或做多产品多环境批量出包时使用。
---

# CI/CD 与构建自动化

## 构建命令速查

```bash
# 依赖安装（CI 里每次都跑）
ohpm install --all

# 构建 HAP（默认产品）
hvigorw assembleHap --no-daemon

# 构建 APP（多 HAP 聚合，用于上架）
hvigorw assembleApp --no-daemon

# 指定产品与模块
hvigorw --mode module -p module=entry@default -p product=prod assembleHap --no-daemon

# 清理
hvigorw clean --no-daemon
```

要点：
- **CI 里必须加 `--no-daemon`**。守护进程在容器里退出不干净，会导致任务挂住或内存不释放。
- `--mode module` 才是按模块构建，不加是工程级构建，产物范围不同。
- 产物路径固定：`<module>/build/<product>/outputs/<target>/`，HAP 与 APP 都在这里。
- 首次构建要联网拉 hvigor 与依赖，CI 缓存 `oh_modules` 和 hvigor 缓存目录能显著提速。

## 环境准备

| 依赖 | 说明 |
|---|---|
| DevEco Studio / 命令行工具 | CI 机器需要 SDK，通常用命令行版 SDK 或整包安装 |
| Node.js | 版本要与 DevEco 要求一致，版本不对会报奇怪的构建错 |
| `ohpm` | 随 SDK 提供，需加入 PATH |
| `hvigorw` | 工程自带 wrapper，不要用全局 hvigor |
| SDK 路径 | 通过环境变量指向，别硬编码在 `local.properties` 里 |

`hvigor/hvigor-config.json5` 里锁定 hvigor 版本，保证本地与 CI 一致。

## 签名密码注入（关键）

**不要**把 `.p12` 密码写进 `build-profile.json5` 提交到仓库。三种做法，按推荐排序：

1. **构建前生成配置**：CI 里用模板 + 环境变量渲染出 `build-profile.json5`（或单独的签名配置片段），构建完删除。
2. **密码走环境变量 + 占位符**：文件里写占位符，构建脚本用 `envsubst` 或 node 脚本替换。
3. **签名文件挂载**：`.p12`/`.cer`/`.p7b` 从 CI Secret 落到临时目录，路径通过参数传入。

```bash
# 示例：从 Secret 还原签名材料
mkdir -p ./sign
echo "$SIGN_P12_BASE64"  | base64 -d > ./sign/release.p12
echo "$SIGN_CER_BASE64"  | base64 -d > ./sign/release.cer
echo "$SIGN_P7B_BASE64"  | base64 -d > ./sign/release.p7b
# 构建后清理
trap 'rm -rf ./sign' EXIT
```

产物与日志里都不能出现密码，构建失败时别把整个 `build-profile.json5` 打印到日志。

## 多产品多环境

`build-profile.json5` 里定义多个 product，CI 按分支或 tag 选择：

```json5
"products": [
  { "name": "dev",  "signingConfig": "debug",   "bundleName": "com.example.app.dev" },
  { "name": "prod", "signingConfig": "release", "bundleName": "com.example.app" }
]
```

```bash
# 按分支决定 product
if [ "$CI_COMMIT_BRANCH" = "main" ]; then P=prod; else P=dev; fi
hvigorw --mode module -p product=$P assembleHap --no-daemon
```

环境差异（接口地址、日志开关）用 `BuildProfile` 生成常量，**不要在运行时读配置文件**——那意味着正式包里带着测试地址。

## versionCode 自动递增

最常见的 CI 事故：连续两次提审 `versionCode` 没变，包传不上去。

```bash
# 用 CI 的构建序号注入，避免手工维护
CODE=$((CI_PIPELINE_IID))
# 构建前改写 AppScope/app.json5 的 versionCode，或用 -p 参数覆盖（视版本支持）
```

做法二选一：
- 用 `-p versionCode=$CODE` 之类的参数覆盖（若当前版本支持）
- 构建前脚本改 `AppScope/app.json5`，构建后还原

## 自定义 hvigor 插件

适合把"构建后自动上传符号表""自动打渠道包""产物体积检查"这类动作固化下来。

```typescript
// hvigorfile.ts（工程根）
import { HvigorNode, HvigorPlugin } from '@ohos/hvigor';

function sizeGuardPlugin(): HvigorPlugin {
  return {
    pluginId: 'sizeGuard',
    apply(node: HvigorNode) {
      node.registerTask({
        name: 'sizeGuard',
        run() {
          // 读取产物大小，超阈值则抛错中断构建
        },
        postDependencies: ['assembleHap']
      });
    }
  };
}

export function systemPlugin() { /* ... */ }
```

要点：
- 插件挂在 `postDependencies` 上，确保在产物生成之后执行。
- 任务里抛异常会让构建失败，这是做质量门禁的正确方式。
- 具体 API（`registerTask` 的参数结构、插件导出方式）随 hvigor 版本变化，**以官方 hvigor 文档为准**，不要照抄旧版示例。

## CI 流水线骨架

```yaml
stages: [build]

build:hap:
  stage: build
  script:
    - export PATH="$OHOS_SDK/toolchains:$PATH"
    - ohpm install --all
    - mkdir -p ./sign && echo "$SIGN_P12" | base64 -d > ./sign/release.p12
    - hvigorw --mode module -p product=prod assembleHap --no-daemon
    - ls -lh entry/build/default/outputs/default/
  artifacts:
    paths:
      - entry/build/default/outputs/default/*.hap
    expire_in: 7 days
  cache:
    paths:
      - oh_modules/
      - .hvigor/
```

要点：
- **缓存 `oh_modules/` 与 `.hvigor/`**，冷构建与热构建能差数倍时间。
- 产物用 `artifacts` 带出，不要指望构建机目录长期存在。
- 日志里禁止输出签名密码与 token。

## 常见 CI 失败

| 现象 | 根因 |
|---|---|
| 构建卡住不退出 | 没加 `--no-daemon` |
| `hvigorw: command not found` | 用了全局 hvigor 而不是工程内 wrapper |
| 签名失败 | 签名材料没还原完整，或路径相对位置不对 |
| 依赖装不上 | ohpm registry 不通，需要配镜像或代理 |
| 本地能过 CI 不过 | Node 版本或 SDK 版本与本地不一致 |
| 产物为空 | `--mode module` 与 `product` 参数不匹配，产物在别的目录 |

## 纪律

- 签名密码、token、证书只走 CI Secret，不写进仓库、不打印进日志。
- 具体命令参数、插件 API、`BuildProfile` 用法以官方文档（`docs-deveco-studio` 的构建与 hvigor 部分、`docs-engineering-tools`）为准。
- 给流水线配置时先确认 CI 平台（GitLab / Jenkins / GitHub Actions），语法不通用。
