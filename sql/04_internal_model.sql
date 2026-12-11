-- SQL-ready internal model for AUTHORIZED Birbank Business data (empty in this public case study).
-- Bank adoption, TPV, revenue and product profitability are UNKNOWN until these tables are populated
-- under an approved internal data request (docs/internal_data_request.md).
-- All identifiers must be pseudonymised (merchant_key = salted hash); no personal data.

DROP TABLE IF EXISTS int_merchant;
DROP TABLE IF EXISTS int_terminal;
DROP TABLE IF EXISTS int_txn_daily;
DROP TABLE IF EXISTS int_settlement;
DROP TABLE IF EXISTS int_recon_exception;
DROP TABLE IF EXISTS int_cost_allocation;
DROP TABLE IF EXISTS int_pilot_assignment;

CREATE TABLE int_merchant (merchant_key TEXT PRIMARY KEY, segment_size TEXT, legal_form TEXT, activity_section TEXT,
  economic_region TEXT, onboarding_date TEXT, offboarding_date TEXT, tariff_package TEXT, acquisition_channel TEXT);
CREATE TABLE int_terminal (terminal_key TEXT PRIMARY KEY, merchant_key TEXT REFERENCES int_merchant(merchant_key),
  terminal_type TEXT CHECK (terminal_type IN ('physical_pos','mobile_pos','ecom_gateway','payment_link')),
  activation_date TEXT, deactivation_date TEXT, device_cost_azn REAL);
-- ACQUIRING perspective: transactions accepted by Birbank Business merchants (any issuer)
CREATE TABLE int_txn_daily (txn_date TEXT, terminal_key TEXT REFERENCES int_terminal(terminal_key),
  issuer_group TEXT CHECK (issuer_group IN ('on_us','domestic_other','foreign')), card_scheme TEXT,
  txn_count INTEGER, gross_amount_azn REAL, refund_amount_azn REAL, mdr_income_azn REAL,
  interchange_cost_azn REAL, scheme_fee_azn REAL, PRIMARY KEY (txn_date, terminal_key, issuer_group, card_scheme));
CREATE TABLE int_settlement (settlement_id TEXT PRIMARY KEY, merchant_key TEXT REFERENCES int_merchant(merchant_key),
  business_date TEXT, expected_amount_azn REAL, settled_amount_azn REAL, settled_at TEXT);
CREATE TABLE int_recon_exception (exception_id TEXT PRIMARY KEY, settlement_id TEXT REFERENCES int_settlement(settlement_id),
  exception_type TEXT, amount_azn REAL, opened_at TEXT, resolved_at TEXT, auto_matched INTEGER);
CREATE TABLE int_cost_allocation (month TEXT, cost_type TEXT, amount_azn REAL, allocation_basis TEXT);
CREATE TABLE int_pilot_assignment (merchant_key TEXT PRIMARY KEY REFERENCES int_merchant(merchant_key),
  arm TEXT CHECK (arm IN ('treatment','comparison')), stratum TEXT, assigned_on TEXT);

-- Metric views (definitions in docs/metric_definitions.md)
DROP VIEW IF EXISTS int_v_active_merchants_monthly;
CREATE VIEW int_v_active_merchants_monthly AS
SELECT substr(t.txn_date,1,7) AS month, COUNT(DISTINCT tr.merchant_key) AS active_merchants_30d_txn
FROM int_txn_daily t JOIN int_terminal tr USING (terminal_key) WHERE t.txn_count > 0 GROUP BY 1;

DROP VIEW IF EXISTS int_v_tpv_revenue_monthly;
CREATE VIEW int_v_tpv_revenue_monthly AS
SELECT substr(txn_date,1,7) AS month, SUM(txn_count) AS txn_count,
  SUM(gross_amount_azn - refund_amount_azn) AS net_tpv_azn,
  SUM(mdr_income_azn) AS mdr_income_azn,
  SUM(mdr_income_azn - interchange_cost_azn - scheme_fee_azn) AS net_acquiring_revenue_azn
FROM int_txn_daily GROUP BY 1;

DROP VIEW IF EXISTS int_v_recon_kpis;
CREATE VIEW int_v_recon_kpis AS
SELECT substr(s.business_date,1,7) AS month, p.arm,
  COUNT(DISTINCT s.settlement_id) AS settlements,
  AVG(CASE WHEN ABS(s.expected_amount_azn - s.settled_amount_azn) < 0.005 THEN 1.0 ELSE 0.0 END) AS exact_match_rate,
  COUNT(e.exception_id) AS exceptions,
  AVG(CASE WHEN e.resolved_at IS NOT NULL THEN (julianday(e.resolved_at) - julianday(e.opened_at)) * 24 END) AS avg_hours_to_resolve,
  AVG(e.auto_matched) AS auto_match_share
FROM int_settlement s
LEFT JOIN int_recon_exception e USING (settlement_id)
LEFT JOIN int_pilot_assignment p USING (merchant_key)
GROUP BY 1, 2;
