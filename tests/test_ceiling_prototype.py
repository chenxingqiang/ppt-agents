import subprocess
import sys
from pathlib import Path

from pptx import Presentation

from src.md_reader import MarkdownReader
from src.ppt_gen import DetailedPPTGenerator
from src.ppt_template_reader import PPTTemplateReader


ROOT = Path(__file__).resolve().parents[1]
LECTURE = ROOT / "llm-lecture-md" / "1.md"


def test_detailed_collapse_keeps_viewpoints_and_reduces_slides(tmp_path):
    template = tmp_path / "template.pptx"
    Presentation().save(str(template))
    reader = MarkdownReader(str(LECTURE))
    output_dir = tmp_path / "out"

    baseline = DetailedPPTGenerator(
        PPTTemplateReader(str(template)),
        reader,
        str(output_dir / "baseline"),
        collapse_sections=False,
    ).generate_ppt()
    collapsed = DetailedPPTGenerator(
        PPTTemplateReader(str(template)),
        reader,
        str(output_dir / "collapsed"),
        collapse_sections=True,
    ).generate_ppt()

    base_count = len(Presentation(str(baseline)).slides)
    collapsed_count = len(Presentation(str(collapsed)).slides)
    assert collapsed_count < base_count
    assert base_count >= 50
    assert collapsed_count <= 40

    baseline_blob = "\n".join(
        shape.text_frame.text
        for slide in Presentation(str(baseline)).slides
        for shape in slide.shapes
        if shape.has_text_frame
    )
    collapsed_blob = "\n".join(
        shape.text_frame.text
        for slide in Presentation(str(collapsed)).slides
        for shape in slide.shapes
        if shape.has_text_frame
    )
    for token in [
        "异构图包含多种类型的节点和边",
        "Heterogeneous Graph Transformer",
    ]:
        assert token in baseline_blob
        assert token in collapsed_blob


def test_generate_jobs_matches_serial_slide_count(tmp_path):
    input_dir = tmp_path / "input"
    input_dir.mkdir()
    for name in ("a.md", "b.md"):
        (input_dir / name).write_text(
            (ROOT / "examples" / "quickstart.md").read_text(encoding="utf-8"),
            encoding="utf-8",
        )
    serial_out = tmp_path / "serial"
    parallel_out = tmp_path / "parallel"
    cmd_base = [
        sys.executable,
        str(ROOT / "main.py"),
        "generate",
        "-i",
        str(input_dir),
        "-o",
    ]
    serial = subprocess.run(
        cmd_base + [str(serial_out)],
        cwd=str(ROOT),
        capture_output=True,
        text=True,
        check=False,
    )
    parallel = subprocess.run(
        cmd_base + [str(parallel_out), "-j", "2"],
        cwd=str(ROOT),
        capture_output=True,
        text=True,
        check=False,
    )
    assert serial.returncode == 0, serial.stdout + serial.stderr
    assert parallel.returncode == 0, parallel.stdout + parallel.stderr
    assert len(list(serial_out.glob("*.pptx"))) == 2
    assert len(list(parallel_out.glob("*.pptx"))) == 2
    serial_counts = sorted(len(Presentation(str(p)).slides) for p in serial_out.glob("*.pptx"))
    parallel_counts = sorted(len(Presentation(str(p)).slides) for p in parallel_out.glob("*.pptx"))
    assert serial_counts == parallel_counts