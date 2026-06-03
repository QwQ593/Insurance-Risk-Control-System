# 账户领域 (Account)

> 数据域：员工账户、登录认证、角色管理。**全部新建，现有代码中不存在。**

## 1. Types 层

### 新建 `backend/types/account.py`

```python
from pydantic import BaseModel, Field
from .enums import AccountRole, AccountStatus

class Account(BaseModel):
    """员工账户——系统登录与身份认证的主体。"""
    account_id: str
    username: str
    display_name: str
    role: AccountRole
    status: AccountStatus

class LoginRequest(BaseModel):
    """登录请求。"""
    username: str
    password: str

class LoginResponse(BaseModel):
    """登录成功响应——包含角色，前端据此直接跳转。"""
    account_id: str
    username: str
    display_name: str
    role: AccountRole
    status: AccountStatus

class CreateAccountRequest(BaseModel):
    """管理员创建新账户。"""
    username: str
    display_name: str
    role: AccountRole
    password: str

class ChangePasswordRequest(BaseModel):
    """员工自行修改密码。"""
    old_password: str
    new_password: str

class ResetPasswordRequest(BaseModel):
    """管理员重置他人密码。"""
    new_password: str

class UpdateStatusRequest(BaseModel):
    """切换账户启用/禁用状态。"""
    status: AccountStatus
```

### 新建枚举（追加到 `backend/types/enums.py`）

```python
class AccountRole(StrEnum):
    ENTRY_CLERK = "entry_clerk"
    REVIEWER = "reviewer"
    MANAGER = "manager"

class AccountStatus(StrEnum):
    ENABLED = "启用"
    DISABLED = "禁用"
```

## 2. Repo 层

### 新建 `AccountRepo` Protocol（追加到 `backend/repo/interfaces.py`）

需要的方法：

| 方法 | 用途 |
|------|------|
| `get(id) -> Account` | 按主键查询 |
| `find_by_username(username) -> Account` | 登录时按用户名查找（含密码哈希） |
| `find(page, page_size, filters) -> (list[Account], int)` | 分页查询，支持按角色/状态筛选 |
| `save(account) -> Account` | 创建或更新 |
| `delete(id) -> None` | 删除账户 |
| `update_password_hash(id, hash) -> None` | 更新密码哈希 |
| `update_status(id, status) -> None` | 切换启用/禁用 |
| `count_by_role(role) -> int` | 按角色计数（用于确保管理员唯一） |

### 内部实现约束

- 密码哈希使用 bcrypt，存储 `password_hash` 字段（不存明文）
- `username` 唯一索引
- `delete` 操作前需将外键引用置空

## 3. Service 层

### 认证服务 `backend/service/auth.py`

```
login(username, password) -> LoginResponse
    ├── 从 repo 按 username 查 Account + password_hash
    ├── bcrypt.verify(password, password_hash)
    ├── 校验 status == ENABLED
    ├── 创建 session
    └── 返回 LoginResponse（含 role）

logout(session_id) -> None
    └── 销毁 session

change_password(account_id, old_password, new_password) -> None
    ├── bcrypt.verify(old_password, current_hash)
    └── bcrypt.hash(new_password) → 写入
```

### 账户管理服务 `backend/service/account.py`

```
create_account(creator_id, username, display_name, role, password) -> Account
    ├── 校验 username 唯一
    ├── 校验不允许创建第二个 manager（count_by_role(MANAGER) == 0）
    ├── bcrypt.hash(password)
    └── 写入，created_by = creator_id

delete_account(account_id) -> None
    ├── 校验目标不是唯一的 manager
    ├── 校验目标不是操作用户自身
    ├── 将外键引用置空（claims.created_by 等）
    └── 删除记录

reset_password(account_id, new_password) -> None
    └── bcrypt.hash(new_password) → 写入

update_status(account_id, status) -> None
    ├── 校验目标不是唯一的 manager（不可禁用管理员）
    └── 写入新状态
```

## 4. Runtime 层

### 路由文件 `backend/runtime/auth.py`

| 路由 | 方法 | 对应 Service |
|------|------|-------------|
| `/api/auth/login` | POST | `login()` |
| `/api/auth/logout` | POST | `logout()` |
| `/api/auth/password` | PUT | `change_password()` |
| `/api/admin/accounts` | GET | `find_accounts()` |
| `/api/admin/accounts` | POST | `create_account()` |
| `/api/admin/accounts/{id}` | DELETE | `delete_account()` |
| `/api/admin/accounts/{id}/password` | PUT | `reset_password()` |
| `/api/admin/accounts/{id}/status` | PUT | `update_status()` |

### Session 中间件

- 从请求 Cookie/Header 提取 session_id
- 查 session store 获取当前 account_id 和 role
- 注入到请求上下文（供下层 Service 通过参数获取，不依赖全局变量）
- `/api/admin/*` 路由需校验 `role == MANAGER`

## 5. 关键不变量

1. **管理员唯一**：任何时候 `count(role=MANAGER) == 1`
2. **管理员不可自毁**：管理员自身不可被删除、不可被禁用
3. **角色不可变**：`Account.role` 创建后不可修改
4. **密码不落地**：任何环节不存储明文密码，不将 `password_hash` 返回给前端
5. **Session 即身份**：前端不传 `operator_id`，后端从 session 获取

## 6. 差异清单

| 项目 | 状态 | 说明 |
|------|------|------|
| `backend/types/account.py` | 🆕 新建 | Account 相关所有 Pydantic 类型 |
| `backend/types/enums.py` | 📝 追加 | AccountRole、AccountStatus 枚举 |
| `backend/repo/interfaces.py` | 📝 追加 | AccountRepo Protocol |
| `backend/service/auth.py` | 🆕 新建 | 登录/登出/自改密码 |
| `backend/service/account.py` | 🆕 新建 | 管理员账户 CRUD |
| `backend/runtime/auth.py` | 🆕 新建 | 认证与账户管理路由 |
| `backend/runtime/session.py` | 🆕 新建 | Session 中间件 |
