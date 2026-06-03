"""Runtime 层 — 认证路由

POST /api/auth/login
POST /api/auth/logout
PUT  /api/auth/password
"""

from fastapi import APIRouter, Cookie, Depends
from pydantic import BaseModel
from sqlalchemy.orm import Session

from ..repo.impl import SQLAccountRepo
from ..service.auth import AuthError, change_password, login
from ..types.account import ChangePasswordRequest, LoginRequest
from . import session as session_store
from .deps import get_current_user, get_db
from .response import error, ok

router = APIRouter(prefix="/api/auth", tags=["认证"])


class LoginBody(BaseModel):
    username: str
    password: str


class ChangePasswordBody(BaseModel):
    old_password: str
    new_password: str


@router.post("/login")
def route_login(body: LoginBody, db: Session = Depends(get_db)):
    try:
        result = login(
            account_repo=SQLAccountRepo(db),
            request=LoginRequest(username=body.username, password=body.password),
        )
    except AuthError as e:
        return error(401, e.message, http_status=401)

    token = session_store.create(
        account_id=result.account_id,
        role=result.role.value,
        display_name=result.display_name,
    )

    data = {**result.model_dump(), "token": token}
    response = ok(data)
    response.set_cookie(
        key="session_token",
        value=token,
        httponly=True,
        max_age=365 * 24 * 3600 * 100,
        samesite="lax",
        path="/",
    )
    return response


@router.post("/logout")
def route_logout(
    session_token: str = Cookie(default=None),
):
    if session_token:
        session_store.destroy(session_token)
    return ok()


@router.put("/password")
def route_change_password(
    body: ChangePasswordBody,
    user: session_store.Session = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        change_password(
            account_repo=SQLAccountRepo(db),
            account_id=user.account_id,
            request=ChangePasswordRequest(
                old_password=body.old_password,
                new_password=body.new_password,
            ),
        )
    except AuthError as e:
        return error(422, e.message)
    return ok(message="密码已更新")
