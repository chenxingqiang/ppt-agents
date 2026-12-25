"""Lecture Kit: one-shot editable deck + instructor handout + quality report."""

from __future__ import annotations

import json
import os
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Tuple

from pptx import Presentation

from src.lecture_outline import is_lecture_outline
from src.slide_compiler import (
    clean_title,
    compile_markdown,
    compile_markdown_file,
    render_handout,
)
from src.ppt_generator import PPTGenerator

KIT_VERSION = "1"


@dataclass
class LectureKitReport:
    kit_version: str
    input_file: str
    generated_at: str
    lecture_outline_detected: bool
    slides_total: int
    content_slides: int
    slides_with_notes: int
    notes_coverage_ratio: float
    chars_body: int
    chars_notes: int
    notes_to_body_char_ratio: float
    pptx_path: str
    handout_path: str
    title_parity_ratio: float
    quality_score: int
    warnings: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


def _extract_pptx_titles(pptx_path: str) -> List[str]:
    titles: List[str] = []
    presentation = Presentation(pptx_path)
    for slide in presentation.slides:
        title_text = ""
        if slide.shapes.title and slide.shapes.title.has_text_frame:
            title_text = slide.shapes.title.text.strip()
        if not title_text:
            for shape in slide.shapes:
                if shape.has_text_frame and shape.text_frame.text.strip():
                    title_text = shape.text_frame.text.split("\n", 1)[0].strip()
                    break
        titles.append(clean_title(title_text) if title_text else "")
    return titles


def _compile_metrics(markdown_text: str) -> Tuple[List, Dict[str, Any]]:
    slides = compile_markdown(markdown_text)
    content_slides = [slide for slide in slides if slide.slide_type == "content"]
    chars_body = sum(len(slide.body) for slide in slides)
    chars_notes = sum(len(slide.notes) for slide in slides)
    with_notes = sum(1 for slide in slides if slide.notes.strip())
    content_with_notes = sum(1 for slide in content_slides if slide.notes.strip())
    notes_coverage = (
        content_with_notes / len(content_slides) if content_slides else 1.0
    )
    return slides, {
        "slides_total": len(slides),
        "content_slides": len(content_slides),
        "slides_with_notes": with_notes,
        "notes_coverage_ratio": round(notes_coverage, 4),
        "chars_body": chars_body,
        "chars_notes": chars_notes,
        "notes_to_body_char_ratio": round(chars_notes / chars_body, 4) if chars_body else 0.0,
    }


def _title_parity(compiled_titles: List[str], pptx_titles: List[str]) -> Tuple[float, List[str]]:
    warnings: List[str] = []
    if not compiled_titles:
        warnings.append("no compiled slides")
        return 0.0, warnings
    compare_len = min(len(compiled_titles), len(pptx_titles))
    if len(compiled_titles) != len(pptx_titles):
        warnings.append(
            f"slide count mismatch: ir={len(compiled_titles)} pptx={len(pptx_titles)}"
        )
    matches = 0
    for index in range(compare_len):
        ir_title = clean_title(compiled_titles[index])
        pptx_title = clean_title(pptx_titles[index])
        if ir_title == pptx_title:
            matches += 1
        else:
            warnings.append(f"title drift at slide {index + 1}: ir={ir_title!r} pptx={pptx_title!r}")
    ratio = matches / len(compiled_titles)
    return round(ratio, 4), warnings


def _quality_score(
    lecture_outline: bool,
    notes_coverage: float,
    title_parity: float,
    warnings: List[str],
) -> int:
    score = 0
    if lecture_outline:
        score += 25
    score += int(min(notes_coverage, 1.0) * 35)
    score += int(title_parity * 30)
    score += max(0, 10 - min(len(warnings), 10))
    return max(0, min(100, score))


def build_lecture_kit(
    markdown_path: str,
    output_dir: str,
    template_path: Optional[str] = None,
    basename: Optional[str] = None,
) -> LectureKitReport:
    """Create PPTX, handout Markdown, and kit-report.json for one source file."""
    with open(markdown_path, "r", encoding="utf-8") as handle:
        markdown_text = handle.read()
    if not markdown_text.strip():
        raise ValueError("empty markdown")

    os.makedirs(output_dir, exist_ok=True)
    base = basename or os.path.splitext(os.path.basename(markdown_path))[0]
    timestamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")

    slides, metrics = _compile_metrics(markdown_text)
    handout_path = os.path.join(output_dir, f"{base}-handout.md")
    with open(handout_path, "w", encoding="utf-8") as handle:
        handle.write(render_handout(slides, source_name=os.path.basename(markdown_path)))

    pptx_path = os.path.join(output_dir, f"{timestamp}-{base}.pptx")
    generator = PPTGenerator(template_path)
    generator.process_markdown_file(markdown_path, pptx_path)

    if not os.path.exists(pptx_path) or len(Presentation(pptx_path).slides) == 0:
        raise RuntimeError("failed to generate pptx")

    compiled_titles = [slide.title for slide in slides]
    pptx_titles = _extract_pptx_titles(pptx_path)
    parity, parity_warnings = _title_parity(compiled_titles, pptx_titles)

    warnings: List[str] = list(parity_warnings)
    for slide in slides:
        if slide.slide_type == "content" and not slide.notes.strip():
            warnings.append(f"content slide without notes: {slide.index} {slide.title}")
        if slide.slide_type == "content" and len(slide.body.strip()) < 20:
            warnings.append(f"thin content slide: {slide.index} {slide.title}")

    lecture_outline = is_lecture_outline(markdown_text)
    report = LectureKitReport(
        kit_version=KIT_VERSION,
        input_file=os.path.abspath(markdown_path),
        generated_at=datetime.now(timezone.utc).isoformat(),
        lecture_outline_detected=lecture_outline,
        slides_total=metrics["slides_total"],
        content_slides=metrics["content_slides"],
        slides_with_notes=metrics["slides_with_notes"],
        notes_coverage_ratio=metrics["notes_coverage_ratio"],
        chars_body=metrics["chars_body"],
        chars_notes=metrics["chars_notes"],
        notes_to_body_char_ratio=metrics["notes_to_body_char_ratio"],
        pptx_path=os.path.abspath(pptx_path),
        handout_path=os.path.abspath(handout_path),
        title_parity_ratio=parity,
        quality_score=_quality_score(lecture_outline, metrics["notes_coverage_ratio"], parity, warnings),
        warnings=warnings,
    )

    report_path = os.path.join(output_dir, f"{base}-kit-report.json")
    with open(report_path, "w", encoding="utf-8") as handle:
        json.dump(report.to_dict(), handle, ensure_ascii=False, indent=2)
        handle.write("\n")
    return report


def build_lecture_kit_from_file(markdown_path: str, output_dir: str, template_path: Optional[str] = None):
    """Backwards-compatible alias used by tests and CLI."""
    return build_lecture_kit(markdown_path, output_dir, template_path=template_path)