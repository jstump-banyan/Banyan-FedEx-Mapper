"""
inspect_columns.py
------------------
Scans all .xlsx files in the current folder (not subfolders) and prints
column names + first data row for each one.

Run from your project folder:
    python inspect_columns.py
"""

import pandas as pd
from pathlib import Path

folder = Path(".")
files = [f for f in folder.glob("*.xlsx") if "output" not in f.parts]

if not files:
    print("No .xlsx files found in current folder.")
else:
    for path in sorted(files):
        print(f"\n{'='*60}")
        print(f"FILE: {path.name}")
        print(f"{'='*60}")
        try:
            df = pd.read_excel(path, dtype=str, nrows=2)
            print(f"Total columns: {len(df.columns)}\n")
            print("--- Column Names ---")
            for i, col in enumerate(df.columns):
                print(f"  [{i:03d}] {repr(col)}")
            print("\n--- Row 1 Sample ---")
            for col in df.columns:
                val = df[col].iloc[0] if len(df) > 0 else "N/A"
                print(f"  {col}: {val}")
        except Exception as e:
            print(f"  ERROR reading file: {e}")
