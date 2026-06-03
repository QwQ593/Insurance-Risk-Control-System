"""E2E 测试 — 管理看板

GET /api/dashboard/summary                  核心指标
GET /api/dashboard/process-status-distribution
GET /api/dashboard/line-status-distribution
GET /api/dashboard/risk-level-distribution
GET /api/dashboard/payment-status-distribution
"""

from _helpers import curl, login, ok


def test_dashboard_summary():
    """看板摘要——返回核心指标卡片。"""
    token = login()
    status, resp, _ = curl("GET", "/api/dashboard/summary", cookie=token)
    ok(status, resp, "看板摘要")
    data = resp["data"]
    keys = [
        "total_claims", "pending_review_claims",
        "pending_resubmission_claims", "high_risk_claims",
        "first_reject_rate", "approval_rate", "terminated_rate",
        "payment_success_rate", "paid_claims", "payment_failed_claims",
    ]
    for k in keys:
        assert k in data, f"缺少字段 {k}"
    print(f"  案件总数: {data['total_claims']} | 待审核: {data['pending_review_claims']} | 高风险: {data['high_risk_claims']}")


def test_distribution_endpoints():
    """各分布端点均返回 items 列表。"""
    token = login()
    for endpoint, desc in [
        ("/api/dashboard/process-status-distribution", "流程状态"),
        ("/api/dashboard/line-status-distribution", "明细状态"),
        ("/api/dashboard/risk-level-distribution", "风险等级"),
        ("/api/dashboard/payment-status-distribution", "支付状态"),
    ]:
        status, resp, _ = curl("GET", endpoint, cookie=token)
        ok(status, resp, desc)
        items = resp["data"]["items"]
        assert isinstance(items, list), f"{desc} items 应为列表"
        print(f"  {desc}: {len(items)} 项")


if __name__ == "__main__":
    import sys
    from _helpers import run_tests
    sys.exit(run_tests(globals()))
