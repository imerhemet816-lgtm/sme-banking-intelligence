-- SME Banking Intelligence | analysis views (SQLite)
-- Every view states its fact class: NATIONAL FACT / CONSOLIDATED FACT / DERIVED.

-- 1. DERIVED from NATIONAL FACT (SSC_002): size-segment share, leaf size classes only (no subtotal double count)
DROP VIEW IF EXISTS v_sme_segment_share;
CREATE VIEW v_sme_segment_share AS
SELECT f.year, f.size_class, s.label_az, f.entity_count,
       ROUND(f.entity_count * 1.0 / t.entity_count, 6) AS share_of_total
FROM fact_sme_size_legal f
JOIN fact_sme_size_legal t ON t.year = f.year AND t.size_class = 'total' AND t.legal_form = 'all'
JOIN dim_size_class s ON s.size_class = f.size_class
WHERE f.legal_form = 'all' AND f.size_class <> 'total';

-- 2. DERIVED: YoY by size class and legal form (2024 vs 2023)
DROP VIEW IF EXISTS v_sme_yoy;
CREATE VIEW v_sme_yoy AS
SELECT c.size_class, c.legal_form, p.entity_count AS count_2023, c.entity_count AS count_2024,
       c.entity_count - p.entity_count AS yoy_abs,
       ROUND((c.entity_count - p.entity_count) * 1.0 / p.entity_count, 6) AS yoy_pct
FROM fact_sme_size_legal c
JOIN fact_sme_size_legal p ON p.size_class = c.size_class AND p.legal_form = c.legal_form AND p.year = c.year - 1
WHERE c.year = 2024 AND c.entity_count IS NOT NULL AND p.entity_count IS NOT NULL;

-- 3. DERIVED: region share at economic-region level only (districts excluded to avoid double count)
DROP VIEW IF EXISTS v_region_share;
CREATE VIEW v_region_share AS
SELECT g.geo_code, g.name_az, g.name_en, c.year,
       c.entity_count, ROUND(c.entity_count * 1.0 / n.entity_count, 6) AS share_of_country,
       p.entity_count AS prev_year_count,
       ROUND((c.entity_count - p.entity_count) * 1.0 / p.entity_count, 6) AS yoy_pct,
       ROUND(mi.entity_count * 1.0 / c.entity_count, 6) AS micro_share_in_region
FROM fact_sme_region c
JOIN dim_geo g ON g.geo_code = c.geo_code AND g.geo_level = 'economic_region'
JOIN fact_sme_region n ON n.year = c.year AND n.geo_code = 'AZ' AND n.size_class = 'total'
LEFT JOIN fact_sme_region p ON p.geo_code = c.geo_code AND p.size_class = 'total' AND p.year = c.year - 1
LEFT JOIN fact_sme_region mi ON mi.geo_code = c.geo_code AND mi.size_class = 'micro' AND mi.year = c.year
WHERE c.size_class = 'total';

-- 4. DERIVED: activity share at section level (Industry sub-branches and ownership splits excluded)
DROP VIEW IF EXISTS v_activity_share;
CREATE VIEW v_activity_share AS
SELECT a.activity_code, a.name_az, a.name_en, c.year, c.entity_count,
       ROUND(c.entity_count * 1.0 / t.entity_count, 6) AS share_of_total,
       ROUND((c.entity_count - p.entity_count) * 1.0 / p.entity_count, 6) AS yoy_pct,
       ROUND((sm.entity_count + md.entity_count) * 1.0 / c.entity_count, 6) AS small_medium_share
FROM fact_sme_activity c
JOIN dim_activity a ON a.activity_code = c.activity_code AND a.activity_level = 'section'
JOIN fact_sme_activity t ON t.year = c.year AND t.activity_code = 'ALL' AND t.ownership_code = 'ALL' AND t.size_class = 'total'
LEFT JOIN fact_sme_activity p ON p.activity_code = c.activity_code AND p.ownership_code = 'ALL' AND p.size_class = 'total' AND p.year = c.year - 1
LEFT JOIN fact_sme_activity sm ON sm.activity_code = c.activity_code AND sm.ownership_code = 'ALL' AND sm.size_class = 'small' AND sm.year = c.year
LEFT JOIN fact_sme_activity md ON md.activity_code = c.activity_code AND md.ownership_code = 'ALL' AND md.size_class = 'medium' AND md.year = c.year
WHERE c.ownership_code = 'ALL' AND c.size_class = 'total';

