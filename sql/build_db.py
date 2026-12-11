#!/usr/bin/env python3
"""Build db/sme_banking.sqlite from data/normalized/*.csv and run SQL tests.
Usage: python sql/build_db.py   (exit code 1 if any SQL test fails)"""
import csv
import sqlite3
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DB = ROOT / "db" / "sme_banking.sqlite"
LOAD_ORDER = ["dim_source", "dim_date", "dim_size_class", "dim_geo", "dim_activity", "dim_ownership", "dim_metric",
              "fact_sme_size_legal", "fact_sme_region", "fact_sme_activity", "fact_payment_indicator",
              "fact_kapital_ifrs", "fact_competitor_offer"]


def conv(v):
    if v == "":
        return None
    try:
        f = float(v)
        return int(f) if f.is_integer() and "." not in v and "e" not in v.lower() else f
    except ValueError:
        return v


def build(db=DB):
    db.parent.mkdir(parents=True, exist_ok=True)
    if db.exists():
        db.unlink()
    con = sqlite3.connect(db)
    con.executescript((ROOT / "sql" / "01_schema.sql").read_text())
    for t in LOAD_ORDER:
        p = ROOT / "data" / "normalized" / f"{t}.csv"
        with open(p, encoding="utf-8") as f:
            r = csv.DictReader(f)
            cols = [c for c in r.fieldnames if c in {x[1] for x in con.execute(f"PRAGMA table_info({t})")}]
            con.executemany(f"INSERT INTO {t} ({','.join(cols)}) VALUES ({','.join('?' * len(cols))})",
                            [[conv(row[c]) for c in cols] for row in r])
    con.executescript((ROOT / "sql" / "02_analysis_views.sql").read_text())
    con.executescript((ROOT / "sql" / "04_internal_model.sql").read_text())
    con.commit()
    fk = con.execute("PRAGMA foreign_key_check").fetchall()
    results = con.execute((ROOT / "sql" / "03_tests.sql").read_text()).fetchall()
    results.append(("foreign_key_check", len(fk)))
    con.close()
    return results


if __name__ == "__main__":
    res = build()
    width = max(len(r[0]) for r in res)
    for name, fails in res:
        print(f"{'PASS' if fails == 0 else 'FAIL'}  {name.ljust(width)}  failures={fails}")
    bad = [r for r in res if r[1] != 0]
    print(f"\n{len(res) - len(bad)}/{len(res)} SQL tests passed")
    sys.exit(1 if bad else 0)
