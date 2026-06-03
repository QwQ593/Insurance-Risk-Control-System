# RiskControl

健康保险理赔风控系统 —— 教学演示型原型。

## 快速启动

```bash
uv sync
uvicorn backend.runtime.app:app --reload --port 8000
python -m pytest tests/ -v
```

默认管理员：`admin` / `admin123`
交互式 API 文档：`http://localhost:8000/docs`
