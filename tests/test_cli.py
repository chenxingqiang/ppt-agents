import subprocess
import sys
from pathlib import Path

from pptx import Presentation


ROOT = Path(__file__).resolve().parents[1]
FIXTURE_DIR = Path(__file__).parent / "fixtures"


def _sample_input_dir(tmp_path):
    input_dir = tmp_path / "input"
    input_dir.mkdir()
    (input_dir / "sample_deck.md").write_text(
        (FIXTURE_DIR / "sample_deck.md").read_text(encoding="utf-8"),
        encoding="utf-8",
    )
    return input_dir


def test_cli_generate_without_preexisting_template(tmp_path):
    output_dir = tmp_path / "out"
    result = subprocess.run(
        [
            sys.executable,
            str(ROOT / "main.py"),
            "generate",
            "-i",
            str(_sample_input_dir(tmp_path)),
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
    assert len(prs.slides) >= 5


def test_cli_detailed_mode_on_sample_fixture(tmp_path):
    output_dir = tmp_path / "detailed"
    result = subprocess.run(
        [
            sys.executable,
            str(ROOT / "main.py"),
            "generate",
            "-i",
            str(_sample_input_dir(tmp_path)),
            "-o",
            str(output_dir),
            "--mode",
            "detailed",
        ],
        cwd=str(ROOT),
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    pptx_files = list(output_dir.glob("*.pptx"))
    assert pptx_files
    prs = Presentation(str(pptx_files[0]))
    assert len(prs.slides) >= 4


def test_cli_detailed_mode_fails_on_empty_markdown(tmp_path):
    input_dir = tmp_path / "empty-md"
    input_dir.mkdir()
    (input_dir / "blank.md").write_text("", encoding="utf-8")
    output_dir = tmp_path / "out"
    result = subprocess.run(
        [
            sys.executable,
            str(ROOT / "main.py"),
            "generate",
            "-i",
            str(input_dir),
            "-o",
            str(output_dir),
            "--mode",
            "detailed",
        ],
        cwd=str(ROOT),
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode != 0
    assert list(output_dir.glob("*.pptx")) == []


def test_cli_fails_on_empty_markdown(tmp_path):
    input_dir = tmp_path / "empty-md"
    input_dir.mkdir()
    (input_dir / "blank.md").write_text("", encoding="utf-8")
    output_dir = tmp_path / "out"
    result = subprocess.run(
        [
            sys.executable,
            str(ROOT / "main.py"),
            "generate",
            "-i",
            str(input_dir),
            "-o",
            str(output_dir),
        ],
        cwd=str(ROOT),
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode != 0


def test_cli_check_succeeds_when_dependencies_are_installed():
    result = subprocess.run(
        [sys.executable, str(ROOT / "main.py"), "check"],
        cwd=str(ROOT),
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0, result.stdout + result.stderr
