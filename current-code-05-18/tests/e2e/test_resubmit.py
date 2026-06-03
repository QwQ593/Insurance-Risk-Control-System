"""E2E 测试 — 补件与二次审核

POST /api/claims/{id}/resubmissions   补件重提
完整路径: 创建 → 全部拒付 → 补件 → 二次审核通过
"""

from _helpers import curl, login, ok, run_tests


def test_resubmit_then_review():
    """补件流程：全部拒付 → 补件 → 二次审核通过。"""
    token = login()

    # 1. 创建案件
    status, resp, _ = curl("POST", "/api/claims", cookie=token, data={
        "applicant_name": "补件测试-郑十",
        "lines": [
            {"sub_amt": 500.0, "diag_code": "J00"},
            {"sub_amt": 800.0, "diag_code": "J01"},
        ],
    })
    ok(status, resp, "创建案件")
    claim_id = resp["data"]["claim_id"]
    assert resp["data"]["created_by_name"] == "系统管理员", \
        f"创建时缺少 created_by_name: {resp['data'].get('created_by_name')}"
    print(f"  创建案件: {claim_id} created_by_name={resp['data']['created_by_name']}")

    # 2. 获取明细
    status, resp, _ = curl("GET", f"/api/claims/{claim_id}/lines", cookie=token)
    ok(status, resp, "获取明细")
    lines_data = resp["data"]
    submission_id = lines_data["submission_id"]
    line_ids = [ln["line_id"] for ln in lines_data["items"]]
    assert len(line_ids) == 2

    # 3. 全部拒付（触发补件状态）
    decisions = [
        {"line_id": lid, "line_decision": "RJ", "reject_reason": "诊断编码可疑"}
        for lid in line_ids
    ]
    status, resp, _ = curl(
        "POST", "/api/reviews", cookie=token,
        data={
            "claim_id": claim_id,
            "submission_id": submission_id,
            "line_reviews": decisions,
            "review_note": "e2e 全部拒付",
        },
    )
    ok(status, resp, "提交拒付")
    assert resp["data"]["review_result"] == "全部拒付"
    print(f"  审核结果: {resp['data']['review_result']}")

    # 4. 验证案件变为待补件
    status, resp, _ = curl("GET", f"/api/claims/{claim_id}", cookie=token)
    ok(status, resp, "案件详情")
    assert resp["data"]["process_status"] == "待补件", \
        f"实际状态: {resp['data']['process_status']}"
    print(f"  案件状态: {resp['data']['process_status']}")

    # 5. 补件重提
    status, resp, _ = curl(
        "POST", f"/api/claims/{claim_id}/resubmissions", cookie=token,
        data={
            "lines": [
                {"sub_amt": 500.0, "diag_code": "J00"},
                {"sub_amt": 800.0, "diag_code": "J01", "diag_desc": "补充说明"},
            ],
            "resubmission_reason": "已补充诊断说明",
        },
    )
    ok(status, resp, "补件重提")
    new_sub = resp["data"]
    assert new_sub["submission_no"] == 2
    assert new_sub["created_by"], "补件提交缺少 created_by"
    assert new_sub["created_by_name"] == "系统管理员", \
        f"补件 created_by_name: {new_sub.get('created_by_name')}"
    new_submission_id = new_sub["submission_id"]
    print(f"  补件: submission_no={new_sub['submission_no']} "
          f"created_by_name={new_sub['created_by_name']}")

    # 6. 二次审核通过
    status, resp, _ = curl("GET", f"/api/claims/{claim_id}/lines", cookie=token)
    ok(status, resp, "获取新明细")
    new_line_ids = [ln["line_id"] for ln in resp["data"]["items"]]

    status, resp, _ = curl(
        "POST", "/api/reviews", cookie=token,
        data={
            "claim_id": claim_id,
            "submission_id": new_submission_id,
            "line_reviews": [
                {"line_id": lid, "line_decision": "AC"}
                for lid in new_line_ids
            ],
            "review_note": "补件后审核通过",
        },
    )
    ok(status, resp, "二次审核")
    assert resp["data"]["review_result"] in ("全部通过", "部分通过")
    print(f"  二次审核: {resp['data']['review_result']}")

    # 7. 最终状态
    status, resp, _ = curl("GET", f"/api/claims/{claim_id}", cookie=token)
    ok(status, resp, "最终状态")
    final_status = resp["data"]["process_status"]
    # 验证提交历史中的 created_by_name
    for item in resp["data"]["submission_history"]:
        assert item.get("created_by_name"), \
            f"提交历史 #{item['submission_no']} 缺少 created_by_name"
    print(f"  最终状态: {final_status} | 提交历史: {len(resp['data']['submission_history'])} 条")
    assert final_status in ("已通过", "已完成"), f"预期已通过/已完成, 实际 {final_status}"


if __name__ == "__main__":
    import sys
    from _helpers import run_tests
    sys.exit(run_tests(globals()))
