---
name: harmonyos-network-data
description: 鸿蒙网络层与数据层设计。当需要封装 HTTP 请求、处理超时重试与错误码、设计缓存与离线策略、接入 WebSocket 长连接、或规划统一的数据访问层时使用。
---

# 网络层与数据层

## 网络层该封什么

裸调 `http.createHttp()` 散落在各个页面，是后期最难改的技术债。封装要解决四件事：

1. **统一入口**：一个 `request()` 收口，页面不直接碰 `@kit.NetworkKit`
2. **统一错误**：网络错误、超时、HTTP 非 2xx、业务错误码，四类要区分开
3. **统一拦截**：加 token、加公共头、统一解包、401 跳登录
4. **可替换**：底层从 HTTP 换 RCP 或换实现时，上层不改

## 分层

```
pages/          只调 service，不碰网络
  ↓
service/        业务语义：getUserProfile()、submitOrder()
  ↓
api/            接口定义：URL、方法、入参出参类型
  ↓
http/           通用能力：请求、重试、拦截、错误映射
```

## 请求封装要点

```typescript
import { http } from '@kit.NetworkKit';

export interface ApiResult<T> { code: number; message: string; data: T; }

export async function request<T>(url: string, options?: http.HttpRequestOptions): Promise<T> {
  const req = http.createHttp();
  try {
    const resp = await req.request(url, {
      method: http.RequestMethod.GET,
      connectTimeout: 10000,
      readTimeout: 15000,
      header: { 'Content-Type': 'application/json' },
      ...options
    });
    if (resp.responseCode !== 200) {
      throw new ApiError(resp.responseCode, `HTTP ${resp.responseCode}`);
    }
    const body = JSON.parse(resp.result as string) as ApiResult<T>;
    if (body.code !== 0) throw new ApiError(body.code, body.message);
    return body.data;
  } finally {
    req.destroy();   // 必须释放，否则连接泄漏
  }
}
```

必须做的四件事：
- **超时必设**：`connectTimeout` 与 `readTimeout` 都要给，不设会一直挂着。
- **`destroy()` 必调**：放在 `finally` 里，异常路径也要释放。
- **错误分类型**：网络不可达 / 超时 / HTTP 错误 / 业务错误码，UI 上的提示与重试策略不同。
- **响应类型明确**：`resp.result` 可能是 string 或 ArrayBuffer，按 `expectDataType` 处理，不要默认是对象。

## 重试策略

| 场景 | 重试 | 说明 |
|---|---|---|
| 网络不可达 | 重试 1-2 次，间隔递增 | 断网重试基本无效，靠用户手动重试更好 |
| 超时 | 重试 1 次 | 避免把服务端打垮 |
| 5xx | 重试 1 次 | 服务端瞬时故障有效 |
| 4xx | **不重试** | 参数错重试多少次都错 |
| 幂等写操作 | 谨慎 | 非幂等接口重试会产生重复订单 |

## 缓存与离线

| 策略 | 适用 | 实现 |
|---|---|---|
| 内存缓存 | 页面内复用、列表分页 | Map + 过期时间 |
| 持久化缓存 | 首屏数据、配置 | `preferences` 存 JSON，或 RDB |
| 离线优先 | 弱网场景的核心数据 | 先读缓存渲染，再请求更新，失败不清空 |
| 强制刷新 | 下拉刷新 | 带时间戳参数绕过缓存 |

关键规则：**缓存要有失效机制**。只写不读是浪费，只读不写是 bug，永不过期是隐患。

## WebSocket / 长连接

- 必须有**心跳**（间隔 30-60s）与**自动重连**（指数退避，设上限）。
- 重连成功后要**重新拉一次状态**，不能假设断线期间的消息还在。
- 前后台切换：`onForeground` 重连、`onBackground` 断开或降频，否则后台耗电会被系统限制。
- 消息要有**序号或幂等键**，避免重连后重复处理。

## 数据层选型

| 需求 | 方案 |
|---|---|
| 少量键值（设置、token 元信息） | `preferences` |
| 结构化数据、需要查询/排序 | RDB（关系型） |
| 跨设备同步 | 分布式 KV / 分布式数据对象 |
| 大文件、媒体 | 沙箱文件 + `rawfile`（只读） |
| 临时缓存 | 内存 Map |

## 交付检查

- [ ] 所有请求有超时
- [ ] 所有 `createHttp` 都有对应 `destroy`
- [ ] 401 有统一处理（跳登录，不是弹个 toast）
- [ ] 错误提示对用户可读（"网络不给力"而不是 "code: -1"）
- [ ] 断网/弱网下页面不白屏
- [ ] 缓存有失效策略
- [ ] 日志不打印 token 与完整响应体

## 纪律

- 具体接口名与参数以官方文档（`docs-capabilities` 的 Network Kit、ArkData）为准。
- 不推荐"关掉证书校验"这类绕过方案。
- 不确定某能力在目标 API 版本是否可用时，先查 `docs-references`。
