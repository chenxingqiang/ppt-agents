"""Compile Markdown into slide bodies and speaker notes.

This is the shared intermediate representation used by PPTX generation and
instructor handout export. Lecture-outline labels stay in notes; talking
points stay on the slide.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import List, Optional, Tuple

from src.lecture_outline import normalize_lecture_outline, split_lecture_slide


TOC_KEYWORDS = ("目录", "大纲", "contents", "outline", "agenda")
SECTION_KEYWORDS = ("章节", "部分", "section", "part")
CLOSING_KEYWORDS = ("谢谢", "感谢", "thank", "q&a", "问答")


@dataclass
class CompiledSlide:
    index: int
    title: str
    slide_type: str
    body: str
    notes: str
    subtitle: str = ""


def clean_title(raw_title: str) -> str:
    title = raw_title.lstrip("#").strip()
    title = re.sub(r"^\d+\.\s*", "", title)
    title = re.sub(r"\*\*([^*]+)\*\*", r"\1", title)
    return title.strip()


def chunk_starts_with_heading(chunk: str) -> bool:
    for line in chunk.splitlines():
        stripped = line.strip()
        if stripped:
            return stripped.startswith("#")
    return False


def split_by_headings(content: str) -> List[str]:
    slides: List[str] = []
    current_slide: List[str] = []
    lines = content.split("\n")

    h2_count = sum(1 for line in lines if line.startswith("## "))
    h3_count = sum(1 for line in lines if line.startswith("### "))
    section_pattern = "### " if h3_count > h2_count else "## "

    for line in lines:
        if line.startswith(section_pattern) or (line.startswith("# ") and not line.startswith("## ")):
            if current_slide:
                slides.append("\n".join(current_slide))
            current_slide = [line]
        else:
            current_slide.append(line)

    if current_slide:
        slides.append("\n".join(current_slide))

    return slides


def split_into_slides(content: str) -> List[str]:
    lines = content.split("\n")
    # Only treat a standalone --- line as a slide break. Markdown tables
    # also contain --- in the separator row and must not be split.
    # A single trailing --- is common in lecture notes and is not a deck
    # structure; require at least two separators before preferring ---.
    dash_breaks = sum(1 for line in lines if line.strip() == "---")
    if dash_breaks >= 2:
        slides: List[str] = []
        current: List[str] = []
        for line in lines:
            if line.strip() == "---":
                chunk = "\n".join(current).strip()
                if chunk:
                    slides.append(chunk)
                current = []
            else:
                current.append(line)
        chunk = "\n".join(current).strip()
        if chunk:
            slides.append(chunk)
        heading_slides = split_by_headings(content)
        # Dense --- decks (BP / Marp-style) keep --- as the slide boundary.
        # Sparse --- rules in lecture notes are usually appendix separators.
        if len(slides) >= 5:
            return slides
        if (
            len(slides) > 1
            and all(chunk_starts_with_heading(chunk) for chunk in slides)
            and len(slides) >= len(heading_slides)
        ):
            return slides

    return split_by_headings(content)


def detect_slide_type(title: str, content: str, is_first: bool) -> str:
    title_lower = title.lower() if title else ""

    if is_first:
        return "title"

    for keyword in TOC_KEYWORDS:
        if keyword in title_lower:
            return "toc"

    content_lines = [line for line in content.split("\n") if line.strip() and not line.startswith("**")]
    if len(content_lines) <= 1 and len(title) < 30:
        for keyword in SECTION_KEYWORDS:
            if keyword in title_lower:
                return "section"

    for keyword in CLOSING_KEYWORDS:
        if keyword in title_lower and len(content_lines) <= 1:
            return "closing"

    return "content"


def extract_subtitle(lines: List[str], start_idx: int) -> Tuple[str, int]:
    subtitle = ""
    new_start = start_idx

    for i, line in enumerate(lines[start_idx:], start_idx):
        stripped = line.strip()
        lowered = stripped.lower()
        if (
            stripped.startswith("- **副标题**")
            or stripped.startswith("- **Subtitle**")
            or stripped.startswith("- 副标题")
            or lowered.startswith("- subtitle")
        ):
            subtitle = stripped.split(":", 1)[-1].strip() if ":" in stripped else ""
            subtitle = re.sub(r"\*\*([^*]+)\*\*", r"\1", subtitle)
            new_start = i + 1
        elif (
            stripped.startswith("- **日期**")
            or stripped.startswith("- **演讲者**")
            or stripped.startswith("- 日期")
            or lowered.startswith("- date")
        ):
            new_start = i + 1
        elif stripped and not stripped.startswith("-"):
            break

    return subtitle, new_start


def extract_explicit_notes(lines: List[str]) -> Tuple[List[str], List[str]]:
    body_lines: List[str] = []
    notes_lines: List[str] = []
    capture_notes = False
    for line in lines:
        stripped = line.strip()
        if stripped.lower().startswith("notes:"):
            capture_notes = True
            remainder = stripped.split(":", 1)[-1].strip()
            if remainder:
                notes_lines.append(remainder)
            continue
        if capture_notes:
            if stripped.startswith("#"):
                capture_notes = False
                body_lines.append(line)
                continue
            if stripped:
                notes_lines.append(stripped.lstrip("- ").strip())
            continue
        body_lines.append(line)
    return body_lines, notes_lines


def parse_slide_chunk(markdown_content: str, is_first: bool = False, index: int = 1) -> Optional[CompiledSlide]:
    lines = markdown_content.strip().split("\n")

    title = None
    content_start = 0
    for i, line in enumerate(lines):
        if line.startswith("#"):
            title = clean_title(line)
            content_start = i + 1
            break

    if not title:
        return None

    raw_content_lines = lines[content_start:]
    content_lines, explicit_notes = extract_explicit_notes(raw_content_lines)
    content = "\n".join(content_lines)
    lecture_notes: List[str] = []
    if not is_first:
        content, lecture_notes = split_lecture_slide(content)

    subtitle = ""
    if is_first:
        subtitle, _ = extract_subtitle(lines, content_start)

    notes = [note for note in explicit_notes + lecture_notes if note]
    slide_type = detect_slide_type(title, content, is_first)
    body = "" if slide_type in {"title", "section"} else content.strip()
    return CompiledSlide(
        index=index,
        title=title,
        slide_type=slide_type,
        body=body,
        notes="\n".join(notes),
        subtitle=subtitle,
    )


def compile_markdown(markdown_text: str) -> List[CompiledSlide]:
    slides_content = split_into_slides(normalize_lecture_outline(markdown_text))
    slides: List[CompiledSlide] = []
    is_first = True
    for slide_content in slides_content:
        if not slide_content.strip():
            continue
        parsed = parse_slide_chunk(
            slide_content.strip(),
            is_first=is_first,
            index=len(slides) + 1,
        )
        is_first = False
        if parsed:
            slides.append(parsed)
    return slides


def compile_markdown_file(markdown_path: str) -> List[CompiledSlide]:
    with open(markdown_path, "r", encoding="utf-8") as handle:
        content = handle.read()
    if not content.strip():
        return []
    return compile_markdown(content)


def _demote_body_headings(body: str) -> str:
    """Keep slide subheadings below the handout section headings."""
    demoted = []
    for line in body.splitlines():
        if line.startswith("#"):
            demoted.append("#" + line)
        else:
            demoted.append(line)
    return "\n".join(demoted)


def render_handout(slides: List[CompiledSlide], source_name: str = "") -> str:
    if not slides:
        return ""

    lines = [f"# {slides[0].title}", ""]
    if slides[0].subtitle:
        lines.append(f"- 副标题: {slides[0].subtitle}")
        lines.append("")
    if source_name:
        lines.append(f"- 来源: {source_name}")
        lines.append("")

    for slide in slides:
        lines.append(f"## {slide.index}. {slide.title}")
        lines.append("")
        if slide.slide_type == "title" and slide.subtitle:
            lines.append(slide.subtitle)
            lines.append("")
        elif slide.body.strip():
            lines.append("### 页面内容")
            lines.append("")
            lines.append(_demote_body_headings(slide.body.strip()))
            lines.append("")
        if slide.notes.strip():
            lines.append("### 讲稿")
            lines.append("")
            lines.append(slide.notes.strip())
            lines.append("")

    return "\n".join(lines).rstrip() + "\n"


def render_deck_markdown(slides: List[CompiledSlide]) -> str:
    """Emit Marp-style Markdown with Notes blocks for other slide tools."""
    chunks: List[str] = []
    for slide in slides:
        chunk = [f"# {slide.title}" if slide.slide_type == "title" else f"## {slide.title}"]
        if slide.slide_type == "title" and slide.subtitle:
            chunk.append("")
            chunk.append(f"- 副标题: {slide.subtitle}")
        elif slide.body.strip():
            chunk.append("")
            chunk.append(slide.body.strip())
        if slide.notes.strip():
            chunk.append("")
            chunk.append("Notes:")
            chunk.extend(slide.notes.splitlines())
        chunks.append("\n".join(chunk).strip())
    return "\n\n---\n\n".join(chunks).strip() + "\n"
