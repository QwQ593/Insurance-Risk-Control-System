# 支付领域 (Payment)

> 数据域：模拟支付处理。现有代码已存在，**无需修改**。

## 1. Types 层

### 现有类型（全部保持不动）

| 文件 | 类型 | 说明 |
|------|------|------|
| `types/payment.py` | `PaymentInfo` | 支付结果（金额、流水号、时间、失败原因） |
| `types/enums.py` | `PaymentStatus` | 不适用 / 支付中 / 已支付 / 支付失败 |

### PaymentInfo 结构

```
claim_id: str
payment_status: PaymentStatus
payment_amount: float | None      # 仅对通过明细的金额汇总
payment_reference: str | None     # 模拟流水号
processed_at: datetime | None
failure_reason: str | None
```

## 2. Repo 层

### 现有接口（保持不动）

| Interface | 关键方法 | 状态 |
|-----------|---------|------|
| `PaymentRepo` | `get_by_claim`, `save` | ✅ |

## 3. Service 层

### 支付流程 (`service/payment.py`)

```
process_payment(claim, submission) -> PaymentInfo
    ├── 触发条件：审核后 decision_summary 为 ALL_APPROVED 或 PARTIALLY_APPROVED
    ├── 计算金额：sum(通过明细的 sub_amt)
    ├── 模拟支付（随机延迟后返回成功/失败）
    ├── 更新 Claim.payment_status
    └── 返回 PaymentInfo
```

### 支付失败处理

- `payment_status = 支付失败` 时，`process_status` 保持 `已通过`
- 不自动重试，不进入补件流程
- 后续如需重试，可通过管理操作触发（当前版本不做）

## 4. 关键不变量

1. **只支付通过的明细**：仅汇总 `line_status == AC` 的明细金额
2. **支付结果挂在整单层**：不拆分明细各自支付
3. **模拟非真实支付**：不做外部渠道对接
4. **支付失败不改变流程状态**：案件仍保持 `已通过`

## 5. 差异清单

无。支付领域现有代码已与设计对齐。
