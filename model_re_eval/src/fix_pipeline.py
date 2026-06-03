"""
修复 feature_pipeline.pkl 中的 TargetEncoder 兼容性问题。

原因：模型文件用 category_encoders 2.9.0 训练，但当前环境是 2.8.1。
反序列化后 TargetEncoder 的内部映射使用整数索引而非实际类别值，
导致 transform 时所有类别都回退到全局均值。

修复方案：用原始训练数据重新拟合 TargetEncoder，替换 pipeline 中的编码器。

用法：
  cd model_re_eval/src
  python fix_pipeline.py
"""

import sys
from pathlib import Path
import shutil
import pandas as pd
import numpy as np
from joblib import dump, load

BASE_DIR = Path(__file__).resolve().parent.parent.parent
MODEL_DIR = BASE_DIR / "current-code-05-18" / "app_data" / "models"
DATA_PATH = Path(__file__).resolve().parent.parent / "data-14-01.xlsx"
ALGO_CONFIG_DIR = BASE_DIR / "current-code-05-18" / "backend" / "service" / "risk_impl" / "algo_config"
if str(ALGO_CONFIG_DIR.parent) not in sys.path:
    sys.path.insert(0, str(ALGO_CONFIG_DIR.parent))

from feature.feature_builder import FeatureBuilder
from feature.preprocessing import FeaturePreprocessor
from feature.feature_selector import FeatureSelector
from algo_config.config import FEATURE_CONFIG

pipeline_path = MODEL_DIR / "feature_pipeline.pkl"
backup_path = MODEL_DIR / "feature_pipeline.pkl.bak"
selector_path = MODEL_DIR / "feature_selector.pkl"

print("[1/5] 备份原始文件")
if not backup_path.exists():
    shutil.copy2(pipeline_path, backup_path)
    print(f"      已备份: {backup_path}")
else:
    print(f"      备份已存在: {backup_path}")

print("[2/5] 加载原始 pipeline 和 selector")
old_pipeline = load(pipeline_path)
selector = load(selector_path) if selector_path.exists() else None
print(f"      Pipeline type: {type(old_pipeline).__name__}")
print(f"      Selector type: {type(selector).__name__}")

print("[3/5] 加载原始训练数据")
df = pd.read_excel(DATA_PATH, engine="openpyxl")
label_col = FEATURE_CONFIG['target_col']
df[label_col] = (df['CL_LINE_STATUS'] == 'RJ').astype(int)

feature_cols = (
    FEATURE_CONFIG['numeric_features']
    + FEATURE_CONFIG['categorical_features']
    + FEATURE_CONFIG['temporal_features']
)
X = df[feature_cols].copy()
y = df[label_col].copy()

X = X.dropna(subset=['APP_AMT', 'DIAG_CODE', 'PROV_CODE', 'INCUR_DATE_FROM'])
y = y.loc[X.index]

for col in FEATURE_CONFIG['numeric_features']:
    if col in X.columns:
        X[col] = pd.to_numeric(X[col], errors='coerce').fillna(0)
for col in FEATURE_CONFIG['categorical_features']:
    if col in X.columns:
        X[col] = X[col].fillna('DEFAULT').astype(str)

print(f"      训练样本数: {len(X)}")
print(f"      标签分布: {y.value_counts().to_dict()}")

print("[4/5] 重新拟合 pipeline")
new_pipeline = FeaturePreprocessor(FEATURE_CONFIG)
new_pipeline.fit(X, y)
print("      拟合完成")

print("[5/5] 验证并保存")

test_row = X.iloc[[0]]
X_new = new_pipeline.transform(test_row)
if selector is not None:
    X_sel = selector.transform(X_new)
else:
    X_sel = X_new

print(f"      测试行特征数: {X_sel.shape[1]}")
print(f"      特征值: {list(X_sel.iloc[0])}")

if selector is not None:
    X_old = old_pipeline.transform(test_row)
    X_old_sel = selector.transform(X_old)
    print(f"      旧 pipeline 特征值: {list(X_old_sel.iloc[0])}")

dump(new_pipeline, pipeline_path)
print(f"\n[OK] 已保存新的 pipeline 到: {pipeline_path}")

import sklearn, category_encoders
print(f"      sklearn: {sklearn.__version__}")
print(f"      category_encoders: {category_encoders.__version__}")
print("\n修复完成！请重启后端测试。")
