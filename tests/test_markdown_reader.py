from pathlib import Path

from src.md_reader import MarkdownReader


FIXTURE = Path(__file__).parent / "fixtures" / "sample_deck.md"


def test_reader_extracts_title_and_ordered_lists(tmp_path):
    reader = MarkdownReader(str(FIXTURE))
    assert reader.get_title() == "Sample Deck"

    sections = reader.get_sections()
    titles = [section["title"] for section in sections]
    assert "Agenda" in titles

    agenda = next(section for section in sections if section["title"] == "Agenda")
    list_items = [item for item in agenda["content"] if item["type"] == "list"]
    assert list_items, "ordered lists must be preserved as list content"
    assert list_items[0]["data"][:3] == ["Goals", "Results", "Summary"]


def test_reader_parses_tables_without_leading_blank_line(tmp_path):
    markdown_path = tmp_path / "table.md"
    markdown_path.write_text(
        "# Table Deck\n\n## Metrics\n\nResults:\n| Name | Score |\n|------|-------|\n| Alpha | 9 |\n",
        encoding="utf-8",
    )

    reader = MarkdownReader(str(markdown_path))
    sections = reader.get_sections()
    metrics = next(section for section in sections if section["title"] == "Metrics")
    tables = [item for item in metrics["content"] if item["type"] == "table"]
    assert tables, "tables must be parsed even when the preceding line has no blank separator"
    assert tables[0]["data"]["headers"] == ["Name", "Score"]
    assert tables[0]["data"]["rows"] == [["Alpha", "9"]]


def test_reader_parses_repo_agentisa_tables():
    reader = MarkdownReader("iechor-bp-md/AgentISA.md")
    sections = reader.get_sections()
    tables = [item for section in sections for item in section["content"] if item["type"] == "table"]
    assert tables, "AgentISA sample contains markdown tables that the reader must extract"
    headers = tables[0]["data"]["headers"]
    assert "Limitation" in headers or "Requirement" in headers or "Metric" in headers
