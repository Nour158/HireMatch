
from pathlib import Path
import json
import pandas as pd
import pyarrow.parquet as pq

ROOT = Path(__file__).resolve().parent / "data"

print("\n===== PRIMARY TRAINING DATASET =====")

for path in sorted(
    (ROOT / "raw/resume_job_fit").glob("*.parquet")
):
    parquet = pq.ParquetFile(path)

    print("\nFile:", path.name)
    print("Rows:", parquet.metadata.num_rows)
    print("Columns:", parquet.schema_arrow.names)
    print("Size MB:", round(path.stat().st_size / 1e6, 2))

print("\n===== SUPPLEMENTARY DATASET =====")

for path in sorted(
    (ROOT / "raw/resume_job_matching").glob("*.csv")
):
    df = pd.read_csv(path, nrows=5)

    print("\nFile:", path.name)
    print("Columns:", df.columns.tolist())
    print("Size MB:", round(path.stat().st_size / 1e6, 2))

print("\n===== O*NET KNOWLEDGE BASE =====")

onet_files = list(
    (ROOT / "knowledge_base/onet").rglob("*.csv")
)

print("CSV files:", len(onet_files))

print("\n===== ESCO KNOWLEDGE BASE =====")

esco_files = list(
    (ROOT / "knowledge_base/esco").rglob("*.csv")
)

print("CSV files:", len(esco_files))

print("\n===== DYNAMIC JOB DATA =====")

with open(
    ROOT / "live_jobs/remotive_snapshot.json",
    encoding="utf-8-sig"
) as file:
    data = json.load(file)

jobs = pd.DataFrame(data["jobs"])

print("Total vacancies:", len(jobs))
print("Columns:", jobs.columns.tolist())

print("\nJob categories:")
print(jobs["category"].value_counts())

print("\nLocation restrictions:")
print(jobs["candidate_required_location"].value_counts())

print("\n===== DATA STORAGE =====")

total_size = sum(
    path.stat().st_size
    for path in ROOT.rglob("*")
    if path.is_file()
)

print("Total data size MB:", round(total_size / 1e6, 2))

print("\nData inspection completed.")
