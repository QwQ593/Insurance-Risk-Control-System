"""E2E 测试 — 审核流程

GET    /api/reviews/pending           待审核列表
GET    /api/claims/{id}/lines         获取明细（供审核表单）
POST   /api/reviews                   提交审核
GET    /api/claims/{id}/reviews       审核历史
GET    /api/claims/{id}/notifications 通知（审核后验证）
GET    /api/claims/{id}/payment       支付状态（审核后验证）
"""

from _helpers import curl, fail, login, ok, run_tests


def _create_claim(token: str, name: str) -> str:
    """创建案件并返回 claim_id。"""
    status, resp, _ = curl("POST", "/api/claims", cookie=token, data={
        "applicant_name": name,
        "lines": [
            {"sub_amt": 1000.0, "diag_code": "J00"},
            {"sub_amt": 2000.0, "diag_code": "J01"},
        ],
    })
    assert status == 200, f"创建案件失败: {resp}"
    return resp["data"]["claim_id"]


def _create_and_review(token: str, name: str, line_decisions: list[dict]) -> dict:
    """创建案件并提交审核，返回审核 response data。"""
    claim_id = _create_claim(token, name)

    # 获取明细
    status, resp, _ = curl("GET", f"/api/claims/{claim_id}/lines", cookie=token)
    ok(status, resp, "获取明细")
    submission_id = resp["data"]["submission_id"]

    # 提交审核
    status, resp, _ = curl(
        "POST", "/api/reviews", cookie=token,
        data={
            "claim_id": claim_id,
            "submission_id": submission_id,
            "line_reviews": line_decisions,
            "review_note": "e2e 测试审核",
        },
    )
    ok(status, resp, "提交审核")
    resp["data"]["_claim_id"] = claim_id
    return resp["data"]


def _find_claim_in_pending(token: str, claim_id: str) -> dict | None:
    """在待审核列表中逐页查找指定案件。"""
    page = 1
    while True:
        status, resp, _ = curl(
            "GET", "/api/reviews/pending", cookie=token,
            params={"page": page, "page_size": 100},
        )
        ok(status, resp, "待审核列表")
        for item in resp["data"]["items"]:
            if item["claim_id"] == claim_id:
                return item
        total_pages = resp["data"]["page"]["total_pages"]
        if page >= total_pages:
            return None
        page += 1


def test_pending_reviews():
    """待审核列表——新案件应出现，且包含 created_by_name。"""
    token = login()
    claim_id = _create_claim(token, "待审-刘七")
    item = _find_claim_in_pending(token, claim_id)
    assert item, f"案件 {claim_id} 不在待审列表中"
    assert item.get("created_by"), "待审列表缺少 created_by"
    assert item["created_by_name"] == "系统管理员", \
        f"待审列表 created_by_name: {item.get('created_by_name')}"
    print(f"✓ 待审案件 claim_id={claim_id} created_by_name={item['created_by_name']}")


