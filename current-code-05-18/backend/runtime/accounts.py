"""Runtime 层 — 账户管理路由（管理员专属）

GET    /api/admin/accounts
POST   /api/admin/accounts
DELETE /api/admin/accounts/{account_id}
PUT    /api/admin/accounts/{account_id}/status
PUT    /api/admin/accounts/{account_id}/password
"""

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel
from sqlalchemy.orm import Session

from ..repo.impl import SQLAccountRepo
from ..service.account import (
    AccountError,
    create_account,
    delete_account,
    find_accounts,
    reset_password,
    update_status,
)
from ..types.account import (
    CreateAccountRequest,
    ResetPasswordRequest,
    UpdateStatusRequest,
)
from ..types.enums import AccountRole, AccountStatus
from .deps import get_admin, get_db
from .response import error, ok

router = APIRouter(prefix="/api/admin/accounts", tags=["账户管理"])


class CreateBody(BaseModel):
    username: str
    display_name: str
    role: str
    password: str


class StatusBody(BaseModel):
    status: str


class PasswordBody(BaseModel):
    new_password: str


@router.get("")
def route_list(
    role: str | None = Query(default=None),
    status: str | None = Query(default=None),
    query: str | None = Query(default=None),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
    _admin=Depends(get_admin),
):
    try:
        role_enum = AccountRole(role) if role else None
    except ValueError:
        return error(400, f"无效的角色值: {role}")
    try:
        status_enum = AccountStatus(status) if status else None
    except ValueError:
        return error(400, f"无效的状态值: {status}")

    items, total = find_accounts(
        account_repo=SQLAccountRepo(db),
        role=role_enum,
        status=status_enum,
        query=query,
        page=page,
        page_size=page_size,
    )
    return ok(
        {
            "items": [item.model_dump() for item in items],
            "page": {
                "page": page,
                "page_size": page_size,
                "total": total,
                "total_pages": (total + page_size - 1) // page_size,
            },
        }
    )


@router.post("", status_code=201)
def route_create(
    body: CreateBody,
    admin=Depends(get_admin),
    db: Session = Depends(get_db),
):
    try:
        role_enum = AccountRole(body.role)
    except ValueError:
        return error(400, f"无效的角色值: {body.role}")

    try:
        result = create_account(
            account_repo=SQLAccountRepo(db),
            request=CreateAccountRequest(
                username=body.username,
                display_name=body.display_name,
                role=role_enum,
                password=body.password,
            ),
            created_by=admin.account_id,
        )
    except AccountError as e:
        return error(422, e.message)
    return ok(result.model_dump(), message="账户已创建")


@router.delete("/{account_id}")
def route_delete(
    account_id: str,
    admin=Depends(get_admin),
    db: Session = Depends(get_db),
):
    try:
        delete_account(
            account_repo=SQLAccountRepo(db),
            account_id=account_id,
            operator_id=admin.account_id,
        )
    except AccountError as e:
        return error(422, e.message)
    return ok(message="账户已删除")


@router.put("/{account_id}/status")
def route_update_status(
    account_id: str,
    body: StatusBody,
    admin=Depends(get_admin),
    db: Session = Depends(get_db),
):
    try:
        status_enum = AccountStatus(body.status)
    except ValueError:
        return error(400, f"无效的状态值: {body.status}")

    try:
        update_status(
            account_repo=SQLAccountRepo(db),
            account_id=account_id,
            request=UpdateStatusRequest(status=status_enum),
        )
    except AccountError as e:
        return error(422, e.message)
    return ok()


@router.put("/{account_id}/password")
def route_reset_password(
    account_id: str,
    body: PasswordBody,
    admin=Depends(get_admin),
    db: Session = Depends(get_db),
):
    try:
        reset_password(
            account_repo=SQLAccountRepo(db),
            account_id=account_id,
            request=ResetPasswordRequest(new_password=body.new_password),
        )
    except AccountError as e:
        return error(422, e.message)
    return ok(message="密码已重置")
