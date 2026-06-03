# 风险模型交付代码合并计划

## 一、现状分析

### 1.1 后端已有的风险模块架构

后端已经为风险模型预留了完整的接口和占位，架构非常清晰：

| 层级 | 文件 | 当前状态 |
|------|------|----------|
| **Types** | `types/enums.py` | 已定义 RiskLevel、ReviewPriority、HitRuleSeverity 等全部枚举 |
| **Types** | `types/risk_input.py` | 已定义 ClaimRiskInput、ClaimLineRiskInput 输入类型 |
| **Types** | `types/risk.py` | 已定义 RiskResult、LineRiskResult、HitRule、FocusLine、ModelResult 输出类型 |
| **Service** | `service/risk.py` | 已定义 RiskEvalPort 协议 + evaluate_submission_risk() 适配函数 |
| **Service** | `service/risk_adapter.py` | 已定义 NullRiskPort 空实现占位符 |
| **Runtime** | `runtime/claims.py` | 已在 create_claim / resubmit_claim 中注入 `risk=NullRiskPort()` |

**关键发现：后端确实已为风险模型预留好了接口。** 接入方式正如 algo/README.md §5 所述——只需将 `NullRiskPort()` 替换为 `RealRiskPort()`。

### 1.2 交付代码结构

```
risk_model_delivery/
├── enums.py                  # 枚举（与后端完全一致）
├── risk_input_types.py       # 输入类型（新增 prov_dept 字段）
├── risk_types.py             # 输出类型（有差异，见下文）
├── risk_impl.py              # 核心实现：RealRiskPort
├── feature/                  # 特征工程模块（pkl 反序列化依赖）
│   ├── __init__.py
│   ├── preprocessing.py      # FeaturePreprocessor
│   ├── feature_builder.py    # FeatureBuilder
│   ├── feature_selector.py   # FeatureSelector
│   └── pipeline.py           # 训练管道
├── config/
│   └── config.py             # 特征定义、模型参数
└── saved_models/             # 模型文件
    ├── best_lgb_model.pkl
    ├── feature_pipeline.pkl
    ├── feature_names.pkl
    ├── feature_selector.pkl
    └── risk_thresholds.pkl
```

---

## 二、差异分析（关键冲突点）

### 2.1 类型差异汇总

| 差异点 | 后端 (`types/risk.py`) | 交付 (`risk_types.py`) | 影响 | 处理方案 |
|--------|------------------------|------------------------|------|----------|
| `LineRiskResult.hit_rules` | `list[HitRule]` (默认 `[]`) | `list[HitRule] \| None` (默认 `None`) | Pydantic 序列化/反序列化 | **以后端为准**，交付代码中 `hit_rules=None` 改为 `hit_rules=[]` |
| `LineRiskResult.classifier_level` | `RiskLevel \| None` | `str \| None` | 类型不一致，后端期望枚举 | **以后端为准**，交付代码中 `risk_levels[i].value` 改为 `risk_levels[i]` |
| `HitRule` 字段差异 | 无 `reason`/`score` 字段 | 多出 `reason: str \| None` 和 `score: float \| None` | 后端不识别额外字段 | **以后端为准**，删除多余字段（或扩展后端，见方案讨论） |
| `FocusLine.focus_reason` | 字段名 `reason` | 字段名 `focus_reason` | 字段名不一致 | **以后端为准**，统一为 `reason` |
| `ModelResult.description` | 字段名 `summary` | 字段名 `description` | 字段名不一致 | **以后端为准**，统一为 `summary` |
| `ClaimLineRiskInput.prov_dept` | 不存在 | 新增字段 | 后端输入类型需扩展 | **扩展后端**，添加 `prov_dept` 字段 |

### 2.2 导入路径差异

交付代码使用扁平导入（`from enums import ...`），后端使用包相对导入（`from ..types.enums import ...`）。合并时需要将交付代码的导入路径改为后端规范。

### 2.3 模型文件与特征工程模块的归属

`feature/`、`config/`、`saved_models/` 是模型运行时的必要依赖。它们不属于后端六层架构的任何一层，而是算法模块的内部实现细节。需要决定放置位置。

---

## 三、合并方案

### 方案 A：最小侵入——仅修改接入点（推荐）

**核心思路**：后端类型定义是"契约"，交付代码的 `RealRiskPort` 是"实现"。契约不动，实现适配契约。

#### 3A.1 Types 层修改

**`types/risk_input.py`** — 新增 `prov_dept` 字段：

```python
class ClaimLineRiskInput(BaseModel):
    # ... 现有字段 ...
    prov_dept: str | None = Field(default=None, description="医院科室")  # 新增
```

**`types/risk.py`** — 不修改。后端已有定义完全满足需求。

#### 3A.2 Service 层修改

