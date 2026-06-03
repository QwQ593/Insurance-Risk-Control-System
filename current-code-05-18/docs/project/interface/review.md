# 审核接口

## GET /api/reviews/pending

### 请求

```
GET /api/reviews/pending?page=1&page_size=20&overall_level=高
```

### 响应（成功）

```json
{
  "code": 0,
  "message": "success",
  "request_id": "req_20260509_0020",
  "data": {
    "items": [
      {
        "claim_id": "C001",
        "claim_no": "C20260509-001",
        "applicant": {
          "applicant_id": "A001",
          "applicant_name": "张三"
        },
        "latest_submission": {
          "submission_id": "S001",
          "submission_no": 1,
          "created_at": "2026-05-09T10:00:00Z",
          "overall_score": 82.0,
          "overall_level": "高",
          "summary": "规则命中较多，且部分明细金额异常"
        },
        "process_status": "待审核",
        "review_priority": "优先复核",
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

## POST /api/reviews

### 请求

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

> 注意：`reviewer_id` 不由前端传入，后端从 session 获取。

### 响应（成功）

```json
{
  "code": 0,
  "message": "success",
  "request_id": "req_20260509_0021",
  "data": {
    "review": {
      "review_id": "R001",
      "claim_id": "C001",
      "submission_id": "S001",
      "reviewer": {
        "account_id": "U003",
        "display_name": "李四"
      },
      "review_result": "部分通过",
      "review_reason": "明细 L001 金额异常，缺少有效发票；其余通过",
      "review_time": "2026-05-09T11:00:00Z",
      "line_reviews": [
        {
          "line_id": "L001",
          "source_line_no": "200000123",
          "line_decision": "RJ",
          "reject_reason": "金额偏高且发票不完整",
          "evidence_note": "同类诊断均值 1600 元，本明细 3200 元"
        }
      ]
    },
    "claim_status": {
      "claim_id": "C001",
      "process_status": "已通过",
      "decision_summary": "全部通过",
      "payment_status": "不适用"
    }
  }
}
```

---

## GET /api/claims/{claim_id}/reviews

### 响应（成功）

```json
{
  "code": 0,
  "message": "success",
  "request_id": "req_20260509_0022",
  "data": {
    "items": [
      {
        "review_id": "R001",
        "claim_id": "C001",
        "submission_id": "S001",
        "reviewer": {
          "account_id": "U003",
          "display_name": "李四"
        },
        "review_result": "全部通过",
        "review_reason": "所有明细均通过",
        "review_time": "2026-05-09T11:00:00Z",
        "line_reviews": [
          {
            "line_id": "L001",
            "source_line_no": "200000123",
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
