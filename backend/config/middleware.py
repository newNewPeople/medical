"""
自定义中间件
1) SimpleCorsMiddleware: 处理跨域响应头和 OPTIONS 预检
2) TokenAuthMiddleware: 对 /api/v1/ 接口执行 token 校验
3) RequestLogMiddleware: 记录请求日志和耗时
"""

import logging
import time

import jwt
from django.conf import settings
from django.http import JsonResponse
from django.utils.deprecation import MiddlewareMixin

logger = logging.getLogger("api")


class SimpleCorsMiddleware(MiddlewareMixin):
    """跨域处理中间件，允许配置的小程序域名访问。"""

    def process_request(self, request):
        if request.method == "OPTIONS":
            response = JsonResponse({"code": 0, "msg": "ok", "data": {}})
            return self._add_headers(request, response)
        return None

    def process_response(self, request, response):
        return self._add_headers(request, response)

    @staticmethod
    def _add_headers(request, response):
        origin = request.headers.get("Origin", "")
        if origin in settings.CORS_ALLOW_ORIGINS:
            response["Access-Control-Allow-Origin"] = origin
            response["Vary"] = "Origin"
        response["Access-Control-Allow-Credentials"] = "true"
        response["Access-Control-Allow-Methods"] = "GET,POST,PUT,PATCH,DELETE,OPTIONS"
        response[
            "Access-Control-Allow-Headers"
        ] = "Authorization,Content-Type,X-Client-Type,X-Request-Id"
        return response


class TokenAuthMiddleware(MiddlewareMixin):
    """为前台 API 强制执行 JWT 校验（登录等白名单除外）。"""

    API_PREFIX = "/api/v1/"
    WHITELIST_PREFIXES = (
        "/api/v1/auth/login/",
        "/api/v1/auth/refresh/",
        "/api/v1/knowledge/contents/",  # 科普列表允许游客访问
    )

    def process_request(self, request):
        path = request.path
        if not path.startswith(self.API_PREFIX):
            return None

        if any(path.startswith(prefix) for prefix in self.WHITELIST_PREFIXES):
            return None

        auth = request.headers.get("Authorization", "")
        if not auth.startswith("Bearer "):
            return JsonResponse(
                {"code": 2001, "msg": "token 失效", "data": {}},
                status=401,
            )

        token = auth.replace("Bearer ", "", 1).strip()
        try:
            claims = jwt.decode(
                token,
                settings.JWT_SECRET_KEY,
                algorithms=[settings.JWT_ALGORITHM],
            )
            request.jwt_claims = claims
        except jwt.PyJWTError:
            return JsonResponse(
                {"code": 2001, "msg": "token 失效", "data": {}},
                status=401,
            )
        return None


class RequestLogMiddleware(MiddlewareMixin):
    """记录接口访问与耗时，便于问题排查。"""

    def process_request(self, request):
        request._start_time = time.time()
        logger.info(
            "request_start method=%s path=%s ip=%s",
            request.method,
            request.path,
            request.META.get("REMOTE_ADDR", ""),
        )
        return None

    def process_response(self, request, response):
        start = getattr(request, "_start_time", time.time())
        cost_ms = int((time.time() - start) * 1000)
        logger.info(
            "request_end method=%s path=%s status=%s cost_ms=%s",
            request.method,
            request.path,
            response.status_code,
            cost_ms,
        )
        return response

    def process_exception(self, request, exception):
        logger.exception("request_exception path=%s error=%s", request.path, str(exception))
        return None
