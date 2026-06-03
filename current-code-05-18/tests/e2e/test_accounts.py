"""E2E 测试 — 账户管理（管理员专属）

POST   /api/admin/accounts            创建账户
GET    /api/admin/accounts            账户列表
PUT    /api/admin/accounts/{id}/status 切换状态
PUT    /api/admin/accounts/{id}/password 重置密码
DELETE /api/admin/accounts/{id}       删除账户
"""

from _helpers import curl, fail, login, ok, run_tests


def _unique_suffix() -> str:
    import time
    return str(int(time.time() * 1000))[-8:]


def test_create_and_list_accounts():
    """管理员创建录入人员，列表中能看到。"""
    token = login()
    uname = f"clerk_{_unique_suffix()}"

    # 创建
    status, resp, _ = curl("POST", "/api/admin/accounts", cookie=token, data={
        "username": uname,
        "display_name": "录入测试员",
        "role": "entry_clerk",
        "password": "pass123456",
    })
    ok(status, resp, "创建账户")
    data = resp["data"]
    assert data["username"] == uname
    assert data["role"] == "entry_clerk"
    assert data["status"] == "启用"
    account_id = data["account_id"]
    assert account_id.startswith("U_")
    print(f"  创建账户: id={account_id} username={uname}")

    # 列表查看
    status, resp, _ = curl("GET", "/api/admin/accounts", cookie=token)
    ok(status, resp, "账户列表")
    usernames = [a["username"] for a in resp["data"]["items"]]
    assert uname in usernames, "新创建的账户不在列表中"

    return account_id, uname


def test_create_duplicate_username_rejected():
    """重复用户名应拒绝。"""
    token = login()
    uname = f"dup_{_unique_suffix()}"
    # 先创建
    curl("POST", "/api/admin/accounts", cookie=token, data={
        "username": uname, "display_name": "首次",
        "role": "entry_clerk", "password": "pass123456",
    })
    # 再创建同名
    status, resp, _ = curl("POST", "/api/admin/accounts", cookie=token, data={
        "username": uname, "display_name": "重复",
        "role": "entry_clerk", "password": "pass123456",
    })
    fail(status, resp, 422, "重复用户名")
    print(f"  重复用户名 → code={resp['code']} msg={resp['message']}")


def test_create_second_manager_rejected():
    """不能创建第二个管理员。"""
    token = login()
    status, resp, _ = curl("POST", "/api/admin/accounts", cookie=token, data={
        "username": f"mgr_{_unique_suffix()}",
        "display_name": "第二个管理员",
        "role": "manager",
        "password": "pass123456",
    })
    fail(status, resp, 422, "第二个管理员")
    print(f"  第二个管理员 → code={resp['code']} msg={resp['message']}")


def test_toggle_account_status():
    """禁用/启用账户。"""
    token = login()
    account_id, uname = test_create_and_list_accounts()

    # 禁用
    status, resp, _ = curl(
        "PUT", f"/api/admin/accounts/{account_id}/status", cookie=token,
        data={"status": "禁用"},
    )
    ok(status, resp, "禁用账户")

    # 禁用后无法登录
    status, resp, _ = curl("POST", "/api/auth/login", data={
        "username": uname, "password": "pass123456",
    })
    fail(status, resp, 401, "禁用后不可登录")
    print(f"  禁用后登录 → code={resp['code']} msg={resp['message']}")

    # 重新启用
    status, resp, _ = curl(
        "PUT", f"/api/admin/accounts/{account_id}/status", cookie=token,
        data={"status": "启用"},
    )
    ok(status, resp, "重新启用")
    print("  重新启用成功")


def test_reset_password():
    """管理员重置其他用户密码后新密码可登录。"""
    token = login()
    uname = f"rst_{_unique_suffix()}"

    # 创建账户
    status, resp, _ = curl("POST", "/api/admin/accounts", cookie=token, data={
        "username": uname,
        "display_name": "重置密码测试",
        "role": "entry_clerk",
        "password": "pass123456",
    })
    ok(status, resp, "创建账户")
    account_id = resp["data"]["account_id"]

    # 旧密码可登录
    old_token = login(uname, "pass123456")
    assert old_token, "旧密码登录失败"

    # 管理员重置密码
    status, resp, _ = curl(
        "PUT", f"/api/admin/accounts/{account_id}/password", cookie=token,
        data={"new_password": "resetPass88"},
    )
    assert status == 200, f"重置密码失败: {resp}"
    assert resp["code"] == 0

    # 旧密码失效
    status, resp, _ = curl("POST", "/api/auth/login", data={
        "username": uname,
        "password": "pass123456",
    })
    fail(status, resp, 401, "旧密码失效")

    # 新密码可登录
    new_token = login(uname, "resetPass88")
    assert new_token, "新密码登录失败"
    print("✓ test_reset_password")


def test_delete_account():
    """删除账户后不可恢复。"""
    token = login()
    uname = f"del_{_unique_suffix()}"
    status, resp, _ = curl("POST", "/api/admin/accounts", cookie=token, data={
        "username": uname, "display_name": "待删除",
        "role": "entry_clerk", "password": "pass123456",
    })
    ok(status, resp, "创建待删除账户")
    del_id = resp["data"]["account_id"]

    status, resp, _ = curl(
        "DELETE", f"/api/admin/accounts/{del_id}", cookie=token,
    )
    assert status == 200, f"删除应成功: {resp}"
    print(f"  删除账户: {del_id}")

    status, resp, _ = curl("POST", "/api/auth/login", data={
        "username": uname, "password": "pass123456",
    })
    fail(status, resp, 401, "删除后不可登录")
    print("  删除后登录被拒绝")


def test_non_admin_cannot_access():
    """录入人员不能访问管理端点。"""
    token = login()
    uname = f"clerk_{_unique_suffix()}"
    curl("POST", "/api/admin/accounts", cookie=token, data={
        "username": uname, "display_name": "普通录入员",
        "role": "entry_clerk", "password": "pass123456",
    })
    clerk_token = login(uname, "pass123456")

    status, resp, _ = curl("GET", "/api/admin/accounts", cookie=clerk_token)
    fail(status, resp, 403, "非管理员被拒")
    print(f"  录入员访问管理端点 → code={resp['code']}")


if __name__ == "__main__":
    import sys
    from _helpers import run_tests
    sys.exit(run_tests(globals()))
