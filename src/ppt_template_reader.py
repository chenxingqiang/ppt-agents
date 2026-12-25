from pptx import Presentation
from pptx.util import Pt, Inches
from pptx.dml.color import RGBColor


CONTENT_PLACEHOLDER_TYPES = {1, 2, 3, 7, 13, 14, 15}
REL_NS = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}"


class PPTTemplateReader:
    def __init__(self, template_path):
        self.prs = Presentation(template_path)
        self._clear_existing_slides()
        self.template_slides = self._categorize_slides()

    def _clear_existing_slides(self):
        """Drop sample slides from the template while keeping layouts."""
        slide_id_list = self.prs.slides._sldIdLst
        for slide_id in list(slide_id_list):
            rel_id = slide_id.get(f"{REL_NS}id") or getattr(slide_id, "rId", None)
            if rel_id:
                self.prs.part.drop_rel(rel_id)
            slide_id_list.remove(slide_id)

    def _layout_name(self, layout) -> str:
        return (layout.name or "").lower().strip()

    def _is_title_layout(self, name: str) -> bool:
        if "vertical" in name:
            return False
        return name in {"title slide", "title"} or (
            "title" in name and "content" not in name and "only" not in name
        )

    def _is_content_layout(self, name: str) -> bool:
        if "vertical" in name or "caption" in name:
            return False
        return name in {"title and content", "content"} or (
            "content" in name and "two" not in name
        )

    def _categorize_slides(self):
        categorized_slides = {
            "title": [],
            "toc": [],
            "content": [],
            "section": [],
            "closing": [],
        }
        layouts = list(self.prs.slide_layouts)
        for slide_layout in layouts:
            name = self._layout_name(slide_layout)
            if self._is_title_layout(name):
                categorized_slides["title"].append(slide_layout)
            elif "toc" in name or "table of contents" in name or "agenda" in name:
                categorized_slides["toc"].append(slide_layout)
            elif "section" in name:
                categorized_slides["section"].append(slide_layout)
            elif "closing" in name or name in {"end", "ending"}:
                categorized_slides["closing"].append(slide_layout)
            elif self._is_content_layout(name):
                categorized_slides["content"].append(slide_layout)

        if not categorized_slides["content"]:
            categorized_slides["content"] = [
                layout for layout in layouts if "title and content" in self._layout_name(layout)
            ] or layouts[:1]
        if not categorized_slides["title"]:
            categorized_slides["title"] = layouts[:1]
        if not categorized_slides["section"]:
            categorized_slides["section"] = categorized_slides["title"]
        if not categorized_slides["toc"]:
            categorized_slides["toc"] = categorized_slides["content"]
        if not categorized_slides["closing"]:
            categorized_slides["closing"] = (
                categorized_slides["section"] or categorized_slides["content"]
            )
        return categorized_slides

    def create_new_slide(self, category, title_text, content_text):
        if category not in self.template_slides:
            raise ValueError(f"No slides found for category '{category}'")

        slide_layout_list = self.template_slides[category]
        if not slide_layout_list:
            raise ValueError(f"No slides available for category '{category}'")

        slide_layout = slide_layout_list[0]
        slide = self.prs.slides.add_slide(slide_layout)

        # Set the title
        if slide.shapes.title:
            slide.shapes.title.text = title_text or ""

        # Find the content placeholder
        content_placeholder = None
        for shape in slide.placeholders:
            if shape.placeholder_format.idx == 0:
                continue
            if shape.placeholder_format.type in CONTENT_PLACEHOLDER_TYPES or shape.placeholder_format.idx == 1:
                content_placeholder = shape
                break

        if content_placeholder and content_text:
            self._set_content(content_placeholder, content_text)
        elif content_text:
            # If no placeholder found, create a new textbox
            left = Inches(0.6)
            top = Inches(1.8)
            width = self.prs.slide_width - Inches(1.2)
            height = self.prs.slide_height - Inches(2.4)
            textbox = slide.shapes.add_textbox(left, top, width, height)
            self._set_content(textbox, content_text)

        return slide

    def add_table_slide(self, title_text, table_data, notes_text=None):
        """Create a content slide that contains a native PowerPoint table."""
        slide = self.create_new_slide("content", title_text, "")
        headers = table_data.get("headers") or []
        rows = table_data.get("rows") or []
        col_count = max(len(headers), max((len(row) for row in rows), default=0), 1)
        row_count = (1 if headers else 0) + max(len(rows), 1)

        left = Inches(0.6)
        top = Inches(1.8)
        width = self.prs.slide_width - Inches(1.2)
        height = min(Inches(0.5) * row_count, self.prs.slide_height - Inches(2.4))
        table_shape = slide.shapes.add_table(row_count, col_count, left, top, width, height)
        table = table_shape.table

        def _write_cell(row_idx, col_idx, value, bold=False):
            cell = table.cell(row_idx, col_idx)
            cell.text = value
            for paragraph in cell.text_frame.paragraphs:
                for run in paragraph.runs:
                    run.font.size = Pt(14)
                    run.font.bold = bold
                    run.font.name = "Arial"

        start_row = 0
        if headers:
            for col_idx in range(col_count):
                _write_cell(0, col_idx, headers[col_idx] if col_idx < len(headers) else "", bold=True)
            start_row = 1
        for row_offset, row in enumerate(rows):
            for col_idx in range(col_count):
                _write_cell(
                    start_row + row_offset,
                    col_idx,
                    row[col_idx] if col_idx < len(row) else "",
                )
        if notes_text and slide.notes_slide:
            slide.notes_slide.notes_text_frame.text = notes_text
        return slide

    def _set_content(self, shape, content_text):
        text_frame = shape.text_frame
        text_frame.clear()
        text_frame.word_wrap = True

        # Split content into paragraphs
        paragraphs = content_text.split('\n')
        
        for para_text in paragraphs:
            if not para_text.strip():
                continue
                
            p = text_frame.add_paragraph()
            p.space_before = Pt(6)
            p.space_after = Pt(6)
            
            # Handle bullet points
            if para_text.startswith('•'):
                p.level = 1
                para_text = para_text[1:].strip()
            
            # Add the text with proper formatting
            run = p.add_run()
            run.text = para_text
            
            # Set font properties
            font = run.font
            font.name = 'Arial'
            font.size = Pt(18)
            
            # If text contains a URL, make it blue
            if 'http://' in para_text or 'https://' in para_text:
                font.color.rgb = RGBColor(0, 0, 255)

    def save_presentation(self, output_path):
        try:
            self.prs.save(output_path)
            return True
        except Exception as e:
            print(f"Error saving presentation: {e}")
            return False
