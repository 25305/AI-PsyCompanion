"""业务异常与统一错误码。

错误码约定:
  0      成功
  400xx  参数/请求错误
  401xx  认证错误
  403xx  权限错误
  404xx  资源不存在
  409xx  状态冲突
  413xx  上传问题
  500xx  服务器错误
"""


class BizError(Exception):
    def __init__(self, code: int, message: str, http_status: int = 400):
        self.code = code
        self.message = message
        self.http_status = http_status
        super().__init__(message)


def bad_request(msg: str = "请求参数错误") -> BizError:
    return BizError(40001, msg, 400)


def auth_failed(msg: str = "用户名或密码错误") -> BizError:
    return BizError(40101, msg, 401)


def token_invalid(msg: str = "登录凭证无效或已过期") -> BizError:
    return BizError(40102, msg, 401)


def logged_out() -> BizError:
    return BizError(40103, "登录已退出,请重新登录", 401)


def forbidden(msg: str = "没有权限执行该操作") -> BizError:
    return BizError(40301, msg, 403)


def not_found(msg: str = "资源不存在") -> BizError:
    return BizError(40401, msg, 404)


def conflict(msg: str = "资源已存在") -> BizError:
    return BizError(40901, msg, 409)


def file_too_large(max_mb: int) -> BizError:
    return BizError(41301, f"文件大小超过限制(最大 {max_mb}MB)", 413)


def unsupported_type(msg: str = "不支持的文件格式") -> BizError:
    return BizError(41501, msg, 415)


def server_error() -> BizError:
    return BizError(50001, "服务器内部错误", 500)
