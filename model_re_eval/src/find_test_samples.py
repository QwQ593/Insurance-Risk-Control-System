import sys
import numpy as np
import pandas as pd
from pathlib import Path
from joblib import load

sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent / "current-code-05-18" / "backend" / "service" / "risk_impl"))

MODEL_DIR = Path(__file__).resolve().parent.parent.parent / "current-code-05-18" / "app_data" / "models"
model = load(MODEL_DIR / "best_lgb_model.pkl")
pipeline = load(MODEL_DIR / "feature_pipeline.pkl")
selector = load(MODEL_DIR / "feature_selector.pkl")

df = pd.read_excel(Path(__file__).resolve().parent.parent / "data-14-01.xlsx", engine="openpyxl")

needed = [
    "APP_AMT", "FX_RATE", "NO_OF_YR", "CWF_AMT_DAY", "BEN_HEAD", "BEN_HEAD_TYPE", "BEN_TYPE",
    "DIAG_CODE", "KIND_CODE", "MBR_TYPE", "PROV_LEVEL", "PROV_CODE", "PROV_DEPT",
    "SCMA_OID_COUNTRY_TREATMENT", "SCMA_OID_PROD_TYPE", "SCMA_OID_CL_TYPE",
    "INCUR_DATE_FROM", "INCUR_DATE_TO", "CRT_DATE",
    "DIAG_DESC", "PROV_NAME", "SUB_AMT", "CL_LINE_STATUS",
]

df_work = df[needed].dropna(subset=["APP_AMT", "DIAG_CODE", "PROV_CODE", "INCUR_DATE_FROM"]).copy()
for col in ["FX_RATE", "NO_OF_YR", "CWF_AMT_DAY"]:
    df_work[col] = df_work[col].fillna(0)
for col in ["BEN_HEAD", "BEN_HEAD_TYPE", "BEN_TYPE", "KIND_CODE", "MBR_TYPE", "PROV_LEVEL", "PROV_DEPT", "SCMA_OID_COUNTRY_TREATMENT", "SCMA_OID_PROD_TYPE", "SCMA_OID_CL_TYPE", "CRT_DATE"]:
    df_work[col] = df_work[col].fillna("DEFAULT")
df_work["INCUR_DATE_TO"] = df_work["INCUR_DATE_TO"].fillna(df_work["INCUR_DATE_FROM"])

model_cols = [
    "APP_AMT", "FX_RATE", "NO_OF_YR", "CWF_AMT_DAY", "BEN_HEAD", "BEN_HEAD_TYPE", "BEN_TYPE",
    "DIAG_CODE", "KIND_CODE", "MBR_TYPE", "PROV_LEVEL", "PROV_CODE", "PROV_DEPT",
    "SCMA_OID_COUNTRY_TREATMENT", "SCMA_OID_PROD_TYPE", "SCMA_OID_CL_TYPE",
    "INCUR_DATE_FROM", "INCUR_DATE_TO", "CRT_DATE",
]

X = pipeline.transform(df_work[model_cols])
X = selector.transform(X)
proba = model.predict_proba(X)[:, 0]
df_work["score"] = (proba * 100).round(1)

low = df_work[df_work["score"] <= 10].sample(3, random_state=42)
med = df_work[(df_work["score"] > 30) & (df_work["score"] <= 70)].sample(3, random_state=42)
high = df_work[df_work["score"] > 70].sample(3, random_state=42)

for label, group in [("LOW", low), ("MEDIUM", med), ("HIGH", high)]:
    print(f"=== {label} ({len(group)} samples) ===")
    for _, r in group.iterrows():
        print(f"  score={r['score']}, actual={r['CL_LINE_STATUS']}, "
              f"SUB_AMT={r['SUB_AMT']}, DIAG_CODE={r['DIAG_CODE']}, DIAG_DESC={r['DIAG_DESC']}, "
              f"PROV_CODE={r['PROV_CODE']}, PROV_NAME={r['PROV_NAME']}, PROV_LEVEL={r['PROV_LEVEL']}, "
              f"BEN_TYPE={r['BEN_TYPE']}, BEN_HEAD={r['BEN_HEAD']}, BEN_HEAD_TYPE={r['BEN_HEAD_TYPE']}, "
              f"KIND_CODE={r['KIND_CODE']}, MBR_TYPE={r['MBR_TYPE']}, "
              f"PROD={r['SCMA_OID_PROD_TYPE']}, COUNTRY={r['SCMA_OID_COUNTRY_TREATMENT']}, "
              f"DEPT={r['PROV_DEPT']}, FROM={r['INCUR_DATE_FROM']}, TO={r['INCUR_DATE_TO']}, "
              f"CWF={r['CWF_AMT_DAY']}, YR={r['NO_OF_YR']}")
    print()
