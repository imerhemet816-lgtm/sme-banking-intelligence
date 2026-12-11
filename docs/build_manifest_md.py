"""Render docs/source_manifest.md from docs/source_manifest.csv + unavailable_sources.csv (no hand-typed hashes)."""
import csv
from pathlib import Path
D = Path(__file__).resolve().parent
LASTMOD = {"SSC_002": "28 Nov 2025", "SSC_003": "05 Dec 2025", "SSC_005": "28 Nov 2025",
           "CBAR_4_5": "30 Nov 2026", "CBAR_4_6": "30 Nov 2026", "CBAR_4_7": "30 Nov 2026",
           "KB_IFRS_2025_CONS": "auditor's report dated 26 Feb 2026", "PASHA_TARIFFS": "19 Oct 2026"}
LINEAGE = {
 "SSC_002": "Sheet1 rows 5-8 (B: total, C/D legal person / IE by size), 2023 & 2024 blocks → fact_sme_size_legal.source_cell (e.g. E5 = 424 437 total 2024)",
 "SSC_003": "Sheet1 rows 6+ : economic region '-cəmi' rows and districts, cols B-G by size × year → fact_sme_region (F8 = Baku 206 225)",
 "SSC_005": "Sheet1: sections (A-S) × ownership (state/non-state/private/foreign/joint) × size → fact_sme_activity; '-' → NULL + na_flag",
 "CBAR_4_5": "Sheet 4.5, annual rows then monthly rows; columns mapped in etl.CBAR45_COLS (e.g. Q = domestic non-cash POS amount, mln AZN; Q236 = 1 139.787381)",
 "CBAR_4_6": "Sheet 4.6, columns mapped in etl.CBAR46_COLS; ratios only (persons per terminal, monthly ops per terminal). Col L header says 'thousand manat' but N = L/J proves manat",
 "CBAR_4_7": "Sheet 4.7, customers/accounts (stocks) and internet/mobile banking (flows) in etl.CBAR47_COLS",
 "KB_REPORTS": "Used only to resolve the current signed href of the 2025 consolidated PDF",
 "KB_IFRS_2025_CONS": "pdftotext pages 8 (P&L), 24 (segments), 29 (Note 9 loans), 47 (due to customers), 53 (Notes 22-23 fees) → fact_kapital_ifrs.source_location",
 "BB_TARIFFS": "Page text snippets verified verbatim by etl.build_competitors (COMP_FETCHED)",
 "PASHA_SME": "Page text snippets verified verbatim (COMP_FETCHED)",
 "PASHA_TARIFFS": "Page text snippets verified verbatim (COMP_FETCHED)",
 "ABB_MPOS": "No file (HTTP 403). Rəsmi səhifədə 2026-12-11 tarixində yoxlanıb (keyfiyyət müşahidəsi)",
 "ABB_POS_CORP": "No file (HTTP 403). Rəsmi səhifədə 2026-12-11 tarixində yoxlanıb: 'Digər' industry row 1.65 % (Azericard & other cards), corporate physical POS only",
}
rows = list(csv.DictReader(open(D / "source_manifest.csv", encoding="utf-8")))
out = ["# Source manifest", "",
       "Retrieved 2026-12-11 (UTC). Raw publisher files are **not** in the public release; they are reproduced with `python etl/etl.py --fetch`.",
       "Hashes are SHA-256 of the bytes as retrieved. Fact classes: national_fact · consolidated_fact · public_tariff · reference.", "",
       "| ID | Publisher / title | Unit | Coverage | Publisher date | Status | Bytes | SHA-256 |", "|---|---|---|---|---|---|---|---|"]
for r in rows:
    out.append(f"| {r['source_id']} | [{r['publisher']}]({r['url'].split(' ')[0]}) – {r['title']} | {r['unit']} | {r['coverage']} | "
               f"{LASTMOD.get(r['source_id'], 'n/a')} | {r['status']} | {r['bytes'] or '–'} | `{r['sha256'][:16] + '…' if r['sha256'] else '–'}` |")
out += ["", "Full hashes: `docs/source_manifest.csv`. Unavailable sources: `docs/unavailable_sources.csv` (never backfilled).", "",
        "## Cell / table lineage", "", "| ID | Lineage |", "|---|---|"]
out += [f"| {k} | {v} |" for k, v in LINEAGE.items()]
out += ["", "## Data anomalies recorded (kept as published)", "",
        "- CBAR 4.5: e-commerce *goods* transaction count roughly halves from 2025-09 (structural/reporting break; amounts continuous). Count YoY for goods is not interpreted.",
        "- CBAR 4.5: 2026-10 e-commerce services amount is exactly 2000.000 mln AZN – published value kept, flagged.",
        "- CBAR 4.6: column L unit label error (see above). 4.6 terminal-side average ticket (12.554 AZN, Oct 2026) is a different base from the 4.5 issuing-side value (11.15 AZN) – never mixed.",
        "- CBAR 4.5 is the **issuing** perspective (cards issued by residents, incl. use abroad); it is not acquiring volume and not any bank's TPV.",
        "- Kapital Bank figures are **consolidated** group figures; no SME segment is disclosed (segments: Corporate, Retail, Treasury, Ecosystem, Unallocated)."]
(D / "source_manifest.md").write_text("\n".join(out) + "\n", encoding="utf-8")
print("ok")
