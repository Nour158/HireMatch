
from pathlib import Path
import pandas as pd
import json

folder = Path("data/live_jobs/mena")

with open(
    folder / "mena_jobs_snapshot.json",
    encoding="utf-8-sig"
) as file:
    jobs = json.load(file)

df = pd.DataFrame(jobs)

print("\n===== MENA JOB DATA =====")
print("Total jobs:", len(df))
print("Columns:", df.columns.tolist())

for col in ["company", "location", "employmentType", "ats"]:
    if col in df.columns:
        print(f"\n{col} distribution:")
        print(df[col].value_counts().head(20))

groups = {
    "AI and Data": (
        r"artificial intelligence|\bAI\b|machine learning|"
        r"data scientist|data analyst|computer vision|\bNLP\b"
    ),
    "Robotics and Automation": (
        r"robotic|mechatronic|automation|embedded|"
        r"autonomous|control systems|\bROS\b"
    ),
    "Business": (
        r"business|finance|financial|account|marketing|"
        r"sales|operations|product|human resources"
    ),
    "Student and Entry Level": (
        r"\bintern\b|internship|graduate|junior|entry.level"
    )
}

titles = df["title"].fillna("").astype(str)

for name, pattern in groups.items():
    matches = df[
        titles.str.contains(pattern, case=False, regex=True)
    ]

    print(f"\n===== {name.upper()} =====")
    print("Matching titles:", len(matches))
    print(matches["title"].to_string(index=False))

description_columns = [
    col for col in df.columns
    if "description" in col.lower()
]

print("\nDescription fields:", description_columns)

for col in description_columns:
    print(col, "Non-empty:", df[col].fillna("").astype(str).str.strip().ne("").sum())

df.to_csv(
    folder / "mena_jobs_snapshot.csv",
    index=False,
    encoding="utf-8-sig"
)

print("\nCSV exported successfully.")
