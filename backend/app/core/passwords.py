from __future__ import annotations

import bcrypt


def hash_password(password: str) -> str:
    # bcrypt 限制 72 字节，超出部分会被忽略；先编码再截断以保持稳定。
    pw = password.encode("utf-8")[:72]
    return bcrypt.hashpw(pw, bcrypt.gensalt()).decode("utf-8")


def verify_password(password: str, password_hash: str | None) -> bool:
    if not password_hash:
        return False
    try:
        return bcrypt.checkpw(password.encode("utf-8")[:72], password_hash.encode("utf-8"))
    except (ValueError, TypeError):
        return False
