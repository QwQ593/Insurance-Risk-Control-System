"""健康保险理赔风控模型 - 后端对接实现

实现 RiskEvalPort 协议，使用 LightGBM 模型进行风险评估。

环境: Python >= 3.11
依赖: pydantic, pandas, numpy, lightgbm, joblib, scikit-learn
"""

import warnings
from pathlib import Path

import numpy as np
import pandas as pd
from joblib import load

from enums import RiskLevel, ReviewPriority
from risk_input_types import ClaimRiskInput, ClaimLineRiskInput
from risk_types import RiskResult, LineRiskResult, HitRule

warnings.filterwarnings("ignore", category=UserWarning)


class RealRiskPort:
    """健康保险理赔风控模型对接接口。

    用途:
        后端风控模块统一调用入口，接收 Pydantic 格式的申请信息，
        返回规范格式的风险评分和等级。

    生命周期:
        1. __init__: 启动时一次性加载模型和预处理器（单例模式）
        2. evaluate(): 每次调用时接收输入、预测、返回结果（纯函数）

    数据流:
        输入 (Pydantic) -> DataFrame -> 特征预处理 -> 模型预测
        -> 阈值映射 -> 规范结果 (Pydantic) -> 输出
    """

    _instance = None

    def __init__(self, model_dir: str | None = None):
        """初始化风控模型组件。

        参数:
            model_dir: 模型文件所在目录。默认为 saved_models/

        异常:
            FileNotFoundError: 如果任意模型文件不存在
            RuntimeError: 如果模型加载失败
        """
        if model_dir is None:
            model_dir = str(Path(__file__).parent / "saved_models")

        self.model_dir = Path(model_dir)

        if not self.model_dir.exists():
            raise FileNotFoundError(f"模型目录不存在: {self.model_dir}")

        self.model_path = self.model_dir / "best_lgb_model.pkl"
        self.pipeline_path = self.model_dir / "feature_pipeline.pkl"
        self.feature_names_path = self.model_dir / "feature_names.pkl"
        self.feature_selector_path = self.model_dir / "feature_selector.pkl"
        self.thresholds_path = self.model_dir / "risk_thresholds.pkl"

        required_files = {
            "model": self.model_path,
            "feature_pipeline": self.pipeline_path,
            "feature_names": self.feature_names_path,
        }

        missing_files = [
            name for name, path in required_files.items() if not path.exists()
        ]

        if missing_files:
            raise FileNotFoundError(
                f"缺少必要的模型文件: {', '.join(missing_files)}\n"
                f"期望路径: {self.model_dir}"
            )

        try:
            print(f"[RealRiskPort] 加载LightGBM模型: {self.model_path}")
            self.model = load(self.model_path)

            print(f"[RealRiskPort] 加载特征预处理器: {self.pipeline_path}")
            self.feature_pipeline = load(self.pipeline_path)

            print(f"[RealRiskPort] 加载特征名列表: {self.feature_names_path}")
            self.feature_names = load(self.feature_names_path)

            if self.feature_selector_path.exists():
                print(f"[RealRiskPort] 加载特征选择器: {self.feature_selector_path}")
                self.feature_selector = load(self.feature_selector_path)
            else:
                print(f"[RealRiskPort] 特征选择器不存在，将用 feature_names 手动选列")
                self.feature_selector = None

            if self.thresholds_path.exists():
                print(f"[RealRiskPort] 加载风险阈值: {self.thresholds_path}")
                self.risk_thresholds = load(self.thresholds_path)
            else:
                self.risk_thresholds = {"low": 30, "high": 70}

        except Exception as e:
            raise RuntimeError(f"模型加载失败: {str(e)}") from e

        print(f"[RealRiskPort] 所有模型组件加载完成")
        print(f"[RealRiskPort] 特征数: {len(self.feature_names)}")
        print(f"[RealRiskPort] 阈值配置: {self.risk_thresholds}")

    @classmethod
    def get_instance(cls, model_dir: str | None = None) -> "RealRiskPort":
        """获取 RealRiskPort 的单例实例。"""
        if cls._instance is None:
            cls._instance = cls(model_dir=model_dir)
        return cls._instance

    def evaluate(
        self,
        claim_input: ClaimRiskInput,
        line_inputs: list[ClaimLineRiskInput],
    ) -> tuple[RiskResult, list[LineRiskResult]]:
        """评估一次提交的综合风险。

        签名遵循 RiskEvalPort 协议，必须返回元组：
        (整单级结果, 明细级结果列表)

        参数:
            claim_input: 整单级输入信息
            line_inputs: 明细级输入列表

        返回:
            tuple[RiskResult, list[LineRiskResult]]:
                1. RiskResult: 整单综合评分、等级、优先级、说明
                2. list[LineRiskResult]: 与输入 line_inputs 一一对应的明细结果
        """
        if not line_inputs:
            raise ValueError("line_inputs 不能为空")

        df = self._convert_to_dataframe(claim_input, line_inputs)

        try:
            X_processed = self.feature_pipeline.transform(df)
        except Exception as e:
            raise ValueError(
                f"特征预处理失败: {str(e)}\n"
                f"输入特征: {list(df.columns)}\n"
                f"期望特征: {self.feature_names}"
            ) from e

        if self.feature_selector is not None:
            X_processed = self.feature_selector.transform(X_processed)
        else:
            if hasattr(X_processed, "columns"):
                available = [f for f in self.feature_names if f in X_processed.columns]
                X_processed = X_processed[available]

        try:
            probabilities = self.model.predict_proba(X_processed)[:, 1]
        except Exception as e:
            raise ValueError(f"模型预测失败: {str(e)}") from e

        risk_scores = (probabilities * 100).astype(int)

        risk_levels = self._score_to_level(risk_scores)

        review_priorities = self._level_to_priority(risk_levels)

        line_results = []
        for i, line_input in enumerate(line_inputs):
            line_result = LineRiskResult(
                line_score=float(risk_scores[i]),
                line_level=risk_levels[i],
                reason_summary=self._generate_reason_summary(
                    risk_levels[i],
                    risk_scores[i],
                    line_input,
                ),
                hit_rules=None,
                classifier_score=float(probabilities[i]),
                classifier_level=risk_levels[i].value,
            )
            line_results.append(line_result)

        overall_score = float(np.mean(risk_scores))
        overall_level = self._aggregate_risk_level(risk_levels)
        review_priority = self._level_to_priority([overall_level])[0]

        risk_result = RiskResult(
            overall_score=overall_score,
            overall_level=overall_level,
            review_priority=review_priority,
            summary=self._generate_overall_summary(
                overall_score,
                overall_level,
                len(line_inputs),
                risk_levels,
            ),
            model_results=[],
            hit_rules=[],
            focus_lines=[],
        )

        return risk_result, line_results

    def _convert_to_dataframe(
        self, claim_input: ClaimRiskInput, line_inputs: list[ClaimLineRiskInput]
    ) -> pd.DataFrame:
        """将 Pydantic 输入转换为模型所需的 DataFrame 格式。

        仅做数据格式翻译，将后端规范字段映射为模型训练时的列名。
        """
        records = []
        for item in line_inputs:
            records.append(
                {
                    "APP_AMT": item.sub_amt,
                    "FX_RATE": 1.0,
                    "NO_OF_YR": 5,
                    "CWF_AMT_DAY": 0,
                    "BEN_HEAD": "医疗",
                    "BEN_HEAD_TYPE": "住院",
                    "BEN_TYPE": item.ben_type or "住院",
                    "DIAG_CODE": item.diag_code or "DEFAULT",
                    "KIND_CODE": "DEFAULT",
                    "MBR_TYPE": "个人",
                    "PROV_LEVEL": item.prov_level or "未知",
                    "PROV_CODE": item.prov_code or "DEFAULT",
                    "PROV_DEPT": getattr(item, "prov_dept", None) or "DEFAULT",
                    "SCMA_OID_COUNTRY_TREATMENT": "CN",
                    "SCMA_OID_PROD_TYPE": "DEFAULT",
                    "SCMA_OID_CL_TYPE": "CL_TYPE_M",
                    "INCUR_DATE_FROM": item.incur_date_from
                    or pd.Timestamp.now().strftime("%Y-%m-%d"),
                    "INCUR_DATE_TO": item.incur_date_to
                    or pd.Timestamp.now().strftime("%Y-%m-%d"),
                    "CRT_DATE": claim_input.created_at
                    or pd.Timestamp.now().strftime("%Y-%m-%d"),
                }
            )

        return pd.DataFrame(records)

    def _score_to_level(self, scores: np.ndarray) -> list[RiskLevel]:
        """将风险评分(0-100)映射到风险等级。

        映射规则:
            [0, 30]   -> LOW (低风险)
            [31, 69]  -> MEDIUM (中风险)
            [70, 100] -> HIGH (高风险)
        """
        levels = []
        for score in scores:
            if score <= 30:
                levels.append(RiskLevel.LOW)
            elif score <= 69:
                levels.append(RiskLevel.MEDIUM)
            else:
                levels.append(RiskLevel.HIGH)
        return levels

    def _level_to_priority(self, levels: list[RiskLevel]) -> list[ReviewPriority]:
        """将风险等级映射到复核优先级。"""
        priority_map = {
            RiskLevel.HIGH: ReviewPriority.IMMEDIATE,
            RiskLevel.MEDIUM: ReviewPriority.PRIORITY_REVIEW,
            RiskLevel.LOW: ReviewPriority.NORMAL,
        }
        return [priority_map[level] for level in levels]

    def _aggregate_risk_level(self, levels: list[RiskLevel]) -> RiskLevel:
        """聚合多个明细的风险等级为整单等级（取最高）。"""
        if RiskLevel.HIGH in levels:
            return RiskLevel.HIGH
        elif RiskLevel.MEDIUM in levels:
            return RiskLevel.MEDIUM
        else:
            return RiskLevel.LOW

    def _generate_reason_summary(
        self,
        level: RiskLevel,
        score: int,
        line_input: ClaimLineRiskInput,
    ) -> str:
        """生成明细级风险原因说明。"""
        parts = [f"风险评分{score}分({level.value}风险)"]

        if line_input.diag_code:
            parts.append(f"诊断:{line_input.diag_code}")

        if line_input.prov_level:
            parts.append(f"医疗机构等级:{line_input.prov_level}")

        if line_input.ben_type:
            parts.append(f"责任类型:{line_input.ben_type}")

        if line_input.sub_amt:
            parts.append(f"申报金额:{line_input.sub_amt:.0f}")

        return " | ".join(parts)

    def _generate_overall_summary(
        self,
        overall_score: float,
        overall_level: RiskLevel,
        total_lines: int,
        line_levels: list[RiskLevel],
    ) -> str:
        """生成整单级风险说明。"""
        high_count = sum(1 for l in line_levels if l == RiskLevel.HIGH)
        medium_count = sum(1 for l in line_levels if l == RiskLevel.MEDIUM)
        low_count = sum(1 for l in line_levels if l == RiskLevel.LOW)

        summary = (
            f"综合评分{overall_score:.1f}分({overall_level.value}风险)。"
            f"明细分布：高{high_count}条、中{medium_count}条、低{low_count}条。"
            f"建议按{self._level_to_priority([overall_level])[0].value}处理。"
        )

        return summary


def create_risk_port(model_dir: str | None = None) -> RealRiskPort:
    """工厂函数：创建 RealRiskPort 实例。"""
    return RealRiskPort(model_dir=model_dir)
