# 案件领域 (Claim)

> 数据域：案件容器、提交版本、费用明细。现有代码主体存在，需修改。

## 1. Types 层

### 现有类型（保持不动）

| 文件 | 类型 | 状态 |
|------|------|------|
| `types/enums.py` | `ProcessStatus`, `DecisionSummary`, `PaymentStatus`, `LineStatus` | ✅ |
| `types/claim_line.py` | `ClaimLine`, `ClaimLineCreate` | ✅ |
| `types/claim.py` | `Claim`, `ApplicantSummary`, `ClaimInfoInput` | 📝 需修改 |
| `types/submission.py` | `Submission`, `SubmissionSummary`, `SubmissionHistoryItem` | 📝 需修改 |
| `types/risk.py` | `RiskResult`, `LineRiskResult`, `HitRule`, `FocusLine`, `ModelResult` | ✅ |

### 需要修改的类型

**`Claim`** — 增加字段：

```
created_by: str | None     # 引用 accounts.id（案件创建人）
```

**`Submission`** — 增加字段：

```
created_by: str | None     # 引用 accounts.id（本次提交操作人）
```

**`SubmissionSummary`** — 增加字段：

```
created_by: str | None     # 操作人 account_id
created_by_name: str | None # 操作人显示姓名（JOIN 或冗余）
```

**`CreateClaimRequest`** — **删除字段，改为 session 获取**：

```
# 删除以下字段：
# operator_id: str   ← 不再由前端传入

# 其余保持：applicant, claim_info, lines
```

**`ResubmitClaimRequest`** — 同理：

```
# 删除以下字段：
# operator_id: str   ← 不再由前端传入
```

## 2. Repo 层

### 现有接口（保持不动）

| Interface | 关键方法 | 状态 |
|-----------|---------|------|
| `ClaimRepo` | `get`, `find`, `find_by_process_status`, `save`, `count_*` | ✅ |
| `SubmissionRepo` | `get`, `get_latest_by_claim`, `find_by_claim`, `save`, `count_by_risk_level` | ✅ |
| `ClaimLineRepo` | `find_by_submission`, `save_batch`, `update_status`, `count_by_status` | ✅ |

### 需要修改的方法签名

**`ClaimRepo.save(claim)`** — 内部实现需确保写入 `created_by` 字段。

**`SubmissionRepo.save(submission)`** — 内部实现需确保写入 `created_by` 字段。

> Repo 接口本身不需要修改签名（`created_by` 已在 Pydantic 类型上），但实现层（SQLAlchemy mapper）需要确保该字段被持久化。

## 3. Service 层

### 案件创建 (`service/claim.py :: create_claim`)

**修改点**：函数签名的 `operator_id: str` 参数改为 `created_by: str`（由 Runtime 层从 session 提取后传入）。

```
create_claim(repos, risk, *, applicant, source_claim_no, created_by, lines) -> Claim
    ├── 校验 lines 非空
    ├── 生成 claim_id, submission_id
    ├── Claim(created_by=created_by, process_status=PENDING_REVIEW, ...)
    ├── Submission(created_by=created_by, submission_no=1, ...)
    ├── ClaimLine 批量组装
    ├── 调用风险模块 → 回填结果
    ├── claim_repo.save(claim)
    ├── submission_repo.save(submission)
    ├── claim_line_repo.save_batch(lines)
    └── 组装 latest_submission → 返回
```

### 补件重提 (`service/claim.py :: resubmit_claim`)

**修改点**：同上，`operator_id` 改为 `created_by`。

### 案件详情 (`service/claim.py :: get_claim_detail`)

**修改点**：返回 `Claim` 中已含 `created_by`，无需额外逻辑。前端按需展示。

### 案件列表 (`service/claim.py :: find_claims`)

**修改点**：`Claim` 对象已含 `created_by`，列表项可附操作人姓名。在组装响应时由 Runtime 层将 `created_by` 转为 `{ account_id, display_name }` 对象。

## 4. 状态机

### 流程状态 `process_status` 流转规则

```
[录入] → 待审核 → [审核完成]
                     ├── 全部通过 / 部分通过 → 已通过 → [支付] → 已完成
                     └── 全部拒付
                           ├── appeal_count < 2 → 待补件 → [补件] → 待审核
                           └── appeal_count >= 2 → 已终结
```

### 结果摘要 `decision_summary` 汇总逻辑

由 `service/review.py` 中的审核服务自动计算，不在此域展开。

## 5. 关键不变量

1. **每个案件至少有一条明细**（创建时校验 `lines` 非空）
2. **补件时生成新 Submission + 新 ClaimLine**，不修改旧数据
3. **风险结果内嵌**：`Submission.risk_result` 和 `ClaimLine.line_risk_result` 跟随版本，不在提交间混用
4. **`created_by` 不可为空**：创建时从 session 获取，不得为 None
5. **补件次数上限 2**：`appeal_count >= 2` 且再次全部拒付时，`process_status` 变为 `已终结`

## 6. 差异清单

| 项目 | 文件 | 改动 |
|------|------|------|
| `Claim` 加 `created_by` | `types/claim.py` | 📝 新增字段 |
| `Submission` 加 `created_by` | `types/submission.py` | 📝 新增字段 |
| `SubmissionSummary` 加操作人姓名 | `types/submission.py` | 📝 新增字段 |
| `CreateClaimRequest` 删 `operator_id` | `types/claim.py` | ❌ 删除字段 |
| `ResubmitClaimRequest` 删 `operator_id` | `types/claim.py` | ❌ 删除字段 |
| `create_claim` 参数改名 | `service/claim.py` | 📝 `operator_id` → `created_by` |
| `resubmit_claim` 参数改名 | `service/claim.py` | 📝 `operator_id` → `created_by` |
| SQLAlchemy 表加 `created_by` 列 | `repo/` 实现层 | 📝 建表/迁移 |
