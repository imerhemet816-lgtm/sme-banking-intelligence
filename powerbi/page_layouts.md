# Report pages (16:9, 1280×720, AZ labels)

Common elements on every page: a title bar (navy `#0B1F3A`, white text); a legend chip row (Milli fakt / Konsolidə fakt / Törəmə / Əl ilə yoxlanılıb / Naməlum / Hipotetik); a footer caption with source and cell lineage; and report-page tooltips showing `dim_metric[perspective]`, unit and `source_cell`.
The standalone `dashboard/index.html` implements the same six pages and is the visual reference (screenshots in `dashboard/assets/page_p1.png` … `page_p6.png`).

## 1 · Bazar strukturu (market structure)
- 4 cards: `Active MSMEs (NF)` 2024; micro share `Segment Share (DER)`; individual entrepreneurs; small enterprises with YoY.
- Clustered bar (horizontal): `Segment YoY % (DER)` by size × legal form. Single colour navy, data labels on.
- Bar: `Segment Share (DER)` by `dim_size_class[label_az]`, teal.
- Caption: "ARDSK 002.xls Sheet1!B5:G8; '-' = tətbiq olunmur (null)".

## 2 · Regionlar
- Page filter: `dim_geo[geo_level] = economic_region`.
- Ranked bar: `Region Count (NF)` (navy). Tooltip: share, YoY, micro share.
- Ranked bar: `Region YoY % (DER)` (teal), with a small-base caption.
- Table view toggled with a bookmark.

## 3 · Fəaliyyət sahələri
- Page filter: `dim_activity[activity_level] = section`, ownership = ALL.
- Ranked bar: `Activity Count (NF)`; bar: small + medium share within section.
- Drill-through to an ownership breakdown (state / non-state → private / foreign / joint) for one selected section.

## 4 · Kart və POS trendləri (issuing perspective)
- Banner text: "Cədvəl 4.5 emitent perspektividir – ekvayrinq deyil".
- Cards: `YTD Flow (NF)` with `YTD YoY % (DER)` for `dom_noncash_pos_amt` and `_cnt`; `Issuing POS Avg Ticket AZN (DER)` for the latest month; contactless cards `Stock YoY % (DER)`.
- Lines (one per visual, so there is never a dual axis): POS amount, POS count, average ticket, contactless share. X axis = `dim_date[month_start]` from 2023-01.
- Table 4.6 terminal ratios: shown only in a separate small card labelled "fərqli baza".

## 5 · E-ticarət və e-bankçılıq
- Line: e-commerce goods vs services (same unit, same axis, navy/teal, legend + end labels).
- Caption flags the structural break in goods transaction count from 2025-09.
- Lines: mobile banking amount; entrepreneur customers; legal-entity customers (stocks, last value).

## 6 · Rəqabət, naməlumlar, ssenari
- Matrix: `fact_competitor_offer` (rows: attribute, columns: provider, value: `value_az`), with a conditional icon by `observation_type`.
- Clustered column: Kapital Group fee lines 2024 vs 2025, tagged (CF), with a caption that it is not product-level.
- Unknowns card: `Unknown Label` alongside the (UNKNOWN) measures, which render blank by design.
- Purple line: hypothetical cumulative cash flow; purple tornado: ±20% sensitivity. Titles prefixed "HİPOTETİK". Never shown next to navy series.
