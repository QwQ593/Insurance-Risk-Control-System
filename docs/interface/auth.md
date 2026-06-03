# 认证接口

## POST /api/auth/login

### 请求

```json
{
  "username": "reviewer01",
  "password": "pass1234"
}
```

### 响应（成功）

```json
{
  "code": 0,
  "message": "success",
  "request_id": "req_20260509_0001",
  "data": {
    "account_id": "U003",
    "username": "reviewer01",
    "display_name": "李四",
    "role": "reviewer",
    "status": "启用"
  }
}
```

> 前端根据 `data.role` 直接跳转：`entry_clerk` → 案件列表、`reviewer` → 待审核列表、`manager` → 管理看板。无需额外调用 `/me` 接口。

### 响应（失败）

```json
{
  "code": 401,
  "message": "用户名或密码错误",
  "request_id": "req_20260509_0002",
  "data": null
}
```

---

## POST /api/auth/logout

### 请求

（无请求体，携带当前 session 即可）

### 响应（成功）

```json
{
  "code": 0,
  "message": "success",
  "request_id": "req_20260509_0003",
  "data": null
}
```

---

## PUT /api/auth/password

> 当前登录账户修改自己的密码，需提供旧密码。

### 请求

```json
{
  "old_password": "pass1234",
  "new_password": "newPass5678"
}
```

### 响应（成功）

```json
{
  "code": 0,
  "message": "密码已更新",
  "request_id": "req_20260509_0004",
  "data": null
}
```

### 响应（失败）

```json
{
  "code": 422,
  "message": "旧密码不正确",
  "request_id": "req_20260509_0005",
  "data": null
}
```
