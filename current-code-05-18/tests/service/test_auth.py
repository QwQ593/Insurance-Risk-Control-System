"""Service 层 — 认证服务单元测试。

覆盖：login（成功 / 密码错误 / 账户禁用 / 用户名不存在）、change_password。
"""

from unittest.mock import Mock

import bcrypt
import pytest

from backend.service.auth import AuthError, change_password, login
from backend.types.account import (
    Account,
    AccountWithHash,
    ChangePasswordRequest,
    LoginRequest,
)
from backend.types.enums import AccountRole, AccountStatus


def _make_account(
    username: str = "entry01",
    role: AccountRole = AccountRole.ENTRY_CLERK,
    status: AccountStatus = AccountStatus.ENABLED,
    password: str = "pass123",
) -> tuple[Account, AccountWithHash]:
    """构建测试用 Account 和含密码哈希的 AccountWithHash。"""
    account = Account(
        account_id="U001",
        username=username,
        display_name="王五",
        role=role,
        status=status,
    )
    record = AccountWithHash(
        account_id="U001",
        username=username,
        display_name="王五",
        role=role,
        status=status,
        password_hash=bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode(),
    )
    return account, record


def _mock_account_repo(*, find_by_username_return=None, get_return=None):
    """构造 AccountRepo mock。"""
    return Mock(
        get=Mock(return_value=get_return),
        find_by_username=Mock(return_value=find_by_username_return),
        update_password_hash=Mock(),
    )


class TestLogin:
    def test_login_success(self):
        account, record = _make_account()
        repo = _mock_account_repo(find_by_username_return=record)

        result = login(
            account_repo=repo,
            request=LoginRequest(username="entry01", password="pass123"),
        )

        assert result.account_id == "U001"
        assert result.display_name == "王五"
        assert result.role == AccountRole.ENTRY_CLERK

    def test_login_wrong_password(self):
        _, record = _make_account(password="correct")
        repo = _mock_account_repo(find_by_username_return=record)

        with pytest.raises(AuthError, match="用户名或密码错误"):
            login(
                account_repo=repo,
                request=LoginRequest(username="entry01", password="wrong_pass"),
            )

    def test_login_disabled_account(self):
        _, record = _make_account(status=AccountStatus.DISABLED)
        repo = _mock_account_repo(find_by_username_return=record)

        with pytest.raises(AuthError, match="账户已被禁用"):
            login(
                account_repo=repo,
                request=LoginRequest(username="entry01", password="pass123"),
            )

    def test_login_nonexistent_user(self):
        repo = _mock_account_repo(find_by_username_return=None)

        with pytest.raises(AuthError, match="用户名或密码错误"):
            login(
                account_repo=repo,
                request=LoginRequest(username="ghost", password="pass123"),
            )


class TestChangePassword:
    def test_change_password_success(self):
        account, record = _make_account()
        repo = _mock_account_repo(find_by_username_return=record, get_return=account)

        change_password(
            account_repo=repo,
            account_id="U001",
            request=ChangePasswordRequest(
                old_password="pass123", new_password="newPass456"
            ),
        )

        repo.update_password_hash.assert_called_once()

    def test_change_password_wrong_old_password(self):
        account, record = _make_account(password="correct")
        repo = _mock_account_repo(find_by_username_return=record, get_return=account)

        with pytest.raises(AuthError, match="旧密码不正确"):
            change_password(
                account_repo=repo,
                account_id="U001",
                request=ChangePasswordRequest(
                    old_password="wrong_old", new_password="newPass456"
                ),
            )
