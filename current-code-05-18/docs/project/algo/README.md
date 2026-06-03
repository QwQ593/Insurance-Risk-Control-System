# 风险模块接入约定

本文档约定算法组与后端的接口格式。算法组自行确定输入/输出字段后交付代码和字段说明，后端据此适配。

## 一、核心契约：方法签名

算法组交付一个 Python 类，必须包含如下方法：

```python
class RealRiskPort:
    def evaluate(
        self,
        claim_input,           # 整单级输入对象（由你们定义字段）
        line_inputs: list,     # 明细级输入对象列表（由你们定义字段）
    ) -> tuple[整体结果, list[明细结果]]:
        """评估一次提交的风险。

        参数:
            claim_input:  案件级上下文，包含整单标识和申请人信息
            line_inputs:  本次提交的全部费用明细列表，按原始顺序传入

        返回:
            (提交级综合结果, 明细级结果列表)
            - 明细结果列表必须与 line_inputs 等长且一一对应
        """
        ...
```

**硬约束（不可协商）**：

| 约束 | 说明 |
|------|------|
| `line_inputs` 顺序 | 后端传入的顺序即原始数据顺序 |
| `line_results` 顺序 | 返回的明细结果列表必须与输入**等长且一一对应** |
| 纯函数 | `evaluate()` 不能有数据库 IO、文件读写等副作用 |
| 类型一致性 | 输入/输出中的枚举类值必须使用后端定义的值（见下文） |

---

## 二、当前已有的枚举值（必须使用）

即使你们重新定义输入输出字段，如果字段含义对应以下枚举，请使用这些后端已有值以保证一致性：

| 枚举 | 可选值 |
|------|--------|
| 风险等级 | `"低"`, `"中"`, `"高"` |
| 复核优先级 | `"普通"`, `"优先复核"`, `"立即处理"` |
| 规则严重程度 | `"提示"`, `"关注"`, `"高风险"` |
| 规则作用层级 | `"claim"`, `"line"` |
| 模型结果类型 | `"规则型"`, `"分类模型"`, `"异常检测"`, `"重复相似检测"` |

完整枚举定义见参考文件 `enums.py`。

---

## 三、交付物

算法组需要交付：

### 1. 实现代码（一个 Python 文件）

例如 `risk_impl.py`，包含 `RealRiskPort` 类。可以直接复制 `null_risk_port.py` 作为模板修改。

### 2. 字段说明文档

说明你们使用的输入/输出字段表，格式参照：

```
输入字段（整单级）：
  - claim_id: str — 案件主键
  - ...

输入字段（明细级）：
  - line_id: str — 明细主键
  - sub_amt: float — 申报金额
  - ...

输出字段（整单级）：
  - overall_score: float — 综合风险评分
  - overall_level: str — 风险等级（"低"/"中"/"高"）
  - ...

输出字段（明细级）：
  - line_score: float — 该行风险评分
  - line_level: str — 该行风险等级
  - ...
```

### 3. 明确标注哪些是必填、哪些可选

输出字段中，后端至少需要：
- **整单级**：风险等级（用于驱动审核优先级和看板）
- **明细级**：风险原因说明（用于审核人员决策参考）

其余字段（规则命中、分类器评分、重点关注标记等）均可选，定义为 `Optional`。

---

## 四、接入流程

```
算法组                             后端
  │                                  │
  ├─ 交付 risk_impl.py + 字段说明 ──→│
  │                                  ├─ 审查字段（检查与枚举一致性）
  │                                  ├─ 按字段说明调整 risk_input.py
  │                                  ├─ 按字段说明调整 risk.py 输出类型
  │                                  ├─ 将 RealRiskPort 连入 claims.py
  │                                  ├─ 补充测试
  │                                  └─ 通知接入完成
  │                                  │
  │←── 如有字段不兼容，反馈修改 ──────┤
```

---

## 五、后端接入方式（交付后由后端执行）

算法组交付 `risk_impl.py` 后，后端会：

1. **调整输入类型**（`backend/types/risk_input.py`）——按你们定义的字段增减
2. **调整输出类型**（`backend/types/risk.py`）——按你们返回的字段调整
3. **接入一行代码**：

```python
# 原来（空实现）：
from ..service.risk_adapter import NullRiskPort
risk = NullRiskPort()

# 改为：
from ..service.risk_impl import RealRiskPort
risk = RealRiskPort()
```

---

## 六、参考文件

已复制到本目录的参考代码（算法组不需要修改这些文件，仅供参考）：

| 文件 | 说明 |
|------|------|
| `risk_port.py` | 当前后端定义的方法签名和调用方式 |
| `null_risk_port.py` | 空实现的示例模板，可直接复制修改 |
| `risk_input_types.py` | 当前后端定义的输入类型（供参考，你们可以重新定义） |
| `risk_types.py` | 当前后端定义的输出类型（供参考） |
| `enums.py` | 系统全局枚举值（必须使用） |

---

## 七、示例：最小实现

以下是对照 `null_risk_port.py` 模板的一个假想实现：

```python
from enums import RiskLevel, ReviewPriority

class RealRiskPort:
    def evaluate(self, claim_input, line_inputs):
        # 假设输入结构你们已定义好，这里忽略 import

        highest_line_score = max(
            (line.sub_amt / 100 for line in line_inputs),
            default=0
        )
        if highest_line_score > 100:
            overall_level = RiskLevel.HIGH
        elif highest_line_score > 50:
            overall_level = RiskLevel.MEDIUM
        else:
            overall_level = RiskLevel.LOW

        line_results = []
        for line in line_inputs:
            score = line.sub_amt / 100
            level = RiskLevel.HIGH if score > 100 else RiskLevel.LOW
            line_results.append(LineRiskResult(
                line_score=score,
                line_level=level,
                reason_summary=f"基于金额 {line.sub_amt} 评估",
            ))

        risk_result = RiskResult(
            overall_score=highest_line_score,
            overall_level=overall_level,
            review_priority=ReviewPriority.NORMAL,
            summary="演示评估",
        )
        return risk_result, line_results
```
