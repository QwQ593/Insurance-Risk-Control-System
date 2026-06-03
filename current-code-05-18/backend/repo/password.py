"""Repo 层 — 密码哈希工具

集中管理 bcrypt 哈希与校验，避免 Service 层直接依赖 bcrypt。

依赖: 无（仅标准库 + bcrypt）
"""

import bcrypt


def hash_password(plain: str) -> str:
    """对明文密码进行 bcrypt 哈希，返回哈希字符串。"""
    return bcrypt.hashpw(plain.encode(), bcrypt.gensalt()).decode()


def verify_password(plain: str, hashed: str) -> bool:
    """校验明文密码是否匹配已存储的哈希。"""
    return bcrypt.checkpw(plain.encode(), hashed.encode())
