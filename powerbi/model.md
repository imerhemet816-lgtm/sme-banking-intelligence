# Semantic model

| From (many) | To (one) | Key | Cardinality | Cross-filter |
|---|---|---|---|---|
| fact_payment_indicator | dim_metric | metric_code | *:1 | single |
| fact_payment_indicator | dim_date | period | *:1 | single |
| fact_payment_indicator | dim_source | source_id | *:1 | single |
| fact_sme_size_legal | dim_size_class | size_class | *:1 | single |
| fact_sme_region | dim_geo | geo_code | *:1 | single |
| fact_sme_region | dim_size_class | size_class | *:1 | single |
| fact_sme_activity | dim_activity | activity_code | *:1 | single |
| fact_sme_activity | dim_ownership | ownership_code | *:1 | single |
| fact_sme_activity | dim_size_class | size_class | *:1 | single |
| fact_kapital_ifrs | dim_source | source_id | *:1 | single |
| fact_competitor_offer | dim_source | source_id | *:1 | single |

Rules
- SSC year (2023, 2024) is a column on the SSC facts. It is not related to `dim_date` (monthly CBAR calendar), so annual stocks and monthly flows never share an axis.
- Hide the raw `value` and `entity_count` columns. Report visuals use measures only.
- `dim_geo[geo_level]`, `dim_activity[activity_level]` and `dim_ownership[parent_ownership_code]` drive hierarchy slicers. Share visuals filter to one level (economic_region / section / ALL ownership) to prevent subtotal double counting.
- `dim_metric[measure_type]` decides aggregation: flow = SUM, stock = last period, ratio = only at single-period grain.
- `dim_metric[perspective]` is shown in the tooltip: Table 4.5 is **issuing** (resident-issued cards), not acquiring.
- Hypothetical scenario table: no relationships. Purple visuals, titles prefixed "HİPOTETİK".
- Internal tables (`int_*`, `sql/04_internal_model.sql`) attach later through `merchant_key` / `terminal_key` under the authorized data request.