**`service/risk.py`** — `evaluate_submission_risk()` 中补充 `prov_dept` 提取：

```python
line_inputs = [
    ClaimLineRiskInput(
        # ... 现有字段 ...
        prov_dept=line.prov_dept,  # 新增
    )
    for line in lines
]
```

但这里有个问题：`ClaimLine` 类型中没有 `prov_dept` 字段。需要同步扩展。

**`types/claim_line.py`** — `ClaimLine` 和 `ClaimLineCreate` 新增 `prov_dept`：

```python
class ClaimLine(BaseModel):
    # ... 现有字段 ...
    prov_dept: str | None = Field(default=None, description="医院科室")

class ClaimLineCreate(BaseModel):
    # ... 现有字段 ...
    prov_dept: str | None = Field(default=None, description="医院科室")
```

**`service/risk_adapter.py`** — 保留 `NullRiskPort` 不变（作为开发/测试 fallback），新增导入 `RealRiskPort`。

#### 3A.3 Runtime 层修改

**`runtime/claims.py`** — 替换风险端口：

```python
# 原来：
from ..service.risk_adapter import NullRiskPort
risk = NullRiskPort()

# 改为：
from ..service.risk_impl import RealRiskPort
_risk_port = RealRiskPort()  # 应用级单例
# 在 route_create / route_resubmit 中使用 risk=_risk_port
```

同时 `LineCreateBody` 新增 `prov_dept` 字段。

#### 3A.4 新增文件

**`service/risk_impl.py`** — 将交付代码的 `RealRiskPort` 适配后端导入路径后放入此文件：

- 导入改为后端相对导入：`from ..types.enums import RiskLevel, ReviewPriority`
- `hit_rules=None` → `hit_rules=[]`（匹配后端类型）
- `classifier_level=risk_levels[i].value` → `classifier_level=risk_levels[i]`（匹配 RiskLevel 枚举类型）
- 移除对 `HitRule.reason`、`HitRule.score` 的使用
- 移除对 `FocusLine.focus_reason` 的使用，改为 `FocusLine.reason`

**`service/feature/`** — 将交付代码的 `feature/` 目录整体放入 `service/` 下：

- 这是 `feature_pipeline.pkl` 反序列化的必要依赖
- 放在 Service 层下是因为它是业务逻辑的一部分（特征工程）
- 内部导入 `from feature.feature_builder import ...` 需改为 `from .feature_builder import ...`

**`service/config/`** — 将交付代码的 `config/config.py` 放入 `service/config/`：

- 同理，是特征工程的配置依赖
- 注意：这与后端已有的 `backend/config/` 是不同模块，需要重命名避免冲突

**`saved_models/`** — 放在项目根目录或 `app_data/` 下：

- 模型文件不属于代码层，属于运行时数据
- 建议放在 `app_data/models/` 下，与 `app_data/database/` 平级

#### 3A.5 Config 层修改

**`config/settings.py`** — 新增模型路径配置：

```python
model_dir: str = "app_data/models"
"""风险模型文件目录。"""
```

#### 3A.6 Repo 层修改

**`repo/impl/_convert.py`** — `claim_line_from_row` 新增 `prov_dept` 字段映射。

**`repo/models.py`** — `ClaimLineModel` 新增 `prov_dept` 列。

#### 3A.7 数据库迁移

需要在 SQLite 的 claim_line 表中新增 `prov_dept` 列。

---

### 方案 B：扩展后端类型——以交付代码为准

**核心思路**：交付代码是算法组的最终产出，后端类型向交付代码对齐。

#### 与方案 A 的区别

1. `HitRule` 新增 `reason` 和 `score` 字段
2. `FocusLine.focus_reason` 替代 `FocusLine.reason`
3. `ModelResult.description` 替代 `ModelResult.summary`
4. `LineRiskResult.classifier_level` 类型改为 `str | None`

#### 方案 B 的问题

- **破坏已有契约**：后端其他模块（如 `_convert.py`、`claim.py`）已经在使用 `FocusLine.reason`、`ModelResult.summary`，改名会导致连锁修改
- **类型安全性降低**：`classifier_level: str | None` 丧失了枚举约束，任何字符串都能通过
- **违反单一真相来源**：后端是类型的定义者，算法组是类型的使用者

#### 结论

**不推荐方案 B**。后端类型定义是系统契约，应保持稳定。算法组的实现应适配后端契约，而非反过来。

---

### 方案 C：混合方案——选择性扩展

**核心思路**：后端类型保持不变，但对有业务价值的字段进行扩展。

#### 具体扩展

