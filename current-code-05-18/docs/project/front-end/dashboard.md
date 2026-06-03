# 管理看板

> 仅提供最低限度约束，不限定 UI 布局和交互细节。

## 对应 API 端点

| 接口 | 方法 | 用途 |
|------|------|------|
| `/api/dashboard/summary` | GET | 获取指标卡片数据 |
| `/api/dashboard/process-status-distribution` | GET | 获取案件流程状态分布 |
| `/api/dashboard/line-status-distribution` | GET | 获取明细状态分布 |
| `/api/dashboard/risk-level-distribution` | GET | 获取风险等级分布 |
| `/api/dashboard/payment-status-distribution` | GET | 获取支付状态分布 |

## 角色要求

仅管理人员可访问。

## 必须覆盖的功能

1. 展示核心指标卡片（至少含以下 6 个，允许补充更多）：
   - 案件总数
   - 待审核案件数
   - 初次拒绝率
   - 总体通过率
   - 终结率
   - 支付成功率
2. 展示案件流程状态分布
3. 展示明细状态分布
4. 展示风险等级分布
5. 展示支付状态分布
6. 支持按日期范围筛选（`start_date` / `end_date`，格式 YYYY-MM-DD）

## 接口约束

- 分布接口返回统一格式 `{ items: [{ code, label, count, ratio }, ...] }`
- 比率类指标取值建议为 0 到 1，前端按需格式化为百分比
- 日期筛选为可选参数，不传则返回全部数据

## UI 自由度说明

前端可自行决定：
- 指标卡片的视觉样式（数字、仪表盘、进度条等）
- 分布数据的展示形式（饼图、柱状图、表格等）
- 图表库选择（ECharts、Chart.js 等）
- 页面网格布局
