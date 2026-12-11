#!/usr/bin/env python3
"""Export verified dashboard data (dashboard/data.json) from db/sme_banking.sqlite and the
hypothetical scenario of the Excel model (re-computed in Python; equality with the
LibreOffice-recalculated workbook is asserted in etl/tests/test_model.py)."""
import json
import sqlite3
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "model"))


def q(con, sql):
    cur = con.execute(sql)
    cols = [d[0] for d in cur.description]
    return [dict(zip(cols, r)) for r in cur.fetchall()]


def scenario():
    import build_model as bm
    import csv
    p = {}
    for k, *_r, sv, _why in bm.INPUTS:
        p[k] = sv
    # ticket = Public_Reference derived anchor (CBAR 4.5 Oct 2026 amount / count)
    vals = {}
    with open(ROOT / "data" / "normalized" / "fact_payment_indicator.csv", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            if r["grain"] == "month" and r["period"] == "2026-10" and r["metric_code"] in ("dom_noncash_pos_amt", "dom_noncash_pos_cnt"):
                vals[r["metric_code"]] = float(r["value"])
    p["ticket"] = vals["dom_noncash_pos_amt"] * 1000 / vals["dom_noncash_pos_cnt"]

    def run(pp):
        opening, cum, rows = pp["open_merch"], 0.0, []
        for m in range(1, 37):
            new = pp[f"new_y{(m - 1) // 12 + 1}"]
            ch = opening * pp["churn"]
            close = opening + new - ch
            avg = (opening + close) / 2
            txn = avg * pp["tx_pm"]
            tpv = txn * pp["ticket"]
            rev = tpv * pp["mdr"] + avg * pp["pkg_fee"]
            var = tpv * pp["ic_cost"] + avg * pp["svc_cost"] + txn * pp["txn_cost"]
            op = rev - var - new * pp["cac"] - pp["fixed"]
            cf = op - new * pp["device"] - (pp["upfront"] if m == 1 else 0)
            cum += cf
            rows.append(dict(m=m, opening=opening, new=new, churned=ch, closing=close, tpv=tpv, revenue=rev,
                             contribution=rev - var, op_profit=op, net_cf=cf, cum_cf=cum))
            opening = close
        return rows

    base = run(p)
    sens = []
    for key, lab in [("new", "Yeni merçant sayı"), ("churn", "Churn"), ("tx_pm", "Əməliyyat/merçant"), ("ticket", "Orta çek"),
                     ("mdr", "MDR"), ("ic_cost", "İnterçeync+sxem"), ("fixed", "Sabit xərc"), ("cac", "Cəlb xərci")]:
        row = dict(driver=lab)
        for flex in (0.8, 1.2):
            pp = dict(p)
            if key == "new":
                for y in (1, 2, 3):
                    pp[f"new_y{y}"] = p[f"new_y{y}"] * flex
            else:
                pp[key] = p[key] * flex
            row["low" if flex == 0.8 else "high"] = run(pp)[-1]["cum_cf"] - base[-1]["cum_cf"]
        sens.append(row)
    be = next((r["m"] for r in base if r["op_profit"] >= 0), None)
    payback = next((r["m"] for r in base if r["cum_cf"] >= 0), None)
    return dict(inputs=p, months=base, sensitivity=sens, first_op_breakeven_month=be, payback_month=payback,
                label="HİPOTETİK ssenari – illüstrativ fərziyyələr, bank məlumatı deyil")


def main():
    con = sqlite3.connect(ROOT / "db" / "sme_banking.sqlite")
    d = {}
    d["segments"] = q(con, "SELECT * FROM v_sme_segment_share ORDER BY year, size_class")
    d["sme_yoy"] = q(con, "SELECT * FROM v_sme_yoy")
    d["regions"] = q(con, "SELECT geo_code,name_az,name_en,entity_count,share_of_country,yoy_pct,micro_share_in_region FROM v_region_share WHERE year=2024 ORDER BY entity_count DESC")
    d["activities"] = q(con, "SELECT activity_code,name_az,name_en,entity_count,share_of_total,yoy_pct,small_medium_share FROM v_activity_share WHERE year=2024 ORDER BY entity_count DESC")
    d["monthly"] = q(con, "SELECT m.*, t.issuing_pos_avg_ticket_azn, t.contactless_share_of_pos_amt, t.ecom_amt_mln, t.ecom_share_of_merchant_payments FROM v_payment_monthly m JOIN v_pos_ecom_trend t USING(period) WHERE period >= '2022-01' ORDER BY period")
    d["ytd"] = q(con, "SELECT * FROM v_payment_ytd_yoy")
    d["annual"] = q(con, "SELECT * FROM v_payment_annual WHERE metric_code IN ('dom_noncash_pos_amt','ecom_goods_amt','ecom_services_amt','card_to_card_amt','dom_cash_atm_amt') AND year >= 2020")
    d["kapital_fee"] = q(con, "SELECT * FROM v_kapital_fee_mix ORDER BY fiscal_year")
    d["kapital_segments"] = q(con, "SELECT fiscal_year, line_code, segment, value_thousand_azn FROM fact_kapital_ifrs WHERE line_code LIKE 'segment_%'")
    d["kapital_lines"] = q(con, "SELECT fiscal_year, line_code, value_thousand_azn, source_location FROM fact_kapital_ifrs WHERE segment='Group'")
    d["competitors"] = q(con, "SELECT provider, product, attribute_code, attribute_label, value, unit, observation_type, source_url FROM fact_competitor_offer")
    d["matrix"] = q(con, "SELECT * FROM v_competitor_matrix_az")
    d["sources"] = q(con, "SELECT source_id, publisher, title, url, unit, fact_class, status, sha256 FROM dim_source")
    d["scenario"] = scenario()
    d["latest_month"] = q(con, "SELECT MAX(period) p FROM fact_payment_indicator WHERE grain='month' AND source_id='CBAR_4_5'")[0]["p"]
    out = ROOT / "dashboard" / "data.json"
    out.write_text(json.dumps(d, ensure_ascii=False, indent=0, default=float), encoding="utf-8")
    print("wrote", out, out.stat().st_size, "bytes")
    return d


if __name__ == "__main__":
    main()