1. **`HitRule` 新增 `reason` 和 `score`** — 这两个字段对审核人员有实际价值，且不影响已有代码（都是 Optional）
2. **`FocusLine` 保持 `reason` 不变** — 交付代码的 `focus_reason` 改为 `reason`
3. **`ModelResult` 保持 `summary` 不变** — 交付代码的 `description` 改为 `summary`
4. **`LineRiskResult.classifier_level` 保持 `RiskLevel | None`** — 交付代码传入枚举值而非字符串

#### 方案 C 的优势

- 在不破坏已有契约的前提下，丰富了规则命中的信息量
- `HitRule.reason` 和 `HitRule.score` 是审核人员判断的重要参考
- 新增字段均为 Optional，对已有代码零影响

---

## 四、推荐方案及理由

**推荐方案 A（最小侵入）**，理由如下：

1. **风险最低**：后端类型不变，只做"接入一行代码"式的替换
2. **符合 algo 规范**：README.md §5 明确说"后端调整输入/输出类型"，但调整方向是按算法组字段说明微调，而非推翻重写
3. **`HitRule.reason`/`score` 的价值待定**：当前 LightGBM 模型不输出规则命中，这两个字段始终为空，扩展意义不大
4. **后续可迭代**：如果未来算法组增加了规则引擎，再扩展 `HitRule` 也不迟

**如果审核页面确实需要更丰富的规则命中信息，则升级为方案 C。**

---

## 五、详细执行步骤（以方案 A 为准）

### 步骤 1：扩展输入类型

| 文件 | 修改内容 |
|------|----------|
| `types/risk_input.py` | `ClaimLineRiskInput` 新增 `prov_dept: str \| None` |
| `types/claim_line.py` | `ClaimLine` 和 `ClaimLineCreate` 新增 `prov_dept: str \| None` |
| `runtime/claims.py` | `LineCreateBody` 新增 `prov_dept: str \| None` |

### 步骤 2：放置算法模块依赖

| 操作 | 说明 |
|------|------|
| 创建 `service/feature/` | 复制交付代码的 `feature/` 目录，修改内部导入为相对导入 |
| 创建 `service/algo_config/` | 复制交付代码的 `config/config.py`，重命名避免与后端 `config/` 冲突 |
| 创建 `app_data/models/` | 复制 `saved_models/` 下的 5 个 pkl 文件 |

### 步骤 3：创建 RealRiskPort 适配层

| 文件 | 修改内容 |
|------|----------|
| 新建 `service/risk_impl.py` | 从交付代码移植 `RealRiskPort`，适配后端导入路径和类型 |

适配要点：
- `from ..types.enums import RiskLevel, ReviewPriority` 替代 `from enums import ...`
- `from ..types.risk_input import ClaimRiskInput, ClaimLineRiskInput` 替代 `from risk_input_types import ...`
- `from ..types.risk import RiskResult, LineRiskResult, HitRule, FocusLine, ModelResult` 替代 `from risk_types import ...`
- `hit_rules=None` → `hit_rules=[]`
- `classifier_level=risk_levels[i].value` → `classifier_level=risk_levels[i]`
- 模型目录默认路径改为 `app_data/models/` 或从 `settings` 读取
- `feature/` 和 `algo_config/` 的导入改为相对导入

### 步骤 4：接入 Runtime 层

| 文件 | 修改内容 |
|------|----------|
| `runtime/claims.py` | 导入 `RealRiskPort`，替换 `NullRiskPort()` 为 `RealRiskPort()` 单例 |
| `runtime/claims.py` | `route_create` 和 `route_resubmit` 中传入 `prov_dept` |

### 步骤 5：扩展 Service 层数据提取

| 文件 | 修改内容 |
|------|----------|
| `service/risk.py` | `evaluate_submission_risk()` 中 `ClaimLineRiskInput` 新增 `prov_dept=line.prov_dept` |

### 步骤 6：扩展 Repo 层

| 文件 | 修改内容 |
|------|----------|
| `repo/models.py` | `ClaimLineModel` 新增 `prov_dept` 列 |
| `repo/impl/_convert.py` | `claim_line_from_row` 新增 `prov_dept` 映射 |

### 步骤 7：扩展 Config 层

| 文件 | 修改内容 |
|------|----------|
| `config/settings.py` | 新增 `model_dir: str = "app_data/models"` |

### 步骤 8：数据库迁移

在 `repo/database.py` 或启动脚本中，对已有 SQLite 数据库执行：
```sql
ALTER TABLE claim_line ADD COLUMN prov_dept VARCHAR DEFAULT NULL;
```

---

## 六、需要讨论的决策点

### 决策 1：`feature/` 和 `algo_config/` 的放置位置

| 选项 | 位置 | 优点 | 缺点 |
|------|------|------|------|
| **A** | `service/feature/` + `service/algo_config/` | 与 `risk_impl.py` 同层，导入简单 | 算法模块的内部实现混入 Service 层 |
| **B** | 项目根目录 `algo/` | 算法模块独立，边界清晰 | 需要调整 `sys.path` 或使用绝对导入 |
| **C** | `service/risk_impl/` 包（目录） | 将 RealRiskPort + feature + config 封装为一个子包 | 改动较大，需要将 risk_impl.py 改为包 |

