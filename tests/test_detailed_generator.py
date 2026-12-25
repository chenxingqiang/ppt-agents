from pathlib import Path

from pptx import Presentation

from src.md_reader import MarkdownReader
from src.ppt_gen import DetailedPPTGenerator
from src.ppt_template_reader import PPTTemplateReader


FIXTURE = Path(__file__).parent / "fixtures" / "sample_deck.md"


def _all_text(prs):
    chunks = []
    for slide in prs.slides:
        for shape in slide.shapes:
            if shape.has_text_frame:
                chunks.append(shape.text_frame.text)
            if shape.has_table:
                for row in shape.table.rows:
                    chunks.append(" | ".join(cell.text for cell in row.cells))
    return "\n".join(chunks)


def test_detailed_mode_works_with_default_template(tmp_path):
    template = tmp_path / "default.pptx"
    Presentation().save(str(template))
    output_dir = tmp_path / "out"

    reader = PPTTemplateReader(str(template))
    markdown_reader = MarkdownReader(str(FIXTURE))
    generator = DetailedPPTGenerator(reader, markdown_reader, str(output_dir))
    output_path = generator.generate_ppt()

    assert Path(output_path).exists()
    prs = Presentation(output_path)
    assert len(prs.slides) >= 4
    blob = _all_text(prs)
    assert "Sample Deck" in blob
    assert "Goals" in blob
    assert "Metric" in blob
    assert "Presentation Title" not in blob
    assert "Section Title" not in blob


def test_detailed_mode_strips_template_sample_slides(tmp_path):
    template = tmp_path / "with_samples.pptx"
    sample = Presentation()
    slide = sample.slides.add_slide(sample.slide_layouts[0])
    slide.shapes.title.text = "Presentation Title"
    sample.save(str(template))

    output_dir = tmp_path / "out"
    reader = PPTTemplateReader(str(template))
    markdown_reader = MarkdownReader(str(FIXTURE))
    output_path = DetailedPPTGenerator(reader, markdown_reader, str(output_dir)).generate_ppt()
    blob = _all_text(Presentation(output_path))
    assert "Presentation Title" not in blob
    assert "Sample Deck" in blob


def test_template_reader_classifies_title_and_content_as_content(tmp_path):
    template = tmp_path / "default.pptx"
    Presentation().save(str(template))
    reader = PPTTemplateReader(str(template))

    content_names = [layout.name.lower() for layout in reader.template_slides["content"]]
    title_names = [layout.name.lower() for layout in reader.template_slides["title"]]
    assert any("title and content" == name or name.endswith("content") for name in content_names)
    assert all("title and content" != name for name in title_names)
    assert reader.template_slides["toc"], "toc slides must fall back to a usable content layout"
