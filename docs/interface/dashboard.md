# 看板接口

## GET /api/dashboard/summary

### 请求

```
GET /api/dashboard/summary?start_date=2026-01-01&end_date=2026-12-31
```

### 响应（成功）

```json
{
  "code": 0,
  "message": "success",
  "request_id": "req_20260509_0030",
  "data": {
    "total_claims": 128,
    "pending_review_claims": 23,
    "pending_resubmission_claims": 5,
    "high_risk_claims": 18,
    "paid_claims": 85,
    "payment_failed_claims": 2,
    "total_lines": 512,
    "high_risk_lines": 37,
    "first_reject_rate": 0.28,
    "approval_rate": 0.72,
    "terminated_rate": 0.05,
    "payment_success_rate": 0.98
  }
}
```

---

## GET /api/dashboard/process-status-distribution

### 请求

```
GET /api/dashboard/process-status-distribution?start_date=2026-01-01&end_date=2026-12-31
```

### 响应（成功）

```json
{
  "code": 0,
  "message": "success",
  "request_id": "req_20260509_0031",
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

---

## GET /api/dashboard/line-status-distribution

### 响应（成功）

```json
{
  "code": 0,
  "message": "success",
  "request_id": "req_20260509_0032",
  "data": {
    "items": [
      { "code": "AC", "label": "通过",  "count": 380, "ratio": 0.74 },
      { "code": "RJ", "label": "拒付",  "count": 82,  "ratio": 0.16 },
      { "code": "PD", "label": "处理中", "count": 30,  "ratio": 0.06 },
      { "code": "PV", "label": "处理中", "count": 20,  "ratio": 0.04 }
    ]
  }
}
```

---

## GET /api/dashboard/risk-level-distribution

### 响应（成功）

```json
{
  "code": 0,
  "message": "success",
  "request_id": "req_20260509_0033",
  "data": {
    "items": [
      { "code": "低", "label": "低风险", "count": 72, "ratio": 0.56 },
      { "code": "中", "label": "中风险", "count": 38, "ratio": 0.30 },
      { "code": "高", "label": "高风险", "count": 18, "ratio": 0.14 }
    ]
  }
}
```

---

## GET /api/dashboard/payment-status-distribution

### 响应（成功）

```json
{
  "code": 0,
  "message": "success",
  "request_id": "req_20260509_0034",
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
