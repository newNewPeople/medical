"""症状模块路由。"""

from django.urls import path

from apps.symptom.views import SymptomDetailView, SymptomSubmitView

urlpatterns = [
    path("submit/", SymptomSubmitView.as_view(), name="symptom-submit"),
    path("detail/", SymptomDetailView.as_view(), name="symptom-detail"),
]
