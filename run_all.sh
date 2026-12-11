#!/usr/bin/env bash
# Reproduce every artifact. Usage: ./run_all.sh [RAW_DIR]   (RAW_DIR omitted -> re-download with --fetch)
set -euo pipefail
cd "$(dirname "$0")"
if [ $# -ge 1 ]; then python3 -I etl/etl.py --raw "$1"; export SME_RAW="$1"; else python3 -I etl/etl.py --fetch --raw ./_raw_local; export SME_RAW=./_raw_local; fi
python3 docs/build_manifest_md.py
python3 sql/build_db.py
python3 model/build_model.py
python3 dashboard/export_data.py
python3 dashboard/build_dashboard.py
python3 docs/build_erd.py
python3 reports/build_reports.py
if [ -n "${PPTX_SKILL_DIR:-}" ]; then node reports/build_deck.js; else echo "skip deck (set NODE_PATH and PPTX_SKILL_DIR)"; fi
python3 -m pytest etl/tests -q
