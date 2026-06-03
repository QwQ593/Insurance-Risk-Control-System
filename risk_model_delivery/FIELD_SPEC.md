# 风险模块字段说明

## 输入字段（整单级）

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| claim_id | str | 是 | 案件主键 |
| source_claim_no | str \| None | 否 | 来源整单号 |
| submission_no | int | 是 | 提交版本序号 |
| member_type | str \| None | 否 | 申请人责任/会员类型 |
| created_at | str \| None | 否 | 提交时间 |

## 输入字段（明细级）

| 字段 | 类型 | 必填 | 说明 | 模型内部使用 |
|------|------|------|------|------|
| line_id | str | 是 | 明细标识，用于结果回挂 | 否（仅回挂用） |
| sub_amt | float | 是 | 申报金额 | 是 → APP_AMT |
| owner_pay_amt | float \| None | 否 | 自付金额 | 否 |
| social_pay_amt | float \| None | 否 | 社保支付金额 | 否 |
| third_party_pay_amt | float \| None | 否 | 第三方支付金额 | 否 |
| diag_code | str \| None | 否 | 诊断编码 | 是 → DIAG_CODE |
| prov_code | str \| None | 否 | 医疗机构编码 | 是 → PROV_CODE |
| prov_level | str \| None | 否 | 医疗机构等级 | 是 → PROV_LEVEL |
| prov_dept | str \| None | 否 | 医院科室 | 是 → PROV_DEPT |
| ben_type | str \| None | 否 | 责任类型 | 是 → BEN_TYPE |
| incur_date_from | str \| None | 否 | 费用发生开始日期 | 是 → INCUR_DATE_FROM |
| incur_date_to | str \| None | 否 | 费用发生结束日期 | 是 → INCUR_DATE_TO |
| rule_codes | list[str] | 否 | 已拆分的规则码列表 | 否 |

### 与后端规范的差异

新增字段：
- **prov_dept** (str | None): 医院科室，用于特征工程中的分类编码

其余字段与后端 `ClaimLineRiskInput` 完全一致。

## 输出字段（整单级）

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| overall_score | float | 是 | 综合风险评分(0-100) |
| overall_level | RiskLevel | 是 | 综合风险等级("低"/"中"/"高") |
| review_priority | ReviewPriority | 是 | 复核优先级("普通"/"优先复核"/"立即处理") |
| summary | str | 是 | 风险评估摘要 |
| model_results | list[ModelResult] | 否 | 模型/规则执行结果明细 |
| hit_rules | list[HitRule] | 否 | 命中的全部规则列表 |
| focus_lines | list[FocusLine] | 否 | 需要重点关注的明细列表 |

## 输出字段（明细级）

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| line_score | float | 是 | 该明细的风险评分(0-100) |
| line_level | RiskLevel | 是 | 该明细的风险等级("低"/"中"/"高") |
| reason_summary | str | 是 | 该明细的风险原因摘要 |
| hit_rules | list[HitRule] \| None | 否 | 该明细命中的规则列表 |
| classifier_score | float \| None | 否 | 分类器评分（原始拒赔概率×100） |
| classifier_level | str \| None | 否 | 分类器风险等级（中文值） |

## 评分映射规则

### 评分 → 风险等级

| 评分范围 | 风险等级 |
|----------|----------|
| [0, 30] | 低 |
| [31, 69] | 中 |
| [70, 100] | 高 |

### 风险等级 → 复核优先级

| 风险等级 | 复核优先级 |
|----------|-----------|
| 高 | 立即处理 |
| 中 | 优先复核 |
| 低 | 普通 |

### 整单等级聚合规则

取所有明细中的最高风险等级作为整单等级。

## 模型信息

- **模型类型**: LightGBM 二分类模型
- **预测目标**: 拒赔概率 (0-1)
- **特征工程**: TargetEncoder编码 + 特征选择
- **输出**: 拒赔概率 × 100 → 风险评分(0-100)
