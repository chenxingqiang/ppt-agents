"""
PowerPoint Generator module for creating presentations from markdown content.

This module provides the PPTGenerator class which handles:
- Template-based slide generation with intelligent layout selection
- Automatic slide type detection (title, toc, section, content, closing)
- Proper font sizing and content formatting
- Table formatting with academic style
"""

from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.oxml.ns import qn
from typing import Dict, List, Tuple, Optional
import os
import re

from src.lecture_outline import normalize_lecture_outline, split_lecture_slide


TABLE_LINE_RE = re.compile(r"^\s*\|.+\|\s*$")
TABLE_SEPARATOR_RE = re.compile(r"^\s*\|?\s*:?-{3,}:?\s*(\|\s*:?-{3,}:?\s*)+\|?\s*$")
ORDERED_LIST_RE = re.compile(r"^\d+\.\s+")
REL_NS = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}"


class PPTGenerator:
    """Generate PowerPoint presentations from markdown content."""

    TITLE_KEYWORDS = []  # First slide is always title
    TOC_KEYWORDS = ['目录', '大纲', 'contents', 'outline', 'agenda']
    SECTION_KEYWORDS = ['章节', '部分', 'section', 'part']
    CLOSING_KEYWORDS = ['谢谢', '感谢', 'thank', 'q&a', '问答']

    def __init__(self, template_path: str = None):
        self.template_path = template_path
        if template_path and os.path.exists(template_path):
            self.prs = Presentation(template_path)
            self._clear_existing_slides()
        else:
            self.prs = Presentation()
            self.prs.slide_width = Inches(13.33)
            self.prs.slide_height = Inches(7.5)

        self.layouts = list(self.prs.slide_layouts)
        self.slide_index = 0

        self.font_sizes = {
            'title_main': Pt(44),
            'title_subtitle': Pt(28),
            'section_title': Pt(40),
            'slide_title': Pt(32),
            'body': Pt(20),
            'bullet_l1': Pt(20),
            'bullet_l2': Pt(18),
            'bullet_l3': Pt(16),
            'toc_item': Pt(22),
            'table_header': Pt(16),
            'table_cell': Pt(14),
        }

        self.table_styles = {
            'academic': {
                'header_bg': RGBColor(69, 69, 69),
                'header_font': RGBColor(255, 255, 255),
                'row_bg_even': RGBColor(242, 242, 242),
                'row_bg_odd': RGBColor(255, 255, 255),
                'cell_font': RGBColor(0, 0, 0),
                'border_color': RGBColor(128, 128, 128),
            }
        }

    def _clear_existing_slides(self):
        """Remove all existing slides from the presentation, keeping only layouts."""
        slide_id_list = self.prs.slides._sldIdLst
        for slide_id in list(slide_id_list):
            rel_id = slide_id.get(f"{REL_NS}id") or getattr(slide_id, "rId", None)
            if rel_id:
                self.prs.part.drop_rel(rel_id)
            slide_id_list.remove(slide_id)

    def _layout_name(self, layout) -> str:
        return (layout.name or "").lower().strip()

    def _find_layout(self, preferred_names: List[str], fallback_index: int = 1):
        named = {self._layout_name(layout): layout for layout in self.layouts}
        for name in preferred_names:
            if name in named:
                return named[name]
        for name in preferred_names:
            for layout in self.layouts:
                layout_name = self._layout_name(layout)
                if name in layout_name and "vertical" not in layout_name:
                    return layout
        if 0 <= fallback_index < len(self.layouts):
            return self.layouts[fallback_index]
        return self.layouts[0]

    def _detect_slide_type(self, title: str, content: str, is_first: bool) -> str:
        title_lower = title.lower() if title else ''

        if is_first:
            return 'title'

        for kw in self.TOC_KEYWORDS:
            if kw in title_lower:
                return 'toc'

        content_lines = [l for l in content.split('\n') if l.strip() and not l.startswith('**')]
        if len(content_lines) <= 1 and len(title) < 30:
            for kw in self.SECTION_KEYWORDS:
                if kw in title_lower:
                    return 'section'

        for kw in self.CLOSING_KEYWORDS:
            if kw in title_lower and len(content_lines) <= 1:
                return 'closing'

        return 'content'

    def _get_layout(self, slide_type: str):
        preferences = {
            'title': ['title slide', 'title'],
            'toc': ['title and content', 'toc', 'contents'],
            'section': ['section header', 'section', 'title only'],
            'closing': ['title and content', 'section header', 'title slide'],
            'content': ['title and content', 'content'],
        }
        fallback_index = 0 if slide_type == 'title' else 1
        return self._find_layout(preferences.get(slide_type, ['title and content']), fallback_index)

    def _clean_title(self, raw_title: str) -> str:
        title = raw_title.lstrip('#').strip()
        title = re.sub(r'^\d+\.\s*', '', title)
        title = re.sub(r'\*\*([^*]+)\*\*', r'\1', title)
        return title.strip()

    def _extract_subtitle(self, lines: List[str], start_idx: int) -> Tuple[str, int]:
        subtitle = ""
        new_start = start_idx

        for i, line in enumerate(lines[start_idx:], start_idx):
            stripped = line.strip()
            lowered = stripped.lower()
            if (
                stripped.startswith('- **副标题**')
                or stripped.startswith('- **Subtitle**')
                or stripped.startswith('- 副标题')
                or lowered.startswith('- subtitle')
            ):
                subtitle = stripped.split(':', 1)[-1].strip() if ':' in stripped else ''
                subtitle = re.sub(r'\*\*([^*]+)\*\*', r'\1', subtitle)
                new_start = i + 1
            elif (
                stripped.startswith('- **日期**')
                or stripped.startswith('- **演讲者**')
                or stripped.startswith('- 日期')
                or lowered.startswith('- date')
            ):
                new_start = i + 1
            elif stripped and not stripped.startswith('-'):
                break

        return subtitle, new_start

    def _parse_table_row(self, line: str) -> List[str]:
        stripped = line.strip().strip('|')
        return [cell.strip() for cell in stripped.split('|')]

    def _extract_tables(self, lines: List[str]) -> Tuple[List[str], List[Dict]]:
        remaining = []
        tables = []
        i = 0
        while i < len(lines):
            line = lines[i]
            if TABLE_LINE_RE.match(line):
                block = []
                while i < len(lines) and TABLE_LINE_RE.match(lines[i]):
                    block.append(lines[i])
                    i += 1
                if len(block) >= 2 and TABLE_SEPARATOR_RE.match(block[1]):
                    headers = self._parse_table_row(block[0])
                    rows = [self._parse_table_row(row) for row in block[2:] if not TABLE_SEPARATOR_RE.match(row)]
                    tables.append({"headers": headers, "rows": rows})
                else:
                    remaining.extend(block)
                continue
            remaining.append(line)
            i += 1
        return remaining, tables

    def _format_content_for_type(self, content: str, slide_type: str) -> List[dict]:
        lines = content.strip().split('\n')
        formatted = []

        filtered_lines = []
        skip_refs = False
        for line in lines:
            if '**参考文献**' in line or '**参考资料**' in line:
                skip_refs = True
                continue
            if skip_refs:
                if line.strip() and not line.strip()[0].isdigit():
                    skip_refs = False
                else:
                    continue
            filtered_lines.append(line)

        text_lines, _tables = self._extract_tables(filtered_lines)

        capture_notes = False
        for line in text_lines:
            stripped = line.strip()
            if not stripped or stripped == '---':
                continue
            if stripped.lower().startswith('notes:'):
                capture_notes = True
                continue
            if capture_notes:
                continue

            item = {'text': stripped, 'level': 0, 'is_bullet': False, 'bold': False}

            if slide_type == 'toc' and ORDERED_LIST_RE.match(stripped):
                item['text'] = stripped
                item['is_bullet'] = False
                item['font_size'] = self.font_sizes['toc_item']
            elif stripped.startswith('- ') or stripped.startswith('* '):
                indent = len(line) - len(line.lstrip())
                item['text'] = stripped[2:].strip()
                item['level'] = min(indent // 2, 2)
                item['is_bullet'] = True
                item['font_size'] = self.font_sizes[f'bullet_l{item["level"]+1}']
            elif ORDERED_LIST_RE.match(stripped):
                item['text'] = ORDERED_LIST_RE.sub('', stripped).strip()
                item['is_bullet'] = True
                item['font_size'] = self.font_sizes['bullet_l1']
            elif stripped.startswith('**') and stripped.endswith('**'):
                item['text'] = stripped.strip('*')
                item['bold'] = True
                item['font_size'] = self.font_sizes['body']
            elif stripped.startswith('#'):
                item['text'] = self._clean_title(stripped)
                item['bold'] = True
                item['font_size'] = self.font_sizes['body']
            else:
                item['font_size'] = self.font_sizes['body']

            item['text'] = re.sub(r'\*\*([^*]+)\*\*', r'\1', item['text'])
            item['text'] = item['text'].replace('`', '')

            if item['text']:
                formatted.append(item)

        return formatted

    def _apply_content_to_placeholder(self, placeholder, items: List[dict], slide_type: str):
        if not placeholder or not items:
            return

        tf = placeholder.text_frame
        tf.clear()
        tf.word_wrap = True

        for i, item in enumerate(items):
            if i == 0:
                p = tf.paragraphs[0]
            else:
                p = tf.add_paragraph()

            p.text = item['text']
            p.level = item.get('level', 0)

            if p.runs:
                run = p.runs[0]
            else:
                run = p.add_run()
                run.text = item['text']

            run.font.size = item.get('font_size', self.font_sizes['body'])
            run.font.color.rgb = RGBColor(0, 0, 0)
            if item.get('bold', False):
                run.font.bold = True
            if not item.get('is_bullet', False):
                self._disable_bullet(p)

    def _add_table(self, slide, table_data: Dict, top_inches: float):
        headers = table_data.get("headers") or []
        rows = table_data.get("rows") or []
        col_count = max(len(headers), max((len(row) for row in rows), default=0), 1)
        row_count = (1 if headers else 0) + max(len(rows), 1)
        left = Inches(0.6)
        top = Inches(top_inches)
        width = self.prs.slide_width - Inches(1.2)
        height = min(Inches(0.42) * row_count, self.prs.slide_height - top - Inches(0.4))
        table = slide.shapes.add_table(row_count, col_count, left, top, width, height).table
        style = self.table_styles['academic']

        def paint(cell, text, header=False, even=False):
            cell.text = text
            fill = style['header_bg'] if header else (style['row_bg_even'] if even else style['row_bg_odd'])
            cell.fill.solid()
            cell.fill.fore_color.rgb = fill
            for paragraph in cell.text_frame.paragraphs:
                for run in paragraph.runs:
                    run.font.size = self.font_sizes['table_header'] if header else self.font_sizes['table_cell']
                    run.font.bold = header
                    run.font.color.rgb = style['header_font'] if header else style['cell_font']
                    run.font.name = 'Arial'

        start = 0
        if headers:
            for col in range(col_count):
                paint(table.cell(0, col), headers[col] if col < len(headers) else "", header=True)
            start = 1
        for row_idx, row in enumerate(rows):
            for col in range(col_count):
                paint(
                    table.cell(start + row_idx, col),
                    row[col] if col < len(row) else "",
                    even=(row_idx % 2 == 0),
                )

    def _disable_bullet(self, paragraph):
        """Turn off the layout's default bullet for non-list paragraphs."""
        pPr = paragraph._p.get_or_add_pPr()
        for child in list(pPr):
            if child.tag.endswith(('buFont', 'buChar', 'buAutoNum', 'buBlip', 'buNone')):
                pPr.remove(child)
        pPr.append(pPr.makeelement(qn('a:buNone'), {}))

    def _find_body_placeholder(self, slide):
        for shape in slide.placeholders:
            if shape.placeholder_format.idx == 1:
                return shape
        return None

    def create_slide(self, markdown_content: str, is_first: bool = False):
        lines = markdown_content.strip().split('\n')

        title = None
        content_start = 0

        for i, line in enumerate(lines):
            if line.startswith('#'):
                title = self._clean_title(line)
                content_start = i + 1
                break

        if not title:
            return None

        content = '\n'.join(lines[content_start:])
        lecture_notes = []
        if not is_first:
            content, lecture_notes = split_lecture_slide(content)
        slide_type = self._detect_slide_type(title, content, is_first)
        layout = self._get_layout(slide_type)
        slide = self.prs.slides.add_slide(layout)

        if slide.shapes.title:
            slide.shapes.title.text = title
            tf = slide.shapes.title.text_frame
            for para in tf.paragraphs:
                if slide_type == 'title':
                    para.font.size = self.font_sizes['title_main']
                elif slide_type == 'section':
                    para.font.size = self.font_sizes['section_title']
                else:
                    para.font.size = self.font_sizes['slide_title']
                para.font.bold = True

        if slide_type == 'title':
            subtitle, _content_start_new = self._extract_subtitle(lines, content_start)
            if subtitle:
                for shape in slide.placeholders:
                    if shape.placeholder_format.idx == 1:
                        shape.text = subtitle
                        for para in shape.text_frame.paragraphs:
                            para.font.size = self.font_sizes['title_subtitle']
                        break
            return slide

        if slide_type == 'section':
            return slide

        formatted_items = self._format_content_for_type(content, slide_type)
        _text_lines, tables = self._extract_tables(content.split('\n'))

        body_placeholder = self._find_body_placeholder(slide)
        if body_placeholder and formatted_items:
            self._apply_content_to_placeholder(body_placeholder, formatted_items, slide_type)
        elif formatted_items:
            textbox = slide.shapes.add_textbox(
                Inches(0.6), Inches(1.6), self.prs.slide_width - Inches(1.2), Inches(2.2)
            )
            self._apply_content_to_placeholder(textbox, formatted_items, slide_type)

        if tables:
            # Keep the body placeholder transform intact. Resizing only the
            # height writes cx=0 and hides the text in LibreOffice/PowerPoint.
            top = 4.6 if formatted_items else 1.8
            self._add_table(slide, tables[0], top)

        notes_lines = []
        capture_notes = False
        for line in lines[content_start:]:
            stripped = line.strip()
            if stripped.lower().startswith('notes:'):
                capture_notes = True
                remainder = stripped.split(':', 1)[-1].strip()
                if remainder:
                    notes_lines.append(remainder)
                continue
            if capture_notes:
                if stripped.startswith('#'):
                    break
                if stripped:
                    notes_lines.append(stripped.lstrip('- ').strip())
        if lecture_notes:
            notes_lines.extend(lecture_notes)
        if notes_lines:
            slide.notes_slide.notes_text_frame.text = "\n".join(notes_lines)

        return slide

    def _chunk_starts_with_heading(self, chunk: str) -> bool:
        for line in chunk.splitlines():
            stripped = line.strip()
            if stripped:
                return stripped.startswith('#')
        return False

    def _split_into_slides(self, content: str) -> List[str]:
        lines = content.split('\n')
        # Only treat a standalone --- line as a slide break. Markdown tables
        # also contain --- in the separator row and must not be split.
        # A single trailing --- is common in lecture notes and is not a deck
        # structure; require at least two separators before preferring ---.
        dash_breaks = sum(1 for line in lines if line.strip() == '---')
        if dash_breaks >= 2:
            slides = []
            current = []
            for line in lines:
                if line.strip() == '---':
                    chunk = '\n'.join(current).strip()
                    if chunk:
                        slides.append(chunk)
                    current = []
                else:
                    current.append(line)
            chunk = '\n'.join(current).strip()
            if chunk:
                slides.append(chunk)
            heading_slides = self._split_by_headings(content)
            # Dense --- decks (BP / Marp-style) keep --- as the slide boundary.
            # Sparse --- rules in lecture notes are usually appendix separators.
            if len(slides) >= 5:
                return slides
            if (
                len(slides) > 1
                and all(self._chunk_starts_with_heading(chunk) for chunk in slides)
                and len(slides) >= len(heading_slides)
            ):
                return slides

        return self._split_by_headings(content)

    def _split_by_headings(self, content: str) -> List[str]:
        slides = []
        current_slide = []
        lines = content.split('\n')

        h2_count = sum(1 for line in lines if line.startswith('## '))
        h3_count = sum(1 for line in lines if line.startswith('### '))
        section_pattern = '### ' if h3_count > h2_count else '## '

        for line in lines:
            if line.startswith(section_pattern) or (line.startswith('# ') and not line.startswith('## ')):
                if current_slide:
                    slides.append('\n'.join(current_slide))
                current_slide = [line]
            else:
                current_slide.append(line)

        if current_slide:
            slides.append('\n'.join(current_slide))

        return slides

    def process_markdown_file(self, markdown_path: str, output_path: str):
        with open(markdown_path, 'r', encoding='utf-8') as f:
            content = f.read()

        slides_content = self._split_into_slides(normalize_lecture_outline(content))

        is_first = True
        for slide_content in slides_content:
            if slide_content.strip():
                self.create_slide(slide_content.strip(), is_first=is_first)
                is_first = False

        output_dir = os.path.dirname(output_path)
        if output_dir:
            os.makedirs(output_dir, exist_ok=True)
        self.prs.save(output_path)

    def apply_theme(self, theme_name: str):
        """Apply a predefined theme to the presentation."""
        theme_settings = {
            'modern': {
                'background_color': 'FFFFFF',
                'title_font': 'Arial',
                'body_font': 'Arial',
                'accent_color': '4472C4'
            },
            'classic': {
                'background_color': 'F2F2F2',
                'title_font': 'Times New Roman',
                'body_font': 'Calibri',
                'accent_color': '8B0000'
            }
        }

        if theme_name in theme_settings:
            theme = theme_settings[theme_name]
            for layout in self.prs.slide_layouts:
                for shape in layout.shapes:
                    if shape.has_text_frame:
                        for para in shape.text_frame.paragraphs:
                            for run in para.runs:
                                if 'title' in layout.name.lower():
                                    run.font.name = theme['title_font']
                                else:
                                    run.font.name = theme['body_font']
