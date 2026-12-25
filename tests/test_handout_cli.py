import subprocess
import sys
from pathlib import Path

from pptx import Presentation


ROOT = Path(__file__).resolve().parents[1]
LECTURE = ROOT / "llm-lecture-md" / "1.md"
QUICKSTART = ROOT / "examples" / "quickstart.md"


def test_cli_generate_accepts_a_single_markdown_file(tmp_path):
    output_dir = tmp_path / "out"
    result = subprocess.run(
        [
            sys.executable,
            str(ROOT / "main.py"),
            "generate",
            "-i",
            str(QUICKSTART),
            "-o",
            str(output_dir),
        ],
        cwd=str(ROOT),
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    pptx_files = list(output_dir.glob("*.pptx"))
    assert len(pptx_files) == 1
    prs = Presentation(str(pptx_files[0]))
    assert len(prs.slides) >= 4


def test_cli_handout_writes_lecture_notes_from_one_file(tmp_path):
    output_dir = tmp_path / "handouts"
    result = subprocess.run(
        [
            sys.executable,
            str(ROOT / "main.py"),
            "handout",
            "-i",
            str(LECTURE),
            "-o",
            str(output_dir),
        ],
        cwd=str(ROOT),
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    files = list(output_dir.glob("*.md"))
    assert len(files) == 1
    text = files[0].read_text(encoding="utf-8")
    assert "Heterogeneous Graph Transformer" in text
    assert "异构图包含多种类型的节点和边" in text
    assert "Sun, Y." in text
    assert "### 讲稿" in text


def test_cli_handout_fails_on_empty_markdown(tmp_path):
    empty = tmp_path / "blank.md"
    empty.write_text("", encoding="utf-8")
    output_dir = tmp_path / "handouts"
    result = subprocess.run(
        [
            sys.executable,
            str(ROOT / "main.py"),
            "handout",
            "-i",
            str(empty),
            "-o",
            str(output_dir),
        ],
        cwd=str(ROOT),
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode != 0
    assert list(output_dir.glob("*.md")) == []
