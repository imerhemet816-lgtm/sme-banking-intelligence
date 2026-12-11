#!/usr/bin/env python3
"""Builds model/SME_Merchant_Feasibility_36M_AZN.xlsx (formula-driven).

* Base case inputs are BLANK: they require authorized internal data. Every Base
  output is gated to blank while any Base input is blank (no silent zeros).
* A separate HYPOTHETICAL scenario (purple) shows the mechanics. Its values are
  illustrative assumptions, NOT Birbank / Kapital Bank data.
* National facts used only as labelled reference anchors (CBAR, Oct 2026).
"""
import csv
from pathlib import Path

from openpyxl import Workbook
from openpyxl.chart import BarChart, LineChart, Reference
from openpyxl.formatting.rule import FormulaRule
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter as L
from openpyxl.worksheet.datavalidation import DataValidation

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "model" / "SME_Merchant_Feasibility_36M_AZN.xlsx"
NAVY, TEAL, PURPLE, GREY, LIGHT = "0B1F3A", "0F8B8D", "6F42C1", "6B7785", "F5F7FA"
F_HEAD = PatternFill("solid", fgColor=NAVY)
F_INPUT = PatternFill("solid", fgColor="FFF4CC")
F_SCEN = PatternFill("solid", fgColor="EDE7F6")
F_FACT = PatternFill("solid", fgColor="E0F2F1")
F_SUB = PatternFill("solid", fgColor=LIGHT)
WHITE_B = Font(color="FFFFFF", bold=True)
B = Font(bold=True)
thin = Side(style="thin", color="D0D5DD")
BOX = Border(top=thin, bottom=thin, left=thin, right=thin)
M = 36
C0 = 3  # first month column (C)
LASTC = L(C0 + M - 1)  # AL


