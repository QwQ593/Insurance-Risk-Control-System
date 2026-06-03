"""Runtime 层 — FastAPI 应用与路由

六层护盾架构第五层。
处理 HTTP 请求/响应，做参数解析和序列化，调用 Service 层执行业务逻辑。
依赖: 所有下层 (Types, Config, Repo, Service)
"""

from .app import app

__all__ = ["app"]
