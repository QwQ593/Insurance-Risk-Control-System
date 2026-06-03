"""
模型离线评估脚本

功能：
  1. 从原始 xlsx 数据集中随机抽取 5% 样本
  2. 使用算法组提供的模型文件进行批量预测
  3. 将预测结果与真实标签（CL_LINE_STATUS）对比
  4. 输出 AUC、准确率、精确率、召回率、F1 等指标
  5. 分析风险评分分布与真实拒赔率的关系

用法：
  cd model_re_eval/src
  python evaluate_model.py

依赖：
  pip install pandas numpy scikit-learn lightgbm joblib openpyxl
"""

import sys
from pathlib import Path

import numpy as np
import pandas as pd
from joblib import load

BASE_DIR = Path(__file__).resolve().parent.parent.parent
MODEL_DIR = BASE_DIR / "current-code-05-18" / "app_data" / "models"
DATA_PATH = Path(__file__).resolve().parent.parent / "data-14-01.xlsx"
FEATURE_IMPL_DIR = BASE_DIR / "current-code-05-18" / "backend" / "service" / "risk_impl"

if str(FEATURE_IMPL_DIR) not in sys.path:
    sys.path.insert(0, str(FEATURE_IMPL_DIR))

from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)

SAMPLE_RATIO = 0.2
RANDOM_SEED = 42

MODEL_INPUT_COLUMNS = [
    "APP_AMT",
    "FX_RATE",
    "NO_OF_YR",
    "CWF_AMT_DAY",
    "BEN_HEAD",
    "BEN_HEAD_TYPE",
    "BEN_TYPE",
    "DIAG_CODE",
    "KIND_CODE",
    "MBR_TYPE",
    "PROV_LEVEL",
    "PROV_CODE",
    "PROV_DEPT",
    "SCMA_OID_COUNTRY_TREATMENT",
    "SCMA_OID_PROD_TYPE",
    "SCMA_OID_CL_TYPE",
    "INCUR_DATE_FROM",
    "INCUR_DATE_TO",
    "CRT_DATE",
]


def load_data(path: Path) -> pd.DataFrame:
    print(f"[1/5] 加载数据: {path}")
    df = pd.read_excel(path, engine="openpyxl")
    print(f"      总行数: {len(df)}, 列数: {len(df.columns)}")
    return df


def build_label(df: pd.DataFrame) -> pd.Series:
    label = (df["CL_LINE_STATUS"] == "RJ").astype(int)
    return label.rename("label")


def sample_data(df: pd.DataFrame, labels: pd.Series, ratio: float, seed: int) -> tuple[pd.DataFrame, pd.Series]:
    print(f"[2/5] 分层抽样 {ratio*100:.0f}% (seed={seed})")
    rng = np.random.RandomState(seed)

    pos_idx = labels[labels == 1].index
    neg_idx = labels[labels == 0].index

    n_pos = max(1, int(len(pos_idx) * ratio))
    n_neg = max(1, int(len(neg_idx) * ratio))

    sampled_pos = rng.choice(pos_idx, size=n_pos, replace=False)
    sampled_neg = rng.choice(neg_idx, size=n_neg, replace=False)
    sampled_idx = np.concatenate([sampled_pos, sampled_neg])
    rng.shuffle(sampled_idx)

    df_sampled = df.loc[sampled_idx].reset_index(drop=True)
    labels_sampled = labels.loc[sampled_idx].reset_index(drop=True)

    print(f"      抽样后行数: {len(df_sampled)}")
    print(f"      正样本(拒赔): {labels_sampled.sum()}, 负样本(通过): {len(labels_sampled) - labels_sampled.sum()}")
    return df_sampled, labels_sampled