def pi_value(period, metric):
    with open(ROOT / "data" / "normalized" / "fact_payment_indicator.csv", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            if r["grain"] == "month" and r["period"] == period and r["metric_code"] == metric:
                return float(r["value"]), r["source_cell"]
    raise KeyError(metric)


# ---------------------------------------------------------------- inputs
# key, label_az, label_en, unit, scenario value (HYPOTHETICAL), rationale
INPUTS = [
    ("open_merch", "Açılış aktiv merçantlar (ay 1)", "Opening active merchants (month 1)", "merchants", 0, "Hypothetical: new product line, starts from zero"),
    ("new_y1", "Yeni merçantlar / ay – 1-ci il", "New merchants per month - year 1", "merchants/month", 150, "Hypothetical ramp"),
    ("new_y2", "Yeni merçantlar / ay – 2-ci il", "New merchants per month - year 2", "merchants/month", 200, "Hypothetical ramp"),
    ("new_y3", "Yeni merçantlar / ay – 3-cü il", "New merchants per month - year 3", "merchants/month", 250, "Hypothetical ramp"),
    ("churn", "Aylıq churn (itki) dərəcəsi", "Monthly merchant churn rate", "% of opening", 0.02, "Hypothetical"),
    ("tx_pm", "Aktiv merçant üzrə aylıq əməliyyat", "Transactions per active merchant per month", "txn", 400, "Hypothetical; CBAR national avg per POS shown as reference only"),
    ("ticket", "Orta çek", "Average ticket", "AZN", "=Public_Reference!C6", "Anchor: CBAR 4.5 issuing-side domestic POS avg ticket, Oct 2026 (derived national figure)"),
    ("mdr", "Merçant komissiyası (MDR)", "Merchant discount rate charged", "% of TPV", 0.015, "Hypothetical; ABB corporate physical POS 1.65% ('Digər') is a manual cross-check reference, not comparable 1:1"),
    ("ic_cost", "İnterçeync + sxem xərci", "Interchange + scheme cost", "% of TPV", 0.009, "Hypothetical"),
    ("pkg_fee", "Əlavə paket gəliri / merçant / ay", "Incremental package revenue per active merchant per month", "AZN", 0, "Hypothetical: 0 (packages already exist; avoid double count)"),
    ("svc_cost", "Xidmət xərci / merçant / ay", "Servicing cost per active merchant per month", "AZN", 6, "Hypothetical"),
    ("txn_cost", "Emal/uzlaşma xərci / əməliyyat", "Processing & reconciliation cost per transaction", "AZN", 0.01, "Hypothetical"),
    ("cac", "Cəlb xərci / yeni merçant", "Acquisition cost per new merchant (opex)", "AZN", 120, "Hypothetical"),
    ("device", "Cihaz xərci / yeni merçant", "Device / onboarding capex per new merchant", "AZN", 150, "Hypothetical (0 for pure mobile/soft POS)"),
    ("fixed", "Sabit aylıq əməliyyat xərci", "Fixed monthly operating cost", "AZN/month", 25000, "Hypothetical"),
    ("upfront", "İlkin investisiya (ay 1)", "Upfront investment (month 1)", "AZN", 300000, "Hypothetical"),
]
IROW = {k: 6 + i for i, (k, *_r) in enumerate(INPUTS)}
LAST_IN = 6 + len(INPUTS) - 1

# ---------------------------------------------------------------- calc rows
ROWS = [
    ("month", "Ay", "Month"), ("year", "İl", "Year"),
    ("opening", "Açılış aktiv merçantlar", "Opening active merchants"),
    ("new", "Yeni merçantlar", "New merchants"),
    ("churned", "İtirilən merçantlar (churn)", "Churned merchants"),
    ("closing", "Bağlanış aktiv merçantlar", "Closing active merchants"),
    ("avg_active", "Orta aktiv merçantlar", "Average active merchants"),
    ("txn", "Əməliyyat sayı", "Transactions"),
    ("tpv", "Əməliyyat həcmi (TPV), AZN", "TPV, AZN"),
    ("rev_mdr", "MDR gəliri", "MDR revenue"),
    ("rev_pkg", "Paket gəliri", "Package revenue"),
    ("revenue", "Əlavə gəlir, cəmi", "Incremental revenue"),
    ("c_ic", "İnterçeync + sxem", "Interchange + scheme"),
    ("c_svc", "Xidmət xərci", "Servicing"),
    ("c_txn", "Emal/uzlaşma xərci", "Processing & reconciliation"),
    ("var_cost", "Dəyişən xərclər, cəmi", "Incremental variable cost"),
    ("contrib", "Marja töhfəsi (contribution)", "Contribution"),
    ("acq", "Cəlb xərci", "Acquisition opex"),
    ("fixed", "Sabit xərc", "Fixed opex"),
    ("op_profit", "Əməliyyat mənfəəti (vergidən əvvəl)", "Operating profit (pre-tax)"),
    ("capex_dev", "Cihaz capex", "Device capex"),
    ("upfront", "İlkin investisiya", "Upfront investment"),
    ("net_cf", "Xalis pul axını", "Net cash flow"),
    ("cum_cf", "Kumulyativ pul axını", "Cumulative cash flow"),
    ("neg_ahead", "Köməkçi: bu aydan M36-dək mənfi ayların sayı", "Helper: months with negative op. profit from this month to M36"),
]
R0 = 6
RROW = {k: R0 + i for i, (k, *_r) in enumerate(ROWS)}


def calc_formulas(col, inp, gate, mult=None, rowmap=RROW, sheet_prefix=""):
    """Return dict row_key -> formula for month column `col` (1-based month m)."""
    mult = mult or {}
    c = L(col)
    p = L(col - 1)
    m = col - C0 + 1

    def I(key):
        ref = f"Inputs!${inp}${IROW[key]}"
        f = mult.get(key)
        return f"({ref}*{f})" if f else ref

    r = rowmap
    f = {
        "month": f"{m}",
        "year": f"=ROUNDUP({c}{r['month']}/12,0)",
        "opening": f"={I('open_merch')}" if m == 1 else f"={p}{r['closing']}",
        "new": f"=CHOOSE({c}{r['year']},{I('new_y1')},{I('new_y2')},{I('new_y3')})" if "new" not in mult else
               f"=CHOOSE({c}{r['year']},Inputs!${inp}${IROW['new_y1']},Inputs!${inp}${IROW['new_y2']},Inputs!${inp}${IROW['new_y3']})*{mult['new']}",
        "churned": f"={c}{r['opening']}*{I('churn')}",
        "closing": f"={c}{r['opening']}+{c}{r['new']}-{c}{r['churned']}",
        "avg_active": f"=({c}{r['opening']}+{c}{r['closing']})/2",
        "txn": f"={c}{r['avg_active']}*{I('tx_pm')}",
        "tpv": f"={c}{r['txn']}*{I('ticket')}",
        "rev_mdr": f"={c}{r['tpv']}*{I('mdr')}",
        "rev_pkg": f"={c}{r['avg_active']}*{I('pkg_fee')}",
        "revenue": f"={c}{r['rev_mdr']}+{c}{r['rev_pkg']}",
        "c_ic": f"={c}{r['tpv']}*{I('ic_cost')}",
        "c_svc": f"={c}{r['avg_active']}*{I('svc_cost')}",
        "c_txn": f"={c}{r['txn']}*{I('txn_cost')}",
        "var_cost": f"={c}{r['c_ic']}+{c}{r['c_svc']}+{c}{r['c_txn']}",
        "contrib": f"={c}{r['revenue']}-{c}{r['var_cost']}",
        "acq": f"={c}{r['new']}*{I('cac')}",
        "fixed": f"={I('fixed')}",
        "op_profit": f"={c}{r['contrib']}-{c}{r['acq']}-{c}{r['fixed']}",
        "capex_dev": f"={c}{r['new']}*{I('device')}",
        "upfront": f"={I('upfront')}" if m == 1 else "=0",
        "net_cf": f"={c}{r['op_profit']}-{c}{r['capex_dev']}-{c}{r['upfront']}",
        "cum_cf": f"={c}{r['net_cf']}" if m == 1 else f"={p}{r['cum_cf']}+{c}{r['net_cf']}",
        "neg_ahead": f"=COUNTIF({c}{r['op_profit']}:${LASTC}${r['op_profit']},\"<0\")",
    }
    if gate:  # blank outputs while any input is blank
        for k, v in f.items():
            if k in ("month",):
                continue
            f[k] = f"=IF({gate}>0,\"\",{v[1:]})"
    return f


def style_header(ws, row, ncol):
    for cc in range(1, ncol + 1):
        cell = ws.cell(row, cc)
        cell.fill, cell.font = F_HEAD, WHITE_B
        cell.alignment = Alignment(wrap_text=True, vertical="center")


def build_calc(wb, name, inp, title, colour_fill, gated):
    ws = wb.create_sheet(name)
    ws["A1"] = title
    ws["A1"].font = Font(bold=True, size=14, color=NAVY)
    ws["A2"] = "Blank Base inputs →" if gated else "HYPOTHETICAL – illustrative assumptions, not bank data"
    ws["A2"].font = Font(bold=True, color=PURPLE if not gated else GREY)
    ws["A3"] = "Boş input sayı / blank inputs:"
    ws["B3"] = f"=COUNTBLANK(Inputs!{inp}{IROW['open_merch']}:{inp}{LAST_IN})"
    ws["B3"].font = B
    ws["C3"] = f'=IF(B3>0,"STATUS: daxili məlumat tələb olunur / INPUTS REQUIRED ("&B3&" blank) – outputs intentionally blank","STATUS: computed")'
    ws["C3"].font = Font(bold=True, color="B42318" if gated else TEAL)
    ws.cell(5, 1, "Sətir (AZ)")
    ws.cell(5, 2, "Line (EN)")
    for m in range(1, M + 1):
        ws.cell(5, C0 + m - 1, f"M{m}")
    style_header(ws, 5, C0 + M - 1)
    gate = "$B$3"
    for k, az, en in ROWS:
        r = RROW[k]
        ws.cell(r, 1, az)
        ws.cell(r, 2, en)
        for m in range(1, M + 1):
            col = C0 + m - 1
            fm = calc_formulas(col, inp, gate)
            v = fm[k]
            cell = ws.cell(r, col, int(v) if k == "month" else v)
            cell.number_format = '#,##0;[Red]-#,##0' if k not in ("month", "year") else "0"
        if k in ("closing", "revenue", "contrib", "op_profit", "net_cf", "cum_cf"):
            for cc in range(1, C0 + M):
                ws.cell(r, cc).font = B
                ws.cell(r, cc).fill = colour_fill
    # summary
    s = RROW["neg_ahead"] + 3
    ws.cell(s, 1, "XÜLASƏ / SUMMARY (36 ay)").font = Font(bold=True, color=NAVY, size=12)
    rng = lambda k: f"$C${RROW[k]}:${LASTC}${RROW[k]}"
    summary = [
        ("TPV 36M, AZN", f"=IF($B$3>0,\"\",SUM({rng('tpv')}))"),
        ("Incremental revenue 36M, AZN", f"=IF($B$3>0,\"\",SUM({rng('revenue')}))"),
        ("Contribution 36M, AZN", f"=IF($B$3>0,\"\",SUM({rng('contrib')}))"),
        ("Operating profit 36M, AZN", f"=IF($B$3>0,\"\",SUM({rng('op_profit')}))"),
        ("Cumulative net cash flow M36, AZN", f"=IF($B$3>0,\"\",{LASTC}{RROW['cum_cf']})"),
        ("Closing active merchants M36", f"=IF($B$3>0,\"\",{LASTC}{RROW['closing']})"),
        ("Total churned merchants 36M", f"=IF($B$3>0,\"\",SUM({rng('churned')}))"),
        ("Operating break-even month (first month op. profit ≥ 0)",
         f"=IF($B$3>0,\"\",IFERROR(INDEX($C$6:${LASTC}$6,MATCH(TRUE,INDEX({rng('op_profit')}>=0,0),0)),\"Not reached in 36M\"))"),
        ("Sustained operating break-even (op. profit ≥ 0 from this month to M36)",
         f"=IF($B$3>0,\"\",IFERROR(INDEX($C$6:${LASTC}$6,MATCH(0,{rng('neg_ahead')},0)),\"Not reached in 36M\"))"),
        ("Investment payback month (cumulative CF ≥ 0)",
         f"=IF($B$3>0,\"\",IFERROR(INDEX($C$6:${LASTC}$6,MATCH(TRUE,INDEX({rng('cum_cf')}>=0,0),0)),\"Not reached in 36M\"))"),
        ("Minimum cumulative cash flow (funding need), AZN", f"=IF($B$3>0,\"\",MIN({rng('cum_cf')}))"),
    ]
    for i, (lab, fm) in enumerate(summary):
        ws.cell(s + 1 + i, 1, lab)
        c = ws.cell(s + 1 + i, 3, fm)
        c.number_format = '#,##0;[Red]-#,##0'
        c.font = B
        c.fill = colour_fill
    ws.column_dimensions["A"].width = 38
    ws.column_dimensions["B"].width = 34
    for m in range(M):
        ws.column_dimensions[L(C0 + m)].width = 11
    ws.freeze_panes = "C6"
    return ws, s + 1


def main():
    wb = Workbook()
    # ------------------------------------------------ README
    ws = wb.active
    ws.title = "README"
    lines = [
        ("SME Merchant Payments – 36-Month Feasibility Model (AZN)", Font(bold=True, size=16, color=NAVY)),
        ("KOB məhsulu və maliyyə əsaslandırması. Kapital Bank və Birbank ilə əlaqəsi və onların təsdiqi olmayan müstəqil araşdırma.", None),
        ("", None),
        ("Rəng açarı / Colour legend", B),
        ("Sarı xana = BASE input, boş saxlanılıb (yalnız səlahiyyətli daxili məlumatla doldurulur) / Yellow = Base input, intentionally BLANK (authorized internal data only)", None),
        ("Bənövşəyi = HİPOTETİK ssenari (illüstrativ fərziyyə, bank məlumatı DEYİL) / Purple = HYPOTHETICAL scenario – illustrative assumption, NOT bank data", Font(color=PURPLE, bold=True)),
        ("Firuzəyi = milli fakt (CBAR) yalnız istinad üçün / Teal = national fact (CBAR) used only as reference anchor", Font(color=TEAL, bold=True)),
        ("", None),
        ("Sheets: Inputs → Calc_Base (gated: blank while Base inputs blank) → Calc_Scenario (hypothetical) → Sens_Calc / Sensitivity (±20% on scenario) → Formula_QA → Public_Reference", None),
        ("Definitions: contribution = incremental revenue − incremental variable cost; operating profit = contribution − acquisition opex − fixed opex (pre-tax);", None),
        ("net cash flow = operating profit − device capex − upfront investment; payback = first month cumulative net cash flow ≥ 0; working capital and tax are out of scope.", None),
        ("Bank adoption, TPV, revenue and product profitability are UNKNOWN in public data. Nothing in this workbook is a Birbank figure.", Font(bold=True, color="B42318")),
    ]
    for i, (t, f) in enumerate(lines, 1):
        ws.cell(i, 1, t)
        if f:
            ws.cell(i, 1).font = f
    ws.column_dimensions["A"].width = 160

    # ------------------------------------------------ Public reference (national facts)
    pr = wb.create_sheet("Public_Reference")
    amt, c_amt = pi_value("2026-10", "dom_noncash_pos_amt")
    cnt, c_cnt = pi_value("2026-10", "dom_noncash_pos_cnt")
    t46, c_t46 = pi_value("2026-10", "avg_ticket_pos")
    opp, c_opp = pi_value("2026-10", "ops_per_pos_cnt")
    pr["A1"] = "Milli faktlar – yalnız istinad / National facts – reference anchors only"
    pr["A1"].font = Font(bold=True, size=13, color=TEAL)
    hdr = ["Item", "Fact class", "Value", "Unit", "Source / lineage"]
    for j, h in enumerate(hdr, 1):
        pr.cell(3, j, h)
    style_header(pr, 3, 5)
    refs = [
        ("Resident-card domestic POS non-cash amount, Oct 2026", "national_fact", amt, "mln AZN", f"CBAR Table 4.5 cell {c_amt}"),
        ("Resident-card domestic POS non-cash count, Oct 2026", "national_fact", cnt, "thousand txn", f"CBAR Table 4.5 cell {c_cnt}"),
        ("Issuing-side avg POS ticket, Oct 2026", "derived", "=C4*1000/C5", "AZN", "Derived = amount / count (mln/thousand → AZN)"),
        ("Terminal-side avg POS ticket (different basis)", "national_fact", t46, "AZN", f"CBAR Table 4.6 cell {c_t46}; not mixed with 4.5"),
        ("Monthly avg operations per POS terminal", "national_fact", opp, "txn/month", f"CBAR Table 4.6 cell {c_opp}"),
        ("Active MSMEs 2024", "national_fact", 424437, "entities", "SSC 002.xls Sheet1!E5"),
        ("ABB corporate physical POS MDR – 'Digər' industry row", "manual_crosscheck_public_observation", 0.0165, "% of amount",
         "abb-bank.az/biznes/korporativ/online-xidmetler-korporativ/pos-servisleri (user browser cross-check; container got HTTP 403)"),
    ]
    for i, row in enumerate(refs, 4):
        for j, v in enumerate(row, 1):
            c = pr.cell(i, j, v)
            c.fill = F_FACT if row[1] != "manual_crosscheck_public_observation" else F_SUB
        pr.cell(i, 3).number_format = "#,##0.0000" if i != 10 else "0.00%"
    pr["C6"].number_format = "0.00"
    for col, w in zip("ABCDE", (56, 36, 16, 14, 100)):
        pr.column_dimensions[col].width = w

    # ------------------------------------------------ Inputs
    wi = wb.create_sheet("Inputs", 1)
    wi["A1"] = "Inputs / Girişlər"
    wi["A1"].font = Font(bold=True, size=14, color=NAVY)
    wi["A2"] = "Column D (Base) is intentionally blank: it requires authorized internal Birbank Business data. Column E is a HYPOTHETICAL illustration."
    wi["A2"].font = Font(color=GREY, italic=True)
    hdr = ["Key", "Driver (AZ)", "Driver (EN)", "BASE – authorized internal data (blank)", "HYPOTHETICAL scenario (illustrative)", "Unit", "Basis / rationale"]
    for j, h in enumerate(hdr, 1):
        wi.cell(5, j, h)
    style_header(wi, 5, 7)
    wi.cell(5, 5).fill = PatternFill("solid", fgColor=PURPLE)
    for k, az, en, unit, sv, why in INPUTS:
        r = IROW[k]
        wi.cell(r, 1, k)
        wi.cell(r, 2, az)
        wi.cell(r, 3, en)
        wi.cell(r, 4).fill = F_INPUT
        wi.cell(r, 4).border = BOX
        c = wi.cell(r, 5, sv)
        c.fill, c.font, c.border = F_SCEN, Font(color=PURPLE, bold=True), BOX
        wi.cell(r, 6, unit)
        wi.cell(r, 7, why)
        fmt = "0.00%" if unit.startswith("%") else ("#,##0.00" if unit == "AZN" and k in ("ticket", "txn_cost") else "#,##0")
        wi.cell(r, 4).number_format = fmt
        wi.cell(r, 5).number_format = fmt
    dv = DataValidation(type="decimal", operator="between", formula1="0", formula2="1", allow_blank=True,
                        error="Rate must be between 0 and 1")
    wi.add_data_validation(dv)
    for k in ("churn", "mdr", "ic_cost"):
        dv.add(f"D{IROW[k]}")
        dv.add(f"E{IROW[k]}")
    dv2 = DataValidation(type="decimal", operator="greaterThanOrEqual", formula1="0", allow_blank=True)
    wi.add_data_validation(dv2)
    for k in IROW:
        if k not in ("churn", "mdr", "ic_cost"):
            dv2.add(f"D{IROW[k]}")
    for col, w in zip("ABCDEFG", (12, 38, 52, 22, 22, 18, 95)):
        wi.column_dimensions[col].width = w
    wi.freeze_panes = "A6"

    cb, sb = build_calc(wb, "Calc_Base", "D", "Calc_Base – authorized data required", F_SUB, True)
    cs, ss = build_calc(wb, "Calc_Scenario", "E", "Calc_Scenario – HYPOTHETICAL", F_SCEN, False)

    # chart on scenario
    ch = LineChart()
    ch.title = "HYPOTHETICAL: cumulative net cash flow & operating profit (AZN)"
    ch.height, ch.width = 8, 22
    for key, colr in (("cum_cf", PURPLE), ("op_profit", TEAL)):
        ref = Reference(cs, min_col=2, max_col=C0 + M - 1, min_row=RROW[key])
        ch.add_data(ref, from_rows=True, titles_from_data=True)
        ch.series[-1].graphicalProperties.line.solidFill = colr
    ch.set_categories(Reference(cs, min_col=C0, max_col=C0 + M - 1, min_row=5))
    cs.add_chart(ch, f"E{ss + 14}")

    # ------------------------------------------------ Sensitivity (full recalculation blocks)
    sc = wb.create_sheet("Sens_Calc")
    sc["A1"] = "Sensitivity recalculation blocks (each case = full 36-month recalculation of the HYPOTHETICAL scenario)"
    sc["A1"].font = Font(bold=True, color=PURPLE)
    cases = [("Base (hypothetical)", None, {})]
    for key, lab in [("new", "New merchants"), ("churn", "Churn rate"), ("tx_pm", "Txn per merchant"), ("ticket", "Average ticket"),
                     ("mdr", "MDR"), ("ic_cost", "Interchange+scheme cost"), ("fixed", "Fixed opex"), ("cac", "Acquisition cost")]:
        for flex in (0.8, 1.2):
            cases.append((f"{lab} ×{flex}", lab, {key: flex}))
    block = len(ROWS) + 3
    outs = []
    for ci, (cname, drv, mult) in enumerate(cases):
        top = 4 + ci * block
        sc.cell(top, 1, cname).font = Font(bold=True, color=PURPLE)
        rmap = {k: top + 1 + i for i, (k, *_r) in enumerate(ROWS)}
        for k, az, en in ROWS:
            r = rmap[k]
            sc.cell(r, 1, en)
            for m in range(1, M + 1):
                col = C0 + m - 1
                v = calc_formulas(col, "E", None, mult, rmap)[k]
                sc.cell(r, col, int(v) if k == "month" else v).number_format = '#,##0;[Red]-#,##0'
        outs.append((cname, drv, mult, rmap))
    sv = wb.create_sheet("Sensitivity")
    sv["A1"] = "Sensitivity – HYPOTHETICAL scenario, ±20% one-at-a-time"
    sv["A1"].font = Font(bold=True, size=14, color=PURPLE)
    hdr = ["Case", "Driver", "Cumulative net CF M36 (AZN)", "Δ vs base (AZN)", "Operating profit 36M (AZN)",
           "Closing merchants M36", "Payback month"]
    for j, h in enumerate(hdr, 1):
        sv.cell(3, j, h)
    style_header(sv, 3, 7)
    for i, (cname, drv, mult, rmap) in enumerate(outs):
        r = 4 + i
        sv.cell(r, 1, cname)
        sv.cell(r, 2, drv or "—")
        sv.cell(r, 3, f"=Sens_Calc!{LASTC}{rmap['cum_cf']}")
        sv.cell(r, 4, f"=C{r}-$C$4")
        sv.cell(r, 5, f"=SUM(Sens_Calc!C{rmap['op_profit']}:{LASTC}{rmap['op_profit']})")
        sv.cell(r, 6, f"=Sens_Calc!{LASTC}{rmap['closing']}")
        sv.cell(r, 7, f"=IFERROR(INDEX(Sens_Calc!C{rmap['month']}:{LASTC}{rmap['month']},MATCH(TRUE,INDEX(Sens_Calc!C{rmap['cum_cf']}:{LASTC}{rmap['cum_cf']}>=0,0),0)),\"Not reached\")")
        for j in range(3, 7):
            sv.cell(r, j).number_format = '#,##0;[Red]-#,##0'
            sv.cell(r, j).fill = F_SCEN
    nlast = 3 + len(outs)
    bc = BarChart()
    bc.type = "bar"
    bc.title = "HYPOTHETICAL: Δ cumulative cash flow M36 vs base (AZN)"
    bc.add_data(Reference(sv, min_col=4, min_row=3, max_row=nlast), titles_from_data=True)
    bc.set_categories(Reference(sv, min_col=1, min_row=4, max_row=nlast))
    bc.series[0].graphicalProperties.solidFill = PURPLE
    bc.height, bc.width = 11, 20
    sv.add_chart(bc, "I3")
    for col, w in zip("ABCDEFG", (30, 24, 26, 18, 24, 20, 14)):
        sv.column_dimensions[col].width = w

    # ------------------------------------------------ Formula QA
    qa = wb.create_sheet("Formula_QA")
    qa["A1"] = "Formula QA – automated checks (recalculated in LibreOffice during build tests)"
    qa["A1"].font = Font(bold=True, size=14, color=NAVY)
    for j, h in enumerate(["Check", "Result value", "Status"], 1):
        qa.cell(3, j, h)
    style_header(qa, 3, 3)
    R = RROW
    sCS = "Calc_Scenario"
    rr = lambda k, sh=sCS: f"{sh}!$C${R[k]}:${LASTC}${R[k]}"
    checks = [
        ("Merchant roll-forward: closing = opening + new − churned (sum |diff|)",
         f"=SUMPRODUCT(ABS({rr('closing')}-({rr('opening')}+{rr('new')}-{rr('churned')})))", "=IF(B{r}<0.000001,\"PASS\",\"FAIL\")"),
        ("Opening(t) = closing(t−1) (sum |diff|)",
         f"=SUMPRODUCT(ABS({sCS}!$D${R['opening']}:${LASTC}${R['opening']}-{sCS}!$C${R['closing']}:${L(C0 + M - 2)}${R['closing']}))", "=IF(B{r}<0.000001,\"PASS\",\"FAIL\")"),
        ("Revenue = MDR + package (sum |diff|)", f"=SUMPRODUCT(ABS({rr('revenue')}-{rr('rev_mdr')}-{rr('rev_pkg')}))", "=IF(B{r}<0.000001,\"PASS\",\"FAIL\")"),
        ("Contribution = revenue − variable cost (sum |diff|)", f"=SUMPRODUCT(ABS({rr('contrib')}-{rr('revenue')}+{rr('var_cost')}))", "=IF(B{r}<0.000001,\"PASS\",\"FAIL\")"),
        ("Cumulative CF M36 = Σ net CF", f"=ABS({sCS}!{LASTC}{R['cum_cf']}-SUM({rr('net_cf')}))", "=IF(B{r}<0.001,\"PASS\",\"FAIL\")"),
        ("Sensitivity base case = Calc_Scenario cum CF", f"=ABS(Sensitivity!C4-{sCS}!{LASTC}{R['cum_cf']})", "=IF(B{r}<0.001,\"PASS\",\"FAIL\")"),
        ("No negative closing merchants", f"=COUNTIF({rr('closing')},\"<0\")", "=IF(B{r}=0,\"PASS\",\"FAIL\")"),
        ("No formula errors in Calc_Scenario", f"=SUMPRODUCT(--ISERROR({sCS}!$C$6:${LASTC}${R['cum_cf']}))", "=IF(B{r}=0,\"PASS\",\"FAIL\")"),
        ("No formula errors in Sens_Calc", f"=SUMPRODUCT(--ISERROR(Sens_Calc!$C$4:${LASTC}${4 + len(cases) * block}))", "=IF(B{r}=0,\"PASS\",\"FAIL\")"),
        ("Base gate: Base inputs blank count", "=Calc_Base!B3", "=IF(B{r}>0,\"INFO: base blank by design\",\"INFO: base populated\")"),
        ("Base gate: no numeric Base outputs while inputs blank", f"=IF(Calc_Base!B3>0,COUNT(Calc_Base!$C$7:${LASTC}${R['cum_cf']}),0)", "=IF(B{r}=0,\"PASS\",\"FAIL\")"),
        ("Scenario rates within [0,1]", f"=COUNTIFS(Inputs!E{IROW['churn']},\">=0\",Inputs!E{IROW['churn']},\"<=1\")+COUNTIFS(Inputs!E{IROW['mdr']},\">=0\",Inputs!E{IROW['mdr']},\"<=1\")+COUNTIFS(Inputs!E{IROW['ic_cost']},\">=0\",Inputs!E{IROW['ic_cost']},\"<=1\")", "=IF(B{r}=3,\"PASS\",\"FAIL\")"),
        ("Churn sensitivity direction (higher churn → lower cum CF)", "=Sensitivity!C8-Sensitivity!C7", "=IF(B{r}<0,\"PASS\",\"FAIL\")"),
        ("MDR sensitivity direction (higher MDR → higher cum CF)", "=Sensitivity!C14-Sensitivity!C13", "=IF(B{r}>0,\"PASS\",\"FAIL\")"),
    ]
    for i, (lab, fm, st) in enumerate(checks):
        r = 4 + i
        qa.cell(r, 1, lab)
        qa.cell(r, 2, fm).number_format = "#,##0.000000"
        qa.cell(r, 3, st.format(r=r))
    last = 3 + len(checks)
    qa.cell(last + 2, 1, "OVERALL").font = B
    qa.cell(last + 2, 3, f"=IF(COUNTIF(C4:C{last},\"FAIL\")=0,\"ALL PASS\",COUNTIF(C4:C{last},\"FAIL\")&\" FAIL\")").font = B
    green = PatternFill("solid", fgColor="D1FADF")
    red = PatternFill("solid", fgColor="FEE4E2")
    qa.conditional_formatting.add(f"C4:C{last + 2}", FormulaRule(formula=[f'ISNUMBER(SEARCH("FAIL",C4))'], fill=red))
    qa.conditional_formatting.add(f"C4:C{last + 2}", FormulaRule(formula=[f'ISNUMBER(SEARCH("PASS",C4))'], fill=green))
    qa.column_dimensions["A"].width = 70
    qa.column_dimensions["B"].width = 18
    qa.column_dimensions["C"].width = 28

    wb.move_sheet("Public_Reference", offset=10)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    wb.save(OUT)
    print("saved", OUT)


if __name__ == "__main__":
    main()
