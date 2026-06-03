"""E2E 测试 — 案件管理

POST   /api/claims           创建案件
GET    /api/claims           案件列表
GET    /api/claims/{id}      案件详情
POST   /api/claims/{id}/resubmissions  补件
GET    /api/claims/{id}/payment       支付状态
GET    /api/claims/{id}/notifications 通知记录
"""

from _helpers import curl, fail, login, ok, run_tests


def _make_claim(token: str, name: str = "测试申请人", **kwargs) -> dict:
    """创建案件并返回 response data。"""
    payload = {
        "applicant_name": name,
        "lines": [{"sub_amt": 1000.0, "diag_code": "J00"}],
        **kwargs,
    }
    status, resp, _ = curl("POST", "/api/claims", cookie=token, data=payload)
    assert status == 200, f"创建案件失败: {resp}"
    assert resp["code"] == 0
    return resp["data"]


def test_create_claim():
    """创建案件——返回完整信息含 created_by_name 和 risk 评估。"""
    token = login()
    data = _make_claim(token, "测试申请人-张三", contact_phone="13800000001",
                       member_type="职工", source_claim_no="CL20260511001",
                       lines=[
                           {"sub_amt": 1500.0, "diag_code": "J00", "diag_desc": "普通感冒"},
                           {"sub_amt": 3200.0, "diag_code": "J01", "diag_desc": "支气管炎"},
                       ])

    assert data["claim_no"], "缺少 claim_no"
    assert data["process_status"] == "待审核"
    assert data["created_by"], "缺少 created_by"
    assert data["created_by_name"] == "系统管理员", \
        f"created_by_name 应为'系统管理员'，实际: {data.get('created_by_name')}"

    sub = data["latest_submission"]
    assert sub, "缺少 latest_submission"
    assert sub["line_count"] == 2
    assert sub["submission_no"] == 1
    assert sub["created_by"], "缺少 submission.created_by"
    assert sub["created_by_name"] == "系统管理员", \
        f"submission.created_by_name 应为'系统管理员'，实际: {sub.get('created_by_name')}"

    print(f"✓ 创建案件: claim_id={data['claim_id']} created_by_name={data['created_by_name']}")


def test_list_claims():
    """案件列表——分页查询、筛选，验证 created_by_name 字段。"""
    token = login()
    # 先创建一个案件确保列表不空
    _make_claim(token, "列表测试-李四")

    status, resp, _ = curl("GET", "/api/claims", cookie=token)
    ok(status, resp, "列出案件")
    data = resp["data"]
    assert "items" in data
    assert "page" in data
    assert data["page"]["page"] == 1

    # 验证列表项包含 created_by_name
    for item in data["items"]:
        assert "created_by_name" in item, f"列表项缺少 created_by_name: {item['claim_no']}"
        if item.get("created_by"):
            assert item["created_by_name"], \
                f"created_by 非空但 created_by_name 为空: {item['claim_no']}"
    print(f"✓ 案件总数: {data['page']['total']}, 当前页: {len(data['items'])}")

    # 按状态筛选
    status, resp, _ = curl(
        "GET", "/api/claims", cookie=token,
        params={"process_status": "待审核"},
    )
    ok(status, resp, "按状态筛选")
    for item in resp["data"]["items"]:
        assert item["process_status"] == "待审核", f"筛选结果含非目标状态: {item}"


def test_claim_detail():
    """案件详情——含 created_by_name、提交历史和明细。"""
    token = login()
    data = _make_claim(token, "详情测试-王五",
                       lines=[{"sub_amt": 2000.0, "diag_code": "J01"}])
    claim_id = data["claim_id"]

    status, resp, _ = curl("GET", f"/api/claims/{claim_id}", cookie=token)
    ok(status, resp, "案件详情")
    detail = resp["data"]

    # 顶层 created_by_name
    assert detail["created_by_name"] == "系统管理员", \
        f"详情 created_by_name: {detail.get('created_by_name')}"

    # 提交历史
    assert detail["submission_history"], "缺少提交历史"
    assert len(detail["submission_history"]) == 1
    hist = detail["submission_history"][0]
    assert hist["submission_no"] == 1
    assert hist["created_by_name"] == "系统管理员", \
        f"提交历史 created_by_name: {hist.get('created_by_name')}"

    # latest_submission
    latest = detail["latest_submission"]
    assert latest, "缺少 latest_submission"
    assert latest["created_by_name"] == "系统管理员", \
        f"latest_submission created_by_name: {latest.get('created_by_name')}"

    print(f"✓ 详情: {detail['applicant']['applicant_name']} "
          f"| created_by_name={detail['created_by_name']} "
          f"| 提交历史 {len(detail['submission_history'])} 条")


def test_claim_not_found():
    """不存在的案件返回 404。"""
    token = login()
    status, resp, _ = curl("GET", "/api/claims/nonexistent_claim", cookie=token)
    fail(status, resp, 404, "不存在的案件")


def test_payment_status_not_paid():
    """未审核案件支付记录不存在。"""
    token = login()
    data = _make_claim(token, "支付测试-赵六")
    claim_id = data["claim_id"]

    status, resp, _ = curl("GET", f"/api/claims/{claim_id}/payment", cookie=token)
    assert status == 404, f"未支付应返回 404, 实际 {status}: {resp}"


def test_notifications_empty():
    """新创建案件无通知记录。"""
    token = login()
    data = _make_claim(token, "通知测试-孙七")
    claim_id = data["claim_id"]

    status, resp, _ = curl("GET", f"/api/claims/{claim_id}/notifications", cookie=token)
    ok(status, resp, "通知列表")
    assert resp["data"]["items"] == [], "应有空列表"


def test_resubmit_not_in_pending_resubmission():
    """非待补件状态不可补件。"""
    token = login()
    data = _make_claim(token, "补件测试-周八")
    claim_id = data["claim_id"]

    status, resp, _ = curl(
        "POST", f"/api/claims/{claim_id}/resubmissions", cookie=token,
        data={"lines": [{"sub_amt": 100.0}]},
    )
    fail(status, resp, 422, "非补件状态")


def test_create_claim_empty_lines():
    """空明细应拒绝。"""
    token = login()
    status, resp, _ = curl("POST", "/api/claims", cookie=token, data={
        "applicant_name": "测试",
        "lines": [],
    })
    fail(status, resp, 422, "空明细")


if __name__ == "__main__":
    import sys
    from _helpers import run_tests
    sys.exit(run_tests(globals()))
