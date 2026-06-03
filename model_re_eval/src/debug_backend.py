import sys
from pathlib import Path

backend_dir = str(Path(__file__).resolve().parent.parent.parent / "current-code-05-18")
sys.path.insert(0, backend_dir)

from backend.service.risk_impl.port import RealRiskPort
from backend.types.risk_input import ClaimRiskInput, ClaimLineRiskInput

port = RealRiskPort()
claim = ClaimRiskInput(claim_id="C1", submission_no=1, member_type="Applicant", created_at="2014-02-13")

line = ClaimLineRiskInput(
    line_id="L1", sub_amt=65.0, diag_code="H52.701", prov_code="11197",
    prov_level="三级", ben_type="OP", ben_head="F-JCF", ben_head_type="JCF",
    kind_code="7100014", scma_oid_prod_type="PRODUCT_MD",
    scma_oid_country_treatment="COUNTRY_086",
    incur_date_from="2014-01-13", incur_date_to="2014-01-13",
)

df = port._convert_to_dataframe(claim, [line])
print("DataFrame:")
for col in df.columns:
    print(f"  {col} = {df[col].iloc[0]} (type: {type(df[col].iloc[0]).__name__})")

X = port.feature_pipeline.transform(df)
print(f"\nAfter pipeline: {X.shape[1]} cols")
if port.feature_selector is not None:
    X = port.feature_selector.transform(X)
    print(f"After selector: {X.shape[1]} cols")

print(f"\nFinal features:")
for col in X.columns:
    print(f"  {col} = {X[col].iloc[0]:.6f}")

proba = port.model.predict_proba(X)
print(f"\npredict_proba: {proba[0]}")
print(f"P(class 0) = {proba[0,0]:.6f}")
print(f"P(class 1) = {proba[0,1]:.6f}")
