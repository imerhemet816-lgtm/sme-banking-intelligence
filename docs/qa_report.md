# QA report (2026-12-11)

Aşağıdakı cədvəllər ilkin buraxılışın yoxlama qeydləridir. Cari yoxlamalar üçün [Audit qeydi](audit.md) sənədinə baxın. The full chain was re-run with `./run_all.sh <raw_dir>` before packaging.

## Automated tests

| Area | Check | Result |
|---|---|---|
| ETL | Manifest SHA-256 of every retrieved raw file matches (run with SME_RAW) | pass |
| ETL | Unavailable sources (ABB ×2) logged with status and treatment; no backfilled values | pass |
| ETL | Golden cells: SSC 002 E5 = 424 437, D6 = 353 355; SSC 003 F8 = 206 225; CBAR 4.5 Q236 = 1 139.787381; 4.6 N230 = 12.554 | pass |
| ETL | CBAR 4.6 column L is manat, not thousand manat (N = L/J) | pass |
| ETL | Kapital values and signs (fee expense negative), scope = consolidated, no SME segment present | pass |
| ETL | No negative counts; "–" stored as NULL with na_flag | pass |
| ETL | Metric registry: each metric is stock / flow / ratio and has a unit | pass |
| SQL | 26 SQL tests + foreign_key_check (27/27): leaf sums = totals, regions = country, districts = regions, ownership hierarchy, Industry = 4 sub-branches, annual flow = Σ months, stock = December, YTD YoY recomputed, e-commerce excludes card-to-card, etc. | pass |
| SQL | Mutation test: a corrupted row is detected by the SQL suite | pass |
| Release | No raw publisher file in the package (by name, by .xls extension, and by SHA-256 against the manifest) | pass |
| Excel | LibreOffice recalculation: no errors; Formula_QA = ALL PASS (14 checks) | pass |
| Excel | Base inputs blank, so every Base output is blank (no unsupported numbers) | pass |
| Excel | Scenario matches an independent Python model: closing merchants, operating profit, cumulative CF, first break-even M21, sustained break-even M21, payback not reached | pass |
| Power BI | theme JSON valid + palette; DAX brackets balanced; every [Measure] reference defined; M CSV paths exist; README states no PBIX | pass (static only) |

`pytest etl/tests`: **19 passed** (with SME_RAW). Without the raw directory, the hash test is skipped and 18 pass.

## Manual / visual checks

| Artifact | Check | Result |
|---|---|---|
| Dashboard | Chromium load: 0 console errors; crosshair tooltip shows values; all 6 pages screenshot-reviewed; AZ number format | pass |
| Palette | dataviz validator: navy #2F6BC0, teal #0FA3A3 and purple #8253D6 pass adjacent-pair CVD checks. Navy–purple fails the all-pairs check, so purple (scenario) is never placed next to navy series | pass with rule |
| PPTX | validate.py "All validations PASSED"; rendered and reviewed per slide (titles, overlaps, labels) | pass |
| Report / memo PDF | Rendered via Chromium (report 8 pages, memo 1 page); page images reviewed | pass |
| ERD | Rendered SVG/PNG reviewed (13 tables, 15 relationships); minor line crossings | pass |

## Data anomalies (kept as published, flagged)
1. CBAR 4.5 e-commerce goods transaction count roughly halves from 2025-09 (amounts are continuous). Count YoY is not interpreted.
2. CBAR 4.5 2026-10 e-commerce services amount is exactly 2000.000 mln AZN.
3. CBAR 4.6 column L English header says "thousand manat"; the values are manat.
4. The 4.6 terminal-side average ticket (12.554 AZN) and the 4.5 issuing-side average ticket (11.15 AZN) use different bases and are never mixed.
5. The Kapital 2025 PDF balance-sheet page has no text layer. Only text-layer notes were used (pages 8, 24, 29, 47, 53).

## Known limitations / not included
- **PBIX not included.** There is no Power BI Desktop here, and DAX/M were not executed by a Power BI engine.
- **ABB raw pages unavailable** (HTTP 403 from the publisher). Hər iki müşahidə 2026-12-11 tarixində rəsmi ABB səhifəsində ayrıca yoxlanılıb.
- Bank adoption, TPV, revenue and product profitability are **unknown**. The internal model and data request are templates with no data.
- The hypothetical scenario is illustrative only and is shown in purple everywhere.
- Publisher pages and files can change after retrieval; re-running `--fetch` will surface any change through hash differences.
