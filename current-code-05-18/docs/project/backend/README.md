# 后端架构总览

> 基于 `docs/agent_guide/develop_guide.md` 的六层护盾架构。

## 层级结构

| 层 | 目录 | 职责 | 依赖方向 |
|----|------|------|----------|
| **Types** | `backend/types/` | Pydantic Schema、枚举，数据的"绝对真理" | 无（根） |
| **Config** | `backend/config/` | 环境变量、常量、开关 | → Types |
| **Repo** | `backend/repo/` | 数据持久化接口（Protocol）+ SQLAlchemy 实现 | → Types, Config |
| **Service** | `backend/service/` | 纯业务逻辑，与 HTTP/DB 解耦 | → Types, Config, Repo |
| **Runtime** | `backend/runtime/` | FastAPI 路由、请求/响应适配 | → 所有下层 |
| **UI** | （本项目不涉及） | 前端 | - |

依赖方向：**只能向前，不能向后**。

## 数据目录约定

所有由系统运行时读取和写入的数据库文件统一存放在项目根目录下的 **`./data/`** 目录中。

- 默认数据库路径：`data/riskcontrol.db`（可在 `config/settings.py` 中修改 `database_url`）
- `data/` 目录下的 `.gitignore` 排除了所有 `*.db` 文件，数据库不纳入版本管理

## 首次启动

系统首次启动时自动创建默认管理员账户：
- 用户名：`admin`
- 密码：`admin123`
- 可通过 `config/settings.py` 中的 `default_admin_username` / `default_admin_password` 修改

调用 `seed_default_admin()` 即可（在 `backend/repo/database.py` 中定义）。

## 数据库表结构 (accounts)

参见各数据域的 Repo 实现文件（`backend/repo/impl/account.py` 中的 ORM 模型定义）。

## 数据域文档索引

按数据域组织，每篇覆盖该域的 Types → Repo → Service → 关键不变量：

| 文档 | 对应数据域 | 现有代码成熟度 |
|------|-----------|--------------|
| [account.md](./account.md) | 账户、认证、角色管理 | 🆕 全部新建 |
| [claim.md](./claim.md) | 案件、提交版本、费用明细 | 📝 需要修改 |
| [review.md](./review.md) | 审核批次、明细裁决 | ✅ 基本就绪 |
| [risk.md](./risk.md) | 风险结果、算法接入 | ✅ 基本就绪 |
| [payment.md](./payment.md) | 模拟支付 | ✅ 基本就绪 |
| [dashboard.md](./dashboard.md) | 统计与看板 | ✅ 基本就绪 |

## 实现顺序建议

1. **account**（新建）→ 所有其他域都依赖认证
2. **claim**（修改）→ 核心业务链路，需要补 `created_by`、移除 `operator_id`
3. **review** → 依赖 claim，需要 `reviewer_id` 从 session 获取
4. **payment + risk + dashboard** → 并行推进

## 与 `interface/` 的关系

`docs/project/interface/` 定义了 API 契约（JSON 请求/响应示例）。每篇 backend 文档末尾的"差异清单"会明确指出：当前代码与 interface 契约的差距在哪里、需要改什么。
