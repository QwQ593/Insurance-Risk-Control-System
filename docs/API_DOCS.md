# RiskControl API 文档

> 本文件为前端开发的唯一接口参考，基于后端实际代码整理。
> 所有示例假设 `created_by_name` 字段已由后端按 `BACKEND_TASKS.md` 完成修改。

---

## 目录

1. [通用约定](#1-通用约定)
2. [认证接口](#2-认证接口)
3. [账户管理接口（管理员）](#3-账户管理接口管理员)
4. [案件接口](#4-案件接口)
5. [审核接口](#5-审核接口)
6. [看板接口](#6-看板接口)
7. [附录：枚举与状态](#7-附录枚举与状态)

---

## 1. 通用约定

### 1.1 响应格式

所有接口统一返回：

```json
{
  "code": 0,
  "message": "success",
  "request_id": "req_xxxxxxxxxxxx",
  "data": { ... }
}
```

| 字段 | 类型 | 说明 |
|------|------|------|
| `code` | int | 业务码：`0` 成功，非 `0` 失败 |
| `message` | string | 成功时为 `"success"`，失败时为错误描述 |
| `request_id` | string | 请求追踪标识（UUID hex） |
| `data` | object/number/string/null | 响应数据，失败时为 `null` |

### 1.2 错误响应

| HTTP 状态码 | 常见场景 |
|------------|---------|
| 401 | 未登录 / 登录已过期 |
| 403 | 无权限（非管理员访问管理接口） |
| 404 | 资源不存在 |
| 409 | 状态冲突（如非最新版本、不可补件） |
| 422 | 业务校验失败（如参数无效、用户名重复） |
| 500 | 服务器内部错误 |

错误响应示例：

```json
{
  "code": 422,
  "message": "用户名或密码错误",
  "request_id": "req_xxxxxxxxxxxx",
  "data": null
}
```

> 前端收到 401 时应清除本地 session 并跳转到登录页。

### 1.3 认证方式

Session 基于 Cookie：登录成功后后端在响应中设置 `session_token`（HttpOnly），后续请求自动携带。

### 1.4 分页约定

列表接口统一分页格式：

```json
{
  "items": [ ... ],
  "page": {
    "page": 1,
    "page_size": 20,
    "total": 100,
    "total_pages": 5
  }
}
```

| 查询参数 | 类型 | 默认值 | 范围 |
|---------|------|--------|------|
| `page` | int | 1 | ≥ 1 |
| `page_size` | int | 20 | 1–100 |

### 1.5 日期格式

所有日期字段使用 ISO 8601 格式：`"2026-05-09T10:00:00"`

---

## 2. 认证接口

基础路径：`/api/auth`

### 2.1 登录

```
POST /api/auth/login
```

**请求体：**

```json
{
  "username": "reviewer01",
  "password": "pass1234"
}
```

**成功响应（200）：**

```json
{
  "code": 0,
  "message": "success",
  "request_id": "req_xxxxxxxxxxxx",
  "data": {
    "account_id": "U003",
    "username": "reviewer01",
    "display_name": "李四",
    "role": "reviewer",
    "status": "启用"
  }
}
```

`role` 取值：`entry_clerk` | `reviewer` | `manager`

**前端根据 `role` 跳转：**
- `entry_clerk` → 案件列表
- `reviewer` → 待审核列表
- `manager` → 管理看板

**失败（401）：**

```json
{
  "code": 401,
  "message": "用户名或密码错误",
  "request_id": "req_xxxxxxxxxxxx",
  "data": null
}
```

> 用户名不存在、密码错误、账户被禁用时均为 401。前端统一展示"用户名或密码错误"。

### 2.2 登出

```
POST /api/auth/logout
```

无请求体。销毁服务端 session。

**成功响应（200）：**

```json
{
  "code": 0,
  "message": "success",
  "request_id": "req_xxxxxxxxxxxx",
  "data": null
}
```

### 2.3 修改密码

```
PUT /api/auth/password
```

**请求体：**

```json
{
  "old_password": "pass1234",
  "new_password": "newPass5678"
}
```

**成功响应（200）：**

```json
{
  "code": 0,
  "message": "密码已更新",
  "request_id": "req_xxxxxxxxxxxx",
  "data": null
}
```

**失败（422）：**

```json
{
  "code": 422,
  "message": "旧密码不正确",
  "request_id": "req_xxxxxxxxxxxx",
  "data": null
}
```

---

## 3. 账户管理接口（管理员）

基础路径：`/api/admin/accounts`

> 仅管理员可访问。后端校验 `role == "manager"`，非管理员返回 403。
> 系统中**有且仅有一个管理员**。管理员自身不可被删除、不可被禁用。

### 3.1 账户列表

```
GET /api/admin/accounts?page=1&page_size=20&role=entry_clerk&status=启用&query=张三
```

| 查询参数 | 类型 | 必填 | 说明 |
|---------|------|------|------|
| `page` | int | 否 | 默认 1 |
| `page_size` | int | 否 | 默认 20，最大 100 |
| `role` | string | 否 | 过滤角色：`entry_clerk` / `reviewer` / `manager` |
| `status` | string | 否 | 过滤状态：`启用` / `禁用` |
| `query` | string | 否 | 关键词搜索（匹配用户名、显示名） |

**成功响应（200）：**

```json
{
  "code": 0,
  "message": "success",
  "request_id": "req_xxxxxxxxxxxx",
  "data": {
    "items": [
      {
        "account_id": "U001",
        "username": "entry01",
        "display_name": "王五",
        "role": "entry_clerk",
        "status": "启用",
        "created_at": "2026-04-01T09:00:00"
      }
    ],
    "page": {
      "page": 1,
      "page_size": 20,
      "total": 1,
      "total_pages": 1
    }
  }
}
```

### 3.2 创建账户

```
POST /api/admin/accounts
```

**请求体：**

```json
{
  "username": "entry02",
  "display_name": "赵六",
  "role": "entry_clerk",
  "password": "passPass12"
}
```

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `username` | string | 是 | 登录账号，唯一 |
| `display_name` | string | 是 | 显示姓名 |
| `role` | string | 是 | `entry_clerk` / `reviewer` / `manager` |
| `password` | string | 是 | 初始密码，至少 6 位 |

**成功响应（201）：**

```json
{
  "code": 0,
  "message": "账户已创建",
  "request_id": "req_xxxxxxxxxxxx",
  "data": {
    "account_id": "U004",
    "username": "entry02",
    "display_name": "赵六",
    "role": "entry_clerk",
    "status": "启用",
    "created_at": "2026-05-09T10:00:00"
  }
}
```

**失败（422）：**

```json
{
  "code": 422,
  "message": "系统中已存在管理员账户，不允许创建第二个",
  "request_id": "req_xxxxxxxxxxxx",
  "data": null
}
```

其他失败场景：用户名重复（422）、角色值无效（400）。

### 3.3 删除账户

```
DELETE /api/admin/accounts/{account_id}
```

**成功响应（200）：**

```json
{
  "code": 0,
  "message": "账户已删除",
  "request_id": "req_xxxxxxxxxxxx",
  "data": null
}
```

**失败（422）：**
- 试图删除管理员自身：`"不可删除当前登录的管理员账户"`
- 试图删除其他管理员：`"不可删除管理员账户"`

### 3.4 切换账户状态

```
PUT /api/admin/accounts/{account_id}/status
```

**请求体：**

```json
{
  "status": "禁用"
}
```

| 字段 | 类型 | 说明 |
|------|------|------|
| `status` | string | `启用` 或 `禁用` |

**成功响应（200）：**

```json
{
  "code": 0,
  "message": "success",
  "request_id": "req_xxxxxxxxxxxx",
  "data": null
}
```

> 管理员自身不可被禁用，否则返回 422。

### 3.5 重置密码

```
PUT /api/admin/accounts/{account_id}/password
```

**请求体：**

```json
{
  "new_password": "resetPass99"
}
```

**成功响应（200）：**

```json
{
  "code": 0,
  "message": "密码已重置",
  "request_id": "req_xxxxxxxxxxxx",
  "data": null
}
```

---

## 4. 案件接口

基础路径：`/api/claims`

### 4.1 案件列表

```
GET /api/claims?page=1&page_size=20&process_status=待审核&overall_level=高&payment_status=不适用&query=C2026
```

| 查询参数 | 类型 | 必填 | 说明 |
|---------|------|------|------|
| `page` | int | 否 | 默认 1 |
| `page_size` | int | 否 | 默认 20，最大 100 |
| `process_status` | string | 否 | 流程状态过滤 |
| `overall_level` | string | 否 | 综合风险等级过滤：`低` / `中` / `高` |
| `payment_status` | string | 否 | 支付状态过滤 |
| `query` | string | 否 | 关键词搜索（案件编号、来源单号模糊匹配） |

**成功响应（200）：**

```json
{
  "code": 0,
  "message": "success",
  "request_id": "req_xxxxxxxxxxxx",
  "data": {
    "items": [
      {
        "claim_id": "C001",
        "claim_no": "C001",
        "source_claim_no": "CL20260330001",
        "applicant": {
          "applicant_id": "A001",
          "applicant_name": "张三",
          "contact_phone": "13800001111",
          "member_type": "职工"
        },
        "created_by": "U001",
        "created_by_name": "王五",
        "process_status": "待审核",
        "decision_summary": "未决",
        "payment_status": "不适用",
        "appeal_count": 0,
        "latest_submission": {
          "submission_id": "S001",
          "submission_no": 1,
          "created_at": "2026-05-09T10:00:00",
          "created_by": "U001",
          "created_by_name": "王五",
          "line_count": 5,
          "overall_score": 82.0,
          "overall_level": "高",
          "summary": "规则命中较多，且部分明细金额异常",
          "decision_summary": null
        }
      }
    ],
    "page": {
      "page": 1,
      "page_size": 20,
      "total": 1,
      "total_pages": 1
    }
  }
}
```

> `created_by` 为 account_id（纯 ID），`created_by_name` 为对应的显示姓名。
> 前端展示"录入人"时使用 `created_by_name`。

### 4.2 创建案件

```
POST /api/claims
```

**请求体：**

```json
{
  "applicant_name": "张三",
  "contact_phone": "13800001111",
  "member_type": "职工",
  "source_claim_no": "CL20260330001",
  "incident_desc": "因肺炎住院治疗",
  "lines": [
    {
      "sub_amt": 3200.0,
      "invoice_no": "INV-001",
      "diag_code": "J18.900",
      "diag_desc": "肺炎",
      "prov_code": "P001",
      "prov_name": "市第一人民医院",
      "prov_level": "三甲",
      "ben_type": "住院医疗",
      "incur_date_from": "2026-04-01",
      "incur_date_to": "2026-04-07",
      "owner_pay_amt": 800.0,
      "social_pay_amt": 1200.0,
      "third_party_pay_amt": 0.0,
      "rule_codes": ["R001", "R005"]
    }
  ]
}
```

> 注意：`operator_id` 不由前端传入，后端从 session 获取。

**请求体字段说明：**

| 外层字段 | 类型 | 必填 | 说明 |
|---------|------|------|------|
| `applicant_name` | string | 是 | 申请人姓名 |
| `contact_phone` | string | 否 | 联系电话 |
| `member_type` | string | 否 | 责任/会员类型 |
| `source_claim_no` | string | 否 | 来源整单号 |
| `incident_desc` | string | 否 | 案情描述 |
| `lines` | array | 是 | 费用明细列表，至少 1 条 |

**明细字段：**

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `sub_amt` | float | 是 | 申报金额（> 0） |
| `invoice_no` | string | 否 | 发票编号 |
| `diag_code` | string | 否 | 诊断编码 |
| `diag_desc` | string | 否 | 诊断描述 |
| `prov_code` | string | 否 | 医疗机构编码 |
| `prov_name` | string | 否 | 医疗机构名称 |
| `prov_level` | string | 否 | 医疗机构等级 |
| `ben_type` | string | 否 | 责任类型 |
| `incur_date_from` | string | 否 | 费用发生开始日期 |
| `incur_date_to` | string | 否 | 费用发生结束日期 |
| `owner_pay_amt` | float | 否 | 自付金额 |
| `social_pay_amt` | float | 否 | 社保支付金额 |
| `third_party_pay_amt` | float | 否 | 第三方支付金额 |
| `rule_codes` | string[] | 否 | 已拆分的规则码列表 |
| `invoice_id` | string | 否 | 发票标识 |

**成功响应（201）：**

```json
{
  "code": 0,
  "message": "案件已创建",
  "request_id": "req_xxxxxxxxxxxx",
  "data": {
    "claim_id": "C001",
    "claim_no": "C001",
    "source_claim_no": "CL20260330001",
    "applicant": {
      "applicant_id": "A001",
      "applicant_name": "张三",
      "contact_phone": "13800001111",
      "member_type": "职工"
    },
    "created_by": "U001",
    "created_by_name": "王五",
    "process_status": "待审核",
    "decision_summary": "未决",
    "payment_status": "不适用",
    "appeal_count": 0,
    "latest_submission": {
      "submission_id": "S001",
      "submission_no": 1,
      "created_at": "2026-05-09T10:00:00",
      "created_by": "U001",
      "created_by_name": "王五",
      "line_count": 1,
      "overall_score": 65.0,
      "overall_level": "中",
      "summary": "单条明细金额偏高",
      "decision_summary": null
    }
  }
}
```

### 4.3 案件详情

```
GET /api/claims/{claim_id}
```

**成功响应（200）：**

```json
{
  "code": 0,
  "message": "success",
  "request_id": "req_xxxxxxxxxxxx",
  "data": {
    "claim_id": "C001",
    "claim_no": "C001",
    "source_claim_no": "CL20260330001",
    "applicant": {
      "applicant_id": "A001",
      "applicant_name": "张三",
      "contact_phone": "13800001111",
      "member_type": "职工"
    },
    "created_by": "U001",
    "created_by_name": "王五",
    "process_status": "待审核",
    "decision_summary": "未决",
    "payment_status": "不适用",
    "appeal_count": 0,
    "latest_submission": {
      "submission_id": "S001",
      "submission_no": 1,
      "created_at": "2026-05-09T10:00:00",
      "created_by": "U001",
      "created_by_name": "王五",
      "line_count": 1,
      "overall_score": 65.0,
      "overall_level": "中",
      "summary": "单条明细金额偏高",
      "decision_summary": null,
      "lines": [
        {
          "line_id": "L001",
          "submission_id": "S001",
          "sub_amt": 3200.0,
          "line_status": "PD",
          "line_status_text": null,
          "invoice_no": "INV-001",
          "diag_code": "J18.900",
          "diag_desc": "肺炎",
          "prov_code": "P001",
          "prov_name": "市第一人民医院",
          "prov_level": "三甲",
          "ben_type": "住院医疗",
          "incur_date_from": "2026-04-01",
          "incur_date_to": "2026-04-07",
          "owner_pay_amt": 800.0,
          "social_pay_amt": 1200.0,
          "third_party_pay_amt": 0.0,
          "rule_codes": ["R001", "R005"],
          "is_focus_line": true,
          "focus_reason": "金额超过同类诊断均值 2 倍",
          "line_risk_result": {
            "line_score": 78.0,
            "line_level": "高",
            "reason_summary": "金额偏高 + 规则码 R001 命中",
            "classifier_score": 0.72,
            "classifier_level": "中",
            "hit_rules": [
              {
                "rule_code": "R001",
                "rule_name": "单条金额异常",
                "severity": "高风险",
                "target_level": "line",
                "matched_line_ids": [],
                "message": "该明细金额超过同类诊断均值的 2 倍"
              }
            ]
          }
        }
      ],
      "risk_result": {
        "overall_score": 65.0,
        "overall_level": "中",
        "review_priority": "普通",
        "summary": "单条明细金额偏高",
        "model_results": [
          {
            "model_code": "classifier_v1",
            "model_name": "行级分类模型",
            "model_version": null,
            "result_type": "分类模型",
            "target_level": "line",
            "score": 0.72,
            "risk_level": "中",
            "confidence": 0.85,
            "summary": "基于金额和诊断特征的综合判断",
            "result_time": null
          }
        ],
        "hit_rules": [
          {
            "rule_code": "R001",
            "rule_name": "单条金额异常",
            "severity": "高风险",
            "target_level": "line",
            "matched_line_ids": ["L001"],
            "message": "该明细金额超过同类诊断均值的 2 倍"
          }
        ],
        "focus_lines": [
          {
            "line_id": "L001",
            "reason": "金额异常",
            "score": 78.0,
            "related_rule_codes": ["R001"]
          }
        ]
      }
    },
    "submission_history": [
      {
        "submission_id": "S001",
        "submission_no": 1,
        "created_at": "2026-05-09T10:00:00",
        "created_by": "U001",
        "created_by_name": "王五",
        "line_count": 1,
        "overall_score": 65.0,
        "overall_level": "中",
        "summary": "单条明细金额偏高",
        "decision_summary": null,
        "process_status_at_submission": "待审核",
        "review_result": null,
        "review_reason": null
      }
    ]
  }
}
```

> **注意**：`available_actions` 不在此接口返回。前端应根据 `process_status`、当前用户 `role` 和 `appeal_count` 自行推断可操作按钮。

**字段说明：**

| 字段 | 类型 | 说明 |
|------|------|------|
| `latest_submission.lines[].line_status` | string | `AC`(通过) / `RJ`(拒付) / `PD`(处理中) / `PV`(处理中) |
| `latest_submission.lines[].is_focus_line` | bool | 是否为重点关注明细 |
| `latest_submission.risk_result.review_priority` | string | `普通` / `优先复核` / `立即处理` |

### 4.4 补件重提

```
POST /api/claims/{claim_id}/resubmissions
```

**请求体：**

```json
{
  "resubmission_reason": "已补充发票材料",
  "lines": [
    {
      "sub_amt": 3200.0,
      "invoice_no": "INV-001",
      "diag_code": "J18.900",
      "diag_desc": "肺炎",
      "prov_code": "P001",
      "prov_name": "市第一人民医院",
      "prov_level": "三甲",
      "ben_type": "住院医疗",
      "incur_date_from": "2026-04-01",
      "incur_date_to": "2026-04-07",
      "owner_pay_amt": 800.0,
      "social_pay_amt": 1200.0,
      "third_party_pay_amt": 0.0,
      "rule_codes": ["R005"]
    }
  ]
}
```

> `resubmission_reason` 为可选补件说明。

**成功响应（201）：**

```json
{
  "code": 0,
  "message": "补件已提交",
  "request_id": "req_xxxxxxxxxxxx",
  "data": {
    "submission_id": "S002",
    "claim_id": "C001",
    "submission_no": 2,
    "created_at": "2026-05-09T12:00:00",
    "created_by": "U001",
    "created_by_name": "王五",
    "line_count": 1,
    "overall_score": 42.0,
    "overall_level": "低",
    "decision_summary": null,
    "summary": "整体风险较低",
    "lines": [...],
    "risk_result": { ... }
  }
}
```

**补充说明：**
- 仅 `process_status == "待补件"` 时允许补件，否则返回 422
- 案件触发"全部拒付"时自动进入待补件状态
- 补件超过 2 次（`appeal_count >= 2`）再次全部拒付则自动终结

### 4.5 支付信息

```
GET /api/claims/{claim_id}/payment
```

**成功响应（200）：**

```json
{
  "code": 0,
  "message": "success",
  "request_id": "req_xxxxxxxxxxxx",
  "data": {
    "claim_id": "C001",
    "payment_status": "已支付",
    "payment_amount": 2400.0,
    "payment_reference": "PAY-20260509-001",
    "processed_at": "2026-05-09T13:00:00",
    "failure_reason": null
  }
}
```

**失败（404）：**

```json
{
  "code": 404,
  "message": "支付记录不存在",
  "request_id": "req_xxxxxxxxxxxx",
  "data": null
}
```

### 4.6 通知记录

```
GET /api/claims/{claim_id}/notifications
```

**成功响应（200）：**

```json
{
  "code": 0,
  "message": "success",
  "request_id": "req_xxxxxxxxxxxx",
  "data": {
    "items": [
      {
        "notification_id": "N001",
        "claim_id": "C001",
        "channel": "站内消息",
        "status": "发送成功",
        "content_summary": "案件 C001：审核完成；结果：全部通过",
        "created_at": "2026-05-09T13:00:00",
        "sent_at": null
      }
    ]
  }
}
```

### 4.7 获取最新提交明细（用于审核页面）

```
GET /api/claims/{claim_id}/lines
```

**成功响应（200）：**

```json
{
  "code": 0,
  "message": "success",
  "request_id": "req_xxxxxxxxxxxx",
  "data": {
    "submission_id": "S001",
    "items": [
      {
        "line_id": "L001",
        "submission_id": "S001",
        "sub_amt": 3200.0,
        "line_status": "PD",
        "line_status_text": null,
        "invoice_no": "INV-001",
        "diag_code": "J18.900",
        "diag_desc": "肺炎",
        "prov_code": "P001",
        "prov_name": "市第一人民医院",
        "prov_level": "三甲",
        "ben_type": "住院医疗",
        "incur_date_from": "2026-04-01",
        "incur_date_to": "2026-04-07",
        "owner_pay_amt": 800.0,
        "social_pay_amt": 1200.0,
        "third_party_pay_amt": 0.0,
        "rule_codes": ["R001", "R005"],
        "is_focus_line": false,
        "focus_reason": null,
        "line_risk_result": null
      }
    ]
  }
}
```

> 此接口主要供审核页面的裁决表单使用。

---

## 5. 审核接口

### 5.1 待审核列表

```
GET /api/reviews/pending?page=1&page_size=20
```

**成功响应（200）：**

```json
{
  "code": 0,
  "message": "success",
  "request_id": "req_xxxxxxxxxxxx",
  "data": {
    "items": [
      {
        "claim_id": "C001",
        "claim_no": "C001",
        "source_claim_no": "CL20260330001",
        "applicant": {
          "applicant_id": "A001",
          "applicant_name": "张三",
          "contact_phone": "13800001111",
          "member_type": "职工"
        },
        "created_by": "U001",
        "created_by_name": "王五",
        "process_status": "待审核",
        "decision_summary": "未决",
        "payment_status": "不适用",
        "appeal_count": 0,
        "latest_submission": {
          "submission_id": "S001",
          "submission_no": 1,
          "created_at": "2026-05-09T10:00:00",
          "created_by": "U001",
          "created_by_name": "王五",
          "line_count": 5,
          "overall_score": 82.0,
          "overall_level": "高",
          "summary": "规则命中较多，且部分明细金额异常",
          "decision_summary": null
        }
      }
    ],
    "page": {
      "page": 1,
      "page_size": 20,
      "total": 1,
      "total_pages": 1
    }
  }
}
```

> 注意：此处复用了案件列表的 `Claim` schema。待审核列表本质上是 `process_status == "待审核"` 的过滤查询。

### 5.2 提交审核

```
POST /api/reviews
```

**请求体：**

```json
{
  "claim_id": "C001",
  "submission_id": "S001",
  "review_note": "明细 L001 金额异常，缺少有效发票；其余通过",
  "line_reviews": [
    {
      "line_id": "L001",
      "line_decision": "RJ",
      "reject_reason": "金额偏高且发票不完整",
      "evidence_note": "同类诊断均值 1600 元，本明细 3200 元"
    }
  ]
}
```

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `claim_id` | string | 是 | 案件 ID |
| `submission_id` | string | 是 | 审核针对的提交版本 ID |
| `review_note` | string | 否 | 本次审核说明 |
| `line_reviews` | array | 是 | 明细裁决列表，至少 1 条 |

**明细裁决字段：**

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `line_id` | string | 是 | 明细 ID |
| `line_decision` | string | 是 | `AC`(通过) 或 `RJ`(拒付) |
| `reject_reason` | string | 仅 RJ | 拒付时必须填写 |
| `evidence_note` | string | 否 | 补充证据说明 |

> 注意：`reviewer_id` 不由前端传入，后端从 session 获取。
> 裁决必须覆盖提交版本下**所有**明细，否则后端返回 422。

**成功响应（201）：**

```json
{
  "code": 0,
  "message": "审核已提交",
  "request_id": "req_xxxxxxxxxxxx",
  "data": {
    "review_id": "R001",
    "claim_id": "C001",
    "submission_id": "S001",
    "reviewer_id": "U003",
    "reviewer_name": "李四",
    "review_result": "部分通过",
    "review_reason": "明细 L001 金额异常，缺少有效发票；其余通过",
    "review_time": "2026-05-09T11:00:00",
    "evidence": null,
    "line_reviews": [
      {
        "line_id": "L001",
        "line_decision": "RJ",
        "reject_reason": "金额偏高且发票不完整",
        "evidence_note": "同类诊断均值 1600 元，本明细 3200 元"
      }
    ]
  }
}
```

**`review_result` 取值：**

| 值 | 含义 | 案件后续动作 |
|----|------|-------------|
| `全部通过` | 全部 AC | 状态 → 已通过，触发支付 |
| `部分通过` | 有 AC 有 RJ | 状态 → 已通过，通过的触发支付 |
| `全部拒付` | 全部 RJ | 补件计数 +1，补件次数 < 2 则状态 → 待补件，否则 → 已终结 |

**失败场景：**
- `409` — 提交版本非最新（被他人抢先审核）
- `422` — 状态不可审核、明细不在提交版本中等

### 5.3 审核历史

```
GET /api/claims/{claim_id}/reviews
```

**成功响应（200）：**

```json
{
  "code": 0,
  "message": "success",
  "request_id": "req_xxxxxxxxxxxx",
  "data": {
    "items": [
      {
        "review_id": "R001",
        "claim_id": "C001",
        "submission_id": "S001",
        "reviewer_id": "U003",
        "reviewer_name": "李四",
        "review_result": "全部通过",
        "review_reason": "所有明细均通过",
        "review_time": "2026-05-09T11:00:00",
        "evidence": null,
        "line_reviews": [
          {
            "line_id": "L001",
            "line_decision": "AC",
            "reject_reason": null,
            "evidence_note": null
          }
        ]
      }
    ]
  }
}
```

---

## 6. 看板接口

基础路径：`/api/dashboard`

> 当前不支持 `start_date` / `end_date` 日期筛选。不传参时返回全部数据。

### 6.1 核心指标

```
GET /api/dashboard/summary
```

**成功响应（200）：**

```json
{
  "code": 0,
  "message": "success",
  "request_id": "req_xxxxxxxxxxxx",
  "data": {
    "total_claims": 128,
    "pending_review_claims": 23,
    "pending_resubmission_claims": 5,
    "high_risk_claims": 18,
    "first_reject_rate": 0.28,
    "approval_rate": 0.72,
    "terminated_rate": 0.05,
    "payment_success_rate": 0.98,
    "paid_claims": 85,
    "payment_failed_claims": 2
  }
}
```

| 字段 | 说明 |
|------|------|
| `total_claims` | 案件总数 |
| `pending_review_claims` | 待审核案件数 |
| `pending_resubmission_claims` | 待补件案件数 |
| `high_risk_claims` | 高风险案件数（最新提交为高风险） |
| `first_reject_rate` | 终结案件占比（简化版本，等语义对标） |
| `approval_rate` | 已完成案件占比 |
| `terminated_rate` | 终结案件占比 |
| `payment_success_rate` | 支付成功率（已支付 / 已支付+支付失败） |
| `paid_claims` | 已支付案件数 |
| `payment_failed_claims` | 支付失败案件数 |

### 6.2 流程状态分布

```
GET /api/dashboard/process-status-distribution
```

```json
{
  "code": 0,
  "message": "success",
  "request_id": "req_xxxxxxxxxxxx",
  "data": {
    "items": [
      { "code": "待审核", "label": "待审核", "count": 23, "ratio": 0.18 },
      { "code": "待补件", "label": "待补件", "count": 5,  "ratio": 0.04 },
      { "code": "已通过", "label": "已通过", "count": 5,  "ratio": 0.04 },
      { "code": "已完成", "label": "已完成", "count": 85, "ratio": 0.66 },
      { "code": "已终结", "label": "已终结", "count": 10, "ratio": 0.08 }
    ]
  }
}
```

### 6.3 明细状态分布

```
GET /api/dashboard/line-status-distribution
```

```json
{
  "code": 0,
  "message": "success",
  "request_id": "req_xxxxxxxxxxxx",
  "data": {
    "items": [
      { "code": "AC", "label": "AC", "count": 380, "ratio": 0.74 },
      { "code": "RJ", "label": "RJ", "count": 82,  "ratio": 0.16 },
      { "code": "PD", "label": "PD", "count": 30,  "ratio": 0.06 },
      { "code": "PV", "label": "PV", "count": 20,  "ratio": 0.04 }
    ]
  }
}
```

> 注意：`label` 当前直接使用枚举值，未做中文映射。前端可按 `code` 自行映射：`AC → "通过"`, `RJ → "拒付"`, `PD → "处理中"`, `PV → "处理中"`。

### 6.4 风险等级分布

```
GET /api/dashboard/risk-level-distribution
```

```json
{
  "code": 0,
  "message": "success",
  "request_id": "req_xxxxxxxxxxxx",
  "data": {
    "items": [
      { "code": "低", "label": "低", "count": 72, "ratio": 0.56 },
      { "code": "中", "label": "中", "count": 38, "ratio": 0.30 },
      { "code": "高", "label": "高", "count": 18, "ratio": 0.14 }
    ]
  }
}
```

### 6.5 支付状态分布

```
GET /api/dashboard/payment-status-distribution
```

```json
{
  "code": 0,
  "message": "success",
  "request_id": "req_xxxxxxxxxxxx",
  "data": {
    "items": [
      { "code": "不适用",   "label": "不适用",   "count": 33, "ratio": 0.26 },
      { "code": "已支付",   "label": "已支付",   "count": 85, "ratio": 0.66 },
      { "code": "支付失败", "label": "支付失败", "count": 2,  "ratio": 0.02 },
      { "code": "支付中",   "label": "支付中",   "count": 8,  "ratio": 0.06 }
    ]
  }
}
```

---

## 7. 附录：枚举与状态

### 7.1 角色 (AccountRole)

| 值 | 说明 |
|----|------|
| `entry_clerk` | 理赔录入人员 |
| `reviewer` | 审核人员 |
| `manager` | 管理员 |

### 7.2 账户状态 (AccountStatus)

| 值 | 说明 |
|----|------|
| `启用` | 可登录 |
| `禁用` | 不可登录 |

### 7.3 案件流程状态 (ProcessStatus)

| 值 | 说明 |
|----|------|
| `待审核` | 待审核人员裁决 |
| `待补件` | 待录入人员补件重提 |
| `已通过` | 审核通过，待支付 |
| `已完成` | 已支付，流程结束 |
| `已终结` | 全部拒付且超出补件次数 |

### 7.4 结果摘要 (DecisionSummary)

| 值 | 说明 |
|----|------|
| `未决` | 尚未审核 |
| `全部通过` | 所有明细通过 |
| `部分通过` | 部分通过，部分拒付 |
| `全部拒付` | 所有明细拒付 |

### 7.5 支付状态 (PaymentStatus)

| 值 | 说明 |
|----|------|
| `不适用` | 未审核或全部拒付 |
| `支付中` | 审核通过后自动触发 |
| `已支付` | 支付成功 |
| `支付失败` | 支付失败 |

### 7.6 明细状态 (LineStatus)

| 值 | 说明 |
|----|------|
| `AC` | 通过 |
| `RJ` | 拒付 |
| `PD` | 处理中（待裁决） |
| `PV` | 处理中（待裁决） |

### 7.7 明细裁决 (LineDecision)

| 值 | 说明 |
|----|------|
| `AC` | 通过 |
| `RJ` | 拒付 |

### 7.8 审核批次结果 (ReviewBatchResult)

| 值 | 说明 |
|----|------|
| `全部通过` | 全部 AC |
| `部分通过` | 有 AC 有 RJ |
| `全部拒付` | 全部 RJ |

### 7.9 风险等级 (RiskLevel)

| 值 | 说明 |
|----|------|
| `低` | 低风险 |
| `中` | 中风险 |
| `高` | 高风险 |

### 7.10 复核优先级 (ReviewPriority)

| 值 | 说明 |
|----|------|
| `普通` | 常规处理 |
| `优先复核` | 建议优先处理 |
| `立即处理` | 需要立即关注 |

---

## 附录：前端功能与接口映射

| 页面/功能 | 角色 | 接口 |
|-----------|------|------|
| 登录 | 全部 | `POST /api/auth/login` |
| 登出 | 全部 | `POST /api/auth/logout` |
| 修改密码 | 全部 | `PUT /api/auth/password` |
| 案件列表 | 全部 | `GET /api/claims` |
| 案件录入 | entry_clerk | `POST /api/claims` |
| 案件详情 | 全部 | `GET /api/claims/{claim_id}` |
| 补件重提 | entry_clerk | `POST /api/claims/{claim_id}/resubmissions` |
| 待审核列表 | reviewer | `GET /api/reviews/pending` |
| 提交审核 | reviewer | `POST /api/reviews` |
| 审核历史 | reviewer | `GET /api/claims/{claim_id}/reviews` |
| 查看支付 | 全部 | `GET /api/claims/{claim_id}/payment` |
| 查看通知 | 全部 | `GET /api/claims/{claim_id}/notifications` |
| 管理看板 | manager | `GET /api/dashboard/*` |
| 账户管理 | manager | `GET/POST/DELETE /api/admin/accounts/*` |
| 获取审核页明细 | reviewer | `GET /api/claims/{claim_id}/lines` |

---

## 附录：流程状态流转图

```
录入 → 待审核
         ↓
      审核裁决
      /  |  \
  全部通过 部分通过  全部拒付
     ↓      ↓        ↓
   已通过  已通过   待补件 (补件计数<2)
     ↓      ↓        ↓
   支付处理 支付处理  重提 → 回到待审核
     ↓      ↓
   已完成  已完成          全部拒付且补件≥2
                               ↓
                            已终结
```
