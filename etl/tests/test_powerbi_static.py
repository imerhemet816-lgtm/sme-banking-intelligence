"""Static checks for the Power BI pack (no Power BI engine in this environment):
balanced brackets, every [Measure] reference is defined, theme JSON valid, M queries reference existing CSVs."""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PB = ROOT / "powerbi"


def test_theme_json_valid_and_palette():
    t = json.loads((PB / "theme.json").read_text(encoding="utf-8"))
    assert t["dataColors"][:2] == ["#2F6BC0", "#0FA3A3"] and "#8253D6" in t["dataColors"]


def measures():
    txt = (PB / "measures.dax").read_text(encoding="utf-8")
    body = "\n".join(l for l in txt.splitlines() if not l.strip().startswith("//"))
    defs = re.findall(r"^([A-Za-z][^=\n\[\]]*?)\s*=", body, flags=re.M)
    return body, [d.strip() for d in defs if not d.strip().upper().startswith(("VAR ", "RETURN"))]


def test_dax_balanced_and_refs_defined():
    body, defs = measures()
    assert body.count("(") == body.count(")") and body.count("{") == body.count("}")
    cols = set(re.findall(r"\w+\[(\w+)\]", body))
    refs = set(re.findall(r"(?<![\w\]])\[([^\[\]]+)\]", body)) - cols
    missing = [r for r in refs if r not in defs]
    assert not missing, missing
    assert len(defs) == len(set(defs))


def test_m_queries_reference_existing_csvs():
    m = (PB / "queries.pq").read_text(encoding="utf-8")
    for name in re.findall(r'LoadCsv\("(\w+)"\)', m):
        assert (ROOT / "data" / "normalized" / f"{name}.csv").exists(), name
    assert m.count("(") == m.count(")")


def test_no_pbix_claimed_unless_present():
    readme = (PB / "README_powerbi.md").read_text(encoding="utf-8")
    if not list(PB.glob("*.pbix")):
        assert "not included" in readme.lower()
