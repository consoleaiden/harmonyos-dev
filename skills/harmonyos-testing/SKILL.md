---
name: harmonyos-testing
description: HarmonyOS 应用测试。当需要写单元测试或 UI 自动化测试、搭建 ohosTest 目录、使用 Hypium 断言与 mock、用 @ohos.UiTest 驱动界面、或设计测试用例覆盖边界场景时使用。
---

# 鸿蒙测试

## 两层测试，别混

| 层 | 框架 | 跑在哪 | 测什么 |
|---|---|---|---|
| 单元测试 | Hypium（`@ohos/hypium`） | 设备/模拟器上的测试运行器 | 纯逻辑：工具函数、状态机、数据转换、ViewModel |
| UI 测试 | `@ohos.UiTest`（UiTest Driver） | 真机/模拟器，真实渲染 | 交互链路：点击、输入、跳转、列表滚动、弹窗 |

目录约定：

```
entry/src/ohosTest/ets/test/
├── List.test.ets          # 测试套件入口，注册用例
└── Ability.test.ets       # 具体用例
entry/src/ohosTest/ets/testability/   # UI 测试的入口 Ability
```

## 单元测试写法

```typescript
import { describe, it, expect, beforeAll } from '@ohos/hypium';

export default function priceTest() {
  describe('price', () => {
    beforeAll(() => { /* 初始化 */ });

    it('discount_applies_above_threshold', 0, () => {
      expect(calcPrice(100, 0.8)).assertEqual(80);
    });

    it('rejects_negative_amount', 0, () => {
      expect(() => calcPrice(-1, 0.8)).assertThrowError('invalid amount');
    });
  });
}
```

要点：
- 每个 `it` 的第二个参数是超时毫秒数，异步用例必须给足，默认值往往不够。
- 断言用 `assertEqual` / `assertTrue` / `assertThrowError` / `assertNull`，**不要自己写 if + throw**，失败时没有定位信息。
- 依赖外部服务的用例用 `@ohos/hamock` 打桩，不要在单测里发真实网络请求。
- 异步用例返回 Promise 或传 `done`，两者不要混。

## UI 测试写法

```typescript
import { Driver, ON } from '@ohos.UiTest';

const driver = Driver.create();
await driver.delayMs(500);
await driver.assertComponentExist(ON.text('登录'));
await driver.findComponent(ON.type('TextInput').id('username')).inputText('tester');
await driver.findComponent(ON.type('Button').text('提交')).click();
await driver.assertComponentExist(ON.text('欢迎'));
```

要点：
- **必须等界面稳定**：`delayMs` 或轮询 `assertComponentExist`，直接找组件是最常见的偶发失败来源。
- 定位优先用 `id()`（在组件上写 `.id('username')`），其次 `text()`，最后才用 `type()` + 索引。用索引的用例一改布局就崩。
- 断言要断言"结果状态"，不是"点过了"。点完不校验等于没测。

## 用例设计：按这五类补齐

| 类型 | 例子 |
|---|---|
| 正常流 | 输入合法手机号 → 收到验证码 → 登录成功 |
| 边界 | 空输入、超长文本、0 条 / 1 条 / 10000 条列表 |
| 异常 | 断网、超时、服务端 500、权限被拒 |
| 状态交叉 | 后台切回前台、横竖屏切换、深色模式切换、字体放大 |
| 设备差异 | 折叠屏展开/折叠、平板分栏、小屏溢出 |

大部分线上问题出在后三类，而不是正常流。

## 跑测试

- DevEco Studio：右键测试文件 → Run，或 `hvigorw test`。
- 命令行 CI：`hvigorw --mode module -p module=entry@ohosTest test`，输出在 `entry/.test/default/outputs/`。
- 覆盖率：DevEco 的 Test Coverage 视图，关注分支覆盖而不是行覆盖。

## 纪律

- 测试失败先看是**用例写错**还是**代码有 bug**，不要为了变绿改断言。
- 不写依赖执行顺序的用例（前一个用例造的数据后一个用）。
- 涉及具体 API 行为（如 UiTest 的查找策略、hypium 的钩子执行顺序）时，用 `harmonyos-official-docs` 核对官方原文。
