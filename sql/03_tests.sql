-- SME Banking Intelligence | SQL data tests. Each row: test_name, failures. All must be 0.
SELECT 'ssc002_size_sum_equals_total' AS test_name, COUNT(*) AS failures FROM (
  SELECT t.year, t.legal_form FROM fact_sme_size_legal t
  JOIN fact_sme_size_legal mi ON mi.year=t.year AND mi.legal_form=t.legal_form AND mi.size_class='micro'
  LEFT JOIN fact_sme_size_legal sm ON sm.year=t.year AND sm.legal_form=t.legal_form AND sm.size_class='small'
  LEFT JOIN fact_sme_size_legal md ON md.year=t.year AND md.legal_form=t.legal_form AND md.size_class='medium'
  WHERE t.size_class='total' AND t.entity_count <> mi.entity_count + COALESCE(sm.entity_count,0) + COALESCE(md.entity_count,0))
UNION ALL
SELECT 'ssc002_legal_forms_sum_to_all', COUNT(*) FROM fact_sme_size_legal a
  JOIN fact_sme_size_legal lp ON lp.year=a.year AND lp.size_class=a.size_class AND lp.legal_form='legal_person'
  JOIN fact_sme_size_legal ie ON ie.year=a.year AND ie.size_class=a.size_class AND ie.legal_form='individual_entrepreneur'
  WHERE a.legal_form='all' AND a.entity_count <> lp.entity_count + COALESCE(ie.entity_count,0)
UNION ALL
SELECT 'ssc003_regions_sum_to_country', COUNT(*) FROM (
  SELECT r.year, r.size_class, SUM(r.entity_count) s FROM fact_sme_region r JOIN dim_geo g USING (geo_code)
  WHERE g.geo_level='economic_region' GROUP BY r.year, r.size_class) x
  JOIN fact_sme_region n ON n.geo_code='AZ' AND n.year=x.year AND n.size_class=x.size_class WHERE x.s <> n.entity_count
UNION ALL
SELECT 'ssc003_districts_sum_to_region', COUNT(*) FROM (
  SELECT g.parent_geo_code pg, r.year, r.size_class, SUM(COALESCE(r.entity_count,0)) s FROM fact_sme_region r
  JOIN dim_geo g USING (geo_code) WHERE g.geo_level='district' GROUP BY 1,2,3) x
  JOIN fact_sme_region p ON p.geo_code=x.pg AND p.year=x.year AND p.size_class=x.size_class WHERE x.s <> p.entity_count
UNION ALL
SELECT 'ssc005_sections_sum_to_total', COUNT(*) FROM (
  SELECT f.year, f.size_class, SUM(f.entity_count) s FROM fact_sme_activity f JOIN dim_activity a USING (activity_code)
  WHERE a.activity_level='section' AND f.ownership_code='ALL' GROUP BY 1,2) x
  JOIN fact_sme_activity t ON t.activity_code='ALL' AND t.ownership_code='ALL' AND t.year=x.year AND t.size_class=x.size_class
  WHERE x.s <> t.entity_count
UNION ALL
SELECT 'ssc005_industry_subbranches_sum', COUNT(*) FROM (
  SELECT f.year, f.size_class, f.ownership_code, SUM(COALESCE(f.entity_count,0)) s FROM fact_sme_activity f
  JOIN dim_activity a USING (activity_code) WHERE a.activity_level='sub_branch' GROUP BY 1,2,3) x
  JOIN fact_sme_activity i ON i.activity_code='IND' AND i.year=x.year AND i.size_class=x.size_class AND i.ownership_code=x.ownership_code
  WHERE x.s <> COALESCE(i.entity_count,0)