**推荐选项 A**：最简单，且 `feature/` 和 `algo_config/` 本质上是 `risk_impl.py` 的内部依赖，放在 Service 层下符合"Service 依赖 Types/Config/Repo"的规则。算法模块的内部实现细节不会泄漏到 Service 层的公开接口中。

### 决策 2：模型文件的放置位置

| 选项 | 位置 | 优点 | 缺点 |
|------|------|------|------|
| **A** | `app_data/models/` | 与 `app_data/database/` 平级，运行时数据统一管理 | 需要确保目录存在 |
| **B** | `backend/saved_models/` | 与代码在一起，部署简单 | 模型文件不属于代码，混入源码目录不优雅 |

**推荐选项 A**：模型文件是运行时数据，不应与源码混放。

### 决策 3：是否保留 NullRiskPort

| 选项 | 说明 |
|------|------|
| **保留** | 作为开发/测试 fallback，当模型文件不可用时降级为空实现 |
| **移除** | 简化代码，生产环境必须使用 RealRiskPort |

**推荐保留**：NullRiskPort 的存在不影响生产环境，但在本地开发（无模型文件）时非常有用。可以通过配置开关切换：

```python
# runtime/claims.py
from ..config.settings import settings

if settings.model_dir and Path(settings.model_dir).exists():
    from ..service.risk_impl import RealRiskPort
    _risk_port = RealRiskPort(model_dir=settings.model_dir)
else:
    from ..service.risk_adapter import NullRiskPort
    _risk_port = NullRiskPort()
```

### 决策 4：`ClaimLine` 是否真的需要 `prov_dept`

`prov_dept` 在当前数据流中的来源不明确：
- 前端 `LineCreateBody` 中没有此字段
- 数据库 `ClaimLineModel` 中没有此列
- `ClaimLine` 类型中没有此属性

如果 `prov_dept` 在实际业务数据中不存在，那么 `evaluate_submission_risk()` 传入的 `prov_dept` 始终为 `None`，模型内部会用默认值 `"DEFAULT"` 替代。

**两种处理方式**：

| 方式 | 说明 |
|------|------|
| **A：全链路扩展** | 前端 → API → ClaimLine → ClaimLineRiskInput 全部加 `prov_dept` |
| **B：仅在风控输入层扩展** | 只在 `ClaimLineRiskInput` 加 `prov_dept`，`evaluate_submission_risk()` 中硬编码为 `None` |

**推荐方式 B**：当前数据源不包含 `prov_dept`，全链路扩展是过度设计。等数据源真正提供此字段时再扩展全链路。

---

## 七、依赖清单

合并后后端新增的 Python 包依赖：

| 包 | 用途 | 当前是否已安装 |
|----|------|----------------|
| `lightgbm` | 模型推理 | 否 |
| `pandas` | DataFrame 转换 | 否 |
| `numpy` | 数值计算 | 否 |
| `scikit-learn` | 特征预处理 | 否 |
| `category_encoders` | TargetEncoder | 否 |
| `joblib` | 模型加载 | 是（sklearn 依赖） |
| `loguru` | 特征工程日志 | 需确认 |

需要在 `requirements.txt` 中补充这些依赖。

---

## 八、风险评估

| 风险 | 概率 | 影响 | 缓解措施 |
|------|------|------|----------|
| pkl 反序列化因环境差异失败 | 中 | 高 | 确保部署环境与训练环境 Python/numpy 版本一致 |
| feature_pipeline.pkl 内部引用路径变化导致加载失败 | 中 | 高 | 合并后立即运行集成测试验证 |
| 新增依赖（lightgbm 等）与现有包冲突 | 低 | 中 | 使用虚拟环境隔离 |
| `prov_dept` 全链路扩展遗漏 | 低 | 低 | 方案 B 仅在风控输入层扩展，避免全链路改动 |
| 数据库迁移失败 | 低 | 中 | SQLite ALTER TABLE 是原子操作，风险极低 |

---

## 九、验证计划

合并完成后需验证：

1. **单元验证**：`RealRiskPort` 能否正常加载模型并返回符合后端类型的结果
2. **集成验证**：`create_claim()` → `evaluate_submission_risk()` → `_fill_risk_results()` 全链路通过
3. **API 验证**：`POST /api/claims` 返回的结果中包含真实风险评分
4. **降级验证**：模型文件不存在时，`NullRiskPort` 仍能正常工作
5. **类型验证**：`LineRiskResult.classifier_level` 是 `RiskLevel` 枚举而非字符串
