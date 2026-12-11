# Metric definitions

Fact-class tags used everywhere (SQL `fact_class`, dashboard chips, DAX suffixes):
**NF** national fact (SSC / CBAR, as published) · **CF** consolidated fact (Kapital Bank group IFRS) · **DER** derived from facts (formula given) ·
**MCO** manually cross-checked public observation · **UNKNOWN** not publicly available, kept blank · **HYP** separate hypothetical scenario (purple, illustrative only).

## Public-data metrics (implemented in `sql/02_analysis_views.sql`)

| Metric | Class | Definition / formula | Grain | Source |
|---|---|---|---|---|
| Active MSMEs | NF | Count of active micro/small/medium entrepreneurship subjects, end of year (stock) | year × size × legal form | SSC 002 |
| Segment share | DER | count(size) / count(ALL sizes), same year; only leaf size classes are summed (no subtotal double count) | year × size | v_sme_segment_share |
| Segment YoY % | DER | count₂₀₂₄ / count₂₀₂₃ − 1 | size × legal form | v_sme_yoy |
| Region share | DER | economic-region total / country total; districts are excluded from the sum | year × region | v_region_share |
| Activity share | DER | section total (ownership = ALL) / sum of sections; Industry = sum of its 4 sub-branches, used once | year × section | v_activity_share |
| Domestic non-cash POS amount / count | NF | Table 4.5 cols for domestic non-cash operations at POS, **issuing perspective** (resident-issued cards) | month (flow) | v_payment_monthly |
| YTD and YTD YoY % | DER | Σ Jan..M(current year) / Σ Jan..M(prior year) − 1 for flows; for stocks, value at month M vs month M a year earlier | year-to-month | v_payment_ytd_yoy |
| Issuing-side POS average ticket | DER | POS amount (AZN) / POS count, same month, Table 4.5 | month | v_pos_ecom_trend |
| Terminal-side average ticket | NF | Table 4.6 monthly average amount per terminal operation (different base; never mixed with 4.5) | month | fact_payment_indicator |
| E-commerce amount | DER | goods (V/W) + services (X/Y); card-to-card (Z/AA) is excluded | month | v_pos_ecom_trend |
| Contactless share | DER | contactless POS amount / domestic non-cash POS amount | month | v_pos_ecom_trend |
| Annual flow / stock / ratio | DER | flow = Σ 12 months; stock = December; ratio = not aggregated across months (simple mean only where labelled) | year | v_payment_annual |
| Card fee share of fee income | DER (on CF) | Note 22 plastic-card fee income / P&L fee and commission income, Kapital Group consolidated | fiscal year | v_kapital_fee_mix |

## Internal metrics (SQL-ready, `sql/04_internal_model.sql`; values UNKNOWN until the authorized data request is fulfilled)

| Metric | Definition | Table / view |
|---|---|---|
| Active merchant (month) | merchant with ≥1 acquiring transaction (txn_count > 0) in the month; opening = prior month closing | int_v_active_merchants_monthly |
| New / churned merchants | new = first active month; churned = active in M−1 and no activity in M..M+2 (90-day rule, to confirm with the product owner) | derived from int_txn_daily + int_merchant (definition, not yet a view) |
| Acquiring TPV | Σ settled amount of transactions **acquired** by the bank's terminals (≠ CBAR 4.5 issuing volume) | int_v_tpv_revenue_monthly |
| MDR revenue | Σ merchant discount fees charged | int_v_tpv_revenue_monthly |
| Net acquiring revenue | MDR revenue − interchange − scheme fees | int_v_tpv_revenue_monthly |
| Contribution | net acquiring revenue + package fees − servicing − transaction processing − allocated direct cost | int_cost_allocation |
| Exact-match rate / auto-match share | settlements whose expected = settled amount (±0.005 AZN) / all settlements; auto-matched exceptions / all exceptions | int_v_recon_kpis |
| Exception resolution time | mean hours from exception opened to resolved (median added in the pilot readout) | int_v_recon_kpis |

## Feasibility model (Excel, AZN, 36 months)

closing = opening + new − churned; churned = opening × churn rate · TPV = average active merchants × transactions per merchant × ticket ·
revenue = TPV × MDR + package fee × active · variable cost = TPV × (interchange + scheme) + active × servicing + transactions × txn cost ·
contribution = revenue − variable cost · operating profit = contribution − new × CAC (acquisition opex) − fixed opex (pre-tax) · net cash flow = operating profit − new × device capex − upfront investment (M1) · working capital and tax out of scope ·
**operating break-even** = first month with operating profit ≥ 0; **sustained break-even** = first month after which no month is negative; **investment payback** = first month with cumulative cash flow ≥ 0.
Base column inputs are blank (no unsupported numbers); outputs stay blank until all inputs are entered. The HYP column is an illustrative purple scenario.
