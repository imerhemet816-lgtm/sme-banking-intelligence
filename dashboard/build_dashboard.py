#!/usr/bin/env python3
"""Inline data.json into template.html -> dashboard/index.html (single offline file, no CDN)."""
import json
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
d = json.loads((ROOT / "dashboard" / "data.json").read_text(encoding="utf-8"))
html = (ROOT / "dashboard" / "template.html").read_text(encoding="utf-8")
html = html.replace("__DATA__", json.dumps(d, ensure_ascii=False).replace("</", "<\\/")).replace("__LATEST__", d["latest_month"])
(ROOT / "dashboard" / "index.html").write_text(html, encoding="utf-8")
print("wrote dashboard/index.html", len(html))
