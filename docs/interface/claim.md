# 案件接口

## GET /api/claims

### 请求

```
GET /api/claims?page=1&page_size=20&process_status=待审核&overall_level=高
```

### 响应（成功）

```json
{
  "code": 0,
  "message": "success",
  "request_id": "req_20260509_0010",
  "data": {
    "items": [
      {
        "claim_id": "C001",
        "claim_no": "C20260509-001",
        "source_claim_no": "CL20260330001",
        "applicant": {
          "applicant_id": "A001",
          "applicant_name": "张三",
          "contact_phone": "13800001111",
          "member_type": "职工"
        },
        "created_by": {
          "account_id": "U001",
          "display_name": "王五"
        },
        "latest_submission": {
          "submission_id": "S001",
          "submission_no": 1,
          "created_at": "2026-05-09T10:00:00Z",
          "line_count": 5,
          "overall_score": 82.0,
          "overall_level": "高",
          "summary": "规则命中较多，且部分明细金额异常"
        },
        "process_status": "待审核",
        "decision_summary": "未决",
        "payment_status": "不适用",
        "available_actions": ["view_detail", "review"]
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

---

## POST /api/claims

### 请求

```json
{
  "applicant": {
    "applicant_name": "张三",
    "contact_phone": "13800001111",
    "member_type": "职工"
  },
  "claim_info": {
    "source_claim_no": "CL20260330001",
    "incident_desc": "因肺炎住院治疗"
  },
  "lines": [
    {
      "source_line_no": "200000123",
      "invoice_no": "INV-001",
      "diag_code": "J18.900",
      "diag_desc": "肺炎",
      "prov_code": "P001",
      "prov_name": "市第一人民医院",
      "prov_level": "三甲",
      "ben_type": "住院医疗",
      "incur_date_from": "2026-04-01",
      "incur_date_to": "2026-04-07",
      "sub_amt": 3200.00,
      "owner_pay_amt": 800.00,
      "social_pay_amt": 1200.00,
      "third_party_pay_amt": 0.00,
      "rule_codes": ["R001", "R005"]
    }
  ]
}
```

> 注意：`operator_id` 不由前端传入，后端从 session 获取。

### 响应（成功）

```json
{
  "code": 0,
  "message": "success",
  "request_id": "req_20260509_0011",
  "data": {
    "claim_id": "C001",
    "claim_no": "C20260509-001",
    "process_status": "待审核",
    "decision_summary": "未决",
    "payment_status": "不适用",
    "latest_submission": {
      "submission_id": "S001",
      "submission_no": 1,
      "created_at": "2026-05-09T10:00:00Z",
      "line_count": 1,
      "overall_score": 65.0,
      "overall_level": "中",
      "summary": "单条明细金额偏高"
    }
  }
}
```

---

## GET /api/claims/{claim_id}

### 响应（成功）

```json
{
  "code": 0,
  "message": "success",
  "request_id": "req_20260509_0012",
  "data": {
    "claim_id": "C001",
    "claim_no": "C20260509-001",
    "source_claim_no": "CL20260330001",
    "applicant": {
      "applicant_id": "A001",
      "applicant_name": "张三",
      "contact_phone": "13800001111",
      "member_type": "职工"
    },
    "created_by": {
      "account_id": "U001",
      "display_name": "王五"
    },
    "process_status": "待审核",
    "decision_summary": "未决",
    "payment_status": "不适用",
    "appeal_count": 0,
    "latest_submission": {
      "submission_id": "S001",
      "submission_no": 1,
      "created_at": "2026-05-09T10:00:00Z",
      "created_by": {
        "account_id": "U001",
        "display_name": "王五"
      },
      "line_count": 1,
      "overall_score": 65.0,
      "overall_level": "中",
      "summary": "单条明细金额偏高",
      "lines": [
        {
          "line_id": "L001",
          "source_line_no": "200000123",
          "invoice_no": "INV-001",
          "diag_code": "J18.900",
          "diag_desc": "肺炎",
          "prov_code": "P001",
          "prov_name": "市第一人民医院",
          "prov_level": "三甲",
          "ben_type": "住院医疗",
          "incur_date_from": "2026-04-01",
          "incur_date_to": "2026-04-07",
          "sub_amt": 3200.00,
          "owner_pay_amt": 800.00,
          "social_pay_amt": 1200.00,
          "third_party_pay_amt": 0.00,
          "line_status": "PD",
          "line_status_text": "处理中",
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
            "model_version": "1.0",
            "result_type": "分类模型",
            "target_level": "line",
            "score": 0.72,
            "risk_level": "中",
            "confidence": 0.85,
            "summary": "基于金额和诊断特征的综合判断"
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
            "source_line_no": "200000123",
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
        "created_at": "2026-05-09T10:00:00Z",
        "line_count": 1,
        "overall_score": 65.0,
        "overall_level": "中",
        "summary": "单条明细金额偏高",
        "process_status_at_submission": "待审核",
        "review_result": null,
        "review_reason": null
      }
    ],
    "reviews": [],
    "available_actions": ["review"]
  }
}
```

---

## POST /api/claims/{claim_id}/resubmissions

### 请求

```json
{
  "resubmission_reason": "已补充发票材料",
  "lines": [
    {
      "source_line_no": "200000123",
      "invoice_no": "INV-001",
      "diag_code": "J18.900",
      "diag_desc": "肺炎",
      "prov_code": "P001",
      "prov_name": "市第一人民医院",
      "prov_level": "三甲",
      "ben_type": "住院医疗",
      "sub_amt": 3200.00,
      "owner_pay_amt": 800.00,
      "social_pay_amt": 1200.00,
      "third_party_pay_amt": 0.00,
      "rule_codes": ["R005"]
    }
  ]
}
```

### 响应（成功）

```json
{
  "code": 0,
  "message": "success",
  "request_id": "req_20260509_0013",
  "data": {
    "claim_id": "C001",
    "claim_no": "C20260509-001",
    "process_status": "待审核",
    "decision_summary": "未决",
    "payment_status": "不适用",
    "latest_submission": {
      "submission_id": "S002",
      "submission_no": 2,
      "created_at": "2026-05-09T12:00:00Z",
      "line_count": 1,
      "overall_score": 42.0,
      "overall_level": "低",
      "summary": "整体风险较低"
    }
  }
}
```

---

## GET /api/claims/{claim_id}/payment

### 响应（成功）

```json
{
  "code": 0,
  "message": "success",
  "request_id": "req_20260509_0014",
  "data": {
    "claim_id": "C001",
    "payment_status": "已支付",
    "payment_amount": 2400.00,
    "payment_reference": "PAY-20260509-001",
    "processed_at": "2026-05-09T13:00:00Z",
    "failure_reason": null
  }
}
```

---

## GET /api/claims/{claim_id}/notifications

### 响应（成功）

```json
{
  "code": 0,
  "message": "success",
  "request_id": "req_20260509_0015",
  "data": {
    "items": [
      {
        "notification_id": "N001",
        "channel": "短信",
        "status": "发送成功",
        "content_summary": "您的理赔案件C20260509-001已审核通过，支付金额2400.00元",
        "created_at": "2026-05-09T13:00:00Z",
        "sent_at": "2026-05-09T13:00:05Z"
      }
    ]
  }
}
```
