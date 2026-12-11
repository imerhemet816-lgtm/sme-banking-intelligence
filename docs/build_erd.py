#!/usr/bin/env python3
"""Generate docs/erd.svg (star schema) from the live SQLite schema + docs/erd.md (Mermaid)."""
import sqlite3
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
con = sqlite3.connect(ROOT / "db" / "sme_banking.sqlite")
cols = {t: [r[1] for r in con.execute(f"PRAGMA table_info({t})")] for (t,) in
        con.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'int_%'")}
fks = [(t, r[3], r[2], r[4]) for t in cols for r in con.execute(f"PRAGMA foreign_key_list({t})")]  # (from, col, to, tocol)

LEFT = ["dim_geo", "dim_activity", "dim_ownership", "dim_size_class"]
MID = ["fact_sme_region", "fact_sme_activity", "fact_sme_size_legal", "fact_payment_indicator", "fact_kapital_ifrs", "fact_competitor_offer"]
RIGHT = ["dim_metric", "dim_date", "dim_source"]
SHOW = {t: [c for c in cols[t]][:7] for t in cols}
W, BW, LH = 1240, 300, 17
pos = {}


def place(names, x, top=60, gap=26):
    y = top
    for n in names:
        h = 30 + LH * len(SHOW[n])
        pos[n] = (x, y, BW, h)
        y += h + gap
    return y


h1 = place(LEFT, 30, 90)
h2 = place(MID, 470, 60, 18)
h3 = place(RIGHT, 910, 140)
H = max(h1, h2, h3) + 40
NAVY, TEAL, GREY = "#0B1F3A", "#0FA3A3", "#6B7785"
svg = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" font-family="Segoe UI, Arial, sans-serif">',
       f'<rect width="{W}" height="{H}" fill="#FFFFFF"/>',
       f'<text x="30" y="34" font-size="20" font-weight="700" fill="{NAVY}">SME Banking Intelligence – star schema (SQLite)</text>',
       f'<text x="30" y="56" font-size="12" fill="{GREY}">Facts (centre) carry grain + lineage (source_cell / source_location). PK/FK enforced; dim_date joins fact_payment_indicator on period (monthly grain).</text>']
# edges
edges = set((a, b) for a, _c, b, _d in fks)
edges.add(("fact_payment_indicator", "dim_date"))
for a, b in sorted(edges):
    if a not in pos or b not in pos:
        continue
    ax, ay, aw, ah = pos[a]
    bx, by, bw, bh = pos[b]
    x1 = ax if bx < ax else ax + aw
    x2 = bx + bw if bx < ax else bx
    y1, y2 = ay + ah / 2, by + bh / 2
    mx = (x1 + x2) / 2
    svg.append(f'<path d="M{x1},{y1} C{mx},{y1} {mx},{y2} {x2},{y2}" fill="none" stroke="#A3ADBD" stroke-width="1.4"/>')
    svg.append(f'<circle cx="{x2}" cy="{y2}" r="3.5" fill="#A3ADBD"/>')
for n, (x, y, w, h) in pos.items():
    fact = n.startswith("fact")
    head = TEAL if fact else NAVY
    svg.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="8" fill="#FFFFFF" stroke="{head}" stroke-width="1.5"/>')
    svg.append(f'<rect x="{x}" y="{y}" width="{w}" height="26" rx="8" fill="{head}"/><rect x="{x}" y="{y + 14}" width="{w}" height="12" fill="{head}"/>')
    svg.append(f'<text x="{x + 10}" y="{y + 18}" font-size="13" font-weight="700" fill="#FFFFFF">{n}</text>')
    fkcols = {c for a, c, _b, _d in fks if a == n}
    for i, c in enumerate(SHOW[n]):
        mark = " (FK)" if c in fkcols else ""
        more = " …" if i == len(SHOW[n]) - 1 and len(cols[n]) > len(SHOW[n]) else ""
        svg.append(f'<text x="{x + 10}" y="{y + 42 + i * LH}" font-size="11.5" fill="{NAVY if mark else GREY}">{c}{mark}{more}</text>')
svg.append("</svg>")
(ROOT / "docs" / "erd.svg").write_text("\n".join(svg), encoding="utf-8")

mm = ["```mermaid", "erDiagram"]
for a, c, b, d in sorted(set(fks)):
    mm.append(f'    {b} ||--o{{ {a} : "{c}"')
mm.append('    dim_date ||--o{ fact_payment_indicator : "period"')
mm.append("```")
(ROOT / "docs" / "erd.md").write_text(
    "# Star schema ERD\n\n![ERD](erd.png)\n\n" + "\n".join(mm) +
    "\n\nGrain rules: `fact_payment_indicator` has `grain` = month | annual — never aggregate both together; `measure_type` in `dim_metric` "
    "(stock / flow / ratio) decides the aggregation (flow = SUM, stock = end-of-period, ratio = never summed). "
    "SSC facts mark subtotals (`is_subtotal`) and hierarchy levels live in `dim_geo.geo_level` / `dim_activity.activity_level`.\n"
    "\nInternal (authorized-data) tables `int_*` are defined in `sql/04_internal_model.sql` and are empty in this release.\n", encoding="utf-8")
print("erd ok", len(pos), "tables", len(edges), "edges")
