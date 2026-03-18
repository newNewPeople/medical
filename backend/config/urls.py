"""全局路由分发。"""

from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path("django-admin/", admin.site.urls),
    # 前台 API
    path("api/v1/symptom/", include("apps.symptom.urls")),
    # 后台 API（示例，可继续拆分到各 app）
    path("admin-api/v1/symptom/", include("apps.symptom.urls")),
]
