# 审核领域 (Review)

> 数据域：审核批次、明细裁决。现有代码已存在，需小幅修改。

## 1. Types 层

### 现有类型（基本保持）

| 文件 | 类型 | 状态 |
|------|------|------|
| `types/enums.py` | `LineDecision`, `ReviewBatchResult` | ✅ |
| `types/review.py` | `ReviewBatch`, `ReviewLineDecision`, `ReviewEvidence` | ✅ |
| `types/review.py` | `SubmitReviewRequest` | 📝 需修改 |

### 需要修改的类型

**`ReviewBatch`** — `reviewer_id` 的语义从"随意字符串"改为"引用 `accounts.id`"：

```
reviewer_id: str         # 引用 accounts.id（审核人员标识）
reviewer_name: str | None # 审核人员显示姓名（查询时 JOIN 填充）
```

**`SubmitReviewRequest`** — **删除 `reviewer_id` 字段**：

```
# 删除以下字段：
# reviewer_id: str   ← 从 session 获取

# 其余保持：claim_id, submission_id, review_note, line_reviews, evidence
```

**`ReviewLineDecision`**（审核请求中）— 不需要修改，字段不变：

```
line_id: str
line_decision: LineDecision
reject_reason: str | None      # line_decision=RJ 时必填
evidence_note: str | None
```

## 2. Repo 层

### 现有接口（保持不动）

| Interface | 关键方法 | 状态 |
|-----------|---------|------|
| `ReviewRepo` | `find_by_claim`, `save` | ✅ |

### 内部实现注意事项

- `save(review, decisions)` 时确保写入 `reviewer_id`（从 session 传入的参数）
- 查询时 JOIN `accounts` 表获取 `reviewer_name`

## 3. Service 层

### 审核提交 (`service/review.py :: submit_review`)

**修改点**：函数签名中 `reviewer_id` 由 Runtime 从 session 获取后传入。

```
submit_review(repos, *, claim_id, submission_id, reviewer_id, review_note, line_reviews, evidence) -> ReviewBatch
    ├── 校验 submission 为最新版本（防止并发审核）
    ├── 校验每条 line_review 的 line_id 属于该 submission
    ├── 创建 ReviewBatch(reviewer_id=reviewer_id, ...)
    ├── 逐条写入 ReviewLineDecision
    ├── 更新对应 ClaimLine.line_status（AC → AC, RJ → RJ）
    ├── 自动汇总 decision_summary：
    │     ├── 全部 AC → ALL_APPROVED
    │     ├── 全部 RJ → ALL_REJECTED
    │     └── 混合   → PARTIALLY_APPROVED
    ├── 更新 Claim.process_status：
    │     ├── ALL_APPROVED/PARTIALLY_APPROVED → APPROVED → 触发支付
    │     └── ALL_REJECTED
    │           ├── appeal_count < 2 → PENDING_RESUBMISSION
    │           └── appeal_count >= 2 → TERMINATED
    └── 返回 ReviewBatch + 变更后的 Claim 状态摘要
```

### 决策汇总逻辑（不变）

- `decision_summary` 由系统自动计算，审核人员不可手工选择
- `ALL_REJECTED` + `appeal_count >= 2` → `process_status = 已终结`

## 4. 关键不变量

1. **裁决落在明细层**：审核人员对每条 `ClaimLine` 做 AC/RJ，整单结果由系统汇总
2. **拒付必填理由**：`line_decision == RJ` 时 `reject_reason` 不可为空
3. **版本一致性**：审核只针对最新 `Submission`，`409` 冲突需报错
4. **一次性提交**：本次审核的所有明细裁决在一个事务内完成
5. **风险结果只读**：审核服务消费 `RiskResult`，不修改

## 5. 差异清单

| 项目 | 文件 | 改动 |
|------|------|------|
| `SubmitReviewRequest` 删 `reviewer_id` | `types/review.py` | ❌ 删除字段 |
| `ReviewBatch` 加 `reviewer_name` | `types/review.py` | 📝 新增字段 |
| `ReviewBatch.reviewer_id` 语义明确 | `types/review.py` | 📝 注释更新 |
| `submit_review` 参数来源改为 session | `service/review.py` | 📝 参数来源变更 |
| SQLAlchemy 审核表 `reviewer_id` 外键 | `repo/` 实现层 | 📝 加 FK 约束 |