UNION ALL
SELECT 'ssc005_ownership_state_plus_nonstate', COUNT(*) FROM fact_sme_activity a
  JOIN fact_sme_activity s ON s.year=a.year AND s.activity_code=a.activity_code AND s.size_class=a.size_class AND s.ownership_code='state'
  JOIN fact_sme_activity n ON n.year=a.year AND n.activity_code=a.activity_code AND n.size_class=a.size_class AND n.ownership_code='non_state'
  WHERE a.ownership_code='ALL' AND COALESCE(a.entity_count,0) <> COALESCE(s.entity_count,0) + COALESCE(n.entity_count,0)
UNION ALL
SELECT 'cross_source_totals_match', COUNT(*) FROM fact_sme_size_legal a
  JOIN fact_sme_region r ON r.geo_code='AZ' AND r.year=a.year AND r.size_class=a.size_class
  JOIN fact_sme_activity v ON v.activity_code='ALL' AND v.ownership_code='ALL' AND v.year=a.year AND v.size_class=a.size_class
  WHERE a.legal_form='all' AND NOT (a.entity_count = r.entity_count AND a.entity_count = v.entity_count)
UNION ALL
SELECT 'segment_shares_sum_to_one', COUNT(*) FROM (SELECT year, SUM(share_of_total) s FROM v_sme_segment_share GROUP BY year) WHERE ABS(s-1) > 1e-4
UNION ALL
SELECT 'region_shares_sum_to_one', COUNT(*) FROM (SELECT year, SUM(share_of_country) s FROM v_region_share GROUP BY year) WHERE ABS(s-1) > 1e-4
UNION ALL
SELECT 'activity_shares_sum_to_one', COUNT(*) FROM (SELECT year, SUM(share_of_total) s FROM v_activity_share GROUP BY year) WHERE ABS(s-1) > 1e-4
UNION ALL
SELECT 'yoy_total_matches_hand_calc', COUNT(*) FROM v_sme_yoy WHERE size_class='total' AND legal_form='all'
  AND ABS(yoy_pct - (424437.0/401149.0 - 1)) > 1e-6
UNION ALL
SELECT 'cbar_annual_flow_equals_sum_of_months', COUNT(*) FROM (
  SELECT a.period, a.metric_code FROM fact_payment_indicator a JOIN dim_metric d USING (metric_code)
  JOIN (SELECT year, metric_code, SUM(value) s, COUNT(*) n FROM fact_payment_indicator WHERE grain='month' GROUP BY 1,2) m
    ON m.year=a.year AND m.metric_code=a.metric_code AND m.n=12
  WHERE a.grain='annual' AND d.measure_type='flow' AND a.year BETWEEN 2015 AND 2025 AND ABS(a.value - m.s) > 0.01 * ABS(m.s) + 0.5)
UNION ALL
SELECT 'cbar_annual_stock_equals_december', COUNT(*) FROM fact_payment_indicator a JOIN dim_metric d USING (metric_code)
  JOIN fact_payment_indicator m ON m.grain='month' AND m.year=a.year AND m.month=12 AND m.metric_code=a.metric_code
  WHERE a.grain='annual' AND d.measure_type='stock' AND a.year BETWEEN 2015 AND 2025 AND ABS(a.value - m.value) > 0.001 * ABS(m.value)
UNION ALL
SELECT 'cbar45_total_equals_components_2024plus', COUNT(*) FROM (
  SELECT period, SUM(CASE WHEN metric_code IN ('dom_cash_atm_amt','dom_cash_pos_amt','dom_noncash_atm_amt','dom_noncash_pos_amt',
     'dom_noncash_online_amt','dom_noncash_selfservice_amt','abroad_total_amt') THEN value END) comp,
     MAX(CASE WHEN metric_code='txn_all_amt' THEN value END) tot
  FROM fact_payment_indicator WHERE grain='month' AND year >= 2024 GROUP BY period) WHERE ABS(comp - tot) > 0.001 * tot
UNION ALL
SELECT 'cbar45_debit_plus_credit_equals_total', COUNT(*) FROM (
  SELECT period, SUM(CASE WHEN metric_code IN ('debit_txn_amt','credit_txn_amt') THEN value END) dc,
         MAX(CASE WHEN metric_code='txn_all_amt' THEN value END) tot
  FROM fact_payment_indicator WHERE grain='month' AND year >= 2024 GROUP BY period) WHERE ABS(dc - tot) > 0.001 * tot
