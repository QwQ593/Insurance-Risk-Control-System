"""Types 层 - 账户类型

定义 Account：员工账户，包含登录凭据、角色和状态。
系统中有且仅有一个管理员账户，角色在创建时确定且不可变更。

依赖: enums
"""

from pydantic import BaseModel, Field, model_validator

from .enums import AccountRole, AccountStatus


class Account(BaseModel):
    """员工账户——系统登录与身份认证的主体。

    角色在创建时确定，后续不可变更。
    """

    account_id: str = Field(description="账户唯一标识")
    username: str = Field(description="登录账号名，唯一")
    display_name: str = Field(description="员工显示姓名")
    role: AccountRole = Field(description="角色")
    status: AccountStatus = Field(description="账户状态")


class AccountWithHash(Account):
    """含密码哈希的完整账户记录——仅 Repo 层内部使用，不对外暴露。"""

    password_hash: str = Field(description="bcrypt 密码哈希")
    created_by: str | None = Field(default=None, description="创建者 account_id")


class LoginRequest(BaseModel):
    """登录请求。"""

    username: str = Field(description="登录账号", min_length=1)
    password: str = Field(description="密码", min_length=1)


class LoginResponse(BaseModel):
    """登录成功响应——含角色，前端据此直接跳转。"""

    account_id: str = Field(description="账户标识")
    username: str = Field(description="登录账号")
    display_name: str = Field(description="显示姓名")
    role: AccountRole = Field(description="角色")
    status: AccountStatus = Field(description="状态")


class CreateAccountRequest(BaseModel):
    """管理员创建新账户。"""

    username: str = Field(description="登录账号名", min_length=1)
    display_name: str = Field(description="显示姓名")
    role: AccountRole = Field(description="角色，创建后不可变更")
    password: str = Field(description="初始密码", min_length=6)


class ChangePasswordRequest(BaseModel):
    """员工自行修改密码。"""

    old_password: str = Field(description="旧密码", min_length=1)
    new_password: str = Field(description="新密码", min_length=6)

    @model_validator(mode="after")
    def _check_different(self) -> "ChangePasswordRequest":
        if self.old_password == self.new_password:
            raise ValueError("新密码不能与旧密码相同")
        return self


class ResetPasswordRequest(BaseModel):
    """管理员重置他人密码。"""

    new_password: str = Field(description="新密码", min_length=6)


class UpdateStatusRequest(BaseModel):
    """切换账户启用/禁用状态。"""

    status: AccountStatus = Field(description="目标状态")
