"""
加密工具 - 用于 API Key 加密存储
"""
import os
import base64
from cryptography.fernet import Fernet
import config


def _get_or_create_key() -> bytes:
    """获取或创建加密密钥"""
    os.makedirs(config.DATA_DIR, exist_ok=True)

    if os.path.exists(config.ENCRYPTION_KEY_PATH):
        with open(config.ENCRYPTION_KEY_PATH, "rb") as f:
            return f.read()
    else:
        key = Fernet.generate_key()
        with open(config.ENCRYPTION_KEY_PATH, "wb") as f:
            f.write(key)
        return key


_fernet = None


def _get_fernet() -> Fernet:
    global _fernet
    if _fernet is None:
        _fernet = Fernet(_get_or_create_key())
    return _fernet


def encrypt_key(plain_text: str) -> str:
    """加密 API Key"""
    f = _get_fernet()
    encrypted = f.encrypt(plain_text.encode("utf-8"))
    return base64.urlsafe_b64encode(encrypted).decode("utf-8")


def decrypt_key(encrypted_text: str) -> str:
    """解密 API Key"""
    f = _get_fernet()
    encrypted = base64.urlsafe_b64decode(encrypted_text.encode("utf-8"))
    return f.decrypt(encrypted).decode("utf-8")


def mask_key(key: str) -> str:
    """脱敏显示 API Key"""
    if len(key) <= 8:
        return "****"
    return key[:4] + "****" + key[-4:]
