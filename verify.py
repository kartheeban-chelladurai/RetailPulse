"""Regenerate the data, run the real mapper and reducer, and check every copy.

Uses only the standard library. Exits with status 1 if any check fails.
"""
import csv
import subprocess
import sys
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parent
HADOOP = ROOT / "hadoop"

# Independent reference values recorded from the original Hadoop run.
EXPECTED = {
    "TOTAL|Revenue": 2497708920, "TOTAL|Transactions": 100000,
    "STORE|S155": 16111050, "STORE|S106": 9444410,
    "PRODUCT|Headphones": 15485, "PRODUCT|Keyboard": 15399,
    "CATEGORY|Electronics": 1466622300, "CATEGORY|Appliances": 504524000,
    "CATEGORY|Furniture": 434452500, "CATEGORY|Clothing": 77560600,
    "CATEGORY|Grocery": 14549520,
    "HOUR|00": 112317175, "HOUR|16": 94576490,
    "DAY|2026-12-01": 356861200, "DAY|2026-12-02": 354930860,
    "DAY|2026-12-03": 353627485, "DAY|2026-12-04": 360171580,
    "DAY|2026-12-05": 356952285, "DAY|2026-12-06": 351588510,
    "DAY|2026-12-07": 363577000,
}
REPORTS = ["top_stores.csv", "bottom_stores.csv", "top_products.csv",
           "daily_sales.csv", "sales_alerts.csv", "store_revenue.png",
           "top_products.png", "category_revenue.png", "hourly_sales.png",
           "daily_sales.png"]
failures = 0


def check(label, passed):
    global failures
    failures += not passed
    print(f"{'PASS' if passed else 'FAIL'}  {label}")


def run(script, folder, data=None):
    result = subprocess.run([sys.executable, str(HADOOP / script)],
                            cwd=folder, input=data, stdout=subprocess.PIPE)
    if result.returncode:
        sys.exit(f"FAIL  {script} exited with status {result.returncode}")
    return result.stdout


def read(path):
    return path.read_bytes() if path.is_file() else b""


def parse(raw):
    return dict(line.split("\t") for line in raw.decode().splitlines())


def ranked(totals, metric):
    rows = [(k.split("|")[1], int(v)) for k, v in totals.items()
            if k.startswith(metric + "|")]
    return sorted(rows, key=lambda row: -row[1])


def aggregate(raw):
    """Recompute the totals without the mapper or reducer."""
    totals = Counter()
    for r in csv.DictReader(raw.decode().splitlines()):
        units, day_hour = int(r["quantity"]), r["timestamp"]
        revenue = units * int(r["unit_price"])
        totals["PRODUCT|" + r["product_name"]] += units
        totals["TOTAL|Transactions"] += 1
        for key in ("STORE|" + r["store_id"], "CATEGORY|" + r["category"],
                    "PRODUCT_REVENUE|" + r["product_name"], "TOTAL|Revenue",
                    "DAY|" + day_hour[:10], "HOUR|" + day_hour[11:13]):
            totals[key] += revenue
    return {key: str(value) for key, value in totals.items()}


with TemporaryDirectory() as tmp:
    run("generate_dataset.py", tmp)
    raw = (Path(tmp) / "retail_sales.csv").read_bytes()
    mapped = run("mapper.py", tmp, raw).splitlines()
    reduced = run("reducer.py", tmp, b"\n".join(sorted(mapped)) + b"\n")
totals = parse(reduced)

check("CSV has 100,001 lines and 6,496,955 bytes",
      (raw.count(b"\r\n"), len(raw)) == (100001, 6496955))
check("Mapper emits 800,000 records", len(mapped) == 800000)
check("Reducer returns 278 unique keys",
      len(totals) == len(reduced.splitlines()) == 278)
check("Reducer matches an independent aggregation", totals == aggregate(raw))
for key, value in EXPECTED.items():
    check(f"{key} = {value:,}", totals.get(key) == str(value))
stores, hours, units = (ranked(totals, m) for m in ("STORE", "HOUR", "PRODUCT"))
check("S155 is the top store and S106 the lowest",
      (stores[0][0], stores[-1][0]) == ("S155", "S106"))
check("Hour 00 is the peak and hour 16 the lowest",
      (hours[0][0], hours[-1][0]) == ("00", "16"))
check("Headphones then Keyboard lead by units",
      [name for name, _ in units[:2]] == ["Headphones", "Keyboard"])
days = [value for _, value in sorted(ranked(totals, "DAY"))]
check("No daily drop of 10% or more",
      all(now > 0.9 * before for before, now in zip(days, days[1:])))

for folder in ("react/public", "streamlit"):
    check(f"{folder}/sales.csv is byte-identical",
          read(ROOT / folder / "sales.csv") == raw)
for folder in ("hadoop", "react/public", "streamlit"):
    check(f"{folder}/results.txt matches the reducer",
          sorted(read(ROOT / folder / "results.txt").splitlines())
          == sorted(reduced.splitlines()))

reports = HADOOP / "reports"
check("5 PNG and 5 CSV reports exist", all(read(reports / r) for r in REPORTS))
for name, expected in {
    "top_stores.csv": stores[:10], "bottom_stores.csv": stores[::-1][:10],
    "top_products.csv": units[:10], "daily_sales.csv": sorted(ranked(totals, "DAY")),
    "sales_alerts.csv": [],
}.items():
    rows = list(csv.reader(read(reports / name).decode().splitlines()))
    check(f"reports/{name} matches the reducer",
          len(rows) > 0 and [(r[1], int(r[2])) for r in rows[1:]] == expected)

print(f"\n{failures} check(s) failed." if failures else "\nAll checks passed.")
sys.exit(1 if failures else 0)
