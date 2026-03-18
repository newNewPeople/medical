"""
症状模块序列化器
负责请求参数校验与格式标准化。
"""

from datetime import date, timedelta

from rest_framework import serializers

from apps.core.models import User


class SymptomSubmitSerializer(serializers.Serializer):
    """症状自评提交参数校验。"""

    user_id = serializers.IntegerField(required=True)
    symptom_list = serializers.DictField(required=True)
    record_date = serializers.DateField(required=False)

    REQUIRED_KEYS = (
        "taste_change",
        "nausea",
        "loss_of_appetite",
        "diarrhea",
        "oral_mucositis",
        "weight_loss",
    )

    def validate_user_id(self, value):
        if not User.objects.filter(id=value, is_active=True).exists():
            raise serializers.ValidationError("用户不存在或已停用")
        return value

    def validate_record_date(self, value):
        # 允许补录近90天，禁止未来日期
        today = date.today()
        if value > today:
            raise serializers.ValidationError("record_date 不能是未来日期")
        if value < today - timedelta(days=90):
            raise serializers.ValidationError("仅允许补录近90天数据")
        return value

    def validate_symptom_list(self, value):
        if not isinstance(value, dict):
            raise serializers.ValidationError("symptom_list 必须为 JSON 对象")

        missing_keys = [key for key in self.REQUIRED_KEYS if key not in value]
        if missing_keys:
            raise serializers.ValidationError(f"symptom_list 缺少字段: {', '.join(missing_keys)}")

        normalized = {}
        for key in self.REQUIRED_KEYS:
            raw_score = value.get(key)
            try:
                score = int(raw_score)
            except (TypeError, ValueError) as exc:
                raise serializers.ValidationError(f"{key} 评分必须为整数") from exc

            if score < 1 or score > 5:
                raise serializers.ValidationError(f"{key} 评分超出范围")

            normalized[key] = score

        return normalized

    def validate(self, attrs):
        # record_date 为空时默认当天
        if "record_date" not in attrs:
            attrs["record_date"] = date.today()
        return attrs
