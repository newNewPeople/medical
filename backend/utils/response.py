"""统一响应格式封装。"""

from rest_framework.response import Response


def api_success(data=None, msg="ok", code=0, http_status=200):
    """成功响应。"""
    return Response(
        {
            "code": code,
            "msg": msg,
            "data": data or {},
        },
        status=http_status,
    )


def api_error(code=1000, msg="error", data=None, http_status=400):
    """失败响应。"""
    return Response(
        {
            "code": code,
            "msg": msg,
            "data": data or {},
        },
        status=http_status,
    )
