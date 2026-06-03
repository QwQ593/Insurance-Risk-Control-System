"""Repo 层 — SQLAccountRepo 集成测试。"""

import bcrypt

from backend.repo.impl import SQLAccountRepo
from backend.types.account import AccountWithHash
from backend.types.enums import AccountRole, AccountStatus


class TestSQLAccountRepo:
    def test_save_and_get(self, session):
        repo = SQLAccountRepo(session)
        record = AccountWithHash(
            account_id="U001",
            username="admin",
            display_name="管理员",
            role=AccountRole.MANAGER,
            status=AccountStatus.ENABLED,
            password_hash=bcrypt.hashpw(b"admin123", bcrypt.gensalt()).decode(),
        )
        saved = repo.save(record)
        assert saved.account_id == "U001"
        assert saved.username == "admin"

        fetched = repo.get("U001")
        assert fetched is not None
        assert fetched.username == "admin"
        assert fetched.role == AccountRole.MANAGER

    def test_find_by_username(self, session):
        repo = SQLAccountRepo(session)
        record = AccountWithHash(
            account_id="U001",
            username="entry01",
            display_name="王五",
            role=AccountRole.ENTRY_CLERK,
            status=AccountStatus.ENABLED,
            password_hash=bcrypt.hashpw(b"pass", bcrypt.gensalt()).decode(),
        )
        repo.save(record)

        found = repo.find_by_username("entry01")
        assert found is not None
        assert found.password_hash

    def test_find_with_filters(self, session):
        repo = SQLAccountRepo(session)
        for i in range(3):
            repo.save(
                AccountWithHash(
                    account_id=f"U{i:03d}",
                    username=f"user{i}",
                    display_name=f"用户{i}",
                    role=AccountRole.ENTRY_CLERK,
                    status=AccountStatus.ENABLED,
                    password_hash="...",
                )
            )
        repo.save(
            AccountWithHash(
                account_id="U_DIS",
                username="disabled_user",
                display_name="禁用用户",
                role=AccountRole.REVIEWER,
                status=AccountStatus.DISABLED,
                password_hash="...",
            )
        )

        items, total = repo.find()
        assert total == 4

        items, total = repo.find(status=AccountStatus.DISABLED)
        assert total == 1
        assert items[0].username == "disabled_user"

        items, total = repo.find(role=AccountRole.ENTRY_CLERK)
        assert total == 3

    def test_delete(self, session):
        repo = SQLAccountRepo(session)
        record = AccountWithHash(
            account_id="U_DEL",
            username="to_delete",
            display_name="待删除",
            role=AccountRole.ENTRY_CLERK,
            status=AccountStatus.ENABLED,
            password_hash="...",
        )
        repo.save(record)
        repo.delete("U_DEL")
        assert repo.get("U_DEL") is None

    def test_update_status(self, session):
        repo = SQLAccountRepo(session)
        record = AccountWithHash(
            account_id="U001",
            username="user1",
            display_name="用户1",
            role=AccountRole.ENTRY_CLERK,
            status=AccountStatus.ENABLED,
            password_hash="...",
        )
        repo.save(record)
        repo.update_status("U001", AccountStatus.DISABLED)

        fetched = repo.get("U001")
        assert fetched.status == AccountStatus.DISABLED

    def test_update_password_hash(self, session):
        repo = SQLAccountRepo(session)
        record = AccountWithHash(
            account_id="U001",
            username="user1",
            display_name="用户1",
            role=AccountRole.ENTRY_CLERK,
            status=AccountStatus.ENABLED,
            password_hash="old_hash",
        )
        repo.save(record)
        repo.update_password_hash("U001", "new_hash")

        found = repo.find_by_username("user1")
        assert found.password_hash == "new_hash"

    def test_count_by_role(self, session):
        repo = SQLAccountRepo(session)
        repo.save(
            AccountWithHash(
                account_id="U_MGR",
                username="admin",
                display_name="管理员",
                role=AccountRole.MANAGER,
                status=AccountStatus.ENABLED,
                password_hash="...",
            )
        )
        repo.save(
            AccountWithHash(
                account_id="U001",
                username="user1",
                display_name="用户1",
                role=AccountRole.ENTRY_CLERK,
                status=AccountStatus.ENABLED,
                password_hash="...",
            )
        )

        assert repo.count_by_role(AccountRole.MANAGER) == 1
        assert repo.count_by_role(AccountRole.ENTRY_CLERK) == 1

    def test_get_nonexistent_returns_none(self, session):
        """查询不存在的账户返回 None。"""
        repo = SQLAccountRepo(session)
        assert repo.get("nonexistent") is None

    def test_find_by_username_nonexistent_returns_none(self, session):
        """查询不存在的用户名返回 None。"""
        repo = SQLAccountRepo(session)
        assert repo.find_by_username("nonexistent") is None

    def test_count_by_role_empty_db_returns_zero(self, session):
        """空库中 count_by_role 返回 0。"""
        repo = SQLAccountRepo(session)
        assert repo.count_by_role(AccountRole.ENTRY_CLERK) == 0

    def test_update_status_nonexistent_is_noop(self, session):
        """更新不存在账户的状态不会抛出异常。"""
        repo = SQLAccountRepo(session)
        repo.update_status("nonexistent", AccountStatus.DISABLED)

    def test_update_password_hash_nonexistent_is_noop(self, session):
        """更新不存在账户的密码哈希不会抛出异常。"""
        repo = SQLAccountRepo(session)
        repo.update_password_hash("nonexistent", "some_hash")
