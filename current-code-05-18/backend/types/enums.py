"""Types 层 - 枚举常量

定义系统中所有跨层使用的枚举类型。
作为 Types 层的根依赖，不引用任何其他模块。
"""

from enum import StrEnum


class ProcessStatus(StrEnum):
    """案件流程状态——回答"现在走到哪一步"。"""

    PENDING_REVIEW = "待审核"
    PENDING_RESUBMISSION = "待补件"
    APPROVED = "已通过"
    COMPLETED = "已完成"
    TERMINATED = "已终结"


class DecisionSummary(StrEnum):
    """案件结果摘要——由当前提交下全部明细裁决自动汇总得到。"""

    UNDECIDED = "未决"
    ALL_APPROVED = "全部通过"
    PARTIALLY_APPROVED = "部分通过"
    ALL_REJECTED = "全部拒付"


class PaymentStatus(StrEnum):
    """支付状态——仅针对通过明细的金额汇总处理。"""

    NOT_APPLICABLE = "不适用"
    PAYING = "支付中"
    PAID = "已支付"
    PAYMENT_FAILED = "支付失败"


class RiskLevel(StrEnum):
    """综合风险等级。"""

    LOW = "低"
    MEDIUM = "中"
    HIGH = "高"


class ReviewPriority(StrEnum):
    """复核优先级。"""

    NORMAL = "普通"
    PRIORITY_REVIEW = "优先复核"
    IMMEDIATE = "立即处理"


class LineDecision(StrEnum):
    """明细裁决结果——审核人员对单条明细的裁决。"""

    AC = "AC"
    RJ = "RJ"


class LineStatus(StrEnum):
    """明细状态——API 对外统一字段名，来源于真实数据字段 CL_LINE_STATUS。"""

    AC = "AC"
    RJ = "RJ"
    PD = "PD"
    PV = "PV"


class ReviewBatchResult(StrEnum):
    """审核批次汇总结果——由本次提交下全部明细裁决自动汇总。"""

    ALL_APPROVED = "全部通过"
    PARTIALLY_APPROVED = "部分通过"
    ALL_REJECTED = "全部拒付"


class NotificationStatus(StrEnum):
    """通知发送状态。"""

    PENDING = "待发送"
    SUCCESS = "发送成功"
    FAILED = "发送失败"


class ModelResultType(StrEnum):
    """算法结果类型。"""

    RULE_BASED = "规则型"
    CLASSIFICATION = "分类模型"
    ANOMALY = "异常检测"
    SIMILARITY = "重复相似检测"


class HitRuleSeverity(StrEnum):
    """规则命中严重程度。"""

    INFO = "提示"
    WARNING = "关注"
    HIGH = "高风险"


class RuleTargetLevel(StrEnum):
    """规则作用层级。"""

    CLAIM = "claim"
    LINE = "line"


class RiskEvalStatus(StrEnum):
    """风险评估状态——为未来异步任务池预留的占位符。

    当前单线程模式下默认为 COMPLETED，
    后续引入任务池时可使用 PENDING / EVALUATING / FAILED 等中间态。
    """

    PENDING = "待评估"
    EVALUATING = "评估中"
    COMPLETED = "已完成"
    FAILED = "评估失败"


class AccountRole(StrEnum):
    """账户角色——创建时确定，后续不可变更。"""

    ENTRY_CLERK = "entry_clerk"
    REVIEWER = "reviewer"
    MANAGER = "manager"


class AccountStatus(StrEnum):
    """账户状态——启用或禁用。禁用的账户无法登录。"""

    ENABLED = "启用"
    DISABLED = "禁用"
