"""从 data-14-01.xlsx 中随机抽取部分数据，保持原格式导出为新 Excel 文件。

用法：python sample_excel.py [采样数量，默认 200]
"""

import sys
from pathlib import Path

import pandas as pd

# ── 配置 ──
SRC = Path(__file__).resolve().parent / "data-14-01.xlsx"
DST = Path(__file__).resolve().parent / "data-sample.xlsx"

# 默认采样数量
SAMPLE_SIZE = int(sys.argv[1]) if len(sys.argv) > 1 else 200


def main():
    print(f"读取源文件: {SRC}")
    df = pd.read_excel(SRC, engine="openpyxl")
    print(f"原始数据: {len(df)} 行 x {len(df.columns)} 列")

    # 随机采样（固定种子保证可复现）
    sample = df.sample(n=min(SAMPLE_SIZE, len(df)), random_state=42).reset_index(drop=True)
    print(f"采样后:   {len(sample)} 行 (seed=42)")

    # 写入新文件，保留所有列和格式
    sample.to_excel(DST, index=False, engine="openpyxl")
    print(f"已保存到: {DST}")


if __name__ == "__main__":
    main()
