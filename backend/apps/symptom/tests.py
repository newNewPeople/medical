"""
症状提交接口单元测试
覆盖场景：
1) 正常提交
2) 空参数
3) 评分越界
4) 重复提交
"""

from datetime import date

import jwt
from django.conf import settings
from django.test import TestCase
from rest_framework.test import APIClient

from apps.core.models import SymptomEvaluation, User


class SymptomSubmitApiTests(TestCase):
    """/api/v1/symptom/submit/ 测试集。"""

    def setUp(self):
        self.client = APIClient()
        self.user = User.objects.create(
            username="patient_a",
            phone="13800000001",
            role=User.ROLE_PATIENT,
            is_active=True,
        )
        self.url = "/api/v1/symptom/submit/"
        self.token = self._build_token(self.user.id)
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {self.token}")

    @staticmethod
    def _build_token(user_id):
        payload = {"user_id": user_id}
        return jwt.encode(
            payload,
            settings.JWT_SECRET_KEY,
            algorithm=settings.JWT_ALGORITHM,
        )

    @staticmethod
    def _valid_symptom_list():
        return {
            "taste_change": 3,
            "nausea": 2,
            "loss_of_appetite": 4,
            "diarrhea": 1,
            "oral_mucositis": 2,
            "weight_loss": 3,
        }

    def test_submit_success(self):
        payload = {
            "user_id": self.user.id,
            "record_date": str(date.today()),
            "symptom_list": self._valid_symptom_list(),
        }
        resp = self.client.post(self.url, payload, format="json")

        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.data["code"], 0)
        self.assertEqual(resp.data["msg"], "提交成功")
        self.assertEqual(SymptomEvaluation.objects.count(), 1)

    def test_submit_empty_params(self):
        resp = self.client.post(self.url, {}, format="json")
        self.assertEqual(resp.status_code, 400)
        self.assertEqual(resp.data["code"], 1001)

    def test_submit_score_out_of_range(self):
        invalid = self._valid_symptom_list()
        invalid["nausea"] = 8
        payload = {
            "user_id": self.user.id,
            "record_date": str(date.today()),
            "symptom_list": invalid,
        }
        resp = self.client.post(self.url, payload, format="json")

        self.assertEqual(resp.status_code, 400)
        self.assertEqual(resp.data["code"], 1001)
        self.assertIn("评分超出范围", resp.data["msg"])

    def test_submit_duplicate_same_date(self):
        payload = {
            "user_id": self.user.id,
            "record_date": str(date.today()),
            "symptom_list": self._valid_symptom_list(),
        }

        first = self.client.post(self.url, payload, format="json")
        second = self.client.post(self.url, payload, format="json")

        self.assertEqual(first.status_code, 200)
        self.assertEqual(second.status_code, 400)
        self.assertEqual(second.data["code"], 1003)