UNION ALL
SELECT 'cbar45_children_not_above_parent', COUNT(*) FROM fact_payment_indicator c JOIN dim_metric d USING (metric_code)
  JOIN fact_payment_indicator p ON p.metric_code=d.parent_metric_code AND p.grain=c.grain AND p.period=c.period
  WHERE c.grain='month' AND c.year >= 2024 AND c.value > p.value * 1.001 + 0.5
UNION ALL
SELECT 'cbar47_customers_individual_plus_legal', COUNT(*) FROM v_payment_monthly v
  JOIN fact_payment_indicator b ON b.grain='month' AND b.period=v.period AND b.metric_code='customers_total'
  JOIN fact_payment_indicator i ON i.grain='month' AND i.period=v.period AND i.metric_code='customers_individuals'
  WHERE v.period >= '2024-01' AND b.value <> i.value + v.customers_legal
UNION ALL
SELECT 'ytd_yoy_pos_amt_hand_calc', COUNT(*) FROM v_payment_ytd_yoy y
  WHERE y.metric_code='dom_noncash_pos_amt' AND ABS(y.current_value - (SELECT SUM(value) FROM fact_payment_indicator
     WHERE grain='month' AND metric_code='dom_noncash_pos_amt' AND year=y.current_year AND month<=y.through_month)) > 1e-6
UNION ALL
SELECT 'no_ratio_metric_summed_in_ytd', COUNT(*) FROM v_payment_ytd_yoy WHERE measure_type='ratio'
UNION ALL
SELECT 'kapital_segments_sum_to_total', COUNT(*) FROM (
  SELECT fiscal_year, line_code, SUM(CASE WHEN segment NOT IN ('Total','Group') THEN value_thousand_azn END) s,
         MAX(CASE WHEN segment='Total' THEN value_thousand_azn END) t
  FROM fact_kapital_ifrs WHERE line_code LIKE 'segment_%' GROUP BY 1,2) WHERE ABS(s - t) > 1
UNION ALL
SELECT 'kapital_net_fee_identity', COUNT(*) FROM (
  SELECT fiscal_year, MAX(CASE WHEN line_code='fee_commission_income' THEN value_thousand_azn END) i,
         MAX(CASE WHEN line_code='fee_commission_expense' THEN value_thousand_azn END) e,
         MAX(CASE WHEN line_code='net_fee_commission_income' THEN value_thousand_azn END) n
  FROM fact_kapital_ifrs WHERE segment='Group' GROUP BY 1) WHERE ABS(i + e - n) > 1
UNION ALL
SELECT 'kapital_segment_total_equals_pl', COUNT(*) FROM fact_kapital_ifrs s JOIN fact_kapital_ifrs g
  ON g.fiscal_year=s.fiscal_year AND g.segment='Group' AND g.line_code='fee_commission_income'
  WHERE s.line_code='segment_fee_commission_income' AND s.segment='Total' AND s.value_thousand_azn <> g.value_thousand_azn
UNION ALL
SELECT 'competitor_fetched_evidence_verified', COUNT(*) FROM fact_competitor_offer
  WHERE observation_type='fetched_page_text' AND evidence_verified <> 1
UNION ALL
SELECT 'manual_crosscheck_not_marked_verified', COUNT(*) FROM fact_competitor_offer
  WHERE observation_type='manual_crosscheck_public_observation' AND evidence_verified <> 0
UNION ALL
SELECT 'every_fact_has_lineage', (SELECT COUNT(*) FROM fact_payment_indicator WHERE source_cell IS NULL OR source_cell='')
  + (SELECT COUNT(*) FROM fact_sme_region WHERE source_cell IS NULL OR source_cell='')
  + (SELECT COUNT(*) FROM fact_kapital_ifrs WHERE source_location IS NULL OR source_location='');
