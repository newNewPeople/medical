"""
核心业务模型定义

说明：
1. 敏感字段（disease_info、symptom_list）采用 AES 加密存储。
2. 关联外键统一使用 on_delete=models.PROTECT，避免误删关联数据。
3. 为 user_id、create_time 增加索引，提升查询与统计性能。
"""

import json
from django.db import models

from utils.encrypt import aes_decrypt, aes_encrypt


class TimeStampedModel(models.Model):
    """抽象基类：统一维护创建/更新时间。"""

    create_time = models.DateTimeField(auto_now_add=True, db_index=True)
    update_time = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True


class User(TimeStampedModel):
    """用户表：包含基础信息、疾病信息（加密）和角色。"""

    ROLE_PATIENT = "patient"
    ROLE_MEDICAL = "medical"
    ROLE_ADMIN = "admin"
    ROLE_CHOICES = (
        (ROLE_PATIENT, "患者"),
        (ROLE_MEDICAL, "医护"),
        (ROLE_ADMIN, "管理员"),
    )

    username = models.CharField(max_length=64, unique=True)
    phone = models.CharField(max_length=20, unique=True)
    real_name = models.CharField(max_length=64, blank=True, default="")
    age = models.PositiveSmallIntegerField(default=0)
    gender = models.CharField(max_length=16, default="unknown")

    # disease_info 明文不落库，真实落库字段为 disease_info_encrypted
    disease_info_encrypted = models.TextField(default="", blank=True)
    role = models.CharField(max_length=16, choices=ROLE_CHOICES, default=ROLE_PATIENT)
    is_active = models.BooleanField(default=True)

    class Meta:
        db_table = "user"
        indexes = [
            models.Index(fields=["create_time"], name="idx_user_create_time"),
        ]

    @property
    def disease_info(self):
        """获取解密后的疾病信息（JSON 对象）。"""
        if not self.disease_info_encrypted:
            return {}
        try:
            raw_text = aes_decrypt(self.disease_info_encrypted)
            return json.loads(raw_text)
        except Exception:
            return {}

    @disease_info.setter
    def disease_info(self, value):
        """设置疾病信息：自动序列化并加密。"""
        payload = value or {}
        self.disease_info_encrypted = aes_encrypt(
            json.dumps(payload, ensure_ascii=False, separators=(",", ":"))
        )

    def __str__(self):
        return f"{self.username}({self.role})"


class SymptomEvaluation(TimeStampedModel):
    """症状自评表。"""

    user = models.ForeignKey(
        User,
        on_delete=models.PROTECT,
        related_name="symptom_evaluations",
        db_index=True,
    )
    record_date = models.DateField(db_index=True)

    # symptom_list 明文不落库，真实落库字段为 symptom_list_encrypted
    symptom_list_encrypted = models.TextField()
    total_score = models.PositiveSmallIntegerField(default=0)
    recipe_recommendation = models.JSONField(default=list, blank=True)

    class Meta:
        db_table = "symptom_evaluation"
        constraints = [
            models.UniqueConstraint(
                fields=["user", "record_date"],
                name="uniq_user_record_date",
            )
        ]
        indexes = [
            models.Index(fields=["user", "create_time"], name="idx_sym_user_create"),
            models.Index(fields=["record_date"], name="idx_sym_record_date"),
        ]

    @property
    def symptom_list(self):
        """获取解密后的症状评分对象。"""
        if not self.symptom_list_encrypted:
            return {}
        try:
            raw_text = aes_decrypt(self.symptom_list_encrypted)
            return json.loads(raw_text)
        except Exception:
            return {}

    @symptom_list.setter
    def symptom_list(self, value):
        """设置症状评分对象：自动加密。"""
        payload = value or {}
        self.symptom_list_encrypted = aes_encrypt(
            json.dumps(payload, ensure_ascii=False, separators=(",", ":"))
        )


class DietRecord(TimeStampedModel):
    """饮食记录表。"""

    user = models.ForeignKey(
        User,
        on_delete=models.PROTECT,
        related_name="diet_records",
        db_index=True,
    )
    record_date = models.DateField(db_index=True)
    meal_type = models.CharField(max_length=16, default="breakfast")
    food_items = models.JSONField(default=list, blank=True)
    food_image_url = models.URLField(max_length=500, blank=True, default="")
    ons_info = models.TextField(blank=True, default="")
    remark = models.TextField(blank=True, default="")

    class Meta:
        db_table = "diet_record"
        indexes = [
            models.Index(fields=["user", "create_time"], name="idx_diet_user_create"),
            models.Index(fields=["record_date"], name="idx_diet_record_date"),
        ]


class KnowledgeContent(TimeStampedModel):
    """知识内容表（视频/图文）。"""

    TYPE_VIDEO = "video"
    TYPE_ARTICLE = "article"
    TYPE_CHOICES = (
        (TYPE_VIDEO, "视频"),
        (TYPE_ARTICLE, "图文"),
    )

    STATUS_DRAFT = "draft"
    STATUS_PUBLISHED = "published"
    STATUS_OFFLINE = "offline"
    STATUS_CHOICES = (
        (STATUS_DRAFT, "草稿"),
        (STATUS_PUBLISHED, "已发布"),
        (STATUS_OFFLINE, "已下线"),
    )

    content_type = models.CharField(max_length=16, choices=TYPE_CHOICES)
    title = models.CharField(max_length=200)
    content = models.TextField()
    category = models.CharField(max_length=64, db_index=True)
    publish_status = models.CharField(
        max_length=16, choices=STATUS_CHOICES, default=STATUS_DRAFT, db_index=True
    )
    cover_url = models.URLField(max_length=500, blank=True, default="")

    class Meta:
        db_table = "knowledge_content"
        indexes = [
            models.Index(fields=["create_time"], name="idx_knowledge_create"),
        ]


class Consultation(TimeStampedModel):
    """咨询表：患者提交，医护回复。"""

    STATUS_PENDING = "pending"
    STATUS_REPLIED = "replied"
    STATUS_CLOSED = "closed"
    STATUS_CHOICES = (
        (STATUS_PENDING, "待回复"),
        (STATUS_REPLIED, "已回复"),
        (STATUS_CLOSED, "已关闭"),
    )

    user = models.ForeignKey(
        User,
        on_delete=models.PROTECT,
        related_name="consultations",
        db_index=True,
    )
    medical_staff = models.ForeignKey(
        User,
        on_delete=models.PROTECT,
        related_name="replied_consultations",
        db_index=True,
        null=True,
        blank=True,
    )
    content = models.TextField()
    status = models.CharField(max_length=16, choices=STATUS_CHOICES, default=STATUS_PENDING)
    reply_content = models.TextField(blank=True, default="")
    reply_time = models.DateTimeField(null=True, blank=True, db_index=True)

    class Meta:
        db_table = "consultation"
        indexes = [
            models.Index(fields=["user", "create_time"], name="idx_consult_user_create"),
            models.Index(fields=["status", "create_time"], name="idx_consult_status_create"),
        ]
