# Daxili məlumat sorğusu / Internal data request (authorized use only)

**Status:** template. Nothing has been requested or received. This case study uses **public data only**. Every Birbank Business figure (adoption, TPV, revenue, product profitability) stays **UNKNOWN** until this request is approved by the data owner and the information security / compliance function.

## 1. Məqsəd / Purpose
Fill the blank Base inputs of `model/SME_Merchant_Feasibility_36M_AZN.xlsx` and the `int_*` tables of `sql/04_internal_model.sql`. Then measure the merchant payment reconciliation pilot (`docs/pilot_reconciliation.md`) against a comparison group.

## 2. Qaydalar / Principles
- **Least data:** monthly aggregates where possible. Daily terminal-level data only for the pilot window.
- **No personal data:** no names, VÖEN/TIN, FIN, PAN, phone or e-mail. `merchant_key` and `terminal_key` are salted SHA-256 hashes, and the bank keeps the salt.
- Processing happens inside the bank's environment (or an approved sandbox). Only aggregated outputs with **n ≥ 10 merchants per cell** leave it.
- **Retention:** destroyed at project end + 30 days. Access is logged.
- **Approvals required:** data owner (SME/Business Banking), Information Security, Compliance/Legal, and the DPO where applicable.

## 3. Sorğu olunan sahələr / Requested fields

| # | Table | Fields | Grain / period | Purpose |
|---|---|---|---|---|
| 1 | int_merchant | merchant_key, segment_size, legal_form, activity_section (NACE section), economic_region, onboarding/offboarding date, tariff_package, acquisition_channel | merchant; 2024-01 → latest | opening/closing actives, churn, segmentation vs SSC structure |
| 2 | int_terminal | terminal_key, merchant_key, terminal_type (physical/mobile/ecom/link), activation/deactivation, device_cost_azn | terminal | device capex, mobile POS uptake |
| 3 | int_txn_daily | date, terminal_key, issuer_group (on-us/domestic other/foreign), scheme, count, gross, refunds, MDR income, interchange, scheme fee | day × terminal (pilot); month × merchant otherwise | acquiring TPV, MDR, net acquiring revenue |
| 4 | int_settlement / int_recon_exception | expected vs settled amount, timestamps, exception type, auto_matched | settlement line | pilot KPIs |
| 5 | int_cost_allocation | servicing, processing, fixed product cost, CAC by month with allocation basis | month | contribution, break-even |
| 6 | package revenue | package fees by tariff (Təməl … Maestro) | month × package | package fee input |

## 4. Çıxışlar / Outputs returned to the analyst
Monthly aggregates only: active merchants (opening/new/churned/closing), TPV, MDR yield, interchange and scheme cost rate, servicing cost per merchant, CAC, plus the pilot KPI table by arm. No row-level extracts.

## 5. Keyfiyyət yoxlamaları / Validation on receipt
Row counts by month; terminals linked to merchants (FK 100%); refunds ≤ gross; and a reconciliation of TPV totals to finance GL within ±0.5%. `sql/03_tests.sql`-style checks are extended to the int_* tables.

Requested by: *(analyst)* · Approved by: *(data owner)* · InfoSec: *(name)* · Compliance: *(name)* · Date: *(—)*
