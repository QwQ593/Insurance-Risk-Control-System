# 账户管理接口

> 仅管理员可访问。系统中有且仅有一个管理员账户。

## GET /api/admin/accounts

### 请求

```
GET /api/admin/accounts?page=1&page_size=20&role=entry_clerk&status=启用
```

### 响应（成功）

```json
{
  "code": 0,
  "message": "success",
  "request_id": "req_20260509_0040",
  "data": {
    "items": [
      {
        "account_id": "U001",
        "username": "entry01",
        "display_name": "王五",
        "role": "entry_clerk",
        "role_label": "理赔录入人员",
        "status": "启用",
        "created_at": "2026-04-01T09:00:00Z"
      },
      {
        "account_id": "U003",
        "username": "reviewer01",
        "display_name": "李四",
        "role": "reviewer",
        "role_label": "审核人员",
        "status": "启用",
        "created_at": "2026-04-01T09:00:00Z"
      }
    ],
    "page": {
      "page": 1,
      "page_size": 20,
      "total": 2,
      "total_pages": 1
    }
  }
}
```

---

## POST /api/admin/accounts

> 创建新账户。角色在创建后不可变更。不允许创建第二个管理员。

### 请求

```json
{
  "username": "entry02",
  "display_name": "赵六",
  "role": "entry_clerk",
  "password": "passPass12"
}
```

### 响应（成功）

```json
{
  "code": 0,
  "message": "success",
  "request_id": "req_20260509_0041",
  "data": {
    "account_id": "U004",
    "username": "entry02",
    "display_name": "赵六",
    "role": "entry_clerk",
    "status": "启用",
    "created_at": "2026-05-09T10:00:00Z"
  }
}
```

### 响应（失败 — 试图创建第二个管理员）

```json
{
  "code": 422,
  "message": "系统中已存在管理员账户，不允许创建第二个",
  "request_id": "req_20260509_0042",
  "data": null
}
```

---

## PUT /api/admin/accounts/{account_id}/status

> 切换账户的启用/禁用状态。管理员自身不可被禁用。

### 请求

```json
{
  "status": "禁用"
}
```

### 响应（成功）

```json
{
  "code": 0,
  "message": "success",
  "request_id": "req_20260509_0043",
  "data": null
}
```

---

## PUT /api/admin/accounts/{account_id}/password

> 管理员为指定账户重置密码（无需旧密码）。

### 请求

```json
{
  "new_password": "resetPass99"
}
```

### 响应（成功）

```json
{
  "code": 0,
  "message": "密码已重置",
  "request_id": "req_20260509_0044",
  "data": null
}
```

---

## DELETE /api/admin/accounts/{account_id}

> 删除指定账户。管理员自身不可被删除。被删除账户的 `created_by` 引用将被置空。

### 请求

（无请求体，路径携带 `account_id` 即可）

### 响应（成功）

```json
{
  "code": 0,
  "message": "账户已删除",
  "request_id": "req_20260509_0045",
  "data": null
}
```

### 响应（失败 — 试图删除管理员自身）

```json
{
  "code": 422,
  "message": "不可删除管理员账户",
  "request_id": "req_20260509_0046",
  "data": null
}
```
