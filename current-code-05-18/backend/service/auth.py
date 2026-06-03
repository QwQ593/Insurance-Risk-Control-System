"""Service 层 — 认证服务

处理员工登录、登出和自行修改密码。
不涉及管理员对他人账户的操作（参见 service/account.py）。

依赖: Types, Repo
"""

from ..repo.interfaces import AccountRepo
from ..repo.password import hash_password, verify_password
from ..types.account import ChangePasswordRequest, LoginRequest, LoginResponse
from ..types.enums import AccountStatus


class AuthError(Exception):
    """认证操作中的业务异常。"""

    def __init__(self, message: str, code: str = "AUTH_ERROR"):
        self.message = message
        self.code = code
        super().__init__(message)


def login(
    account_repo: AccountRepo,
    *,
    request: LoginRequest,
) -> LoginResponse:
    """员工登录——校验用户名密码，返回账户信息供前端跳转。

    登录成功后由 Runtime 层创建 session。
    """
    record = account_repo.find_by_username(request.username)
    if record is None:
        raise AuthError("用户名或密码错误", code="INVALID_CREDENTIALS")

    if record.status != AccountStatus.ENABLED:
        raise AuthError("账户已被禁用", code="ACCOUNT_DISABLED")

    if not verify_password(request.password, record.password_hash):
        raise AuthError("用户名或密码错误", code="INVALID_CREDENTIALS")

    return LoginResponse(
        account_id=record.account_id,
        username=record.username,
        display_name=record.display_name,
        role=record.role,
        status=record.status,
    )


def change_password(
    account_repo: AccountRepo,
    *,
    account_id: str,
    request: ChangePasswordRequest,
) -> None:
    """当前登录账户修改自己的密码——需旧密码验证。"""
    account = account_repo.get(account_id)
    if account is None:
        raise AuthError("账户不存在", code="ACCOUNT_NOT_FOUND")

    record = account_repo.find_by_username(account.username)
    if record is None:
        raise AuthError("账户不存在", code="ACCOUNT_NOT_FOUND")

    if not verify_password(request.old_password, record.password_hash):
        raise AuthError("旧密码不正确", code="INVALID_OLD_PASSWORD")

    account_repo.update_password_hash(
        account_id,
        hash_password(request.new_password),
    )