def prepare_features(df: pd.DataFrame) -> pd.DataFrame:
    records = []
    for _, row in df.iterrows():
        records.append(
            {
                "APP_AMT": row.get("APP_AMT", 0) if pd.notna(row.get("APP_AMT")) else 0,
                "FX_RATE": row.get("FX_RATE", 1) if pd.notna(row.get("FX_RATE")) else 1,
                "NO_OF_YR": row.get("NO_OF_YR", 1) if pd.notna(row.get("NO_OF_YR")) else 1,
                "CWF_AMT_DAY": row.get("CWF_AMT_DAY", 0) if pd.notna(row.get("CWF_AMT_DAY")) else 0,
                "BEN_HEAD": str(row.get("BEN_HEAD", "DEFAULT")) if pd.notna(row.get("BEN_HEAD")) else "DEFAULT",
                "BEN_HEAD_TYPE": str(row.get("BEN_HEAD_TYPE", "DEFAULT")) if pd.notna(row.get("BEN_HEAD_TYPE")) else "DEFAULT",
                "BEN_TYPE": str(row.get("BEN_TYPE", "DEFAULT")) if pd.notna(row.get("BEN_TYPE")) else "DEFAULT",
                "DIAG_CODE": str(row.get("DIAG_CODE", "DEFAULT")) if pd.notna(row.get("DIAG_CODE")) else "DEFAULT",
                "KIND_CODE": str(row.get("KIND_CODE", "DEFAULT")) if pd.notna(row.get("KIND_CODE")) else "DEFAULT",
                "MBR_TYPE": str(row.get("MBR_TYPE", "DEFAULT")) if pd.notna(row.get("MBR_TYPE")) else "DEFAULT",
                "PROV_LEVEL": str(row.get("PROV_LEVEL", "未知")) if pd.notna(row.get("PROV_LEVEL")) else "未知",
                "PROV_CODE": str(row.get("PROV_CODE", "DEFAULT")) if pd.notna(row.get("PROV_CODE")) else "DEFAULT",
                "PROV_DEPT": str(row.get("PROV_DEPT", "DEFAULT")) if pd.notna(row.get("PROV_DEPT")) else "DEFAULT",
                "SCMA_OID_COUNTRY_TREATMENT": str(row.get("SCMA_OID_COUNTRY_TREATMENT", "DEFAULT")) if pd.notna(row.get("SCMA_OID_COUNTRY_TREATMENT")) else "DEFAULT",
                "SCMA_OID_PROD_TYPE": str(row.get("SCMA_OID_PROD_TYPE", "DEFAULT")) if pd.notna(row.get("SCMA_OID_PROD_TYPE")) else "DEFAULT",
                "SCMA_OID_CL_TYPE": str(row.get("SCMA_OID_CL_TYPE", "CL_TYPE_M")) if pd.notna(row.get("SCMA_OID_CL_TYPE")) else "CL_TYPE_M",
                "INCUR_DATE_FROM": str(row["INCUR_DATE_FROM"]) if pd.notna(row.get("INCUR_DATE_FROM")) else pd.Timestamp.now().strftime("%Y-%m-%d"),
                "INCUR_DATE_TO": str(row["INCUR_DATE_TO"]) if pd.notna(row.get("INCUR_DATE_TO")) else str(row.get("INCUR_DATE_FROM", pd.Timestamp.now().strftime("%Y-%m-%d"))),
                "CRT_DATE": str(row.get("CRT_DATE", pd.Timestamp.now().strftime("%Y-%m-%d"))) if pd.notna(row.get("CRT_DATE")) else pd.Timestamp.now().strftime("%Y-%m-%d"),
            }
        )
    return pd.DataFrame(records)


def load_model_components(model_dir: Path):
    print(f"[3/5] 加载模型组件: {model_dir}")
    model = load(model_dir / "best_lgb_model.pkl")
    pipeline = load(model_dir / "feature_pipeline.pkl")
    feature_names = load(model_dir / "feature_names.pkl")

    selector_path = model_dir / "feature_selector.pkl"
    selector = load(selector_path) if selector_path.exists() else None

    thresholds_path = model_dir / "risk_thresholds.pkl"
    thresholds = load(thresholds_path) if thresholds_path.exists() else {"low": 30, "high": 70}

    print(f"      特征数: {len(feature_names)}")
    print(f"      阈值: {thresholds}")
    print(f"      特征选择器: {'有' if selector is not None else '无'}")
    return model, pipeline, feature_names, selector, thresholds


def predict(model, pipeline, feature_names, selector, df_features: pd.DataFrame) -> tuple[np.ndarray, np.ndarray]:
    print(f"[4/5] 特征工程 + 模型预测 ({len(df_features)} 条)")
    X = pipeline.transform(df_features)

    if selector is not None:
        X = selector.transform(X)
    else:
        available = [f for f in feature_names if f in X.columns]
        X = X[available]

    proba_matrix = model.predict_proba(X)
    print(f"      model.classes_ = {model.classes_}")
    print(f"      proba_matrix.shape = {proba_matrix.shape}")
    print(f"      前3样本的 predict_proba: {proba_matrix[:3]}")
    print(f"      [:, 1] 均值: {proba_matrix[:, 1].mean():.4f}")
    print(f"      [:, 0] 均值: {proba_matrix[:, 0].mean():.4f}")
    return proba_matrix[:, 0], proba_matrix[:, 1]


