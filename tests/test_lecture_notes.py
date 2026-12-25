from pathlib import Path

from pptx import Presentation

from src.ppt_generator import PPTGenerator


FIXTURE = Path(__file__).parent / "fixtures" / "lecture_notes.md"
REPO_LECTURE = Path(__file__).resolve().parents[1] / "llm-lecture-md" / "1.md"


def _body_and_notes(slide):
    body = []
    for shape in slide.shapes:
        if shape.has_text_frame and shape != slide.shapes.title:
            text = shape.text_frame.text.strip()
            if text:
                body.append(text)
    notes = ""
    if slide.has_notes_slide:
        notes = slide.notes_slide.notes_text_frame.text
    return "\n".join(body), notes


def test_lecture_content_slide_keeps_viewpoints_and_moves_meta_to_notes(tmp_path):
    output = tmp_path / "lecture_notes.pptx"
    PPTGenerator().process_markdown_file(str(FIXTURE), str(output))
    prs = Presentation(str(output))
    content_slide = None
    for slide in prs.slides:
        title = slide.shapes.title.text if slide.shapes.title else ""
        if "异构图的基本概念" in title:
            content_slide = slide
            break
    assert content_slide is not None
    body, notes = _body_and_notes(content_slide)
    assert "异构图包含多种类型的节点和边" in body
    assert "适用于知识图谱和社交网络" in body
    assert "主要内容简述" not in body
    assert "重要参考文献" not in body
    assert "图1" not in body
    assert "Mining Heterogeneous Information Networks" in notes
    assert "图1" in notes


def test_repo_lecture_content_slide_is_presentable(tmp_path):
    output = tmp_path / "lecture1.pptx"
    PPTGenerator().process_markdown_file(str(REPO_LECTURE), str(output))
    prs = Presentation(str(output))
    slide = list(prs.slides)[2]
    body, notes = _body_and_notes(slide)
    assert "异构图包含多种类型的节点和边" in body
    assert "主要内容简述" not in body
    assert "Sun, Y." in notes


def test_course_deck_body_is_unchanged(tmp_path):
    output = tmp_path / "course.pptx"
    PPTGenerator().process_markdown_file("llm-course-md/PPT1.md", str(output))
    prs = Presentation(str(output))
    blob = "\n".join(
        shape.text_frame.text
        for slide in prs.slides
        for shape in slide.shapes
        if shape.has_text_frame
    )
    assert "20世纪50年代的早期探索" in blob
