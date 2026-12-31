"""Split outputs/metrics.json into one CSV per dataset for the dashboard."""
import csv, json, os, sys

src = sys.argv[1] if len(sys.argv) > 1 else "outputs/metrics.json"
out = sys.argv[2] if len(sys.argv) > 2 else "outputs/csv"
os.makedirs(out, exist_ok=True)
data = json.load(open(src, encoding="utf-8"))["data"]

LIMITS = {"sellers": 40}   # page shows a ranked short list; full table stays in the DB

for name, rows in data.items():
    if not rows:
        continue
    rows = rows[: LIMITS[name]] if name in LIMITS else rows
    path = os.path.join(out, f"{name}.csv")
    with open(path, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    print(f"  {name}.csv  {len(rows)} rows, {os.path.getsize(path)} bytes")
