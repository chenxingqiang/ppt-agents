from pathlib import Path

from pptx import Presentation
from pptx.enum.shapes import MSO_SHAPE_TYPE

from src.ppt_generator import PPTGenerator


FIXTURE = Path(__file__).parent / "fixtures" / "sample_deck.md"


def _slide_texts(slide):
    texts = []
    for shape in slide.shapes:
        if shape.has_text_frame:
            text = shape.text_frame.text.strip()
            if text:
                texts.append(text)
        if shape.has_table:
            table = shape.table
            for row in table.rows:
                texts.append(" | ".join(cell.text.strip() for cell in row.cells))
    return texts


def test_generator_imports_and_builds_widescreen_deck(tmp_path):
    output = tmp_path / "sample.pptx"
    generator = PPTGenerator()
    generator.process_markdown_file(str(FIXTURE), str(output))

    assert output.exists() and output.stat().st_size > 0
    prs = Presentation(str(output))
    assert len(prs.slides) >= 5
    assert round(prs.slide_width.inches, 2) == 13.33
    assert round(prs.slide_height.inches, 2) == 7.5


def test_generator_uses_standard_layouts_and_keeps_body_text(tmp_path):
    output = tmp_path / "sample.pptx"
    PPTGenerator().process_markdown_file(str(FIXTURE), str(output))
    prs = Presentation(str(output))

    title_slide = prs.slides[0]
    assert title_slide.slide_layout.name in {"Title Slide", "Title Only"}
    title_blob = " ".join(_slide_texts(title_slide))
    assert "Sample Deck" in title_blob

    agenda = prs.slides[1]
    assert agenda.slide_layout.name == "Title and Content"
    agenda_blob = " ".join(_slide_texts(agenda))
    assert "Agenda" in agenda_blob
    assert "Goals" in agenda_blob
    assert "Results" in agenda_blob


def test_generator_renders_native_tables(tmp_path):
    output = tmp_path / "sample.pptx"
    PPTGenerator().process_markdown_file(str(FIXTURE), str(output))
    prs = Presentation(str(output))

    table_slide = None
    for slide in prs.slides:
        blob = " ".join(_slide_texts(slide))
        if "Results" in blob and "Metric" in blob:
            table_slide = slide
            break
    assert table_slide is not None
    assert any(shape.shape_type == MSO_SHAPE_TYPE.TABLE or shape.has_table for shape in table_slide.shapes)

    tables = [shape.table for shape in table_slide.shapes if shape.has_table]
    assert tables
    table = tables[0]
    assert table.cell(0, 0).text == "Metric"
    assert table.cell(1, 0).text == "Success"
    assert table.cell(1, 1).text == "100"
    body_shapes = [
        shape for shape in table_slide.shapes
        if shape.has_text_frame and shape != table_slide.shapes.title
    ]
    assert body_shapes
    assert all(shape.width > 0 for shape in body_shapes)


def test_summary_slide_keeps_content(tmp_path):
    output = tmp_path / "sample.pptx"
    PPTGenerator().process_markdown_file(str(FIXTURE), str(output))
    prs = Presentation(str(output))
    last_blob = " ".join(_slide_texts(prs.slides[-1]))
    assert "Summary" in last_blob
    assert "closing content" in last_blob


def test_table_separator_is_not_treated_as_slide_break(tmp_path):
    markdown_path = tmp_path / "table_break.md"
    markdown_path.write_text(
        "# Title\n\n---\n\n## Metrics\n\n| Name | Score |\n|------|-------|\n| Alpha | 9 |\n",
        encoding="utf-8",
    )
    output = tmp_path / "table_break.pptx"
    PPTGenerator().process_markdown_file(str(markdown_path), str(output))
    prs = Presentation(str(output))
    assert len(prs.slides) == 2
    assert any(shape.has_table for shape in prs.slides[1].shapes)


def test_horizontal_rules_around_appendix_do_not_collapse_heading_deck(tmp_path):
    markdown_path = tmp_path / "appendix.md"
    markdown_path.write_text(
        "# Topic\n\n## Agenda\n\n- One\n\n## Details\n\n- Two\n\n---\n\n### References\n\n1. Paper\n\n---\n\nClosing note.\n",
        encoding="utf-8",
    )
    output = tmp_path / "appendix.pptx"
    PPTGenerator().process_markdown_file(str(markdown_path), str(output))
    prs = Presentation(str(output))
    assert len(prs.slides) >= 3
    blob = " ".join(
        shape.text_frame.text
        for slide in prs.slides
        for shape in slide.shapes
        if shape.has_text_frame
    )
    assert "Agenda" in blob
    assert "Details" in blob
    assert "References" in blob


def test_single_trailing_rule_does_not_collapse_heading_deck(tmp_path):
    markdown_path = tmp_path / "lecture.md"
    markdown_path.write_text(
        "## Course\n\n# Topic\n\n## Agenda\n\n1. One\n2. Two\n\n## Details\n\n- Point\n\n---\n\nClosing note.\n",
        encoding="utf-8",
    )
    output = tmp_path / "lecture.pptx"
    PPTGenerator().process_markdown_file(str(markdown_path), str(output))
    prs = Presentation(str(output))
    slides = list(prs.slides)
    assert len(slides) >= 3
    assert slides[0].slide_layout.name == "Title Slide"
    blob = " ".join(
        shape.text_frame.text
        for slide in slides
        for shape in slide.shapes
        if shape.has_text_frame
    )
    assert "Topic" in blob
    assert "Agenda" in blob
    assert "Details" in blob


def test_notes_block_is_kept_out_of_slide_body(tmp_path):
    markdown_path = tmp_path / "notes.md"
    markdown_path.write_text(
        "# Title\n\n---\n\n## Body\n\n- Visible point\n\nNotes:\n- Hidden speaker note\n",
        encoding="utf-8",
    )
    output = tmp_path / "notes.pptx"
    PPTGenerator().process_markdown_file(str(markdown_path), str(output))
    prs = Presentation(str(output))
    body = " ".join(
        shape.text_frame.text
        for shape in prs.slides[1].shapes
        if shape.has_text_frame
    )
    notes = prs.slides[1].notes_slide.notes_text_frame.text
    assert "Visible point" in body
    assert "Hidden speaker note" not in body
    assert "Hidden speaker note" in notes


def test_custom_template_without_toc_layout(tmp_path):
    template = tmp_path / "custom.pptx"
    Presentation().save(str(template))
    output = tmp_path / "from_custom.pptx"

    PPTGenerator(str(template)).process_markdown_file(str(FIXTURE), str(output))
    prs = Presentation(str(output))
    assert len(prs.slides) >= 5
    assert "Sample Deck" in " ".join(_slide_texts(prs.slides[0]))
