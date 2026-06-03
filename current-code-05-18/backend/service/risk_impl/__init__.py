"""Service 层 — 风险模型实现子包

封装 RealRiskPort 及其内部依赖（特征工程、算法配置、模型文件）。
对外仅暴露 RealRiskPort 类，内部实现细节不泄漏到 Service 层公开接口。

依赖: Types（枚举、输入/输出类型）
"""

from .port import RealRiskPort

__all__ = ["RealRiskPort"]
