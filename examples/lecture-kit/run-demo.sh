#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
cd "$ROOT"
OUT="${ROOT}/output/lecture-kit-demo"
rm -rf "$OUT"
mkdir -p "$OUT"
python main.py kit -i llm-lecture-md/1.md -o "$OUT"
echo ""
echo "Artifacts:"
ls -la "$OUT"
echo ""
python - <<'PY'
import json
from pathlib import Path
report = next(Path("output/lecture-kit-demo").glob("*-kit-report.json"))
data = json.loads(report.read_text(encoding="utf-8"))
print("quality_score:", data["quality_score"])
print("title_parity_ratio:", data["title_parity_ratio"])
print("notes_coverage_ratio:", data["notes_coverage_ratio"])
print("warnings:", len(data["warnings"]))
PY