"""Service 层 — 账户管理服务

处理管理员对账户的创建、删除、启用/禁用和密码重置。
不涉及登录和自改密码（参见 service/auth.py）。

依赖: Types, Repo
"""

from ..config.utils import generate_id
from ..repo.interfaces import AccountRepo
from ..repo.password import hash_password
from ..types.account import (
    Account,
    AccountWithHash,
    CreateAccountRequest,
    ResetPasswordRequest,
    UpdateStatusRequest,
)
from ..types.enums import AccountRole, AccountStatus


class AccountError(Exception):
    """账户管理操作中的业务异常。"""

    def __init__(self, message: str, code: str = "ACCOUNT_ERROR"):
        self.message = message
        self.code = code
        super().__init__(message)


def create_account(
    account_repo: AccountRepo,
    *,
    request: CreateAccountRequest,
    created_by: str,
) -> Account:
    """管理员创建新账户。

    角色在创建时确定且不可变更。系统中仅允许存在一个管理员。
    """
    existing = account_repo.find_by_username(request.username)
    if existing is not None:
        raise AccountError(f"用户名 {request.username} 已被占用", code="USERNAME_TAKEN")

    if request.role == AccountRole.MANAGER:
        manager_count = account_repo.count_by_role(AccountRole.MANAGER)
        if manager_count > 0:
            raise AccountError(
                "系统中已存在管理员账户，不允许创建第二个",
                code="MANAGER_ALREADY_EXISTS",
            )

    record = AccountWithHash(
        account_id=generate_id("U"),
        username=request.username,
        display_name=request.display_name,
        role=request.role,
        status=AccountStatus.ENABLED,
        password_hash=hash_password(request.password),
    )
    return account_repo.save(record)


def delete_account(
    account_repo: AccountRepo,
    *,
    account_id: str,
    operator_id: str,
) -> None:
    """管理员删除指定账户。

    管理员自身不可被删除，系统中唯一的管理员也不可被删除。
    """
    if account_id == operator_id:
        raise AccountError("不可删除当前登录的管理员账户", code="CANNOT_DELETE_SELF")

    target = account_repo.get(account_id)
    if target is None:
        raise AccountError(f"账户 {account_id} 不存在", code="ACCOUNT_NOT_FOUND")

    if target.role == AccountRole.MANAGER:
        raise AccountError("不可删除管理员账户", code="CANNOT_DELETE_MANAGER")

    account_repo.delete(account_id)


def reset_password(
    account_repo: AccountRepo,
    *,
    account_id: str,
    request: ResetPasswordRequest,
) -> None:
    """管理员为指定账户重置密码（无需旧密码）。"""
    target = account_repo.get(account_id)
    if target is None:
        raise AccountError(f"账户 {account_id} 不存在", code="ACCOUNT_NOT_FOUND")

    account_repo.update_password_hash(account_id, hash_password(request.new_password))


def update_status(
    account_repo: AccountRepo,
    *,
    account_id: str,
    request: UpdateStatusRequest,
) -> None:
    """管理员切换账户的启用/禁用状态。

    管理员自身不可被禁用。
    """
    target = account_repo.get(account_id)
    if target is None:
        raise AccountError(f"账户 {account_id} 不存在", code="ACCOUNT_NOT_FOUND")

    if target.role == AccountRole.MANAGER and request.status == AccountStatus.DISABLED:
        raise AccountError("不可禁用管理员账户", code="CANNOT_DISABLE_MANAGER")

    account_repo.update_status(account_id, request.status)


def find_accounts(
    account_repo: AccountRepo,
    *,
    role: AccountRole | None = None,
    status: AccountStatus | None = None,
    query: str | None = None,
    page: int = 1,
    page_size: int = 20,
) -> tuple[list[Account], int]:
    """分页查询账户列表。"""
    return account_repo.find(
        role=role,
        status=status,
        query=query,
        page=page,
        page_size=page_size,
    )
