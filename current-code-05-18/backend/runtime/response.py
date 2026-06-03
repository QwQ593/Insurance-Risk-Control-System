"""Runtime 层 — 统一响应格式

所有 API 响应遵循 { code, message, request_id, data } 结构。
"""

import uuid

from fastapi.responses import JSONResponse


def ok(data: object = None, message: str = "success") -> JSONResponse:
    return JSONResponse(
        content={
            "code": 0,
            "message": message,
            "request_id": uuid.uuid4().hex,
            "data": data,
        }
    )


def error(code: int, message: str, http_status: int | None = None) -> JSONResponse:
    return JSONResponse(
        status_code=http_status if http_status is not None else code,
        content={
            "code": code,
            "message": message,
            "request_id": uuid.uuid4().hex,
            "data": None,
        },
    )
