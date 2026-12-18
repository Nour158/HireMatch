
from pathlib import Path
import pandas as pd

folders = [
    Path("data/raw/egypt_wuzzuf"),
    Path("data/raw/mena_arabjobs")
]

for folder in folders:

    print(f"\n===== {folder.name.upper()} =====")

    for path in folder.rglob("*.csv"):

        df = pd.read_csv(path, encoding="utf-8-sig")

        print("\nFile:", path.name)
        print("Rows:", len(df))
        print("Columns:", df.columns.tolist())
        print("Missing values:")
        print(df.isnull().sum())
        print("Duplicate rows:", df.duplicated().sum())

        for col in df.columns:
            if col.lower().strip() in [
                "country", "location", "category", "language"
            ]:
                print(f"\nDistribution of {col}:")
                print(df[col].value_counts().head(15))

print("\nRegional data inspection completed.")
