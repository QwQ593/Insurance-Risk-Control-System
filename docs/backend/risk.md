# 风险领域 (Risk)

> 数据域：风险结果两层结构（行级 + 提交级）、算法模块接入。现有代码已完整，**无需修改**。

## 1. Types 层

### 现有类型（全部保持不动）

| 文件 | 类型 | 说明 |
|------|------|------|
| `types/risk.py` | `RiskResult` | 提交级综合风险结果 |
| `types/risk.py` | `LineRiskResult` | 行级风险结果 |
| `types/risk.py` | `HitRule` | 命中的规则（含 rule_code、severity、message 等） |
| `types/risk.py` | `FocusLine` | 重点关注明细 |
| `types/risk.py` | `ModelResult` | 单算法/规则引擎结果 |
| `types/enums.py` | `RiskLevel`, `ReviewPriority`, `ModelResultType`, `RuleTargetLevel` | 相关枚举 |
| `types/risk_input.py` | `ClaimRiskInput`, `ClaimLineRiskInput` | 算法输入结构 |

### 风险结果挂载方式

```
Submission
  └── risk_result: RiskResult          # 提交级综合结论
        └── focus_lines: [FocusLine]   # → 指向具体 ClaimLine

ClaimLine
  └── line_risk_result: LineRiskResult # 行级结论
        └── hit_rules: [HitRule]       # → 该明细命中的规则
```

两个风险结果直接内嵌在对应实体上，前端不需要二次查询。

## 2. Service 层

### 风险模块接入 (`service/risk.py`)

现有 `RiskEvalPort` Protocol 定义已存在，`evaluate_submission_risk()` 函数已实现：

```
evaluate_submission_risk(risk: RiskEvalPort, claim, submission, lines)
    -> (RiskResult, [LineRiskResult])
    ├── 输入：Claim + Submission + [ClaimLine]
    ├── 调用 risk.evaluate()
    ├── 输出：
    │     ├── RiskResult（提交级汇总结论）
    │     └── [LineRiskResult]（每个明细的行级结果）
    └── 返回
```

### 汇总规则（由算法模块内部实现，后端只负责调用）

- 先对每条明细做行级判断
- 再根据全部行级结果做提交级混合汇总
- 极高风险明细或强规则命中会向上调高提交级风险等级

## 3. 字段安全边界

### 算法输入白名单（优先使用的字段）

| 类别 | 字段 |
|------|------|
| 身份/责任 | `member_type`, `ben_type` |
| 医疗 | `diag_code`, `prov_code`, `prov_level` |
| 金额 | `sub_amt`, `owner_pay_amt`, `social_pay_amt`, `third_party_pay_amt` |
| 时间 | `incur_date_from`, `incur_date_to` |
| 规则码 | `rule_codes`（已拆分） |

### 必须拉黑的字段（结案后才出现，禁止作为输入）

- `APP_AMT`
- `PAY_AMT_USD`
- `RECHARGE_AMT`
- 任何结案后补全的赔付结果字段

## 4. 关键不变量

1. **风险结果跟随版本**：每个 `Submission` 和它的 `ClaimLine` 绑定各自的风险结果，不在版本间混用
2. **输入不包含泄漏字段**：算法输入在 `risk_input.py` 中限定，不包含结案后字段
3. **后端是调用方，不是算法实现方**：风险模块的内部逻辑（训练、调参）不在后端范围内
4. **第一版不做异步**：当前单线程模式，风险调用同步完成

## 5. 差异清单

无。风险领域现有代码已与最新设计对齐。