def evaluate(y_true: np.ndarray, y_proba: np.ndarray, thresholds: dict):
    print(f"[5/5] 评估结果")
    print("=" * 70)

    auc = roc_auc_score(y_true, y_proba)
    print(f"\nAUC: {auc:.4f}")

    scores = (y_proba * 100).round(1)

    low_thr = thresholds.get("low", 30)
    high_thr = thresholds.get("high", 70)

    risk_levels = np.where(scores <= low_thr, 0, np.where(scores <= high_thr, 1, 2))

    y_pred = (y_proba >= 0.5).astype(int)
    acc = accuracy_score(y_true, y_pred)
    prec = precision_score(y_true, y_pred, zero_division=0)
    rec = recall_score(y_true, y_pred, zero_division=0)
    f1 = f1_score(y_true, y_pred, zero_division=0)

    print(f"阈值=0.5 时:")
    print(f"  准确率: {acc:.4f}")
    print(f"  精确率: {prec:.4f}")
    print(f"  召回率: {rec:.4f}")
    print(f"  F1:     {f1:.4f}")
    print()
    print("混淆矩阵:")
    cm = confusion_matrix(y_true, y_pred)
    print(f"  TN={cm[0][0]:5d}  FP={cm[0][1]:5d}")
    print(f"  FN={cm[1][0]:5d}  TP={cm[1][1]:5d}")
    print()
    print(classification_report(y_true, y_pred, target_names=["通过", "拒赔"]))

    print("=" * 70)
    print("风险等级分布与真实拒赔率:")
    print("-" * 70)
    for level, label in [(0, "低风险"), (1, "中风险"), (2, "高风险")]:
        mask = risk_levels == level
        count = mask.sum()
        if count == 0:
            print(f"  {label} (评分{'<=' if level == 0 else '<=' if level == 1 else '>'}{low_thr if level == 0 else high_thr if level == 1 else high_thr}): {count:5d} 条, 无数据")
            continue
        rej_count = y_true[mask].sum()
        rej_rate = rej_count / count * 100
        print(f"  {label}: {count:5d} 条, 真实拒赔 {int(rej_count):4d} 条 ({rej_rate:.1f}%)")

    print("-" * 70)
    print("评分分位数:")
    for pct in [10, 25, 50, 75, 90, 95, 99]:
        print(f"  P{pct:2d}: {np.percentile(scores, pct):.1f}")

    print("-" * 70)
    print("真实拒赔率按评分十分位:")
    for decile in range(10):
        lo = np.percentile(scores, decile * 10)
        hi = np.percentile(scores, (decile + 1) * 10)
        if decile == 9:
            mask = scores >= lo
        else:
            mask = (scores >= lo) & (scores < hi)
        count = mask.sum()
        if count == 0:
            continue
        rej_rate = y_true[mask].sum() / count * 100
        print(f"  [{lo:5.1f}, {hi:5.1f}): {count:4d} 条, 拒赔率 {rej_rate:.1f}%")


def main():
    print("=" * 70)
    print("保险风控模型离线评估")
    print("=" * 70)
    print()

    df = load_data(DATA_PATH)
    labels = build_label(df)
    df_sampled, labels_sampled = sample_data(df, labels, SAMPLE_RATIO, RANDOM_SEED)
    df_features = prepare_features(df_sampled)
    model, pipeline, feature_names, selector, thresholds = load_model_components(MODEL_DIR)
    proba_class0, proba_class1 = predict(model, pipeline, feature_names, selector, df_features)

    print()
    print("=" * 70)
    print("【评估 A】使用 predict_proba[:, 1]（默认索引）")
    print("=" * 70)
    evaluate(labels_sampled.values, proba_class1, thresholds)

    print()
    print("=" * 70)
    print("【评估 B】使用 predict_proba[:, 0]（取反方向）")
    print("=" * 70)
    evaluate(labels_sampled.values, proba_class0, thresholds)

    print()
    print("=" * 70)
    print("评估完成")
    print("=" * 70)


if __name__ == "__main__":
    main()
