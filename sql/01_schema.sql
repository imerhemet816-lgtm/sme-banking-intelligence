-- SME Banking Intelligence | star schema (SQLite)
-- Grain and fact class are explicit to avoid stock/flow and issuing/acquiring confusion.
PRAGMA foreign_keys = ON;

DROP TABLE IF EXISTS fact_sme_size_legal;
DROP TABLE IF EXISTS fact_sme_region;
DROP TABLE IF EXISTS fact_sme_activity;
DROP TABLE IF EXISTS fact_payment_indicator;
DROP TABLE IF EXISTS fact_kapital_ifrs;
DROP TABLE IF EXISTS fact_competitor_offer;
DROP TABLE IF EXISTS dim_metric;
DROP TABLE IF EXISTS dim_geo;
DROP TABLE IF EXISTS dim_activity;
DROP TABLE IF EXISTS dim_ownership;
DROP TABLE IF EXISTS dim_size_class;
DROP TABLE IF EXISTS dim_date;
DROP TABLE IF EXISTS dim_source;

CREATE TABLE dim_source (
  source_id TEXT PRIMARY KEY, publisher TEXT, title TEXT, url TEXT, unit TEXT, coverage TEXT,
  fact_class TEXT CHECK (fact_class IN ('national_fact','consolidated_fact','public_tariff','reference')),
  raw_file TEXT, bytes INTEGER, sha256 TEXT, retrieved_utc TEXT, status TEXT, in_public_release TEXT);

CREATE TABLE dim_date (period TEXT PRIMARY KEY, year INTEGER, month INTEGER, quarter INTEGER, month_start TEXT);

CREATE TABLE dim_size_class (size_class TEXT PRIMARY KEY, label_az TEXT, label_en TEXT, sort INTEGER);

CREATE TABLE dim_geo (geo_code TEXT PRIMARY KEY, name_az TEXT, name_en TEXT,
  geo_level TEXT CHECK (geo_level IN ('country','economic_region','district')),
  parent_geo_code TEXT, source_row INTEGER);

CREATE TABLE dim_activity (activity_code TEXT PRIMARY KEY, name_az TEXT, name_en TEXT,
  activity_level TEXT CHECK (activity_level IN ('total','section','sub_branch')),
  parent_activity_code TEXT, source_row INTEGER);

CREATE TABLE dim_ownership (ownership_code TEXT PRIMARY KEY, name_en TEXT, parent_ownership_code TEXT);

CREATE TABLE dim_metric (metric_code TEXT PRIMARY KEY, source_id TEXT REFERENCES dim_source(source_id),
  name_en TEXT, name_az TEXT, unit TEXT,
  measure_type TEXT CHECK (measure_type IN ('stock','flow','ratio')),
  parent_metric_code TEXT, source_column TEXT, perspective TEXT, additive_over_time INTEGER);

-- National facts: SSC (annual stock of active entities)
CREATE TABLE fact_sme_size_legal (source_id TEXT REFERENCES dim_source(source_id), year INTEGER,
  size_class TEXT REFERENCES dim_size_class(size_class), legal_form TEXT, entity_count REAL,
  is_subtotal INTEGER, na_flag INTEGER, source_cell TEXT,
  PRIMARY KEY (year, size_class, legal_form));

CREATE TABLE fact_sme_region (source_id TEXT REFERENCES dim_source(source_id), year INTEGER,
  geo_code TEXT REFERENCES dim_geo(geo_code), size_class TEXT REFERENCES dim_size_class(size_class),
  entity_count REAL, na_flag INTEGER, is_subtotal INTEGER, source_cell TEXT,
  PRIMARY KEY (year, geo_code, size_class));

CREATE TABLE fact_sme_activity (source_id TEXT REFERENCES dim_source(source_id), year INTEGER,
  activity_code TEXT REFERENCES dim_activity(activity_code),
  ownership_code TEXT REFERENCES dim_ownership(ownership_code),
  size_class TEXT REFERENCES dim_size_class(size_class), entity_count REAL, na_flag INTEGER, source_cell TEXT,
  PRIMARY KEY (year, activity_code, ownership_code, size_class));

-- National facts: CBAR (long format). grain = month | annual. Never sum annual + monthly rows.
CREATE TABLE fact_payment_indicator (source_id TEXT REFERENCES dim_source(source_id),
  grain TEXT CHECK (grain IN ('month','annual')), period TEXT, year INTEGER, month INTEGER,
  metric_code TEXT REFERENCES dim_metric(metric_code), value REAL, source_cell TEXT,
  PRIMARY KEY (grain, period, metric_code));

-- Consolidated facts: Kapital Bank Group (thousand AZN). Scope = consolidated, not SME product level.
CREATE TABLE fact_kapital_ifrs (source_id TEXT REFERENCES dim_source(source_id), scope TEXT, fiscal_year INTEGER,
  line_code TEXT, segment TEXT, value_thousand_azn REAL, statement TEXT, source_location TEXT, note TEXT,
  PRIMARY KEY (fiscal_year, line_code, segment));

-- Public tariff observations (fetched page text or manual cross-check)
CREATE TABLE fact_competitor_offer (provider TEXT, product TEXT, attribute_code TEXT, attribute_label TEXT,
  value TEXT, value_az TEXT, unit TEXT, source_id TEXT REFERENCES dim_source(source_id), source_url TEXT, evidence_snippet TEXT,
  evidence_verified INTEGER,
  observation_type TEXT CHECK (observation_type IN ('fetched_page_text','manual_crosscheck_public_observation','unknown_not_found')),
  observed_date TEXT);
