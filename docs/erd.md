# Star schema ERD

![ERD](erd.png)

```mermaid
erDiagram
    dim_source ||--o{ dim_metric : "source_id"
    dim_source ||--o{ fact_competitor_offer : "source_id"
    dim_source ||--o{ fact_kapital_ifrs : "source_id"
    dim_metric ||--o{ fact_payment_indicator : "metric_code"
    dim_source ||--o{ fact_payment_indicator : "source_id"
    dim_activity ||--o{ fact_sme_activity : "activity_code"
    dim_ownership ||--o{ fact_sme_activity : "ownership_code"
    dim_size_class ||--o{ fact_sme_activity : "size_class"
    dim_source ||--o{ fact_sme_activity : "source_id"
    dim_geo ||--o{ fact_sme_region : "geo_code"
    dim_size_class ||--o{ fact_sme_region : "size_class"
    dim_source ||--o{ fact_sme_region : "source_id"
    dim_size_class ||--o{ fact_sme_size_legal : "size_class"
    dim_source ||--o{ fact_sme_size_legal : "source_id"
    dim_date ||--o{ fact_payment_indicator : "period"
```

Grain rules: `fact_payment_indicator` has `grain` = month | annual — never aggregate both together; `measure_type` in `dim_metric` (stock / flow / ratio) decides the aggregation (flow = SUM, stock = end-of-period, ratio = never summed). SSC facts mark subtotals (`is_subtotal`) and hierarchy levels live in `dim_geo.geo_level` / `dim_activity.activity_level`.

Internal (authorized-data) tables `int_*` are defined in `sql/04_internal_model.sql` and are empty in this release.
