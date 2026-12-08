---
name: harmonyos-signing-release
description: 鸿蒙应用签名与打包。当需要配置签名证书（.p12/.cer/.p7b）、在自动签名与手动签名之间选择、配置多环境构建产物、解决签名不匹配或安装失败、或准备正式包提审时使用。
---

# 鸿蒙签名与打包

签名出问题的表现往往很隐蔽：装不上、装上了打不开、能调试但提审失败。根因基本都是**四件套不匹配**。

## 签名四件套

| 文件 | 是什么 | 从哪来 |
|---|---|---|
| `.p12` | 密钥库，含私钥 | DevEco 自动生成，或自己用工具生成 |
| `.cer` | 数字证书，绑定公钥 | AGC 申请（调试证书 / 发布证书） |
| `.p7b` | Profile，绑定证书 + 应用 + 设备 | AGC 申请（调试 profile 含设备 UDID 列表） |
| 密钥别名 + 密码 | 访问 `.p12` 的凭据 | 生成时设置 |

**匹配关系**：`.p7b` 里引用的证书必须是那个 `.cer`，`.cer` 的公钥必须来自那个 `.p12`。三者任一错位，就报签名失败或安装被拒。

## 自动签名 vs 手动签名

| | 自动签名 | 手动签名 |
|---|---|---|
| 适用 | 本地开发、个人调试 | 团队协作、CI 构建、正式发布 |
| 原理 | DevEco 登录账号后代为申请并管理 | 自己申请证书与 profile 并配置 |
| 设备 | 自动登记当前设备 | 调试 profile 需手动加 UDID |
| 风险 | 换机器/换账号易失效 | 配置错一处就失败，但可复现 |

**团队项目一律手动签名**，把 `.p12`/`.cer`/`.p7b` 放安全位置，通过 CI 变量注入，不要提交进仓库。

## build-profile.json5 配置

```json5
{
  "app": {
    "signingConfigs": [
      {
        "name": "release",
        "type": "HarmonyOS",
        "material": {
          "certpath": "./sign/release.cer",
          "storePassword": "******",
          "keyAlias": "releaseKey",
          "keyPassword": "******",
          "profile": "./sign/release.p7b",
          "signAlg": "SHA256withECDSA",
          "storeFile": "./sign/release.p12"
        }
      }
    ],
    "products": [
      { "name": "default", "signingConfig": "release" }
    ]
  }
}
```

要点：
- 密码不要写死在文件里，用 CI 环境变量或本地 `local.properties`（并加进 `.gitignore`）。
- `products` 支持多环境：`dev` / `staging` / `prod` 各一个 product，各自绑定不同 `signingConfig` 与 `bundleName` 后缀。
- 同一 product 下的多模块共用签名配置，模块级 `build-profile.json5` 不用重复声明。

## 多环境包

```json5
"products": [
  { "name": "dev",  "signingConfig": "debug",   "bundleName": "com.example.app.dev" },
  { "name": "prod", "signingConfig": "release", "bundleName": "com.example.app" }
]
```

环境差异（接口地址、日志开关）用 `BuildProfile` 生成常量注入，不要靠运行时读配置——运行时读配置意味着正式包里带着测试地址。

## 常见失败与定位

| 现象 | 根因 | 处理 |
|---|---|---|
| 安装报 `9568320` 类错误 | profile 里没有这台设备的 UDID | 在 AGC 调试 profile 里补设备，重新下载 `.p7b` |
| 签名校验失败 | `.p12` 与 `.cer` 不是一对 | 重新导出匹配的一组 |
| 提审被拒"签名不一致" | 上传包与 AGC 上应用证书不匹配 | 用发布证书重签，确认 `bundleName` 一致 |
| 能装但打不开 | profile 类型是调试，设备不在列表 | 换发布 profile |
| 覆盖安装失败 | `versionCode` 未递增 | 递增后重打 |

排查顺序：**先看 `bundleName` → 再看证书与 p12 是否同源 → 再看 profile 类型与设备列表 → 最后看 versionCode**。

## 交付前检查

- [ ] 正式包用的是发布证书，不是 debug
- [ ] `versionCode` 已递增
- [ ] 包内无测试接口地址、无调试日志开关
- [ ] 混淆已开启且回归通过
- [ ] `.p12` 与密码不在仓库里
- [ ] 产物路径确认：`entry/build/default/outputs/default/`

## 纪律

- 签名文件属于凭据，不写进仓库、不贴进对话、不发给第三方。
- 具体字段名与错误码以官方文档（`docs-deveco-studio`、`docs-submission`、`docs-distribution`）为准，不同版本可能有差异。
