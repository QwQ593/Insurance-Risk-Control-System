"""Runtime 层 — FastAPI 应用入口

创建 FastAPI 实例，注册路由、中间件、异常处理器和生命周期事件。
支持优雅关闭 (Ctrl+C) 和全局异常持久化。
"""

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware

from ..config.logging import get_logger, persist_exception
from ..config.settings import settings
from ..repo.database import _engine
from .accounts import router as accounts_router
from .auth import router as auth_router
from .claims import router as claims_router
from .dashboard import router as dashboard_router
from .meta import router as meta_router
from .response import error
from .reviews import router as reviews_router

_log = get_logger(__name__)

app = FastAPI(title="RiskControl API", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth_router)
app.include_router(accounts_router)
app.include_router(claims_router)
app.include_router(dashboard_router)
app.include_router(meta_router)
app.include_router(reviews_router)


@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException):
    """统一 HTTPException 响应格式，确保与业务 error() 结构一致。"""
    _log.warning("%s %s → %d %s", request.method, request.url.path, exc.status_code, exc.detail)
    return error(exc.status_code, exc.detail)


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    """全局异常处理器——确保未预期的异常返回统一响应格式。

    将异常持久化到 JSONL 文件以支持 e2e 调试，
    同时返回 {code: 500, message, request_id, data: null}。
    """
    ctx = f"{request.method} {request.url.path}"
    persist_exception(exc, context=ctx)
    return error(500, "内部服务器错误", http_status=500)


@app.on_event("shutdown")
def _graceful_shutdown():
    """应用关闭时释放数据库引擎连接池（uvicorn 原生处理 Ctrl+C 信号）。"""
    _log.info("正在优雅关闭...")
    try:
        _engine.dispose()
        _log.info("数据库引擎已释放")
    except Exception as e:
        _log.error("关闭数据库引擎时出错: %s", e)
