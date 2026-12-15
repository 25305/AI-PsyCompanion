"""认证相关的请求与响应模型。"""

from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.user import UserOut


class RegisterRequest(BaseModel):
    """注册请求。"""

    model_config = ConfigDict(populate_by_name=True)

    username: str = Field(min_length=3, max_length=32, description="登录账号")
    password: str = Field(min_length=6, max_length=64, description="明文密码")
    nickname: Optional[str] = Field(default=None, max_length=64, description="昵称")
    email: Optional[str] = Field(default=None, max_length=128, description="邮箱")
    phone: Optional[str] = Field(default=None, max_length=32, description="手机号")
    role: Literal["student", "counselor"] = Field(default="student", description="注册角色")


class LoginRequest(BaseModel):
    """登录请求。"""

    model_config = ConfigDict(populate_by_name=True)

    username: str = Field(description="登录账号")
    password: str = Field(description="明文密码")


class TokenResponse(BaseModel):
    """登录成功返回的令牌与用户信息。"""

    model_config = ConfigDict(populate_by_name=True)

    token: str = Field(description="访问令牌")
    token_type: str = Field(default="Bearer", alias="tokenType", description="令牌类型")
    expires_in: int = Field(alias="expiresIn", description="有效期（秒）")
    user: UserOut = Field(description="当前用户信息")


class ChangePasswordRequest(BaseModel):
    """修改密码请求。"""

    model_config = ConfigDict(populate_by_name=True)

    old_password: str = Field(alias="oldPassword", min_length=6, max_length=64, description="原密码")
    new_password: str = Field(alias="newPassword", min_length=6, max_length=64, description="新密码")
