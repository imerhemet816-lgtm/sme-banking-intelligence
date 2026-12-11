"""Excel model test: rebuild workbook, recalculate with LibreOffice headless, and compare
against an independent Python re-implementation of the hypothetical scenario."""
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "model"))


def python_model(p):
    opening, rows = p["open_merch"], []
    cum = 0.0
    for m in range(1, 37):
        y = (m - 1) // 12 + 1
        new = p[f"new_y{y}"]
        churned = opening * p["churn"]
        closing = opening + new - churned
        avg = (opening + closing) / 2
        txn = avg * p["tx_pm"]
        tpv = txn * p["ticket"]
        rev = tpv * p["mdr"] + avg * p["pkg_fee"]
        var = tpv * p["ic_cost"] + avg * p["svc_cost"] + txn * p["txn_cost"]
        op = rev - var - new * p["cac"] - p["fixed"]
        cf = op - new * p["device"] - (p["upfront"] if m == 1 else 0)
        cum += cf
        rows.append(dict(m=m, closing=closing, tpv=tpv, rev=rev, contrib=rev - var, op=op, cum=cum))
        opening = closing
    return rows


@pytest.fixture(scope="module")
def recalculated(tmp_path_factory):
    if not shutil.which("soffice"):
        pytest.skip("LibreOffice not available")
    import build_model
    build_model.main()
    out = tmp_path_factory.mktemp("recalc")
    subprocess.run(["soffice", "--headless", "--calc", "--convert-to", "xlsx", "--outdir", str(out),
                    str(build_model.OUT)], check=True, capture_output=True, timeout=240)
    import openpyxl
    return build_model, openpyxl.load_workbook(out / build_model.OUT.name, data_only=True)


def test_formula_qa_all_pass(recalculated):
    _, wb = recalculated
    qa = wb["Formula_QA"]
    statuses = [r[2] for r in qa.iter_rows(min_row=4, values_only=True) if r[0]]
    assert statuses[-1] == "ALL PASS"
    assert not any(isinstance(s, str) and "FAIL" in s for s in statuses[:-1])


def test_base_outputs_blank_while_inputs_blank(recalculated):
    bm, wb = recalculated
    cb = wb["Calc_Base"]
    assert cb["B3"].value == len(bm.INPUTS)
    for k in ("closing", "tpv", "revenue", "op_profit", "cum_cf"):
        assert all(cb.cell(bm.RROW[k], c).value in (None, "") for c in range(3, 39))


def test_scenario_matches_independent_python(recalculated):
    bm, wb = recalculated
    wi = wb["Inputs"]
    p = {k: wi.cell(bm.IROW[k], 5).value for k in bm.IROW}
    assert abs(p["ticket"] - wb["Public_Reference"]["C6"].value) < 1e-9
    ref = python_model(p)
    cs = wb["Calc_Scenario"]
    for r in ref:
        col = 2 + r["m"]
        assert abs(cs.cell(bm.RROW["closing"], col).value - r["closing"]) < 1e-6
        assert abs(cs.cell(bm.RROW["op_profit"], col).value - r["op"]) < 1e-4
        assert abs(cs.cell(bm.RROW["cum_cf"], col).value - r["cum"]) < 1e-4
    first_be = next((r["m"] for r in ref if r["op"] >= 0), "Not reached in 36M")
    payback = next((r["m"] for r in ref if r["cum"] >= 0), "Not reached in 36M")
    summary = {cs.cell(i, 1).value: cs.cell(i, 3).value for i in range(30, 50) if cs.cell(i, 1).value}
    assert summary["Operating break-even month (first month op. profit ≥ 0)"] == first_be
    assert summary["Investment payback month (cumulative CF ≥ 0)"] == payback
    sustained = next((r["m"] for r in ref if all(x["op"] >= 0 for x in ref[r["m"] - 1:])), "Not reached in 36M")
    assert summary["Sustained operating break-even (op. profit ≥ 0 from this month to M36)"] == sustained
