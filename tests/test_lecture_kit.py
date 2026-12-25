import json
import subprocess
import sys
from pathlib import Path

from pptx import Presentation

from src.lecture_kit import build_lecture_kit


ROOT = Path(__file__).resolve().parents[1]
LECTURE = ROOT / "llm-lecture-md" / "1.md"


def test_build_lecture_kit_writes_triplet_and_strong_parity(tmp_path):
    report = build_lecture_kit(str(LECTURE), str(tmp_path), template_path=None)
    assert Path(report.handout_path).exists()
    assert Path(report.pptx_path).exists()
    report_path = tmp_path / "1-kit-report.json"
    assert report_path.exists()
    data = json.loads(report_path.read_text(encoding="utf-8"))
    assert data["slides_total"] == report.slides_total
    assert report.title_parity_ratio >= 0.95
    assert report.notes_coverage_ratio > 0.5
    assert report.quality_score >= 70
    assert "Heterogeneous Graph Transformer" in Path(report.handout_path).read_text(encoding="utf-8")
    assert len(Presentation(report.pptx_path).slides) == report.slides_total


def test_cli_kit_demo_script(tmp_path):
    out = tmp_path / "kit"
    proc = subprocess.run(
        [
            sys.executable,
            str(ROOT / "main.py"),
            "kit",
            "-i",
            str(ROOT / "examples" / "quickstart.md"),
            "-o",
            str(out),
        ],
        cwd=str(ROOT),
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert list(out.glob("*-handout.md"))
    assert list(out.glob("*-kit-report.json"))
    assert list(out.glob("*.pptx"))