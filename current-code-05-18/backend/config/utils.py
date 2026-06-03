"""Config 层 — 通用工具函数

集中管理跨层共享的纯函数，避免在各 Service 中重复定义。

依赖: 无
"""

from datetime import datetime


def generate_id(prefix: str) -> str:
    """生成带前缀的唯一标识符。

    格式：{prefix}_{YYYYMMDDHHmmssffffff}_{random}
    用于 Claim / Submission / ClaimLine / Review / Payment / Notification 的主键生成。
    添加随机后缀避免并发创建时的ID冲突。

    原先在 service/account.py, service/claim.py, service/review.py,
    service/payment.py, service/notification.py, service/stats.py 中有六处重复定义。
    """
    import random
    return f"{prefix}_{datetime.now().strftime('%Y%m%d%H%M%S%f')}_{random.randint(1000, 9999)}"
