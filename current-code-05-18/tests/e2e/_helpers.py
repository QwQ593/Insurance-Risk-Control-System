"""E2E 测试 — 共享工具

提供 curl 请求封装、登录、断言辅助。
"""

import json
import subprocess
from urllib.parse import urlencode

BASE = "http://localhost:12354"


def curl(
    method: str,
    path: str,
    *,
    data: dict | None = None,
    cookie: str | None = None,
    params: dict | None = None,
) -> tuple[int, dict, dict]:
    """执行 curl 请求，返回 (status_code, response_json, headers_dict)。"""
    url = f"{BASE}{path}"
    if params:
        url += "?" + urlencode(params)
    cmd = ["curl", "-s", "-i", "-X", method, url]
    if data is not None:
        cmd += ["-H", "Content-Type: application/json", "-d", json.dumps(data)]
    if cookie:
        cmd += ["-H", f"Cookie: session_token={cookie}"]

    result = subprocess.run(cmd, capture_output=True, text=True, timeout=10)

    parts = result.stdout.split("\n\n", 1)
    header_block = parts[0] if len(parts) > 1 else result.stdout
    body = parts[1] if len(parts) > 1 else ""

    status_line = header_block.split("\n")[0]
    status_code = int(status_line.split()[1])

    headers = {}
    for line in header_block.split("\n")[1:]:
        if ":" in line:
            key, val = line.split(":", 1)
            headers[key.strip().lower()] = val.strip()

    try:
        resp_json = json.loads(body)
    except json.JSONDecodeError:
        resp_json = {"_raw": body}

    return status_code, resp_json, headers


def login(username: str = "admin", password: str = "admin123") -> str:
    """登录并返回 session_token。"""
    _, resp, headers = curl("POST", "/api/auth/login", data={
        "username": username,
        "password": password,
    })
    assert resp["code"] == 0, f"登录失败: {resp}"
    cookie_val = headers.get("set-cookie", "")
    token = cookie_val.split(";")[0].replace("session_token=", "")
    assert token, "未提取到 session_token"
    return token


def ok(status: int, resp: dict, msg: str = ""):
    """断言接口返回 code=0。"""
    assert status == 200, f"{msg}: status={status}, resp={resp}"
    assert resp["code"] == 0, f"{msg}: code={resp.get('code')}"


def fail(status: int, resp: dict, expected_code: int, msg: str = ""):
    """断言接口返回预期错误码。"""
    assert resp["code"] == expected_code, f"{msg}: 期望 code={expected_code} 实际 code={resp.get('code')}, resp={resp}"


def print_json(label: str, obj):
    """格式化输出 JSON 以供人工审查。"""
    print(f"--- {label} ---")
    print(json.dumps(obj, ensure_ascii=False, indent=2))


def run_tests(scope: dict) -> int:
    """自动发现并运行当前模块中所有 test_* 函数。

    用法（放在模块末尾）：
        if __name__ == "__main__":
            import sys
            from _helpers import run_tests
            sys.exit(run_tests(globals()))
    """
    failed = 0
    for name, fn in sorted(scope.items()):
        if name.startswith("test_") and callable(fn):
            try:
                fn()
                print(f"✓ {name}")
            except AssertionError as e:
                print(f"✗ {name}: {e}")
                failed += 1
            except Exception as e:
                print(f"✗ {name}: {type(e).__name__}: {e}")
                failed += 1
    print(f"\n{'✓ 全部通过' if failed == 0 else f'✗ {failed} 个失败'}")
    return failed
