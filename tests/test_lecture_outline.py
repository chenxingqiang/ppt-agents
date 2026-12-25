from pathlib import Path

from pptx import Presentation

from src.md_reader import MarkdownReader
from src.ppt_gen import DetailedPPTGenerator
from src.ppt_generator import PPTGenerator
from src.ppt_template_reader import PPTTemplateReader


FIXTURE = Path(__file__).parent / "fixtures" / "lecture_outline.md"
REPO_LECTURE = Path(__file__).resolve().parents[1] / "llm-lecture-md" / "1.md"


def _slide_blob(slide):
    texts = []
    for shape in slide.shapes:
        if shape.has_text_frame and shape.text_frame.text.strip():
            texts.append(shape.text_frame.text.strip())
    return "\n".join(texts)


def test_simple_mode_uses_lecture_h1_as_title_slide(tmp_path):
    output = tmp_path / "lecture.pptx"
    PPTGenerator().process_markdown_file(str(FIXTURE), str(output))
    prs = Presentation(str(output))
    slides = list(prs.slides)

    first = slides[0]
    assert first.slide_layout.name == "Title Slide"
    blob = _slide_blob(first)
    assert "Heterogeneous Graph Transformer" in blob
    assert "第三阶段:大模型进阶" in blob
    assert "大模型算法工程入门与进阶课程" not in blob

    titles = [slide.shapes.title.text for slide in slides if slide.shapes.title]
    assert "标题页" not in titles
    assert "目录页" in titles
    assert "异构图的基本概念" in titles


def test_simple_mode_repo_lecture_starts_with_topic_title(tmp_path):
    output = tmp_path / "lecture1.pptx"
    PPTGenerator().process_markdown_file(str(REPO_LECTURE), str(output))
    prs = Presentation(str(output))
    first = list(prs.slides)[0]
    assert first.slide_layout.name == "Title Slide"
    assert "Heterogeneous Graph Transformer" in _slide_blob(first)


def test_detailed_mode_lecture_title_and_toc(tmp_path):
    template = tmp_path / "default.pptx"
    Presentation().save(str(template))
    reader = PPTTemplateReader(str(template))
    markdown_reader = MarkdownReader(str(FIXTURE))
    output_path = DetailedPPTGenerator(reader, markdown_reader, str(tmp_path / "out")).generate_ppt()

    prs = Presentation(output_path)
    slides = list(prs.slides)
    assert "Heterogeneous Graph Transformer" in _slide_blob(slides[0])
    assert "第三阶段:大模型进阶" in _slide_blob(slides[0])

    toc_blob = _slide_blob(slides[1])
    assert "目录" in toc_blob
    assert "2. 2." not in toc_blob
    assert "异构图的基本概念" in toc_blob
    assert "标题页" not in toc_blob
    assert "1. Heterogeneous Graph Transformer" not in toc_blob


def test_course_deck_title_slide_is_unchanged(tmp_path):
    output = tmp_path / "course.pptx"
    PPTGenerator().process_markdown_file("llm-course-md/PPT1.md", str(output))
    prs = Presentation(str(output))
    first = list(prs.slides)[0]
    assert first.slide_layout.name == "Title Slide"
    assert "从人工智能到大模型" in _slide_blob(first)