-- 5. Monthly wide view of CBAR indicators (NATIONAL FACT, issuing perspective for 4.5)
DROP VIEW IF EXISTS v_payment_monthly;
CREATE VIEW v_payment_monthly AS
SELECT period,
  MAX(CASE WHEN metric_code='cards_total' THEN value END) AS cards_total_k,
  MAX(CASE WHEN metric_code='cards_contactless' THEN value END) AS cards_contactless_k,
  MAX(CASE WHEN metric_code='dom_noncash_pos_amt' THEN value END) AS pos_noncash_amt_mln,
  MAX(CASE WHEN metric_code='dom_noncash_pos_cnt' THEN value END) AS pos_noncash_cnt_k,
  MAX(CASE WHEN metric_code='dom_noncash_pos_contactless_amt' THEN value END) AS pos_contactless_amt_mln,
  MAX(CASE WHEN metric_code='dom_cash_atm_amt' THEN value END) AS atm_cash_amt_mln,
  MAX(CASE WHEN metric_code='dom_noncash_online_amt' THEN value END) AS online_amt_mln,
  MAX(CASE WHEN metric_code='ecom_goods_amt' THEN value END) AS ecom_goods_amt_mln,
  MAX(CASE WHEN metric_code='ecom_services_amt' THEN value END) AS ecom_services_amt_mln,
  MAX(CASE WHEN metric_code='ecom_goods_cnt' THEN value END) AS ecom_goods_cnt_k,
  MAX(CASE WHEN metric_code='ecom_services_cnt' THEN value END) AS ecom_services_cnt_k,
  MAX(CASE WHEN metric_code='card_to_card_amt' THEN value END) AS card_to_card_amt_mln,
  MAX(CASE WHEN metric_code='abroad_noncash_amt' THEN value END) AS abroad_noncash_amt_mln,
  MAX(CASE WHEN metric_code='persons_per_pos' THEN value END) AS persons_per_pos_k,
  MAX(CASE WHEN metric_code='ops_per_pos_cnt' THEN value END) AS ops_per_pos_cnt,
  MAX(CASE WHEN metric_code='avg_ticket_pos' THEN value END) AS terminal_avg_ticket_azn,
  MAX(CASE WHEN metric_code='customers_legal' THEN value END) AS customers_legal,
  MAX(CASE WHEN metric_code='customers_ie' THEN value END) AS customers_ie,
  MAX(CASE WHEN metric_code='current_acc_legal' THEN value END) AS current_acc_legal,
  MAX(CASE WHEN metric_code='current_acc_ie' THEN value END) AS current_acc_ie,
  MAX(CASE WHEN metric_code='internet_banking_amt' THEN value END) AS internet_banking_amt_mln,
  MAX(CASE WHEN metric_code='mobile_banking_amt' THEN value END) AS mobile_banking_amt_mln,
  MAX(CASE WHEN metric_code='internet_banking_cnt' THEN value END) AS internet_banking_cnt_k,
  MAX(CASE WHEN metric_code='mobile_banking_cnt' THEN value END) AS mobile_banking_cnt_k
FROM fact_payment_indicator WHERE grain = 'month' GROUP BY period;

-- 6. DERIVED: POS & e-commerce trend ratios (issuing-side, resident cards at domestic POS / online)
DROP VIEW IF EXISTS v_pos_ecom_trend;
CREATE VIEW v_pos_ecom_trend AS
SELECT period, pos_noncash_amt_mln, pos_noncash_cnt_k,
  ROUND(pos_noncash_amt_mln * 1000.0 / pos_noncash_cnt_k, 4) AS issuing_pos_avg_ticket_azn,   -- mln/thousand -> AZN
  ROUND(pos_contactless_amt_mln / pos_noncash_amt_mln, 6) AS contactless_share_of_pos_amt,
  ecom_goods_amt_mln + ecom_services_amt_mln AS ecom_amt_mln,
  ROUND((ecom_goods_amt_mln + ecom_services_amt_mln) / (ecom_goods_amt_mln + ecom_services_amt_mln + pos_noncash_amt_mln), 6)
      AS ecom_share_of_merchant_payments,   -- e-commerce / (e-commerce + POS non-cash); card-to-card excluded
  ROUND(pos_noncash_amt_mln / (pos_noncash_amt_mln + atm_cash_amt_mln), 6) AS pos_vs_atm_cash_ratio,
  terminal_avg_ticket_azn   -- CBAR 4.6 terminal-side ratio: different basis, never mixed with 4.5
FROM v_payment_monthly;

-- 7. DERIVED: YTD YoY at the latest available month (flows summed Jan..latest; stocks = end of latest month)
DROP VIEW IF EXISTS v_payment_ytd_yoy;
CREATE VIEW v_payment_ytd_yoy AS
WITH latest AS (SELECT MAX(period) AS p FROM fact_payment_indicator WHERE grain='month' AND source_id='CBAR_4_5'),
lm AS (SELECT CAST(substr(p,1,4) AS INT) AS y, CAST(substr(p,6,2) AS INT) AS m FROM latest),
agg AS (
  SELECT f.metric_code, d.measure_type, f.year,
         CASE WHEN d.measure_type = 'flow' THEN SUM(f.value)
              ELSE MAX(CASE WHEN f.month = (SELECT m FROM lm) THEN f.value END) END AS v
  FROM fact_payment_indicator f JOIN dim_metric d USING (metric_code)
  WHERE f.grain='month' AND f.month <= (SELECT m FROM lm) AND f.year IN ((SELECT y FROM lm), (SELECT y FROM lm)-1)
    AND d.measure_type IN ('flow','stock')
  GROUP BY f.metric_code, d.measure_type, f.year)