def test_review_full_flow():
    """完整审核流程：创建 → 获取明细 → 全部通过 → 验证通知和支付。"""
    token = login()
    claim_id = _create_claim(token, "全流程-陈八")

    # 1. 获取明细（供审核表单渲染）
    status, resp, _ = curl("GET", f"/api/claims/{claim_id}/lines", cookie=token)
    ok(status, resp, "获取明细")
    lines_data = resp["data"]
    submission_id = lines_data["submission_id"]
    line_ids = [ln["line_id"] for ln in lines_data["items"]]
    assert len(line_ids) == 2, f"应有 2 条明细, 实际 {len(line_ids)}"
    print(f"  获取明细: {len(line_ids)} 条")

    # 2. 提交审核——全部通过
    decisions = [{"line_id": lid, "line_decision": "AC"} for lid in line_ids]
    status, resp, _ = curl(
        "POST", "/api/reviews", cookie=token,
        data={
            "claim_id": claim_id,
            "submission_id": submission_id,
            "line_reviews": decisions,
            "review_note": "e2e 测试审核",
        },
    )
    ok(status, resp, "提交审核")
    review_data = resp["data"]
    assert review_data["review_result"] in (
        "全部通过", "部分通过"
    ), f"审核结果: {review_data}"
    assert review_data["reviewer_id"], "缺少 reviewer_id"
    print(f"  审核结果: {review_data['review_result']} reviewer_id={review_data['reviewer_id']}")

    # 3. 验证审核历史
    status, resp, _ = curl("GET", f"/api/claims/{claim_id}/reviews", cookie=token)
    ok(status, resp, "审核历史")
    assert len(resp["data"]["items"]) >= 1
    for item in resp["data"]["items"]:
        assert "reviewer_name" in item, "审核历史缺少 reviewer_name"
    print(f"  审核历史: {len(resp['data']['items'])} 条")

    # 4. 审核后应有通知
    status, resp, _ = curl("GET", f"/api/claims/{claim_id}/notifications", cookie=token)
    ok(status, resp, "通知列表")
    notifications = resp["data"]["items"]
    assert len(notifications) >= 1, f"审核后应有通知, 实际 {len(notifications)}"
    print(f"  通知: {len(notifications)} 条 → {notifications[0]['content_summary'][:50]}")

    # 5. 审核全部通过后有支付记录
    status, resp, _ = curl("GET", f"/api/claims/{claim_id}/payment", cookie=token)
    ok(status, resp, "支付状态")
    pay = resp["data"]
    assert pay["payment_status"] in (
        "已支付", "支付中"
    ), f"支付状态: {pay}"
    print(f"  支付状态: {pay['payment_status']} amount={pay.get('payment_amount')}")


def test_review_history_empty():
    """新案件审核历史为空。"""
    token = login()
    claim_id = _create_claim(token, "无审核-周九")
    status, resp, _ = curl("GET", f"/api/claims/{claim_id}/reviews", cookie=token)
    ok(status, resp, "审核历史")
    assert resp["data"]["items"] == []


def test_review_not_latest_submission():
    """不能审核非最新提交版本——先创建→全部拒付→补件重提→用旧版本 ID 审核。"""
    token = login()
    claim_id = _create_claim(token, "版本冲突-吴十一")

    # 获取第一版 submission 和明细
    status, resp, _ = curl("GET", f"/api/claims/{claim_id}/lines", cookie=token)
    ok(status, resp, "获取第一版明细")
    old_submission_id = resp["data"]["submission_id"]
    old_line_ids = [ln["line_id"] for ln in resp["data"]["items"]]

    # 全部拒付（触发补件状态）
    decisions = [
        {"line_id": lid, "line_decision": "RJ", "reject_reason": "测试拒付"}
        for lid in old_line_ids
    ]
    curl("POST", "/api/reviews", cookie=token, data={
        "claim_id": claim_id,
        "submission_id": old_submission_id,
        "line_reviews": decisions,
    })

    # 补件重提（生成 submission #2）
    status, resp, _ = curl(
        "POST", f"/api/claims/{claim_id}/resubmissions", cookie=token,
        data={"lines": [{"sub_amt": 500.0, "diag_code": "J00"}]},
    )
    ok(status, resp, "补件重提")
    assert resp["data"]["submission_no"] == 2

    # 用旧版本 ID 再审核——应被拒绝 (409 NOT_LATEST_SUBMISSION)
    status, resp, _ = curl(
        "POST", "/api/reviews", cookie=token,
        data={
            "claim_id": claim_id,
            "submission_id": old_submission_id,
            "line_reviews": [{"line_id": old_line_ids[0], "line_decision": "AC"}],
        },
    )
    fail(status, resp, 409, "非最新提交版本")
    print(f"  非最新版本被拒: code={resp['code']} msg={resp['message']}")


if __name__ == "__main__":
    import sys
    from _helpers import run_tests
    sys.exit(run_tests(globals()))
