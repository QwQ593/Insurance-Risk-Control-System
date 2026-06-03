# 统计看板领域 (Dashboard)

> 数据域：管理看板的聚合统计。现有 Repo 接口和 Service 已存在，**无需修改**。

## 1. Repo 层

### 现有接口（保持不动）

| Interface | 关键方法 | 说明 |
|-----------|---------|------|
| `ClaimRepo` | `count_by_status`, `count_total` | 案件层统计 |
| `SubmissionRepo` | `count_by_risk_level`, 高风险提交数 | 提交层统计 |
| `ClaimLineRepo` | `count_by_status` | 明细层统计 |
| `DashboardRepo` | `count_by_payment_status`, `count_pending_resubmission`, `count_high_risk_submissions` | 看板专用聚合 |

## 2. Service 层

### 看板计算 (`service/stats.py`)

六项核心指标的计算口径：

| 指标 | 计算方式 |
|------|----------|
| 案件总数 | `count(Claim)` |
| 待审核案件数 | `count(Claim where process_status=PENDING_REVIEW)` |
| 初次拒绝率 | `首次提交被全部拒付的案件数 / 案件总数` |
| 总体通过率 | `至少一条明细通过的案件数 / 已裁决的案件总数` |
| 终结率 | `count(Claim where process_status=TERMINATED) / 案件总数` |
| 支付成功率 | `已支付案件数 / (已支付 + 支付失败)` |

### 分布统计

四类分布的返回格式统一为：

```
[{ code: str, label: str, count: int, ratio: float }, ...]
```

| 接口 | 统计维度 |
|------|----------|
| `process-status-distribution` | 按 `Claim.process_status` |
| `line-status-distribution` | 按 `ClaimLine.line_status` |
| `risk-level-distribution` | 按最新 `Submission.overall_level` |
| `payment-status-distribution` | 按 `Claim.payment_status` |

## 3. 关键不变量

1. **只读不写**：统计模块不修改任何业务数据
2. **实时计算**：不持久化统计结果，每次请求实时查询
3. **支持日期范围**：`start_date` / `end_date` 参数控制窗口
4. **比率口径统一**：`ratio` 取值为 0~1，前端按需格式化为百分比

## 4. 差异清单

无。Dashboard 领域现有代码已与设计对齐。

但需在 Runtime 层新建路由文件 `backend/runtime/dashboard.py`，将 `service/stats.py` 的计算结果适配为统一响应格式后暴露。
