import pandas as pd
from pathlib import Path

df = pd.read_excel(Path(__file__).resolve().parent.parent / "data-14-01.xlsx", engine="openpyxl", usecols=["CRT_DATE"])
df["CRT_DATE"] = pd.to_datetime(df["CRT_DATE"], errors="coerce")
print(f"CRT_DATE range: {df['CRT_DATE'].min()} ~ {df['CRT_DATE'].max()}")
print(f"Max CRT_DATE: {df['CRT_DATE'].max()}")
