# Source manifest

Retrieved 2026-12-11 (UTC). Raw publisher files are **not** in the public release; they are reproduced with `python etl/etl.py --fetch`.
Hashes are SHA-256 of the bytes as retrieved. Fact classes: national_fact · consolidated_fact · public_tariff · reference.

| ID | Publisher / title | Unit | Coverage | Publisher date | Status | Bytes | SHA-256 |
|---|---|---|---|---|---|---|---|
| SSC_002 | [State Statistics Committee (stat.gov.az)](https://stat.gov.az/source/entrepreneurship/az/002.xls) – 2. Fəaliyyətdə olan mikro, kiçik və orta sahibkarlıq subyektlərinin sayı / Number of active micro, small and medium entrepreneurship subjects | number of entities (stock, end of year) | 2023-2024 annual | 28 Nov 2025 | retrieved | 32768 | `3a4fdac1277a929e…` |
| SSC_003 | [State Statistics Committee (stat.gov.az)](https://stat.gov.az/source/entrepreneurship/az/003.xls) – 3. Active MSMEs by economic regions and administrative districts | number of entities (stock, end of year) | 2023-2024 annual | 05 Dec 2025 | retrieved | 57856 | `460e00fccb064460…` |
| SSC_005 | [State Statistics Committee (stat.gov.az)](https://stat.gov.az/source/entrepreneurship/az/005.xls) – 5. Active MSMEs by economic activity and ownership | number of entities (stock, end of year) | 2023-2024 annual | 28 Nov 2025 | retrieved | 59904 | `576fe98a28f5a050…` |
| CBAR_4_5 | [Central Bank of the Republic of Azerbaijan (CBAR)](https://uploads.cbar.az/assets/790aacbd78f4ad80287ff7360.xlsx) – Table 4.5. Transactions carried out using payment cards issued by resident statistical units | cards: thousand (end of period, stock); transactions: thousand / mln AZN (flow in period) | 2008-Oct 2026 (annual then monthly) | 30 Nov 2026 | retrieved | 181211 | `1e8a00fd113b8fdf…` |
| CBAR_4_6 | [Central Bank of the Republic of Azerbaijan (CBAR)](https://uploads.cbar.az/assets/9347497631ca6e8aa61eed6b9.xlsx) – Table 4.6. Statistics on operations with payment cards and terminals | ratios: thousand persons per terminal; monthly-average operations per terminal (count / AZN) | 2009-Oct 2026 | 30 Nov 2026 | retrieved | 57194 | `5f2255a26c180f10…` |
| CBAR_4_7 | [Central Bank of the Republic of Azerbaijan (CBAR)](https://uploads.cbar.az/assets/638c462b7ed4901d9c7666d50.xlsx) – Table 4.7. Structure of customers' bank accounts and electronic banking | customers: persons, accounts: units (stock); e-banking: thousand ops / mln AZN (flow) | 2009-Oct 2026 | 30 Nov 2026 | retrieved | 45949 | `042104898c8ee885…` |
| KB_REPORTS | [OJSC Kapital Bank](https://www.kapitalbank.az/en/reports) – Kapital Bank reports page (used to resolve the current signed link of the 2025 consolidated IFRS PDF) | n/a (index page) | index | n/a | retrieved | 319967 | `add8926c09b69a34…` |
| KB_IFRS_2025_CONS | [OJSC Kapital Bank (auditor report dated 26 Feb 2026)](https://www.kapitalbank.az/file/files/reports/2025__Consolidated__en_1776846646.pdf) – Consolidated financial statements for the year ended 31 December 2025 (IFRS, audited) | thousand AZN | FY2025 with FY2024 comparatives | auditor's report dated 26 Feb 2026 | retrieved | 1593238 | `9ed5e9520bbd4634…` |
| BB_TARIFFS | [Birbank Biznes (trade mark of Kapital Bank OJSC)](https://birbank.business/hesab-xidmetleri/tarif-paketleri) – Tarif paketləri (business tariff packages) | AZN (package price, one-off, valid up to 1 year) | page as retrieved | n/a | retrieved | 223039 | `5cb51dfadadf5ae9…` |
| ABB_MPOS | [ABB (abb-bank.az)](https://abb-bank.az/biznes/mikro-biznes/odenis-sistemleri/mobil-pos) – Mobil POS (micro business) | qualitative | page | n/a | unavailable | – | `–` |
| ABB_POS_CORP | [ABB (abb-bank.az)](https://abb-bank.az/biznes/korporativ/online-xidmetler-korporativ/pos-servisleri) – POS servisləri (corporate) | % of transaction amount | page | n/a | unavailable | – | `–` |
| PASHA_SME | [PAŞA Bank](https://alb-sme.pashabank.az/) – Kiçik və Orta Biznes (SME landing page) | mixed | page as retrieved | n/a | retrieved | 108676 | `26ba3f44d5d233dd…` |
| PASHA_TARIFFS | [PAŞA Bank](https://kampaniya.pashabank.az/) – Tariflər (welcome tariff packages) | AZN per month | page as retrieved | 19 Oct 2026 | retrieved | 977604 | `4f37c6758ca8557d…` |

Full hashes: `docs/source_manifest.csv`. Unavailable sources: `docs/unavailable_sources.csv` (never backfilled).

## Cell / table lineage

| ID | Lineage |
|---|---|
| SSC_002 | Sheet1 rows 5-8 (B: total, C/D legal person / IE by size), 2023 & 2024 blocks → fact_sme_size_legal.source_cell (e.g. E5 = 424 437 total 2024) |
| SSC_003 | Sheet1 rows 6+ : economic region '-cəmi' rows and districts, cols B-G by size × year → fact_sme_region (F8 = Baku 206 225) |
| SSC_005 | Sheet1: sections (A-S) × ownership (state/non-state/private/foreign/joint) × size → fact_sme_activity; '-' → NULL + na_flag |
| CBAR_4_5 | Sheet 4.5, annual rows then monthly rows; columns mapped in etl.CBAR45_COLS (e.g. Q = domestic non-cash POS amount, mln AZN; Q236 = 1 139.787381) |
| CBAR_4_6 | Sheet 4.6, columns mapped in etl.CBAR46_COLS; ratios only (persons per terminal, monthly ops per terminal). Col L header says 'thousand manat' but N = L/J proves manat |
| CBAR_4_7 | Sheet 4.7, customers/accounts (stocks) and internet/mobile banking (flows) in etl.CBAR47_COLS |
| KB_REPORTS | Used only to resolve the current signed href of the 2025 consolidated PDF |
| KB_IFRS_2025_CONS | pdftotext pages 8 (P&L), 24 (segments), 29 (Note 9 loans), 47 (due to customers), 53 (Notes 22-23 fees) → fact_kapital_ifrs.source_location |
| BB_TARIFFS | Page text snippets verified verbatim by etl.build_competitors (COMP_FETCHED) |
| PASHA_SME | Page text snippets verified verbatim (COMP_FETCHED) |
| PASHA_TARIFFS | Page text snippets verified verbatim (COMP_FETCHED) |
| ABB_MPOS | No file (HTTP 403). Rəsmi səhifədə 2026-12-11 tarixində yoxlanıb (keyfiyyət müşahidəsi) |
| ABB_POS_CORP | No file (HTTP 403). Rəsmi səhifədə 2026-12-11 tarixində yoxlanıb: 'Digər' industry row 1.65 % (Azericard & other cards), corporate physical POS only |

## Data anomalies recorded (kept as published)

- CBAR 4.5: e-commerce *goods* transaction count roughly halves from 2025-09 (structural/reporting break; amounts continuous). Count YoY for goods is not interpreted.
- CBAR 4.5: 2026-10 e-commerce services amount is exactly 2000.000 mln AZN – published value kept, flagged.
- CBAR 4.6: column L unit label error (see above). 4.6 terminal-side average ticket (12.554 AZN, Oct 2026) is a different base from the 4.5 issuing-side value (11.15 AZN) – never mixed.
- CBAR 4.5 is the **issuing** perspective (cards issued by residents, incl. use abroad); it is not acquiring volume and not any bank's TPV.
- Kapital Bank figures are **consolidated** group figures; no SME segment is disclosed (segments: Corporate, Retail, Treasury, Ecosystem, Unallocated).

### ABB üzrə əl ilə yoxlama

11.12.2026 tarixində ABB-nin rəsmi səhifələrinin mətnində Android üçün Mobil POS, ABB Biz vasitəsilə müraciət, rəqəmsal imza və aktivləşmə ardıcıllığı yoxlanılıb. Korporativ POS səhifəsində «Digər» sətrində hər iki standart kart sütununda 1,65% göstərilir. American Express və DC/Discovery ayrıca cədvəldədir. Qalan ABB müqayisə sahələri naməlum saxlanılıb.

- [ABB Mobil POS](https://abb-bank.az/biznes/mikro-biznes/odenis-sistemleri/mobil-pos)
- [ABB korporativ POS tarifləri](https://abb-bank.az/biznes/korporativ/online-xidmetler-korporativ/pos-servisleri)
