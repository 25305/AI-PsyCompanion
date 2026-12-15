"""通用请求/响应模型。"""

from typing import Any, List

from pydantic import BaseModel, ConfigDict, Field


class PageQuery(BaseModel):
    """分页查询参数。"""

    model_config = ConfigDict(populate_by_name=True)

    page: int = Field(default=1, ge=1, description="页码，从 1 开始")
    page_size: int = Field(default=10, ge=1, le=100, alias="pageSize", description="每页条数")


class PageResult(BaseModel):
    """分页结果。"""

    model_config = ConfigDict(populate_by_name=True)

    # 字段名固定为 list（与前端分页结构一致），注解使用 typing.List 避免与内置 list 冲突
    list: List[Any] = Field(default_factory=list, description="当前页数据")
    total: int = Field(default=0, description="总条数")
    page: int = Field(default=1, description="页码，从 1 开始")
    page_size: int = Field(default=10, alias="pageSize", description="每页条数")


class ApiResponse(BaseModel):
    """统一响应体。"""

    code: int = Field(default=0, description="业务状态码，0 表示成功")
    message: str = Field(default="success", description="提示信息")
    data: Any = Field(default=None, description="业务数据")
