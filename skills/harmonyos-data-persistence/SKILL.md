---
name: harmonyos-data-persistence
description: 鸿蒙应用数据存储选型与实现。当需要在 preferences、RDB、分布式 KV、文件之间选择、设计数据模型与表结构、处理数据迁移与版本升级、或排查存储性能与一致性问题时使用。
---

# 数据存储

## 选型表（先定这个，再写代码）

| 数据特征 | 方案 | 理由 |
|---|---|---|
| 少量键值、读多写少（设置项、开关、上次登录账号） | `preferences` | 简单、同步快，但**全量加载进内存**，不适合大数据 |
| 结构化、需要查询/排序/分页/关联 | RDB（关系型数据库） | 支持 SQL、事务、索引 |
| 跨设备同步的小数据 | 分布式 KV / 分布式数据对象 | 系统负责同步 |
| 大文件、图片、音视频、导入导出 | 沙箱文件 + Picker | 不占数据库 |
| 只读随包资源 | `rawfile` | 打包进 HAP，不可写 |
| 临时数据、页面级缓存 | 内存（Map / 状态） | 不落盘 |

**判断口诀**：能放进 `preferences` 的就别上 RDB；要按条件查的别用 `preferences`；超过几百 KB 的别用 `preferences`。

## preferences

```typescript
import { preferences } from '@kit.ArkData';

const store = await preferences.getPreferences(getContext(this), 'settings');
await store.put('token', value);
await store.flush();                       // 必须 flush，否则可能没落盘
const token = await store.get('token', '') as string;
```

- `put` 只改内存，**必须 `flush()`** 才持久化。这是最常见的"存了但读不到"原因。
- 适合小数据；存大 JSON 会拖慢启动，因为整个文件会被读进内存。
- **不要存明文 token**，见 `harmonyos-security-compliance`。

## RDB

```typescript
import { relationalStore } from '@kit.ArkData';

const config: relationalStore.StoreConfig = {
  name: 'app.db',
  securityLevel: relationalStore.SecurityLevel.S1
};
const store = await relationalStore.getRdbStore(context, config);
await store.executeSql(`CREATE TABLE IF NOT EXISTS orders (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  order_no TEXT NOT NULL UNIQUE,
  amount REAL NOT NULL,
  created_at INTEGER NOT NULL
)`);
```

要点：
- **建表用 `CREATE TABLE IF NOT EXISTS`**，配合版本号做迁移，不要靠"第一次启动判断"。
- 查询用谓词（`RdbPredicates`）而不是拼 SQL 字符串，避免注入与转义问题。
- 批量写入用事务，逐条 insert 在千级数据上会明显慢。
- 表结构变更走**版本升级**：`store.version` 判断，逐版本递增执行 `ALTER TABLE`，不要删库重建（会丢用户数据）。
- `securityLevel` 按数据敏感度选，选了高等级就不能降级。

## 数据迁移（最容易被忽略）

```typescript
const VERSION = 3;
if (store.version === 0) {
  await store.executeSql(CREATE_V1);
  store.version = 1;
}
if (store.version === 1) {
  await store.executeSql('ALTER TABLE orders ADD COLUMN status TEXT');
  store.version = 2;
}
if (store.version === 2) {
  await store.executeSql(CREATE_INDEX);
  store.version = 3;
}
```

原则：
- **只前进不后退**，每步幂等。
- 迁移前做备份（导出到文件），失败可回滚。
- 迁移代码要有测试：造一个旧版本库，跑迁移，验证数据完整。

## 文件存储

- 应用沙箱路径通过 `context.filesDir` / `cacheDir` 获取，**不要硬编码路径**。
- `cacheDir` 会被系统清理，重要数据不要放这里。
- 用户可见的文件用 Picker（文件选择器）拿 URI，不需要存储权限。
- 大文件读写用流，不要一次读进内存。

## 常见问题

| 现象 | 根因 |
|---|---|
| 存了读不到 | `preferences` 忘了 `flush()` |
| 升级后数据没了 | 用删库重建做迁移 |
| 列表越来越慢 | 没建索引 / 全表扫描 |
| 启动变慢 | `preferences` 存了大 JSON，启动时全量加载 |
| 多线程写入冲突 | 没有事务或没有串行化 |
| 换设备数据不同步 | 用了本地存储但期望跨端 |

## 交付检查

- [ ] 选型理由说得清（为什么不用另一种）
- [ ] `preferences` 每处写入都有 `flush()`
- [ ] RDB 有版本号与迁移路径
- [ ] 敏感字段已加密
- [ ] 大文件走流式读写
- [ ] 路径来自 `context`，无硬编码
- [ ] 有清理策略（缓存不会无限增长）

## 纪律

- 具体接口名与枚举值以官方文档（`docs-capabilities` 的 ArkData）为准，不同 API 版本有差异。
- 涉及数据结构变更时，先问"存量数据怎么办"，再给代码。
