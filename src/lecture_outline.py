"""Normalize lecture-outline Markdown into a deck-ready structure."""

import re
from typing import Dict, List, Optional, Tuple


H1_RE = re.compile(r"^# (?!#)(.+)$")
H2_RE = re.compile(r"^## (?!#)(.+)$")
META_RE = re.compile(r"^[-*]\s*(标题|副标题|日期|Title|Subtitle|Date)\s*[:：]\s*(.+)$", re.I)
LEADING_NUMBER_RE = re.compile(r"^\d+\.\s*")


def _heading_text(line: str) -> Optional[Tuple[int, str]]:
    if line.startswith("### "):
        return 3, line[4:].strip()
    if line.startswith("## "):
        return 2, line[3:].strip()
    if line.startswith("# "):
        return 1, line[2:].strip()
    return None


def is_lecture_outline(markdown_text: str) -> bool:
    """Return True when a file looks like the in-repo lecture outline format."""
    lines = markdown_text.splitlines()
    h1_index = next((i for i, line in enumerate(lines) if H1_RE.match(line)), None)
    if h1_index is None:
        return False
    has_title_page = any(H2_RE.match(line) and H2_RE.match(line).group(1).strip() == "标题页" for line in lines)
    leading_h2 = any(H2_RE.match(line) for line in lines[:h1_index])
    return has_title_page or leading_h2


def extract_lecture_metadata(markdown_text: str) -> Dict[str, str]:
    lines = markdown_text.splitlines()
    h1_index = next((i for i, line in enumerate(lines) if H1_RE.match(line)), None)
    title = H1_RE.match(lines[h1_index]).group(1).strip() if h1_index is not None else ""
    subtitle = ""
    date = ""
    leading_headers: List[str] = []

    in_title_page = False
    for i, line in enumerate(lines):
        heading = _heading_text(line)
        if heading:
            level, text = heading
            in_title_page = level == 2 and text == "标题页"
            if h1_index is not None and i < h1_index and level == 2:
                leading_headers.append(text)
            continue
        if in_title_page:
            match = META_RE.match(line.strip())
            if not match:
                continue
            key = match.group(1).lower()
            value = match.group(2).strip()
            if key in {"标题", "title"} and value:
                title = value
            elif key in {"副标题", "subtitle"} and value:
                subtitle = value
            elif key in {"日期", "date"} and value:
                date = value

    if not subtitle and leading_headers:
        subtitle = leading_headers[-1]
    return {"title": title, "subtitle": subtitle, "date": date}


def normalize_lecture_outline(markdown_text: str) -> str:
    """Rewrite a lecture outline so generation starts from the topic title page."""
    if not is_lecture_outline(markdown_text):
        return markdown_text

    meta = extract_lecture_metadata(markdown_text)
    lines = markdown_text.splitlines()
    h1_index = next(i for i, line in enumerate(lines) if H1_RE.match(line))

    kept: List[str] = []
    skipping_title_page = False
    for i, line in enumerate(lines):
        if i <= h1_index:
            continue
        heading = _heading_text(line)
        if heading and heading[0] <= 2:
            skipping_title_page = heading[1] == "标题页"
            if skipping_title_page:
                continue
        if skipping_title_page:
            continue
        kept.append(line)

    output = [f"# {meta['title']}", ""]
    if meta["subtitle"]:
        output.append(f"- 副标题: {meta['subtitle']}")
    if meta["date"]:
        output.append(f"- 日期: {meta['date']}")
    if meta["subtitle"] or meta["date"]:
        output.append("")
    output.extend(kept)
    normalized = "\n".join(output).strip() + "\n"
    return normalized


def strip_leading_number(title: str) -> str:
    return LEADING_NUMBER_RE.sub("", title).strip()


NOTE_LABELS = ("主要内容简述", "重要参考文献", "参考文献", "示例")
BODY_LABELS = ("主要观点",)
LABEL_RE = re.compile(
    r"^\s*[-*]?\s*\**(" + "|".join(NOTE_LABELS + BODY_LABELS) + r")\**\s*[:：]?\s*(.*)$"
)


def looks_like_lecture_slide(content: str) -> bool:
    # Require the lecture-outline labels. A generic 参考文献 block is not enough,
    # because course and business-plan decks also use that heading.
    return "主要内容简述" in content or "主要观点" in content


def split_lecture_slide(content: str) -> Tuple[str, List[str]]:
    """Keep teaching points on the slide and move outline metadata into notes."""
    if not looks_like_lecture_slide(content):
        return content, []

    body: List[str] = []
    notes: List[str] = []
    destination = "body"

    for raw_line in content.splitlines():
        stripped = raw_line.strip()
        if not stripped:
            continue
        match = LABEL_RE.match(stripped)
        if match:
            label, remainder = match.group(1), match.group(2).strip()
            if label in BODY_LABELS:
                destination = "body"
                if remainder:
                    body.append(remainder)
            else:
                destination = "notes"
                notes.append(label if not remainder else f"{label}: {remainder}")
            continue
        cleaned = stripped.lstrip("-* ").strip()
        if destination == "notes":
            notes.append(cleaned)
        elif stripped.startswith(("-", "*")):
            body.append(f"- {cleaned}")
        else:
            body.append(cleaned)

    return "\n".join(body), [note for note in notes if note]
