"""
症状模块视图
实现：POST /api/v1/symptom/submit/
"""

import logging
from datetime import date

import jwt
from django.conf import settings
from django.db import IntegrityError, transaction
from django.utils import timezone
from rest_framework.views import APIView

from apps.core.models import SymptomEvaluation
from apps.symptom.serializers import SymptomSubmitSerializer
from utils.response import api_error, api_success

logger = logging.getLogger("api")


class SymptomSubmitView(APIView):
    """
    症状自评提交接口

    处理流程：
    1. token 校验
    2. 参数校验
    3. 重复提交校验（user_id + record_date）
    4. 数据加密入库（由模型 setter 自动完成）
    5. 返回推荐食谱标签
    """

    authentication_classes = []
    permission_classes = []

    def post(self, request, *args, **kwargs):
        logger.info(
            "symptom_submit_called",
            extra={"path": request.path, "ip": request.META.get("REMOTE_ADDR", "")},
        )

        # 1) token 校验
        token_error = self._validate_token(request)
        if token_error:
            logger.warning("symptom_submit_token_invalid")
            return api_error(code=2001, msg="token 失效", http_status=401)

        # 2) 参数校验
        serializer = SymptomSubmitSerializer(data=request.data)
        if not serializer.is_valid():
            logger.warning("symptom_submit_bad_params: %s", serializer.errors)
            first_error = self._flatten_first_error(serializer.errors)
            return api_error(code=1001, msg=first_error, http_status=400)

        validated = serializer.validated_data
        user_id = validated["user_id"]
        symptom_list = validated["symptom_list"]
        record_date = validated.get("record_date", date.today())
        total_score = sum(symptom_list.values())
        recipe_recommendation = self._generate_recipe_recommendation(symptom_list, total_score)

        try:
            with transaction.atomic():
                evaluation = SymptomEvaluation(
                    user_id=user_id,
                    record_date=record_date,
                    total_score=total_score,
                    recipe_recommendation=recipe_recommendation,
                )
                # 敏感字段自动加密：写入 symptom_list 属性
                evaluation.symptom_list = symptom_list
                evaluation.save()
        except IntegrityError:
            logger.warning("symptom_submit_duplicate user=%s date=%s", user_id, record_date)
            return api_error(code=1003, msg="该日期已提交，请勿重复提交", http_status=400)
        except Exception:
            logger.exception("symptom_submit_server_error")
            return api_error(code=9000, msg="服务器异常", http_status=500)

        logger.info(
            "symptom_submit_success user=%s date=%s id=%s",
            user_id,
            record_date,
            evaluation.id,
        )
        return api_success(
            msg="提交成功",
            data={
                "evaluation_id": evaluation.id,
                "record_date": str(record_date),
                "total_score": total_score,
                "recipe_recommendation": recipe_recommendation,
                "submitted_at": timezone.now().isoformat(),
            },
        )

    @staticmethod
    def _flatten_first_error(errors):
        """把 DRF 错误对象转为前端易读的首条错误消息。"""
        if isinstance(errors, dict):
            for value in errors.values():
                if isinstance(value, list) and value:
                    return str(value[0])
                if isinstance(value, dict):
                    nested = SymptomSubmitView._flatten_first_error(value)
                    if nested:
                        return nested
        return "参数错误"

    @staticmethod
    def _validate_token(request):
        """基础 JWT 校验，失败返回错误字符串，成功返回 None。"""
        auth = request.headers.get("Authorization", "")
        if not auth.startswith("Bearer "):
            return "missing token"

        token = auth.replace("Bearer ", "", 1).strip()
        if not token:
            return "empty token"

        try:
            jwt.decode(
                token,
                settings.JWT_SECRET_KEY,
                algorithms=[settings.JWT_ALGORITHM],
            )
        except jwt.PyJWTError:
            return "invalid token"
        return None

    @staticmethod
    def _generate_recipe_recommendation(symptom_list, total_score):
        """根据高分症状和总分生成简易食谱标签。"""
        mapping = {
            "taste_change": "清淡调味+少量多餐",
            "nausea": "温凉流食+避免油腻",
            "loss_of_appetite": "高能量密度小份餐",
            "diarrhea": "低渣易消化饮食",
            "oral_mucositis": "软食半流食+避免刺激",
            "weight_loss": "高蛋白+口服营养补充剂",
        }

        result = []
        for key, score in symptom_list.items():
            if score >= 4 and key in mapping:
                result.append(mapping[key])

        if total_score >= 18:
            result.append("高风险：建议尽快联系医护")

        # 去重并保持顺序
        dedup = []
        for item in result:
            if item not in dedup:
                dedup.append(item)
        return dedup


class SymptomDetailView(APIView):
    """按日期查询症状记录，用于前端补录回显。"""

    authentication_classes = []
    permission_classes = []

    def get(self, request, *args, **kwargs):
        token_error = SymptomSubmitView._validate_token(request)
        if token_error:
            return api_error(code=2001, msg="token 失效", http_status=401)

        user_id = request.query_params.get("user_id")
        record_date = request.query_params.get("record_date")
        if not user_id or not record_date:
            return api_error(code=1001, msg="缺少 user_id 或 record_date", http_status=400)

        item = (
            SymptomEvaluation.objects.filter(user_id=user_id, record_date=record_date)
            .order_by("-id")
            .first()
        )
        if not item:
            return api_success(msg="查询成功", data={"exists": False})

        return api_success(
            msg="查询成功",
            data={
                "exists": True,
                "evaluation_id": item.id,
                "record_date": str(item.record_date),
                "total_score": item.total_score,
                "symptom_list": item.symptom_list,
                "recipe_recommendation": item.recipe_recommendation,
            },
        )
