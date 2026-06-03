# 后端修改任务：接口返回创建人/录入人显示名称

## 背景

当前 `Claim.created_by` 仅存储 `account_id`（字符串），前端列表页和详情页的"录入人/创建人"列只能显示 ID 而无法展示人员姓名。需要扩展类型和查询逻辑，让这些字段同时返回姓名。

## 修改范围

### 1. Types 层 — 扩展 model 字段

#### `types/claim.py` — `Claim`
添加 `created_by_name` 字段：

```python
class Claim(BaseModel):
    claim_id: str
    claim_no: str
    source_claim_no: str | None = None
    applicant: ApplicantSummary
    created_by: str | None = None                                # 保持不变
    created_by_name: str | None = None                           # 新增
    process_status: ProcessStatus
    decision_summary: DecisionSummary
    payment_status: PaymentStatus
    appeal_count: int = 0
    latest_submission: SubmissionSummary | None = None
    submission_history: list[SubmissionHistoryItem] = []
```

#### `types/submission.py` — `Submission`（完整视图）
添加 `created_by_name`：

```python
class Submission(BaseModel):
    submission_id: str
    claim_id: str
    submission_no: int
    created_at: datetime
    created_by: str | None = None
    created_by_name: str | None = None                           # 新增
    line_count: int
    ...
```

`SubmissionSummary` 已存在 `created_by_name: str | None = None`，无需改动。

---

### 2. Repo 层 — 查询时关联 Account 表获取姓名

#### `repo/impl/_convert.py`

**`claim_from_row`** — 额外接收 `account_name_map: dict[str, str]`，将 `created_by_name` 回填：

```python
def claim_from_row(
    row: m.ClaimModel,
    account_name_map: dict[str, str] | None = None,
) -> Claim:
    return Claim(
        ...
        created_by=row.created_by,
        created_by_name=(
            account_name_map.get(row.created_by)
            if account_name_map and row.created_by
            else None
        ),
        ...
    )
```

**`submission_summary_from_row`** — 同上：

```python
def submission_summary_from_row(
    row: m.SubmissionModel,
    account_name_map: dict[str, str] | None = None,
) -> SubmissionSummary:
    return SubmissionSummary(
        ...
        created_by=row.created_by,
        created_by_name=(
            account_name_map.get(row.created_by)
            if account_name_map and row.created_by
            else None
        ),
        ...
    )
```

#### `repo/impl/claim.py` — `SQLClaimRepo`

**`get(self, claim_id)`** — 查询案件时同时 JOIN AccountModel 获取创建人姓名。可通过在 `claim_from_row` 调用前先查出 account_name_map，或直接在模型层用关系加载。

**`find(...)`** — 批量查询时，收集所有出现的 `created_by` 去重，一次查询 AccountModel 后构建 name_map，传给 `claim_from_row`。同理批量加载 latest_submission 时也需将 name_map 传给 `submission_summary_from_row`。

**`_build_submission`** — 在构建完整 `Submission`（含明细）时，将 `created_by_name` 一并填充。

---

### 3. 触及链路一览

| 数据流 | 当前行为 | 修改后 |
|--------|---------|--------|
| `GET /api/claims` (list) | `created_by: "U001"` | `created_by: "U001"` + `created_by_name: "王五"` |
| `GET /api/claims/{claim_id}` (detail) | `created_by: "U001"` | `created_by: "U001"` + `created_by_name: "王五"` |
| `detail.latest_submission` | `created_by: "U001"`, `created_by_name: null` | 同上，`created_by_name` 正确填充 |
| `detail.submission_history[*]` | `created_by: "U001"`, `created_by_name: null` | 同上 |

---

### 4. 不改动的部分

- **账户管理的 Account CRUD** — 已有完整 `display_name` 字段，无需修改
- **审核历史 `reviewer_name`** — ReviewBatch 已正确从 reviewer 关系加载姓名
- **`POST /api/claims` / `POST /api/claims/{...}/resubmissions` 请求体** — 前端不传姓名，后端从 session 获取当前用户信息，在 Service 层构造时填入
- **前端推断 `available_actions`** — 保持由前端判断，后端不新增此字段

---

### 5. 验收标准

1. 案件列表每项返回 `created_by_name`，且值正确
2. 案件详情顶层返回 `created_by_name`，且值正确
3. 案件详情 `latest_submission.created_by_name` 正确
4. 案件详情 `submission_history` 中每项的 `created_by_name` 正确
5. 新建案件后，姓名能正确入库和读出
6. 新、旧查询性能无明显退化（单次额外 account 查询 + 内存映射）