SELECT c.metric_code, c.measure_type, (SELECT y FROM lm) AS current_year, (SELECT m FROM lm) AS through_month,
       p.v AS prior_value, c.v AS current_value, ROUND(c.v / p.v - 1, 6) AS yoy_pct
FROM agg c JOIN agg p ON p.metric_code = c.metric_code AND p.year = c.year - 1
WHERE c.year = (SELECT y FROM lm);

-- 8. DERIVED: annual series of selected flows from full-year monthly sums (complete years only)
DROP VIEW IF EXISTS v_payment_annual;
CREATE VIEW v_payment_annual AS
SELECT f.year, f.metric_code, d.measure_type, d.unit,
       CASE WHEN d.measure_type='flow' THEN SUM(f.value)
            WHEN d.measure_type='stock' THEN MAX(CASE WHEN f.month=12 THEN f.value END)
            ELSE AVG(f.value) END AS value,
       COUNT(*) AS months
FROM fact_payment_indicator f JOIN dim_metric d USING (metric_code)
WHERE f.grain='month' GROUP BY f.year, f.metric_code HAVING COUNT(*) = 12;

-- 9. CONSOLIDATED FACT: Kapital Group fee mix (thousand AZN). Not SME- or product-level.
DROP VIEW IF EXISTS v_kapital_fee_mix;
CREATE VIEW v_kapital_fee_mix AS
SELECT fiscal_year,
  MAX(CASE WHEN line_code='fee_commission_income' THEN value_thousand_azn END) AS fee_income,
  MAX(CASE WHEN line_code='fci_plastic_cards' THEN value_thousand_azn END) AS card_fee_income,
  MAX(CASE WHEN line_code='fce_plastic_cards' THEN value_thousand_azn END) AS card_fee_expense,
  MAX(CASE WHEN line_code='fci_settlement' THEN value_thousand_azn END) AS settlement_fee_income,
  MAX(CASE WHEN line_code='net_fee_commission_income' THEN value_thousand_azn END) AS net_fee_income,
  ROUND(MAX(CASE WHEN line_code='fci_plastic_cards' THEN value_thousand_azn END) * 1.0 /
        MAX(CASE WHEN line_code='fee_commission_income' THEN value_thousand_azn END), 6) AS card_share_of_fee_income
FROM fact_kapital_ifrs WHERE segment='Group' GROUP BY fiscal_year;

-- 10. Comparable competitor matrix (public observations; unknown where not published)
DROP VIEW IF EXISTS v_competitor_matrix;
CREATE VIEW v_competitor_matrix AS
SELECT a.attribute_code, a.attribute_label,
  COALESCE(MAX(CASE WHEN provider='Birbank Biznes' THEN value || CASE WHEN unit<>'text' THEN ' ' || unit ELSE '' END END), 'unknown (not published on fetched page)') AS birbank_biznes,
  COALESCE(MAX(CASE WHEN provider='PAŞA Bank' THEN value || CASE WHEN unit<>'text' THEN ' ' || unit ELSE '' END END), 'unknown (not published on fetched page)') AS pasha_bank,
  COALESCE(MAX(CASE WHEN provider='ABB' THEN value END), 'unknown (page HTTP 403; not cross-checked)') AS abb,
  GROUP_CONCAT(DISTINCT observation_type) AS observation_types
FROM (SELECT attribute_code, MIN(attribute_label) AS attribute_label FROM fact_competitor_offer GROUP BY attribute_code) a
LEFT JOIN fact_competitor_offer o USING (attribute_code)
GROUP BY a.attribute_code;

-- 10b. Same matrix with Azerbaijani values (for AZ visuals)
DROP VIEW IF EXISTS v_competitor_matrix_az;
CREATE VIEW v_competitor_matrix_az AS
SELECT attribute_code,
  MAX(CASE WHEN provider='Birbank Biznes' THEN value_az END) AS birbank_biznes,
  MAX(CASE WHEN provider='PAŞA Bank' THEN value_az END) AS pasha_bank,
  MAX(CASE WHEN provider='ABB' THEN value_az END) AS abb,
  GROUP_CONCAT(DISTINCT observation_type) AS observation_types
FROM (SELECT DISTINCT attribute_code FROM fact_competitor_offer) a
LEFT JOIN fact_competitor_offer o USING (attribute_code)
GROUP BY attribute_code;
