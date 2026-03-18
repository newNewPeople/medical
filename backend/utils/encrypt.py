"""
AES 加解密工具

实现说明：
1. 使用 AES-GCM（对称加密）保障机密性与完整性。
2. 密钥来源 settings.AES_SECRET_KEY（生产环境必须改为环境变量注入）。
3. 返回值为 URL-safe Base64 字符串，便于数据库文本字段存储。
"""

import base64
import hashlib
import os

from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from django.conf import settings


def _derive_key(secret_text: str) -> bytes:
    """
    将字符串密钥派生为 32 字节 AES Key（AES-256）。
    这里使用 SHA-256 固定长度输出，便于部署一致性。
    """
    if not secret_text:
        raise ValueError("AES_SECRET_KEY 不能为空")
    return hashlib.sha256(secret_text.encode("utf-8")).digest()


def aes_encrypt(plain_text: str) -> str:
    """加密字符串并返回 Base64 编码密文。"""
    if plain_text is None:
        plain_text = ""

    key = _derive_key(settings.AES_SECRET_KEY)
    aesgcm = AESGCM(key)
    nonce = os.urandom(12)
    encrypted = aesgcm.encrypt(nonce, plain_text.encode("utf-8"), None)
    packed = nonce + encrypted
    return base64.urlsafe_b64encode(packed).decode("utf-8")


def aes_decrypt(cipher_text: str) -> str:
    """解密 Base64 密文并返回明文。"""
    if not cipher_text:
        return ""

    raw = base64.urlsafe_b64decode(cipher_text.encode("utf-8"))
    nonce, encrypted = raw[:12], raw[12:]
    key = _derive_key(settings.AES_SECRET_KEY)
    aesgcm = AESGCM(key)
    plain = aesgcm.decrypt(nonce, encrypted, None)
    return plain.decode("utf-8")
