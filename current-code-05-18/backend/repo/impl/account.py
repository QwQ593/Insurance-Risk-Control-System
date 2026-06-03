"""Repo 实现 — 账户数据访问（SQLAlchemy）"""

from sqlalchemy import func, select, update
from sqlalchemy.orm import Session

from ...types.account import Account, AccountWithHash
from ...types.enums import AccountRole, AccountStatus
from .. import models as m
from ._convert import account_from_row, account_with_hash_from_row


class SQLAccountRepo:
    def __init__(self, session: Session) -> None:
        super().__init__()
        self._s = session

    def get(self, account_id: str) -> Account | None:
        row = self._s.get(m.AccountModel, account_id)
        return account_from_row(row) if row else None

    def find_by_username(self, username: str) -> AccountWithHash | None:
        row = self._s.execute(
            select(m.AccountModel).where(m.AccountModel.username == username)
        ).scalar_one_or_none()
        return account_with_hash_from_row(row) if row else None

    def find(
        self,
        *,
        role: AccountRole | None = None,
        status: AccountStatus | None = None,
        query: str | None = None,
        page: int = 1,
        page_size: int = 20,
    ) -> tuple[list[Account], int]:
        stmt = select(m.AccountModel)
        if role is not None:
            stmt = stmt.where(m.AccountModel.role == role.value)
        if status is not None:
            stmt = stmt.where(m.AccountModel.status == status.value)
        if query:
            pattern = f"%{query}%"
            stmt = stmt.where(
                (m.AccountModel.username.like(pattern))
                | (m.AccountModel.display_name.like(pattern))
            )

        total = self._s.execute(
            select(func.count()).select_from(stmt.subquery())
        ).scalar_one()

        rows = (
            self._s.execute(stmt.offset((page - 1) * page_size).limit(page_size))
            .scalars()
            .all()
        )

        return [account_from_row(r) for r in rows], total

    def save(self, account: AccountWithHash) -> Account:
        row = m.AccountModel(
            id=account.account_id,
            username=account.username,
            password_hash=account.password_hash,
            display_name=account.display_name,
            role=account.role.value,
            status=account.status.value,
            created_by=account.created_by,
        )
        self._s.merge(row)
        self._s.flush()
        return account_from_row(row)

    def delete(self, account_id: str) -> None:
        self._s.execute(
            update(m.ClaimModel)
            .where(m.ClaimModel.created_by == account_id)
            .values(created_by=None)
        )
        self._s.execute(
            update(m.SubmissionModel)
            .where(m.SubmissionModel.created_by == account_id)
            .values(created_by=None)
        )
        row = self._s.get(m.AccountModel, account_id)
        if row:
            self._s.delete(row)
            self._s.flush()

    def update_password_hash(self, account_id: str, password_hash: str) -> None:
        row = self._s.get(m.AccountModel, account_id)
        if row:
            row.password_hash = password_hash
            self._s.flush()

    def update_status(self, account_id: str, status: AccountStatus) -> None:
        row = self._s.get(m.AccountModel, account_id)
        if row:
            row.status = status.value
            self._s.flush()

    def count_by_role(self, role: AccountRole) -> int:
        return self._s.execute(
            select(func.count()).select_from(
                select(m.AccountModel)
                .where(m.AccountModel.role == role.value)
                .subquery()
            )
        ).scalar_one()
