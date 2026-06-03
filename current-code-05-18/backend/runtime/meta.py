"""Runtime 层 — 元数据路由

GET /api/meta/roles  返回系统可用角色列表
"""

from fastapi import APIRouter, Depends

from ..types.enums import AccountRole
from .deps import get_current_user
from .response import ok

router = APIRouter(prefix="/api/meta", tags=["元数据"])


@router.get("/roles")
def route_roles(_user=Depends(get_current_user)):
    roles = [
        {"value": role.value, "label": _role_label(role)}
        for role in AccountRole
    ]
    return ok(roles)


def _role_label(role: AccountRole) -> str:
    labels = {
        AccountRole.ENTRY_CLERK: "录入员",
        AccountRole.REVIEWER: "审核员",
        AccountRole.MANAGER: "管理员",
    }
    return labels.get(role, role.value)
