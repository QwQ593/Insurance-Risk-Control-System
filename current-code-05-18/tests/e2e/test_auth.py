"""E2E 测试 — 认证流程

测试登录、登出、改密、Cookie 种下、受保护资源访问。
使用 curl 子进程，不依赖第三方 HTTP 库。
"""

from _helpers import curl, fail, login, run_tests


def test_login_success():
    """管理员登录成功，返回账户信息 + Set-Cookie。"""
    status, resp, headers = curl("POST", "/api/auth/login", data={
        "username": "admin",
        "password": "admin123",
    })
    assert status == 200, f"登录失败: {resp}"
    assert resp["code"] == 0
    assert resp["data"]["username"] == "admin"
    assert resp["data"]["role"] == "manager"
    assert "set-cookie" in headers, "未种下 session cookie"
    print("✓ test_login_success")


def test_login_wrong_password():
    """错误密码返回 401。"""
    status, resp, _ = curl("POST", "/api/auth/login", data={
        "username": "admin",
        "password": "wrong",
    })
    assert status == 401, f"应返回 401 但返回 {status}"
    assert resp["code"] == 401
    print("✓ test_login_wrong_password")


def test_login_disabled_account():
    """禁用账户登录返回 401。"""
    token = login()
    import time
    suffix = str(int(time.time() * 1000))[-8:]
    uname = f"disabled_{suffix}"
    # 创建账户
    curl("POST", "/api/admin/accounts", cookie=token, data={
        "username": uname,
        "display_name": "待禁用",
        "role": "entry_clerk",
        "password": "pass123456",
    })
    # 获取新账户 ID 并禁用
    _, resp, _ = curl("GET", "/api/admin/accounts", cookie=token, params={"query": uname, "page_size": 100})
    account_id = resp["data"]["items"][0]["account_id"]
    curl("PUT", f"/api/admin/accounts/{account_id}/status", cookie=token, data={"status": "禁用"})
    # 尝试登录
    status, resp, _ = curl("POST", "/api/auth/login", data={
        "username": uname,
        "password": "pass123456",
    })
    fail(status, resp, 401, "禁用账户登录")
    print("✓ test_login_disabled_account")


def test_logout():
    """登出后 session 失效。"""
    # 登录获取 token
    _, _, headers = curl("POST", "/api/auth/login", data={
        "username": "admin",
        "password": "admin123",
    })
    cookie_val = headers.get("set-cookie", "")
    token = cookie_val.split(";")[0].replace("session_token=", "")

    # 登出
    status, resp, _ = curl("POST", "/api/auth/logout", cookie=token)
    assert status == 200, f"登出失败: {resp}"
    assert resp["code"] == 0

    # 登出后访问受保护接口应返回 401
    status, resp, _ = curl("GET", "/api/claims", cookie=token)
    assert status == 401, f"登出后应返回 401 但返回 {status}"
    print("✓ test_logout")


def test_change_password():
    """修改密码后旧密码失效、新密码可登录。"""
    import time
    suffix = str(int(time.time() * 1000))[-8:]
    uname = f"pwd_{suffix}"

    # 管理员创建测试账户
    token = login()
    curl("POST", "/api/admin/accounts", cookie=token, data={
        "username": uname,
        "display_name": "改密测试",
        "role": "entry_clerk",
        "password": "oldPass12",
    })

    # 用测试账户登录
    test_token = login(uname, "oldPass12")

    # 修改密码
    status, resp, _ = curl("PUT", "/api/auth/password", cookie=test_token, data={
        "old_password": "oldPass12",
        "new_password": "newPass34",
    })
    assert status == 200, f"改密失败: {resp}"
    assert resp["code"] == 0

    # 旧密码失效
    status, resp, _ = curl("POST", "/api/auth/login", data={
        "username": uname,
        "password": "oldPass12",
    })
    fail(status, resp, 401, "旧密码失效")

    # 新密码可登录
    test_token2 = login(uname, "newPass34")
    assert test_token2, "新密码登录失败"
    print("✓ test_change_password")


def test_change_password_wrong_old():
    """旧密码错误时改密被拒。"""
    import time
    suffix = str(int(time.time() * 1000))[-8:]
    uname = f"pwd2_{suffix}"

    token = login()
    curl("POST", "/api/admin/accounts", cookie=token, data={
        "username": uname,
        "display_name": "改密测试2",
        "role": "entry_clerk",
        "password": "pass12345",
    })
    test_token = login(uname, "pass12345")

    status, resp, _ = curl("PUT", "/api/auth/password", cookie=test_token, data={
        "old_password": "wrongOld",
        "new_password": "newPass56",
    })
    fail(status, resp, 422, "旧密码错误")
    print("✓ test_change_password_wrong_old")


def test_protected_endpoint_without_cookie():
    """无 Cookie 访问受保护接口返回 401。"""
    status, resp, _ = curl("GET", "/api/claims")
    assert status == 401, f"应返回 401 但返回 {status}"
    print("✓ test_protected_endpoint_without_cookie")


def test_protected_endpoint_with_cookie():
    """携带有效 Cookie 可访问受保护接口。"""
    _, _, headers = curl("POST", "/api/auth/login", data={
        "username": "admin",
        "password": "admin123",
    })
    cookie_val = headers.get("set-cookie", "")
    token = cookie_val.split(";")[0].replace("session_token=", "")

    status, resp, _ = curl("GET", "/api/claims", cookie=token)
    assert status == 200, f"受保护接口失败: {resp}"
    assert resp["code"] == 0
    print("✓ test_protected_endpoint_with_cookie")


if __name__ == "__main__":
    import sys
    sys.exit(run_tests(globals()))
