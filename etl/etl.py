#!/usr/bin/env python3
"""
SME Banking Intelligence | Birbank Business - reproducible ETL.

Reads publisher files (State Statistics Committee of Azerbaijan, Central Bank of
Azerbaijan, Kapital Bank 2025 consolidated IFRS statements and public tariff
pages) from a local RAW directory that is NOT part of the public release,
validates their structure, and writes normalized CSVs with cell/table lineage.

Usage:
    python etl/etl.py --raw <raw_dir> [--fetch] [--out data/normalized]

--fetch downloads the files into <raw_dir> first. Unavailable files are logged
to docs/unavailable_sources.csv and are NEVER back-filled.
Raw files stay out of the release package by design.
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import hashlib
import html
import json
import re
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

# --------------------------------------------------------------------------
# Source registry
# --------------------------------------------------------------------------
SOURCES = [
    dict(source_id="SSC_002", file="stat_002_active_sme.xls", publisher="State Statistics Committee (stat.gov.az)",
         title="2. Fəaliyyətdə olan mikro, kiçik və orta sahibkarlıq subyektlərinin sayı / Number of active micro, small and medium entrepreneurship subjects",
         url="https://stat.gov.az/source/entrepreneurship/az/002.xls", unit="number of entities (stock, end of year)",
         coverage="2023-2024 annual", fact_class="national_fact"),
    dict(source_id="SSC_003", file="stat_003_regions.xls", publisher="State Statistics Committee (stat.gov.az)",
         title="3. Active MSMEs by economic regions and administrative districts",
         url="https://stat.gov.az/source/entrepreneurship/az/003.xls", unit="number of entities (stock, end of year)",
         coverage="2023-2024 annual", fact_class="national_fact"),
    dict(source_id="SSC_005", file="stat_005_activities.xls", publisher="State Statistics Committee (stat.gov.az)",
         title="5. Active MSMEs by economic activity and ownership",
         url="https://stat.gov.az/source/entrepreneurship/az/005.xls", unit="number of entities (stock, end of year)",
         coverage="2023-2024 annual", fact_class="national_fact"),
    dict(source_id="CBAR_4_5", file="cbar_card_ops.xlsx", publisher="Central Bank of the Republic of Azerbaijan (CBAR)",
         title="Table 4.5. Transactions carried out using payment cards issued by resident statistical units",
         url="https://uploads.cbar.az/assets/790aacbd78f4ad80287ff7360.xlsx",
         unit="cards: thousand (end of period, stock); transactions: thousand / mln AZN (flow in period)",
         coverage="2008-Oct 2026 (annual then monthly)", fact_class="national_fact"),
    dict(source_id="CBAR_4_6", file="cbar_cards_pos.xlsx", publisher="Central Bank of the Republic of Azerbaijan (CBAR)",
         title="Table 4.6. Statistics on operations with payment cards and terminals",
         url="https://uploads.cbar.az/assets/9347497631ca6e8aa61eed6b9.xlsx",
         unit="ratios: thousand persons per terminal; monthly-average operations per terminal (count / AZN)",
         coverage="2009-Oct 2026", fact_class="national_fact"),
    dict(source_id="CBAR_4_7", file="cbar_ebanking.xlsx", publisher="Central Bank of the Republic of Azerbaijan (CBAR)",
         title="Table 4.7. Structure of customers' bank accounts and electronic banking",
         url="https://uploads.cbar.az/assets/638c462b7ed4901d9c7666d50.xlsx",
         unit="customers: persons, accounts: units (stock); e-banking: thousand ops / mln AZN (flow)",
         coverage="2009-Oct 2026", fact_class="national_fact"),
    dict(source_id="KB_REPORTS", file="kapital_reports.html", publisher="OJSC Kapital Bank",
         title="Kapital Bank reports page (used to resolve the current signed link of the 2025 consolidated IFRS PDF)",
         url="https://www.kapitalbank.az/en/reports", unit="n/a (index page)", coverage="index",
         fact_class="reference"),
    dict(source_id="KB_IFRS_2025_CONS", file="kapital_2025_consolidated_ifrs.pdf", publisher="OJSC Kapital Bank (auditor report dated 26 Feb 2026)",
         title="Consolidated financial statements for the year ended 31 December 2025 (IFRS, audited)",
         url="https://www.kapitalbank.az/file/files/reports/2025__Consolidated__en_1776846646.pdf (signed query string resolved from /en/reports at fetch time)",
         unit="thousand AZN", coverage="FY2025 with FY2024 comparatives", fact_class="consolidated_fact"),
    dict(source_id="BB_TARIFFS", file="birbank_tariffs.html", publisher="Birbank Biznes (trade mark of Kapital Bank OJSC)",
         title="Tarif paketləri (business tariff packages)", url="https://birbank.business/hesab-xidmetleri/tarif-paketleri",
         unit="AZN (package price, one-off, valid up to 1 year)", coverage="page as retrieved", fact_class="public_tariff"),
    dict(source_id="ABB_MPOS", file=None, publisher="ABB (abb-bank.az)", title="Mobil POS (micro business)",
         url="https://abb-bank.az/biznes/mikro-biznes/odenis-sistemleri/mobil-pos", unit="qualitative",
         coverage="page", fact_class="public_tariff"),
    dict(source_id="ABB_POS_CORP", file=None, publisher="ABB (abb-bank.az)", title="POS servisləri (corporate)",
         url="https://abb-bank.az/biznes/korporativ/online-xidmetler-korporativ/pos-servisleri", unit="% of transaction amount",
         coverage="page", fact_class="public_tariff"),
    dict(source_id="PASHA_SME", file="pasha_albsme.html", publisher="PAŞA Bank", title="Kiçik və Orta Biznes (SME landing page)",
         url="https://alb-sme.pashabank.az/", unit="mixed", coverage="page as retrieved", fact_class="public_tariff"),
    dict(source_id="PASHA_TARIFFS", file="pasha_kampaniya.html", publisher="PAŞA Bank", title="Tariflər (welcome tariff packages)",
         url="https://kampaniya.pashabank.az/", unit="AZN per month", coverage="page as retrieved", fact_class="public_tariff"),
]

# Sources the container could not retrieve (site answered HTTP 403 to automated
# clients). They are NOT back-filled; the user supplied a manual browser
# cross-check, recorded separately as 'manual_crosscheck_public_observation'.
UNAVAILABLE = [
    dict(source_id="ABB_MPOS", url="https://abb-bank.az/biznes/mikro-biznes/odenis-sistemleri/mobil-pos",
         status="HTTP 403 (publisher site refused automated client)", attempted_utc="2026-12-11",
         treatment="Xam fayl və heş yoxdur. Rəsmi səhifənin mətnində 2026-12-11 tarixində əl ilə yoxlanılıb."),
    dict(source_id="ABB_POS_CORP", url="https://abb-bank.az/biznes/korporativ/online-xidmetler-korporativ/pos-servisleri",
         status="HTTP 403 (publisher site refused automated client)", attempted_utc="2026-12-11",
         treatment="Xam fayl və heş yoxdur. Rəsmi səhifənin mətnində 2026-12-11 tarixində əl ilə yoxlanılıb."),
]

SIZE_MAP = {"Cəmi": "total", "Mikro": "micro", "Kiçik": "small", "Orta": "medium"}


# --------------------------------------------------------------------------
# helpers
# --------------------------------------------------------------------------
def sha256(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 16), b""):
            h.update(chunk)
    return h.hexdigest()


def col_letter(idx0: int) -> str:
    s, n = "", idx0 + 1
    while n:
        n, r = divmod(n - 1, 26)
        s = chr(65 + r) + s
    return s


def num(v):
    """Publisher cells: '-' means 'not applicable / none' -> None (never 0)."""
    if v is None:
        return None
    if isinstance(v, (int, float)):
        return float(v)
    s = str(v).strip().replace("\xa0", "").replace(" ", "")
    if s in ("", "-", "–", "…", "x"):
        return None
    try:
        return float(s.replace(",", "."))
    except ValueError:
        return None


def first_line(s) -> str:
    return " ".join(str(s).split("\n")[0].split())


def en_line(s) -> str:
    parts = [p.strip() for p in str(s).split("\n") if p.strip()]
    return " ".join(parts[-1].split()) if len(parts) > 1 else " ".join(parts[0].split()) if parts else ""


def write_csv(path: Path, rows: list[dict], fields: list[str]):
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
        w.writeheader()
        for r in rows:
            w.writerow({k: ("" if r.get(k) is None else r.get(k)) for k in fields})


def slug(s: str) -> str:
    import unicodedata
    t = unicodedata.normalize("NFKD", s.lower().replace("ə", "e").replace("ı", "i"))
    t = "".join(c for c in t if not unicodedata.combining(c))
    return re.sub(r"[^a-z0-9]+", "_", t).strip("_")[:40]


# --------------------------------------------------------------------------
# fetch (optional)
# --------------------------------------------------------------------------
def fetch(raw: Path) -> list[dict]:
    raw.mkdir(parents=True, exist_ok=True)
    log = []
    ua = {"User-Agent": "Mozilla/5.0 (research-etl)"}
    for s in SOURCES:
        if not s["file"] or s["source_id"] == "KB_IFRS_2025_CONS":
            continue
        try:
            req = urllib.request.Request(s["url"], headers=ua)
            with urllib.request.urlopen(req, timeout=90) as r:
                (raw / s["file"]).write_bytes(r.read())
        except Exception as e:  # logged, never back-filled
            log.append(dict(source_id=s["source_id"], url=s["url"], status=f"fetch failed: {e}"))
    # Kapital PDF: resolve current signed href from the live reports page
    try:
        page = (raw / "kapital_reports.html").read_text(encoding="utf-8", errors="ignore")
        m = re.search(r'https://www\.kapitalbank\.az/file/files/reports/2025__Consolidated__en_[^"]+', page)
        if not m:
            raise RuntimeError("2025__Consolidated href not found on reports page")
        url = m.group(0).replace("&amp;", "&")
        req = urllib.request.Request(url, headers=ua)
        with urllib.request.urlopen(req, timeout=120) as r:
            (raw / "kapital_2025_consolidated_ifrs.pdf").write_bytes(r.read())
    except Exception as e:
        log.append(dict(source_id="KB_IFRS_2025_CONS", url="(resolved from reports page)", status=f"fetch failed: {e}"))
    return log


# --------------------------------------------------------------------------
# SSC parsers
# --------------------------------------------------------------------------
def parse_ssc_002(path: Path):
    import xlrd
    sh = xlrd.open_workbook(str(path)).sheet_by_index(0)
    assert "mikro, kiçik və orta" in sh.cell_value(0, 0), "SSC_002 title changed"
    years = {1: int(sh.cell_value(1, 1)), 4: int(sh.cell_value(1, 4))}
    assert years == {1: 2023, 4: 2024}, f"SSC_002 year header changed: {years}"
    rowmap = {4: "total", 5: "micro", 6: "small", 7: "medium"}
    legal = {0: "all", 1: "legal_person", 2: "individual_entrepreneur"}
    out = []
    for r, size in rowmap.items():
        for base, yr in years.items():
            for off, lf in legal.items():
                c = base + off
                raw_v = sh.cell_value(r, c)
                out.append(dict(source_id="SSC_002", year=yr, size_class=size, legal_form=lf,
                                entity_count=num(raw_v),
                                is_subtotal=int(size == "total" or lf == "all"),
                                na_flag=int(str(raw_v).strip() == "-"),
                                source_cell=f"Sheet1!{col_letter(c)}{r + 1}"))
    return out


def parse_ssc_003(path: Path):
    import xlrd
    sh = xlrd.open_workbook(str(path)).sheet_by_index(0)
    assert int(sh.cell_value(1, 1)) == 2023 and int(sh.cell_value(1, 5)) == 2024, "SSC_003 year header changed"
    sizes = ["total", "micro", "small", "medium"]
    geo, facts = [], []
    current_region = None
    for r in range(6, sh.nrows):
        label = sh.cell_value(r, 0)
        if not str(label).strip():
            continue
        az, en = first_line(label), en_line(label)
        low = az.lower()
        if r == 6:
            level, parent = "country", None
        elif "iqtisadi rayon" in low or low.startswith("bakı şəhəri") or low.startswith("naxçıvan"):
            level, parent = "economic_region", "AZ"
        else:
            level, parent = "district", current_region
        code = "AZ" if level == "country" else f"G{r + 1:03d}"
        if level == "economic_region":
            current_region = code
        geo.append(dict(geo_code=code, name_az=az, name_en=en, geo_level=level, parent_geo_code=parent,
                        source_row=r + 1))
        for i, yr in enumerate([2023, 2024]):
            for j, sz in enumerate(sizes):
                c = 1 + i * 4 + j
                v = sh.cell_value(r, c)
                facts.append(dict(source_id="SSC_003", year=yr, geo_code=code, size_class=sz,
                                  entity_count=num(v), na_flag=int(str(v).strip() == "-"),
                                  is_subtotal=int(sz == "total" or level != "district"),
                                  source_cell=f"Sheet1!{col_letter(c)}{r + 1}"))
    return geo, facts


OWN_MAP = {"dövlət mülkiyyəti": ("state", "ALL"), "qeyri-dövlət mülkiyyəti": ("non_state", "ALL"),
           "xüsusi mülkiyyət": ("private", "non_state"), "xarici mülkiyyət": ("foreign", "non_state"),
           "birgə mülkiyyət": ("joint", "non_state")}
INDUSTRY_CHILDREN = ("Mədənçıxarma", "Emal sənayesi", "Elektrik enerjisi", "Su təchizatı")


def parse_ssc_005(path: Path):
    import xlrd
    sh = xlrd.open_workbook(str(path)).sheet_by_index(0)
    sizes = ["total", "micro", "small", "medium"]
    acts, facts = [], []
    cur = None
    for r in range(3, sh.nrows):
        label = sh.cell_value(r, 0)
        az = first_line(label).strip()
        if not az or az.startswith("o cümlədən"):
            continue
        own = OWN_MAP.get(az.strip())
        if own is None:
            # activity row
            if r == 3:
                code, level, parent = "ALL", "total", None
            elif az.startswith(INDUSTRY_CHILDREN):
                code, level, parent = f"A{r + 1:03d}", "sub_branch", "IND"
            elif az.startswith("Sənaye cəmi"):
                code, level, parent = "IND", "section", "ALL"
            else:
                code, level, parent = f"A{r + 1:03d}", "section", "ALL"
            cur = code
            acts.append(dict(activity_code=code, name_az=az, name_en=en_line(label), activity_level=level,
                             parent_activity_code=parent, source_row=r + 1))
            own_code, own_parent = "ALL", None
        else:
            own_code, own_parent = own
        for i, yr in enumerate([2023, 2024]):
            for j, sz in enumerate(sizes):
                c = 1 + i * 4 + j
                v = sh.cell_value(r, c)
                facts.append(dict(source_id="SSC_005", year=yr, activity_code=cur, ownership_code=own_code,
                                  size_class=sz, entity_count=num(v), na_flag=int(str(v).strip() == "-"),
                                  source_cell=f"Sheet1!{col_letter(c)}{r + 1}"))
    return acts, facts


# --------------------------------------------------------------------------
# CBAR parsers (long format, explicit metric registry)
# --------------------------------------------------------------------------
# (column, metric_code, name_en, name_az_short, unit, measure_type, parent_metric, perspective_note)
CBAR45_COLS = [
    ("B", "cards_total", "Payment cards issued by residents (end of period)", "Ödəniş kartları, cəmi", "thousand cards", "stock", None),
    ("C", "cards_contactless", "of which contactless cards", "o cümlədən təmassız", "thousand cards", "stock", "cards_total"),
    ("D", "cards_debit_social", "Debit cards - social", "Sosial kartlar", "thousand cards", "stock", "cards_total"),
    ("E", "cards_debit_salary", "Debit cards - salary", "Əməkhaqqı kartları", "thousand cards", "stock", "cards_total"),
    ("F", "cards_debit_other", "Debit cards - other", "Digər debet", "thousand cards", "stock", "cards_total"),
    ("G", "cards_credit", "Credit cards", "Kredit kartları", "thousand cards", "stock", "cards_total"),
    ("H", "txn_all_cnt", "All card transactions - number", "Bütün əməliyyatlar, say", "thousand transactions", "flow", None),
    ("I", "txn_all_amt", "All card transactions - amount", "Bütün əməliyyatlar, həcm", "mln AZN", "flow", None),
    ("J", "dom_cash_atm_cnt", "Domestic cash withdrawal via ATM - number", "ATM nağd", "thousand transactions", "flow", "txn_all_cnt"),
    ("K", "dom_cash_atm_amt", "Domestic cash withdrawal via ATM - amount", "ATM nağd", "mln AZN", "flow", "txn_all_amt"),
    ("L", "dom_cash_pos_cnt", "Domestic cash withdrawal via POS - number", "POS nağd", "thousand transactions", "flow", "txn_all_cnt"),
    ("M", "dom_cash_pos_amt", "Domestic cash withdrawal via POS - amount", "POS nağd", "mln AZN", "flow", "txn_all_amt"),
    ("N", "dom_noncash_atm_cnt", "Domestic non-cash payments via ATM - number", "ATM nağdsız", "thousand transactions", "flow", "txn_all_cnt"),
    ("O", "dom_noncash_atm_amt", "Domestic non-cash payments via ATM - amount", "ATM nağdsız", "mln AZN", "flow", "txn_all_amt"),
    ("P", "dom_noncash_pos_cnt", "Domestic non-cash payments via POS - number", "POS nağdsız", "thousand transactions", "flow", "txn_all_cnt"),
    ("Q", "dom_noncash_pos_amt", "Domestic non-cash payments via POS - amount", "POS nağdsız", "mln AZN", "flow", "txn_all_amt"),
    ("R", "dom_noncash_pos_contactless_cnt", "of which contactless POS - number", "təmassız POS", "thousand transactions", "flow", "dom_noncash_pos_cnt"),
    ("S", "dom_noncash_pos_contactless_amt", "of which contactless POS - amount", "təmassız POS", "mln AZN", "flow", "dom_noncash_pos_amt"),
    ("T", "dom_noncash_online_cnt", "Domestic payments via websites, mobile apps, other e-networks - number", "İnternet/mobil", "thousand transactions", "flow", "txn_all_cnt"),
    ("U", "dom_noncash_online_amt", "Domestic payments via websites, mobile apps, other e-networks - amount", "İnternet/mobil", "mln AZN", "flow", "txn_all_amt"),
    ("V", "ecom_goods_cnt", "of which e-commerce payment for goods - number", "e-ticarət: mal", "thousand transactions", "flow", "dom_noncash_online_cnt"),
    ("W", "ecom_goods_amt", "of which e-commerce payment for goods - amount", "e-ticarət: mal", "mln AZN", "flow", "dom_noncash_online_amt"),
    ("X", "ecom_services_cnt", "of which e-commerce payment for works/services - number", "e-ticarət: xidmət", "thousand transactions", "flow", "dom_noncash_online_cnt"),
    ("Y", "ecom_services_amt", "of which e-commerce payment for works/services - amount", "e-ticarət: xidmət", "mln AZN", "flow", "dom_noncash_online_amt"),
    ("Z", "card_to_card_cnt", "of which transfers to another payment card - number", "kartdan karta", "thousand transactions", "flow", "dom_noncash_online_cnt"),
    ("AA", "card_to_card_amt", "of which transfers to another payment card - amount", "kartdan karta", "mln AZN", "flow", "dom_noncash_online_amt"),
    ("AB", "dom_noncash_selfservice_cnt", "Domestic payments via self-service terminals - number", "özünəxidmət", "thousand transactions", "flow", "txn_all_cnt"),
    ("AC", "dom_noncash_selfservice_amt", "Domestic payments via self-service terminals - amount", "özünəxidmət", "mln AZN", "flow", "txn_all_amt"),
    ("AD", "abroad_total_cnt", "Operations abroad - total number", "Ölkəxarici, cəmi", "thousand transactions", "flow", "txn_all_cnt"),
    ("AE", "abroad_total_amt", "Operations abroad - total amount", "Ölkəxarici, cəmi", "mln AZN", "flow", "txn_all_amt"),
    ("AF", "abroad_cash_cnt", "Abroad cash withdrawal - number", "Ölkəxarici nağd", "thousand transactions", "flow", "abroad_total_cnt"),
    ("AG", "abroad_cash_amt", "Abroad cash withdrawal - amount", "Ölkəxarici nağd", "mln AZN", "flow", "abroad_total_amt"),
    ("AH", "abroad_noncash_cnt", "Abroad non-cash payments - number", "Ölkəxarici nağdsız", "thousand transactions", "flow", "abroad_total_cnt"),
    ("AI", "abroad_noncash_amt", "Abroad non-cash payments - amount", "Ölkəxarici nağdsız", "mln AZN", "flow", "abroad_total_amt"),
    ("AJ", "debit_txn_cnt", "Debit card transactions - number", "Debet kart əməliyyatları", "thousand transactions", "flow", None),
    ("AK", "debit_txn_amt", "Debit card transactions - amount", "Debet kart əməliyyatları", "mln AZN", "flow", None),
    ("AN", "debit_dom_pos_cnt", "Debit cards - domestic via POS - number", "Debet POS", "thousand transactions", "flow", "debit_txn_cnt"),
    ("AO", "debit_dom_pos_amt", "Debit cards - domestic via POS - amount", "Debet POS", "mln AZN", "flow", "debit_txn_amt"),
    ("BB", "credit_txn_cnt", "Credit card transactions - number", "Kredit kart əməliyyatları", "thousand transactions", "flow", None),
    ("BC", "credit_txn_amt", "Credit card transactions - amount", "Kredit kart əməliyyatları", "mln AZN", "flow", None),
    ("BF", "credit_dom_pos_cnt", "Credit cards - domestic via POS - number", "Kredit POS", "thousand transactions", "flow", "credit_txn_cnt"),
    ("BG", "credit_dom_pos_amt", "Credit cards - domestic via POS - amount", "Kredit POS", "mln AZN", "flow", "credit_txn_amt"),
]
CBAR46_COLS = [
    ("B", "persons_per_atm", "Persons per ATM", "Bir bankomata düşən əhali", "thousand persons", "ratio", None),
    ("C", "persons_per_pos", "Persons per POS terminal", "Bir POS-terminala düşən əhali", "thousand persons", "ratio", None),
    ("D", "persons_per_pos_trade", "Persons per POS terminal in trade & service", "Ticarət/xidmət POS-a düşən əhali", "thousand persons", "ratio", None),
    ("E", "ops_per_1000_cards_cnt", "Monthly-average operations per 1000 cards - number", "1000 karta düşən əməliyyat sayı", "transactions", "ratio", None),
    ("F", "ops_per_1000_cards_amt", "Monthly-average operations per 1000 cards - volume", "1000 karta düşən həcm", "AZN", "ratio", None),
    ("G", "ops_per_atm_cnt", "Monthly-average operations per ATM - number", "ATM üzrə say", "transactions", "ratio", None),
    ("H", "ops_per_atm_amt", "Monthly-average operations per ATM - volume", "ATM üzrə həcm", "AZN", "ratio", None),
    ("I", "avg_ticket_atm", "Average value of one ATM operation", "ATM orta məbləğ", "AZN", "ratio", None),
    ("J", "ops_per_pos_cnt", "Monthly-average operations per POS terminal - number", "POS üzrə say", "transactions", "ratio", None),
    ("K", "ops_per_pos_trade_cnt", "Monthly-average operations per trade/service POS - number", "Ticarət POS üzrə say", "transactions", "ratio", None),
    ("L", "ops_per_pos_amt", "Monthly-average operations per POS terminal - volume", "POS üzrə həcm", "AZN", "ratio", None),
    ("M", "ops_per_pos_trade_amt", "Monthly-average operations per trade/service POS - volume", "Ticarət POS üzrə həcm", "AZN", "ratio", None),
    ("N", "avg_ticket_pos", "Average value of one POS operation", "POS orta məbləğ", "AZN", "ratio", None),
    ("O", "avg_ticket_pos_trade", "Average value of one trade/service POS operation", "Ticarət POS orta məbləğ", "AZN", "ratio", None),
]
CBAR47_COLS = [
    ("B", "customers_total", "Bank customers (end of period)", "Bank müştəriləri", "persons", "stock", None),
    ("C", "customers_individuals", "of which individuals", "fiziki şəxslər", "persons", "stock", "customers_total"),
    ("D", "customers_ie", "of which individuals engaged in entrepreneurship", "sahibkarlıqla məşğul olanlar", "persons", "stock", "customers_individuals"),
    ("E", "customers_legal", "of which legal entities", "hüquqi şəxslər", "persons", "stock", "customers_total"),
    ("F", "accounts_total", "Customer accounts (end of period)", "Müştəri hesabları", "accounts", "stock", None),
    ("G", "accounts_current", "of which current (transaction) accounts", "cari hesablar", "accounts", "stock", "accounts_total"),
    ("H", "accounts_credit", "of which credit accounts", "kredit hesabları", "accounts", "stock", "accounts_total"),
    ("I", "accounts_deposit", "of which deposit accounts", "depozit hesabları", "accounts", "stock", "accounts_total"),
    ("J", "current_acc_individuals", "Current accounts - individuals", "cari: fiziki şəxslər", "accounts", "stock", "accounts_current"),
    ("K", "current_acc_ie", "Current accounts - of which entrepreneurs", "cari: sahibkarlar", "accounts", "stock", "current_acc_individuals"),
    ("L", "current_acc_legal", "Current accounts - legal entities", "cari: hüquqi şəxslər", "accounts", "stock", "accounts_current"),
    ("M", "internet_banking_cnt", "Internet banking operations - number", "internet bankçılıq, say", "thousand operations", "flow", None),
    ("N", "internet_banking_amt", "Internet banking operations - volume", "internet bankçılıq, həcm", "mln AZN", "flow", None),
    ("O", "mobile_banking_cnt", "Mobile banking operations - number", "mobil bankçılıq, say", "thousand operations", "flow", None),
    ("P", "mobile_banking_amt", "Mobile banking operations - volume", "mobil bankçılıq, həcm", "mln AZN", "flow", None),
]


def col_idx(letter: str) -> int:
    n = 0
    for ch in letter:
        n = n * 26 + ord(ch) - 64
    return n


AZ_MONTH = {"dekabr": 12}


def parse_cbar(path: Path, source_id: str, cols, first_data_row: int, title_check: str):
    import openpyxl
    ws = openpyxl.load_workbook(path, data_only=True).worksheets[0]
    assert title_check in str(ws["A2"].value), f"{source_id} title changed: {ws['A2'].value}"
    out = []
    year, pending_annual = None, False
    for r in range(first_data_row, ws.max_row + 1):
        lab = ws.cell(r, 1).value
        vals = {c[0]: ws.cell(r, col_idx(c[0])).value for c in cols}
        has_vals = any(num(v) is not None for v in vals.values())
        s = str(lab).strip() if lab is not None else ""
        grain = None
        if re.fullmatch(r"\d{4}", s.split(".")[0]) and len(s.split(".")[0]) == 4:
            year = int(s.split(".")[0])
            if has_vals:
                grain, month = "annual", None
                pending_annual = False
            else:
                pending_annual = True
                continue
        elif s == "" and has_vals and pending_annual:
            grain, month = "annual", None
            pending_annual = False
        elif re.fullmatch(r"\d{1,2}", s) or s.lower() in AZ_MONTH:
            month = AZ_MONTH.get(s.lower()) or int(s)
            grain = "month"
            pending_annual = False
        else:
            continue  # notes / blank rows
        if grain is None or year is None:
            continue
        period = f"{year}-{month:02d}" if grain == "month" else f"{year}"
        for c in cols:
            v = num(vals[c[0]])
            if v is None:
                continue
            out.append(dict(source_id=source_id, grain=grain, period=period, year=year,
                            month=month if grain == "month" else None, metric_code=c[1], value=v,
                            source_cell=f"{ws.title}!{c[0]}{r}"))
    return out


def metric_dim(source_id, cols, perspective):
    return [dict(metric_code=c[1], source_id=source_id, name_en=c[2], name_az=c[3], unit=c[4],
                 measure_type=c[5], parent_metric_code=c[6], source_column=c[0], perspective=perspective,
                 additive_over_time=int(c[5] == "flow"))
            for c in cols]


# --------------------------------------------------------------------------
# Kapital Bank consolidated IFRS (text layer of audited PDF)
# --------------------------------------------------------------------------
KB_LINES = [
    # (page, statement, regex label, line_code, note)
    (8, "Consolidated statement of profit or loss", r"^Net interest income\s", "net_interest_income", "FY"),
    (8, "Consolidated statement of profit or loss", r"^Fee and commission income\s+22", "fee_commission_income", "FY"),
    (8, "Consolidated statement of profit or loss", r"^Fee and commission expense\s+22", "fee_commission_expense", "FY"),
    (8, "Consolidated statement of profit or loss", r"^Net fee and commission income\s+22", "net_fee_commission_income", "FY"),
    (8, "Consolidated statement of profit or loss", r"^Profit before income tax expense", "profit_before_tax", "FY"),
    (8, "Consolidated statement of profit or loss", r"^Profit for the year", "profit_for_year", "FY"),
    (53, "Note 22 Net fee and commission income", r"^Servicing plastic card operations\s+3", "fci_plastic_cards", "FY; income line"),
    (53, "Note 22 Net fee and commission income", r"^Settlement operations\s+1", "fci_settlement", "FY; income line"),
    (53, "Note 22 Net fee and commission income", r"^Servicing plastic card operations\s+\(", "fce_plastic_cards", "FY; expense line"),
    (53, "Note 23 Other operating income", r"^Annual subscription fee for banking packages", "ooi_banking_package_fees", "FY; Group-wide, not SME-specific"),
    (29, "Note 9 Loans to customers", r"^Individual entrepreneurs\s", "gross_loans_individual_entrepreneurs", "31 Dec; amortised cost, gross"),
    (29, "Note 9 Loans to customers", r"^Corporate loans\s+6", "gross_loans_corporate", "31 Dec; amortised cost, gross"),
    (29, "Note 9 Loans to customers", r"^Loans to customers\s+5", "loans_to_customers_total", "31 Dec; amortised cost net + FVTPL"),
    (47, "Note: Amounts due to customers", r"^Current accounts\s+4", "due_to_customers_legal_current", "31 Dec; legal entities current accounts"),
    (47, "Note: Amounts due to customers", r"^Amounts due to customers\s+8", "due_to_customers_total", "31 Dec"),
]
KB_SEGMENTS = ["Corporate", "Retail", "Treasury", "Ecosystem", "Unallocated", "Total"]
KB_SEG_LINES = [(r"^Fee and commission income\s", "segment_fee_commission_income"),
                (r"^Net profit/\(loss\) for the year", "segment_net_profit"),
                (r"^Segment assets", "segment_assets")]


def _nums(line: str):
    vals = []
    for tok in re.findall(r"\(?-?[\d,]+\)?|−", line):
        if tok == "−":
            vals.append(0.0)
            continue
        neg = tok.startswith("(")
        t = tok.strip("()").replace(",", "")
        if not t or not t.replace("-", "").isdigit():
            continue
        v = float(t)
        vals.append(-v if neg else v)
    return vals


def parse_kapital(pdf: Path):
    import subprocess
    out = []
    for page, stmt, rx, code, note in KB_LINES:
        txt = subprocess.run(["pdftotext", "-layout", "-f", str(page), "-l", str(page), str(pdf), "-"],
                             capture_output=True, text=True, check=True).stdout
        hits = [l.strip() for l in txt.splitlines() if re.search(rx, l.strip())]
        assert hits, f"Kapital line not found: {code} p{page}"
        nums = _nums(re.sub(r"^[^\d(]+", "", hits[0]))
        nums = [n for n in nums if abs(n) >= 100]  # drop note references (e.g. '22')
        assert len(nums) >= 2, f"Kapital parse failed {code}: {hits[0]}"
        for yr, v in zip([2025, 2024], nums[-2:]):
            out.append(dict(source_id="KB_IFRS_2025_CONS", scope="consolidated (Group)", fiscal_year=yr,
                            line_code=code, segment="Group", value_thousand_azn=v, statement=stmt,
                            source_location=f"PDF page {page}; line '{hits[0][:60].strip()}'", note=note))
    txt = subprocess.run(["pdftotext", "-layout", "-f", "24", "-l", "24", str(pdf), "-"],
                         capture_output=True, text=True, check=True).stdout
    for rx, code in KB_SEG_LINES:
        hits = [l.strip() for l in txt.splitlines() if re.search(rx, l.strip())]
        assert hits, f"segment line missing {code}"
        nums = _nums(re.sub(r"^[^\d(−]+", "", hits[0]))
        assert len(nums) == 12, f"segment parse {code}: {nums}"
        for k, seg in enumerate(KB_SEGMENTS):
            for yr, v in zip([2025, 2024], nums[2 * k: 2 * k + 2]):
                out.append(dict(source_id="KB_IFRS_2025_CONS", scope="consolidated (Group)", fiscal_year=yr,
                                line_code=code, segment=seg, value_thousand_azn=v,
                                statement="Note 5 Segment reporting (IFRS 8)",
                                source_location=f"PDF page 24; line '{hits[0][:40].strip()}'",
                                note="No SME / Birbank Business segment is disclosed"))
    return out


# --------------------------------------------------------------------------
# Competitor public observations
# --------------------------------------------------------------------------
def page_text(p: Path) -> str:
    s = p.read_text(encoding="utf-8", errors="ignore")
    s = re.sub(r"(?is)<(script|style|noscript|svg)[^>]*>.*?</\1>", " ", s)
    s = re.sub(r"(?s)<[^>]+>", "\n", s)
    s = html.unescape(s)
    return " | ".join(l.strip() for l in s.split("\n") if l.strip())


# provider, product, attribute_code, attribute_label, value, unit, evidence snippet (must exist in page text)
COMP_FETCHED = [
    ("BB_TARIFFS", "Birbank Biznes", "Tariff packages", "pricing_model", "Pricing model", "One-off payment, valid up to 1 year or until turnover/count limit is used", "text",
     "Tarif Təkliflərini yalniz birdəfəlik, tam ödəniş etməklə"),
    ("BB_TARIFFS", "Birbank Biznes", "Təməl package", "entry_package_price", "Entry package price", 300, "AZN per package (≤1 year)", "Təməl | 300 AZN"),
    ("BB_TARIFFS", "Birbank Biznes", "Hədəf package", "top_package_price", "Top standard package price", 8000, "AZN per package (≤1 year)", "Hədəf | 8000 AZN"),
    ("BB_TARIFFS", "Birbank Biznes", "Tariff packages", "domestic_azn_transfers", "Domestic AZN transfers in package", "Free", "text",
     "Milli valyutada adi və təcili köçürmələr | pulsuz"),
    ("BB_TARIFFS", "Birbank Biznes", "Tariff packages", "pos_terminal_fee", "POS terminal order & monthly service fee", "Free (within packages)", "text",
     "POS terminal sifarişi və aylıq xidmət haqqı | Pulsuz"),
    ("BB_TARIFFS", "Birbank Biznes", "Tariff packages", "custom_package", "Custom (build-your-own) package", "Yes (Maestro)", "text",
     "Maestro Tarif Paketi sahibkarların biznes ehtiyaclarına uyğun"),
    ("PASHA_TARIFFS", "PAŞA Bank", "Welcome packages", "pricing_model", "Pricing model", "Monthly subscription", "text", "25 ₼ / aylıq"),
    ("PASHA_TARIFFS", "PAŞA Bank", "Start package", "entry_package_price", "Entry package price", 25, "AZN per month", "Start | 25 ₼ / aylıq"),
    ("PASHA_TARIFFS", "PAŞA Bank", "Biznes package", "top_package_price", "Top welcome package price", 165, "AZN per month", "Biznes | 165 ₼ / aylıq"),
    ("PASHA_TARIFFS", "PAŞA Bank", "Start package", "domestic_azn_transfers", "Domestic AZN transfers in package", "0% up to 9,000 AZN (Start)", "text", "9 000 ₼ - dək | 0%"),
    ("PASHA_TARIFFS", "PAŞA Bank", "Welcome packages", "mobile_pos", "Mobile POS listed as free add-on with package", "Yes", "text", "Mobil POS terminal"),
    ("PASHA_TARIFFS", "PAŞA Bank", "Welcome packages", "online_onboarding", "Remote account opening", "3 minutes with SİMA video verification (as advertised)", "text", "3 dəqiqəyə biznes"),
    ("PASHA_SME", "PAŞA Bank", "POS terminal & SMART kassa", "pos_terminal_fee", "POS terminal order", "Free POS terminals, online order (as advertised)", "text", "pulsuz POS-terminalların onlayn sifarişi"),
    ("PASHA_SME", "PAŞA Bank", "Tarifim", "custom_package", "Custom (build-your-own) package", "Yes (Tarifim, 3 or 12 months)", "text", "3 və 12 aylıq seçim imkanı"),
    ("PASHA_SME", "PAŞA Bank", "Online business loan", "online_loan_apr_range", "Online business loan APR range", "17.99% - 22.25%", "% APR (FİFD)", "Min 17.99% - Max 22.25%"),
]
COMP_MANUAL = [
    ("ABB_MPOS", "ABB", "Mobil POS", "mobile_pos", "Mobile POS offered", "Yes - Android acceptance; apply in ABB Biz; digitally signed agreement, then activation", "text"),
    ("ABB_POS_CORP", "ABB", "Corporate POS tariff", "mdr_published_example", "Published MDR example (corporate physical POS, 'Digər' industry row)",
     "1.65% for Azericard-issued and other cards; AMEX / DC-Discovery excluded from the two-column grid; not a mobile-POS or universal rate", "% of amount"),
]


VALUE_AZ = {
    ("BB_TARIFFS", "pricing_model"): "Birdəfəlik ödəniş; 1 ilədək və ya dövriyyə/say limiti bitənədək qüvvədə",
    ("BB_TARIFFS", "entry_package_price"): "300 AZN / paket (≤1 il)",
    ("BB_TARIFFS", "top_package_price"): "8 000 AZN / paket (≤1 il)",
    ("BB_TARIFFS", "domestic_azn_transfers"): "Pulsuz",
    ("BB_TARIFFS", "pos_terminal_fee"): "Pulsuz (paketlər daxilində)",
    ("BB_TARIFFS", "custom_package"): "Var (Maestro)",
    ("PASHA_TARIFFS", "pricing_model"): "Aylıq abunə",
    ("PASHA_TARIFFS", "entry_package_price"): "25 AZN / ay (Start)",
    ("PASHA_TARIFFS", "top_package_price"): "165 AZN / ay (Biznes)",
    ("PASHA_TARIFFS", "domestic_azn_transfers"): "9 000 AZN-dək 0% (Start)",
    ("PASHA_TARIFFS", "mobile_pos"): "Var (paketlə pulsuz əlavə kimi)",
    ("PASHA_TARIFFS", "online_onboarding"): "3 dəqiqə, SİMA video təsdiqi (elan edildiyi kimi)",
    ("PASHA_SME", "pos_terminal_fee"): "Pulsuz POS-terminal, onlayn sifariş (elan edildiyi kimi)",
    ("PASHA_SME", "custom_package"): "Var (Tarifim, 3 və ya 12 ay)",
    ("PASHA_SME", "online_loan_apr_range"): "FİFD 17,99% – 22,25%",
    ("ABB_MPOS", "mobile_pos"): "Var – Android qəbulu; ABB Biz-də müraciət, rəqəmsal imzalı müqavilə, sonra aktivləşmə",
    ("ABB_POS_CORP", "mdr_published_example"): "1,65% (Azericard və digər kartlar, \"Digər\" sahə sətri); korporativ fiziki POS şərti, mobil POS/universal dərəcə deyil; AMEX/DC-Discovery cədvəldən kənar",
}


def build_competitors(raw: Path):
    rows = []
    texts = {}
    for sid, prov, prod, code, label, val, unit, snip in COMP_FETCHED:
        src = next(s for s in SOURCES if s["source_id"] == sid)
        p = raw / src["file"]
        if sid not in texts:
            texts[sid] = page_text(p) if p.exists() else ""
        found = snip in texts[sid]
        rows.append(dict(provider=prov, product=prod, attribute_code=code, attribute_label=label,
                         value=val if found else None, value_az=VALUE_AZ.get((sid, code)) if found else None, unit=unit, source_id=sid, source_url=src["url"],
                         evidence_snippet=snip, evidence_verified=int(found),
                         observation_type="fetched_page_text" if found else "unknown_not_found",
                         observed_date="2026-12-11"))
    for sid, prov, prod, code, label, val, unit in COMP_MANUAL:
        src = next(s for s in SOURCES if s["source_id"] == sid)
        rows.append(dict(provider=prov, product=prod, attribute_code=code, attribute_label=label, value=val,
                         value_az=VALUE_AZ.get((sid, code)), unit=unit,
                         source_id=sid, source_url=src["url"], evidence_snippet="(Rəsmi ABB səhifəsində əl ilə yoxlanılıb (2026-12-11); avtomatik endirmə HTTP 403)",
                         evidence_verified=0, observation_type="manual_crosscheck_public_observation",
                         observed_date="2026-12-11"))
    return rows


# --------------------------------------------------------------------------
# main
# --------------------------------------------------------------------------
def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--raw", required=True, type=Path)
    ap.add_argument("--out", default=ROOT / "data" / "normalized", type=Path)
    ap.add_argument("--docs", default=ROOT / "docs", type=Path)
    ap.add_argument("--fetch", action="store_true")
    a = ap.parse_args(argv)
    raw, out = a.raw, a.out
    fetch_log = fetch(raw) if a.fetch else []

    unavailable = list(UNAVAILABLE) + fetch_log
    manifest = []
    for s in SOURCES:
        p = raw / s["file"] if s["file"] else None
        ok = bool(p and p.exists() and p.stat().st_size > 1000)
        manifest.append(dict(source_id=s["source_id"], publisher=s["publisher"], title=s["title"], url=s["url"],
                             unit=s["unit"], coverage=s["coverage"], fact_class=s["fact_class"],
                             raw_file=s["file"] or "", bytes=p.stat().st_size if ok else "",
                             sha256=sha256(p) if ok else "", retrieved_utc="2026-12-11" if ok else "",
                             status="retrieved" if ok else "unavailable", in_public_release="no (raw kept out)"))
        if s["file"] and not ok and not any(u["source_id"] == s["source_id"] for u in unavailable):
            unavailable.append(dict(source_id=s["source_id"], url=s["url"], status="raw file missing",
                                    attempted_utc=dt.date.today().isoformat(), treatment="not back-filled"))

    have = {m["source_id"] for m in manifest if m["status"] == "retrieved"}
    rows = {}
    if "SSC_002" in have:
        rows["fact_sme_size_legal"] = parse_ssc_002(raw / "stat_002_active_sme.xls")
    if "SSC_003" in have:
        rows["dim_geo"], rows["fact_sme_region"] = parse_ssc_003(raw / "stat_003_regions.xls")
    if "SSC_005" in have:
        rows["dim_activity"], rows["fact_sme_activity"] = parse_ssc_005(raw / "stat_005_activities.xls")
    cbar = []
    if "CBAR_4_5" in have:
        cbar += parse_cbar(raw / "cbar_card_ops.xlsx", "CBAR_4_5", CBAR45_COLS, 16, "4.5")
    if "CBAR_4_6" in have:
        cbar += parse_cbar(raw / "cbar_cards_pos.xlsx", "CBAR_4_6", CBAR46_COLS, 10, "4.6")
    if "CBAR_4_7" in have:
        cbar += parse_cbar(raw / "cbar_ebanking.xlsx", "CBAR_4_7", CBAR47_COLS, 13, "4.7")
    rows["fact_payment_indicator"] = cbar
    rows["dim_metric"] = (metric_dim("CBAR_4_5", CBAR45_COLS, "issuing: cards issued by residents (incl. use abroad)")
                          + metric_dim("CBAR_4_6", CBAR46_COLS, "infrastructure ratios (terminal counts not published in table)")
                          + metric_dim("CBAR_4_7", CBAR47_COLS, "customer accounts & e-banking (all banks + Azerpost since 2016)"))
    if "KB_IFRS_2025_CONS" in have:
        rows["fact_kapital_ifrs"] = parse_kapital(raw / "kapital_2025_consolidated_ifrs.pdf")
    rows["fact_competitor_offer"] = build_competitors(raw)
    rows["dim_source"] = manifest

    # dim_date (months covered by CBAR + years)
    months = sorted({r["period"] for r in cbar if r["grain"] == "month"})
    rows["dim_date"] = [dict(period=p, year=int(p[:4]), month=int(p[5:]), quarter=(int(p[5:]) - 1) // 3 + 1,
                             month_start=f"{p}-01") for p in months]
    sizes = [dict(size_class=k, label_az=a, label_en=e, sort=i) for i, (k, a, e) in enumerate(
        [("total", "Cəmi", "Total"), ("micro", "Mikro", "Micro"), ("small", "Kiçik", "Small"), ("medium", "Orta", "Medium")])]
    rows["dim_size_class"] = sizes
    rows["dim_ownership"] = [dict(ownership_code="ALL", name_en="All ownership", parent_ownership_code=""),
                             dict(ownership_code="state", name_en="State", parent_ownership_code="ALL"),
                             dict(ownership_code="non_state", name_en="Non-state", parent_ownership_code="ALL"),
                             dict(ownership_code="private", name_en="Private", parent_ownership_code="non_state"),
                             dict(ownership_code="foreign", name_en="Foreign", parent_ownership_code="non_state"),
                             dict(ownership_code="joint", name_en="Joint", parent_ownership_code="non_state")]

    for name, data in rows.items():
        if not data:
            continue
        fields = list(data[0].keys())
        for r in data:
            for k in r:
                if k not in fields:
                    fields.append(k)
        write_csv(out / f"{name}.csv", data, fields)

    a.docs.mkdir(parents=True, exist_ok=True)
    write_csv(a.docs / "source_manifest.csv", manifest, list(manifest[0].keys()))
    write_csv(a.docs / "unavailable_sources.csv", unavailable, ["source_id", "url", "status", "attempted_utc", "treatment"])
    summary = {k: len(v) for k, v in rows.items()}
    print(json.dumps(summary, indent=1))
    return summary


if __name__ == "__main__":
    sys.exit(0 if main() else 1)
