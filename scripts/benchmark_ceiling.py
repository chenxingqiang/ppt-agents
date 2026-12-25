#!/usr/bin/env python3
"""Run ceiling-review benchmarks and print JSON results."""

from __future__ import annotations

import json
import os
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
from concurrent.futures import ProcessPoolExecutor
from pptx import Presentation

from src.batch_generate import generate_one_markdown_file, generate_one_markdown_file_picklable
from src.md_reader import MarkdownReader
from src.ppt_gen import DetailedPPTGenerator
from src.ppt_template_reader import PPTTemplateReader

LECTURE = ROOT / "llm-lecture-md" / "1.md"


def benchmark_parallel(sample_size: int = 50) -> dict:
    files = [
        str(path)
        for path in sorted(ROOT.glob("llm-lecture-md/*.md"), key=lambda p: int(p.stem))
        if path.read_text(encoding="utf-8").strip()
    ][:sample_size]
    out = Path("/tmp/ppt-agents-bench")
    tpl = ROOT / "templates" / "modern_template.pptx"
    template = str(tpl) if tpl.exists() else None

    def run_serial():
        out.mkdir(parents=True, exist_ok=True)
        for md in files:
            generate_one_markdown_file(md, str(out), template, mode="simple")

    def run_parallel(workers: int):
        out.mkdir(parents=True, exist_ok=True)
        args = [(md, str(out), template, "simple", False) for md in files]
        with ProcessPoolExecutor(max_workers=workers) as pool:
            list(pool.map(generate_one_markdown_file_picklable, args))

    t0 = time.perf_counter()
    run_serial()
    serial_s = time.perf_counter() - t0

    workers = min(4, os.cpu_count() or 1)
    t0 = time.perf_counter()
    run_parallel(workers)
    parallel_s = time.perf_counter() - t0

    return {
        "sample_files": len(files),
        "cpu_count": os.cpu_count(),
        "serial_seconds": round(serial_s, 3),
        "parallel_seconds": round(parallel_s, 3),
        "workers": workers,
        "speedup": round(serial_s / parallel_s, 2) if parallel_s else None,
    }


def benchmark_collapse() -> dict:
    template = Path("/tmp/ppt-agents-bench/template.pptx")
    template.parent.mkdir(parents=True, exist_ok=True)
    Presentation().save(str(template))
    reader = MarkdownReader(str(LECTURE))
    out = template.parent

    baseline = DetailedPPTGenerator(
        PPTTemplateReader(str(template)),
        reader,
        str(out / "baseline"),
        collapse_sections=False,
    ).generate_ppt()
    collapsed = DetailedPPTGenerator(
        PPTTemplateReader(str(template)),
        reader,
        str(out / "collapsed"),
        collapse_sections=True,
    ).generate_ppt()

    base_slides = len(Presentation(str(baseline)).slides)
    collapsed_slides = len(Presentation(str(collapsed)).slides)
    return {
        "lecture_file": "llm-lecture-md/1.md",
        "detailed_baseline_slides": base_slides,
        "detailed_collapsed_slides": collapsed_slides,
        "reduction_ratio": round(collapsed_slides / base_slides, 3),
        "slides_removed": base_slides - collapsed_slides,
    }


def main():
    results = {
        "parallel_batch": benchmark_parallel(),
        "detailed_section_collapse": benchmark_collapse(),
    }
    print(json.dumps(results, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()