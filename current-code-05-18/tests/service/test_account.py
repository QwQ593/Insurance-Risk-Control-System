"""Service 层 — 账户管理服务单元测试。

覆盖：create_account（成功 / 重名 / 第二个管理员）、delete_account、
update_status、reset_password。
"""

from unittest.mock import Mock

import pytest

from backend.service.account import (
    AccountError,
    create_account,
    delete_account,
    reset_password,
    update_status,
)
from backend.types.account import (
    Account,
    AccountWithHash,
    CreateAccountRequest,
    ResetPasswordRequest,
    UpdateStatusRequest,
)
from backend.types.enums import AccountRole, AccountStatus


def _mock_account_repo(
    *,
    find_by_username_return=None,
    count_by_role_return: int = 0,
    get_return=None,
):
    """构造 AccountRepo mock。"""
    return Mock(
        get=Mock(return_value=get_return),
        find_by_username=Mock(return_value=find_by_username_return),
        save=Mock(
            side_effect=lambda record: Account(
                account_id=record.account_id,
                username=record.username,
                display_name=record.display_name,
                role=record.role,
                status=record.status,
            )
        ),
        delete=Mock(),
        update_password_hash=Mock(),
        update_status=Mock(),
        count_by_role=Mock(return_value=count_by_role_return),
    )


def _make_account(
    account_id: str = "U002",
    role: AccountRole = AccountRole.ENTRY_CLERK,
) -> Account:
    return Account(
        account_id=account_id,
        username="entry01",
        display_name="王五",
        role=role,
        status=AccountStatus.ENABLED,
    )


class TestCreateAccount:
    def test_create_success(self):
        repo = _mock_account_repo()

        result = create_account(
            account_repo=repo,
            request=CreateAccountRequest(
                username="entry01",
                display_name="王五",
                role=AccountRole.ENTRY_CLERK,
                password="pass123",
            ),
            created_by="U001",
        )

        assert result.username == "entry01"
        assert result.role == AccountRole.ENTRY_CLERK
        assert result.status == AccountStatus.ENABLED
        repo.save.assert_called_once()

    def test_duplicate_username(self):
        existing = AccountWithHash(
            account_id="U002",
            username="entry01",
            display_name="already_exists",
            role=AccountRole.ENTRY_CLERK,
            status=AccountStatus.ENABLED,
            password_hash="...",
        )
        repo = _mock_account_repo(find_by_username_return=existing)

        with pytest.raises(AccountError, match="已被占用"):
            create_account(
                account_repo=repo,
                request=CreateAccountRequest(
                    username="entry01",
                    display_name="王五",
                    role=AccountRole.ENTRY_CLERK,
                    password="pass123",
                ),
                created_by="U001",
            )

    def test_cannot_create_second_manager(self):
        repo = _mock_account_repo(count_by_role_return=1)

        with pytest.raises(AccountError, match="不允许创建第二个"):
            create_account(
                account_repo=repo,
                request=CreateAccountRequest(
                    username="admin2",
                    display_name="管理员二号",
                    role=AccountRole.MANAGER,
                    password="pass123",
                ),
                created_by="U001",
            )


class TestDeleteAccount:
    def test_delete_success(self):
        target = _make_account()
        repo = _mock_account_repo(get_return=target)

        delete_account(
            account_repo=repo,
            account_id="U002",
            operator_id="U001",
        )

        repo.delete.assert_called_once_with("U002")

    def test_cannot_delete_self(self):
        repo = _mock_account_repo()

        with pytest.raises(AccountError, match="不可删除当前登录的管理员"):
            delete_account(
                account_repo=repo,
                account_id="U001",
                operator_id="U001",
            )

    def test_cannot_delete_manager(self):
        target = _make_account(role=AccountRole.MANAGER)
        repo = _mock_account_repo(get_return=target)

        with pytest.raises(AccountError, match="不可删除管理员"):
            delete_account(
                account_repo=repo,
                account_id="U_MGR",
                operator_id="U_OTHER",
            )


class TestUpdateStatus:
    def test_disable_success(self):
        target = _make_account()
        repo = _mock_account_repo(get_return=target)

        update_status(
            account_repo=repo,
            account_id="U002",
            request=UpdateStatusRequest(status=AccountStatus.DISABLED),
        )

        repo.update_status.assert_called_once_with("U002", AccountStatus.DISABLED)

    def test_cannot_disable_manager(self):
        target = _make_account(role=AccountRole.MANAGER)
        repo = _mock_account_repo(get_return=target)

        with pytest.raises(AccountError, match="不可禁用管理员"):
            update_status(
                account_repo=repo,
                account_id="U_MGR",
                request=UpdateStatusRequest(status=AccountStatus.DISABLED),
            )


class TestResetPassword:
    def test_reset_success(self):
        target = _make_account()
        repo = _mock_account_repo(get_return=target)

        reset_password(
            account_repo=repo,
            account_id="U002",
            request=ResetPasswordRequest(new_password="newPass456"),
        )

        repo.update_password_hash.assert_called_once()

    def test_account_not_found(self):
        repo = _mock_account_repo(get_return=None)

        with pytest.raises(AccountError, match="不存在"):
            reset_password(
                account_repo=repo,
                account_id="NONEXISTENT",
                request=ResetPasswordRequest(new_password="newPass456"),
            )
