"""ETL + SQL tests. Run: python -m pytest etl/tests -q
If SME_RAW points to the (non-public) raw directory, the ETL is re-run from raw and
hashes are verified; otherwise the committed normalized CSVs are tested."""
import csv
import hashlib
import os
import shutil
import sqlite3
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "etl"))
sys.path.insert(0, str(ROOT / "sql"))
RAW = Path(os.environ["SME_RAW"]) if os.environ.get("SME_RAW") else None
NORM = ROOT / "data" / "normalized"


def rows(name):
    with open(NORM / f"{name}.csv", encoding="utf-8") as f:
        return list(csv.DictReader(f))


@pytest.fixture(scope="session", autouse=True)
def etl_run(tmp_path_factory):
    if RAW and RAW.exists():
        import etl
        etl.main(["--raw", str(RAW)])
    yield


def test_manifest_hashes_match_raw():
    man = rows("dim_source")
    if not RAW:
        pytest.skip("raw directory not supplied (raw files are excluded from the public release)")
    for m in man:
        if m["status"] == "retrieved":
            h = hashlib.sha256((RAW / m["raw_file"]).read_bytes()).hexdigest()
            assert h == m["sha256"], m["source_id"]


def test_unavailable_sources_logged_not_backfilled():
    with open(ROOT / "docs" / "unavailable_sources.csv", encoding="utf-8") as f:
        un = {r["source_id"] for r in csv.DictReader(f)}
    assert {"ABB_MPOS", "ABB_POS_CORP"} <= un
    abb = [r for r in rows("fact_competitor_offer") if r["provider"] == "ABB"]
    assert abb and all(r["observation_type"] == "manual_crosscheck_public_observation" for r in abb)
    assert not any(r["sha256"] for r in rows("dim_source") if r["source_id"].startswith("ABB"))


@pytest.mark.parametrize("table,key,expected,cell", [
    ("fact_sme_size_legal", dict(year="2024", size_class="total", legal_form="all"), 424437, "Sheet1!E5"),
    ("fact_sme_size_legal", dict(year="2023", size_class="micro", legal_form="individual_entrepreneur"), 353355, "Sheet1!D6"),
    ("fact_sme_region", dict(year="2024", geo_code="G008", size_class="total"), 206225, "Sheet1!F8"),
])
def test_golden_ssc_cells(table, key, expected, cell):
    hit = [r for r in rows(table) if all(r[k] == v for k, v in key.items())]
    assert len(hit) == 1
    assert float(hit[0]["entity_count"]) == expected and hit[0]["source_cell"] == cell


def test_golden_cbar_cells():
    pi = {(r["grain"], r["period"], r["metric_code"]): r for r in rows("fact_payment_indicator")}
    r = pi[("month", "2026-10", "dom_noncash_pos_amt")]
    assert abs(float(r["value"]) - 1139.787381) < 1e-5 and r["source_cell"] == "4.5!Q236"
    r = pi[("month", "2026-10", "avg_ticket_pos")]
    assert abs(float(r["value"]) - 12.554) < 1e-9 and r["source_cell"] == "4.6!N230"


def test_cbar_pos_volume_unit_is_manat_not_thousand():
    # Table 4.6 EN header for column L says 'thousand manat'; N = L / J proves AZN.
    pi = {(r["period"], r["metric_code"]): float(r["value"]) for r in rows("fact_payment_indicator") if r["grain"] == "month"}
    for p in ["2025-10", "2026-10"]:
        assert abs(pi[(p, "ops_per_pos_amt")] / pi[(p, "ops_per_pos_cnt")] - pi[(p, "avg_ticket_pos")]) / pi[(p, "avg_ticket_pos")] < 0.01
    unit = {r["metric_code"]: r["unit"] for r in rows("dim_metric")}["ops_per_pos_amt"]
    assert unit == "AZN"


def test_kapital_consolidated_values_and_signs():
    k = {(r["fiscal_year"], r["line_code"], r["segment"]): float(r["value_thousand_azn"]) for r in rows("fact_kapital_ifrs")}
    assert k[("2025", "profit_for_year", "Group")] == 274560
    assert k[("2025", "fee_commission_income", "Group")] == 572404
    for code in ["fee_commission_expense", "fce_plastic_cards"]:
        assert k[("2025", code, "Group")] < 0 and k[("2024", code, "Group")] < 0
    assert all(r["scope"].startswith("consolidated") for r in rows("fact_kapital_ifrs"))
    segs = {r["segment"] for r in rows("fact_kapital_ifrs")}
    assert not any("sme" in s.lower() for s in segs)  # no SME segment disclosed -> stays unknown


def test_no_negative_counts_and_na_is_null():
    for t in ["fact_sme_size_legal", "fact_sme_region", "fact_sme_activity"]:
        for r in rows(t):
            if r["na_flag"] == "1":
                assert r["entity_count"] == ""
            elif r["entity_count"]:
                assert float(r["entity_count"]) >= 0


def test_metric_registry_stock_flow_ratio():
    m = {r["metric_code"]: r for r in rows("dim_metric")}
    assert m["cards_total"]["measure_type"] == "stock"
    assert m["dom_noncash_pos_amt"]["measure_type"] == "flow"
    assert m["avg_ticket_pos"]["measure_type"] == "ratio"
    assert "issuing" in m["dom_noncash_pos_amt"]["perspective"]


def test_sql_suite_passes_and_detects_mutation(tmp_path):
    import build_db
    res = build_db.build(tmp_path / "t.sqlite")
    assert all(f == 0 for _, f in res), [r for r in res if r[1]]
    # mutation: break a regional subtotal -> test must fail
    con = sqlite3.connect(tmp_path / "t.sqlite")
    con.execute("UPDATE fact_sme_region SET entity_count = entity_count + 1 WHERE geo_code='G010' AND year=2024 AND size_class='total'")
    con.commit()
    out = dict(con.execute((ROOT / "sql" / "03_tests.sql").read_text()).fetchall())
    con.close()
    assert out["ssc003_regions_sum_to_country"] > 0 and out["ssc003_districts_sum_to_region"] > 0


def test_release_has_no_raw_publisher_files():
    import csv
    raw_names = {r["raw_file"] for r in csv.DictReader(open(ROOT / "docs" / "source_manifest.csv", encoding="utf-8")) if r["raw_file"]}
    hashes = {r["sha256"] for r in csv.DictReader(open(ROOT / "docs" / "source_manifest.csv", encoding="utf-8")) if r["sha256"]}
    files = [p for p in ROOT.rglob("*") if p.is_file() and "_raw_local" not in p.parts]
    bad = [p for p in files if p.name in raw_names or p.suffix.lower() == ".xls"]
    bad += [p for p in files if p.stat().st_size < 5_000_000 and hashlib.sha256(p.read_bytes()).hexdigest() in hashes]
    bad += [p for p in (ROOT / "data").rglob("*") if p.suffix.lower() in {".xls", ".xlsx", ".pdf", ".html"}]
    assert not bad, bad
