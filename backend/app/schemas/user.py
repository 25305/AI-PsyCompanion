"""用户相关的请求与响应模型。"""

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field


class UserCreate(BaseModel):
    """创建用户（管理端）。"""

    model_config = ConfigDict(populate_by_name=True)

    username: str = Field(min_length=3, max_length=32, description="登录账号")
    password: str = Field(min_length=6, max_length=64, description="明文密码")
    nickname: Optional[str] = Field(default=None, max_length=64, description="昵称")
    email: Optional[str] = Field(default=None, max_length=128, description="邮箱")
    phone: Optional[str] = Field(default=None, max_length=32, description="手机号")
    role: str = Field(default="student", description="角色：admin/counselor/student")
    avatar: Optional[str] = Field(default=None, max_length=255, description="头像地址")
    gender: int = Field(default=0, description="性别：0 未知 / 1 男 / 2 女")
    age: Optional[int] = Field(default=None, ge=0, le=150, description="年龄")
    status: int = Field(default=1, description="状态：1 正常 / 0 禁用")


class UserUpdate(BaseModel):
    """更新用户（管理端，字段全部可选）。"""

    model_config = ConfigDict(populate_by_name=True)

    nickname: Optional[str] = Field(default=None, max_length=64, description="昵称")
    email: Optional[str] = Field(default=None, max_length=128, description="邮箱")
    phone: Optional[str] = Field(default=None, max_length=32, description="手机号")
    role: Optional[str] = Field(default=None, description="角色")
    avatar: Optional[str] = Field(default=None, max_length=255, description="头像地址")
    gender: Optional[int] = Field(default=None, description="性别")
    age: Optional[int] = Field(default=None, ge=0, le=150, description="年龄")
    status: Optional[int] = Field(default=None, description="状态")
    password: Optional[str] = Field(default=None, min_length=6, max_length=64, description="新密码")


class UserProfileUpdate(BaseModel):
    """用户自助修改资料。"""

    model_config = ConfigDict(populate_by_name=True)

    nickname: Optional[str] = Field(default=None, max_length=64, description="昵称")
    avatar: Optional[str] = Field(default=None, max_length=255, description="头像地址")
    gender: Optional[int] = Field(default=None, description="性别：0 未知 / 1 男 / 2 女")
    age: Optional[int] = Field(default=None, ge=0, le=150, description="年龄")


class UserOut(BaseModel):
    """用户信息输出。"""

    model_config = ConfigDict(from_attributes=True, populate_by_name=True)

    id: int
    username: str
    nickname: str
    email: Optional[str] = None
    phone: Optional[str] = None
    role: str
    avatar: Optional[str] = None
    gender: int = 0
    age: Optional[int] = None
    status: int = 1
    last_login_at: Optional[datetime] = Field(default=None, alias="lastLoginAt")
    created_at: Optional[datetime] = Field(default=None, alias="createdAt")


class CounselorCreate(BaseModel):
    """创建咨询师档案。"""

    model_config = ConfigDict(populate_by_name=True)

    user_id: int = Field(alias="userId", description="关联用户 ID")
    real_name: str = Field(alias="realName", max_length=64, description="真实姓名")
    title: Optional[str] = Field(default=None, max_length=64, description="职称")
    specialty: Optional[str] = Field(default=None, max_length=255, description="擅长领域")
    introduction: Optional[str] = Field(default=None, description="个人简介")
    avatar: Optional[str] = Field(default=None, max_length=255, description="头像地址")
    available_time: Optional[str] = Field(
        default=None, alias="availableTime", max_length=255, description="可预约时间"
    )
    status: int = Field(default=1, description="状态：1 可预约 / 0 停用")


class CounselorUpdate(BaseModel):
    """更新咨询师档案（字段全部可选）。"""

    model_config = ConfigDict(populate_by_name=True)

    real_name: Optional[str] = Field(default=None, alias="realName", max_length=64)
    title: Optional[str] = Field(default=None, max_length=64, description="职称")
    specialty: Optional[str] = Field(default=None, max_length=255, description="擅长领域")
    introduction: Optional[str] = Field(default=None, description="个人简介")
    avatar: Optional[str] = Field(default=None, max_length=255, description="头像地址")
    available_time: Optional[str] = Field(
        default=None, alias="availableTime", max_length=255, description="可预约时间"
    )
    status: Optional[int] = Field(default=None, description="状态")


class CounselorOut(BaseModel):
    """咨询师档案输出。"""

    model_config = ConfigDict(from_attributes=True, populate_by_name=True)

    id: int
    user_id: int = Field(alias="userId")
    real_name: str = Field(alias="realName")
    title: Optional[str] = None
    specialty: Optional[str] = None
    introduction: Optional[str] = None
    avatar: Optional[str] = None
    available_time: Optional[str] = Field(default=None, alias="availableTime")
    status: int = 1
