"""主启动入口

首次运行：创建数据库表 → 种子默认管理员 → 启动 FastAPI 服务。

可直接运行此文件，或使用 uvicorn CLI 以获得热重载等特性：
  uvicorn backend.runtime.app:app --reload --port 8000
"""

from backend.config.settings import ensure_data_dirs
from backend.repo.database import create_all, seed_default_admin

ensure_data_dirs()
create_all()
seed_default_admin()

if __name__ == "__main__":
    import uvicorn
    from backend.config.settings import settings
    uvicorn.run("backend.runtime.app:app", host=settings.host, port=settings.port, reload=True)
