"""Batch generation helpers used by the CLI and benchmark scripts."""

from __future__ import annotations

import os
from datetime import datetime
from typing import Dict, Optional, Tuple


def generate_one_markdown_file(
    md_file: str,
    output_dir: str,
    template_path: Optional[str],
    mode: str = "simple",
    collapse_sections: bool = False,
) -> Tuple[bool, str, Optional[str]]:
    """Generate one PPTX from a markdown file. Returns success, output path, error."""
    from pptx import Presentation

    try:
        with open(md_file, "r", encoding="utf-8") as handle:
            if not handle.read().strip():
                return False, "", "empty markdown"

        os.makedirs(output_dir, exist_ok=True)
        base_name = os.path.splitext(os.path.basename(md_file))[0]
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        output_file = os.path.join(output_dir, f"{timestamp}-{base_name}.pptx")

        if mode == "detailed":
            from src.ppt_gen import DetailedPPTGenerator, MarkdownReader
            from src.ppt_template_reader import PPTTemplateReader

            template_reader = PPTTemplateReader(template_path)
            markdown_reader = MarkdownReader(md_file)
            generator = DetailedPPTGenerator(
                template_reader,
                markdown_reader,
                output_dir,
                collapse_sections=collapse_sections,
            )
            output_file = generator.generate_ppt()
        else:
            from src.ppt_generator import PPTGenerator

            generator = PPTGenerator(template_path)
            generator.process_markdown_file(md_file, output_file)

        if not os.path.exists(output_file) or os.path.getsize(output_file) == 0:
            return False, output_file, "missing output"
        if len(Presentation(output_file).slides) == 0:
            return False, output_file, "empty deck"
        return True, output_file, None
    except Exception as exc:  # pragma: no cover - surfaced to CLI caller
        return False, "", str(exc)


def _worker_args(
    md_file: str,
    output_dir: str,
    template_path: Optional[str],
    mode: str,
    collapse_sections: bool,
) -> Tuple[str, str, Optional[str], str, bool]:
    return md_file, output_dir, template_path, mode, collapse_sections


def generate_one_markdown_file_picklable(args: Tuple[str, str, Optional[str], str, bool]):
    return generate_one_markdown_file(*args)