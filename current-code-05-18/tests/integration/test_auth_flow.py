"""集成测试 — 账户认证全链路

测试 Service + Repo 连通性：创建管理员 → 登录 → 创建员工 → 员工登录 → 改密码。
"""

import bcrypt

from backend.repo.impl import SQLAccountRepo
from backend.service.account import create_account
from backend.service.auth import login
from backend.types.account import (
    AccountWithHash,
    ChangePasswordRequest,
    CreateAccountRequest,
    LoginRequest,
)
from backend.types.enums import AccountRole, AccountStatus


class TestAuthFlow:
    def test_full_auth_lifecycle(self, session):
        """管理员创建 → 登录 → 创建员工 → 员工登录 → 员工改密码"""
        repo = SQLAccountRepo(session)

        # 1. 预置管理员
        repo.save(
            AccountWithHash(
                account_id="U_ADMIN",
                username="admin",
                display_name="系统管理员",
                role=AccountRole.MANAGER,
                status=AccountStatus.ENABLED,
                password_hash=bcrypt.hashpw(b"admin123", bcrypt.gensalt()).decode(),
            )
        )

        # 2. 管理员登录
        login_result = login(
            account_repo=repo,
            request=LoginRequest(username="admin", password="admin123"),
        )
        assert login_result.role == AccountRole.MANAGER
        assert login_result.account_id == "U_ADMIN"

        # 3. 管理员创建录入人员
        entry = create_account(
            account_repo=repo,
            request=CreateAccountRequest(
                username="entry01",
                display_name="王五",
                role=AccountRole.ENTRY_CLERK,
                password="pass123",
            ),
            created_by="U_ADMIN",
        )
        assert entry.role == AccountRole.ENTRY_CLERK
        assert entry.status == AccountStatus.ENABLED

        # 4. 录入人员登录
        entry_login = login(
            account_repo=repo,
            request=LoginRequest(username="entry01", password="pass123"),
        )
        assert entry_login.account_id == entry.account_id

        # 5. 员工自行修改密码
        repo_ref = SQLAccountRepo(session)
        from backend.service.auth import change_password

        change_password(
            account_repo=repo_ref,
            account_id=entry.account_id,
            request=ChangePasswordRequest(
                old_password="pass123", new_password="newPass456"
            ),
        )

        # 6. 验证新密码可用，旧密码不可用
        login(
            account_repo=SQLAccountRepo(session),
            request=LoginRequest(username="entry01", password="newPass456"),
        )

        from backend.service.auth import AuthError
        import pytest as pt

        with pt.raises(AuthError):
            login(
                account_repo=SQLAccountRepo(session),
                request=LoginRequest(username="entry01", password="pass123"),
            )
