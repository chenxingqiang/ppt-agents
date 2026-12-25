from pathlib import Path

from pptx import Presentation

from src.ppt_generator import PPTGenerator
from src.slide_compiler import compile_markdown, compile_markdown_file, render_handout


FIXTURE = Path(__file__).parent / "fixtures" / "lecture_notes.md"
SAMPLE = Path(__file__).parent / "fixtures" / "sample_deck.md"
REPO_LECTURE = Path(__file__).resolve().parents[1] / "llm-lecture-md" / "1.md"
AGENTISA = Path(__file__).resolve().parents[1] / "iechor-bp-md" / "AgentISA.md"
COURSE = Path(__file__).resolve().parents[1] / "llm-course-md" / "PPT1.md"


def test_compile_lecture_keeps_viewpoints_on_slide_and_notes_off_slide():
    slides = compile_markdown_file(str(FIXTURE))
    content = next(slide for slide in slides if "异构图的基本概念" in slide.title)
    assert "异构图包含多种类型的节点和边" in content.body
    assert "主要内容简述" not in content.body
    assert "重要参考文献" not in content.body
    assert "图1" not in content.body
    assert "Mining Heterogeneous Information Networks" in content.notes
    assert "图1" in content.notes
    assert "主要内容简述" in content.notes


def test_compile_agentisa_keeps_explicit_notes_blocks():
    slides = compile_markdown_file(str(AGENTISA))
    notes_blob = "\n".join(slide.notes for slide in slides)
    assert "Language Models are Few-Shot Learners" in notes_blob
    body_blob = "\n".join(slide.body for slide in slides)
    assert "Notes:" not in body_blob


def test_compile_titles_match_generated_pptx(tmp_path):
    output = tmp_path / "lecture1.pptx"
    PPTGenerator().process_markdown_file(str(REPO_LECTURE), str(output))
    prs = Presentation(str(output))
    pptx_titles = [slide.shapes.title.text for slide in prs.slides if slide.shapes.title]
    compiled_titles = [slide.title for slide in compile_markdown_file(str(REPO_LECTURE))]
    assert compiled_titles == pptx_titles


def test_handout_includes_slide_points_and_lecture_notes():
    handout = render_handout(compile_markdown_file(str(REPO_LECTURE)), source_name="1.md")
    assert "Heterogeneous Graph Transformer" in handout
    assert "异构图包含多种类型的节点和边" in handout
    assert "Sun, Y." in handout
    assert "主要内容简述" in handout
    # Outline labels belong in the notes section, not as slide-body headings.
    body_before_notes = handout.split("### 讲稿", 1)[0]
    assert "主要内容简述" not in body_before_notes
    assert "#### 异构图概念" in handout


def test_course_handout_keeps_references_with_slide_content():
    handout = render_handout(compile_markdown_file(str(COURSE)), source_name="PPT1.md")
    assert "20世纪50年代的早期探索" in handout
    assert "Russell, S., & Norvig, P." in handout


def test_agentisa_handout_includes_speaker_notes():
    handout = render_handout(compile_markdown_file(str(AGENTISA)), source_name="AgentISA.md")
    assert "Background & Motivation" in handout
    assert "Language Models are Few-Shot Learners" in handout
