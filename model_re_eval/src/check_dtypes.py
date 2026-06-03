import pandas as pd
df = pd.read_excel("../data-14-01.xlsx", engine="openpyxl", usecols=["PROV_CODE","KIND_CODE"])
print("PROV_CODE dtype:", df["PROV_CODE"].dtype)
print("KIND_CODE dtype:", df["KIND_CODE"].dtype)
print()
for v in df["PROV_CODE"].dropna().head(5):
    print(f"  PROV_CODE: {v} -> str: '{str(v)}' -> type: {type(v).__name__}")
print()
for v in df["KIND_CODE"].dropna().head(5):
    print(f"  KIND_CODE: {v} -> str: '{str(v)}' -> type: {type(v).__name__}")
