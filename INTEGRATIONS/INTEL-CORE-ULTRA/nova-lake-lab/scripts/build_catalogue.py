import csv
import json
from pathlib import Path

root = Path(__file__).resolve().parents[1]
repo = root.parent / "intel-processors"
source = repo / "Intel_Core_Ultra_Processors_v1_10.csv"

if not source.is_file():
    raise SystemExit(f"Missing source dataset: {source}")

with source.open(encoding="utf-8-sig", newline="") as f:
    reader = csv.DictReader(f)
    rows = list(reader)
    columns = reader.fieldnames or []

if not rows:
    raise SystemExit("Processor catalogue is empty")

records = []
for row in rows:
    clean = {
        str(k).strip(): (v or "").strip()
        for k, v in row.items() if k
    }
    records.append(clean)

output = root / "web" / "processors.json"
output.write_text(
    json.dumps({
        "source": str(source.relative_to(root.parent)),
        "version": "1.10",
        "count": len(records),
        "columns": columns,
        "processors": records
    }, indent=2, ensure_ascii=False),
    encoding="utf-8"
)

print("Catalogue imported:", len(records))
print("CSV columns:", columns)
print("Output:", output)
