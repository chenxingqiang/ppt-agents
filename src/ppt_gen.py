"""
Core PPT generation module providing DetailedPPTGenerator for creating PowerPoint presentations.

This module exports:
- DetailedPPTGenerator: Main class for generating detailed PPT from markdown
- MarkdownReader: Re-exported from md_reader for convenience
- PPTTemplateReader: Re-exported from ppt_template_reader for convenience
"""

from pptx.enum.text import PP_ALIGN
from pptx.util import Pt, Inches
from pptx.dml.color import RGBColor
import re
import os
from datetime import datetime

# Re-export commonly used classes for convenience
from src.lecture_outline import split_lecture_slide, strip_leading_number
from src.md_reader import MarkdownReader
from src.ppt_template_reader import PPTTemplateReader

__all__ = ['DetailedPPTGenerator', 'MarkdownReader', 'PPTTemplateReader', 'remove_non_alphanumeric']


def remove_non_alphanumeric(s: str) -> str:
    """
    Remove non-alphanumeric characters from a string.
    Preserves Chinese characters, English letters, and digits.
    
    Args:
        s: Input string to filter
        
    Returns:
        Filtered string containing only Chinese, English, and numeric characters
    """
    filtered_string = re.sub(r"[^\u4e00-\u9fa5a-zA-Z0-9]", "", s)
    return filtered_string

class DetailedPPTGenerator:
    def __init__(self, template_reader, markdown_reader, output_dir, collapse_sections: bool = False):
        self.template_reader = template_reader
        self.markdown_reader = markdown_reader
        self.output_dir = output_dir
        self.collapse_sections = collapse_sections
        self.title = markdown_reader.get_title()
        self.subtitle = markdown_reader.get_subtitle()

    def _format_references(self, references):
        """Format references for slide notes."""
        if not references:
            return ""
        
        # Group references by section
        formatted_refs = []
        formatted_refs.append("参考文献：")
        formatted_refs.append("-" * 40)  # Add a separator line
        
        for ref in references:
            # Add some spacing for better readability
            formatted_refs.append("")  # Add blank line before each reference
            formatted_refs.append(ref)
        
        return "\n".join(formatted_refs)

    def _add_slide(self, category, title, content, notes=None, references=None):
        """Add a slide with content and references in notes."""
        slide = self.template_reader.create_new_slide(category, title, content)
        if slide.notes_slide:
            notes_text = []
            
            # Add content notes if any
            if notes:
                notes_text.extend(notes)
                notes_text.append("")  # Add a blank line after notes
            
            # Add references if any
            if references:
                notes_text.append(self._format_references(references))
            
            if notes_text:
                slide.notes_slide.notes_text_frame.text = "\n".join(notes_text)
        
        return slide

    def _format_table_for_slide(self, table_data):
        """Format table data into a string suitable for PPT."""
        lines = []
        
        # Add headers
        if table_data["headers"]:
            headers = " | ".join(table_data["headers"])
            lines.append(headers)
            lines.append("-" * len(headers))  # Add separator
        
        # Add rows
        for row in table_data["rows"]:
            lines.append(" | ".join(row))
        
        return "\n".join(lines)

    def _is_structural_section(self, section) -> bool:
        title = strip_leading_number(section.get("title", "")).strip().lower()
        if title in {"目录", "目录页", "contents", "agenda", "outline", "标题页", "title"}:
            return True
        if title == (self.title or "").strip().lower():
            return True
        return False

    def _partition_section_content(self, section):
        """Split section blocks into merged prose/lists, tables, and lecture notes."""
        body_parts = []
        lecture_notes = []
        tables = []
        for content_item in section.get("content", []):
            if content_item["type"] == "table":
                tables.append(content_item["data"])
            elif content_item["type"] == "list":
                list_content, notes = split_lecture_slide("\n".join(content_item["data"]))
                if list_content.strip():
                    body_parts.append(list_content.strip())
                lecture_notes.extend(notes)
            else:
                text_content, notes = split_lecture_slide(content_item["data"])
                if text_content.strip():
                    body_parts.append(text_content.strip())
                lecture_notes.extend(notes)
        merged_body = "\n\n".join(body_parts)
        return merged_body, lecture_notes, tables

    def _emit_section_slides(self, section):
        references = section.get("references", [])
        section_title = strip_leading_number(section["title"])
        merged_body, lecture_notes, tables = self._partition_section_content(section)

        if self.collapse_sections:
            if merged_body:
                notes = list(section.get("notes", [])) + lecture_notes
                self._add_slide(
                    "content",
                    section_title,
                    merged_body,
                    notes=notes,
                    references=references,
                )
            for table_data in tables:
                notes_text = None
                notes = list(section.get("notes", [])) + lecture_notes
                if notes or references:
                    notes_parts = list(notes) if notes else []
                    if references:
                        notes_parts.append(self._format_references(references))
                    notes_text = "\n".join(notes_parts)
                if hasattr(self.template_reader, "add_table_slide"):
                    self.template_reader.add_table_slide(
                        section_title,
                        table_data,
                        notes_text=notes_text,
                    )
                else:
                    table_content = self._format_table_for_slide(table_data)
                    self._add_slide(
                        "content",
                        section_title,
                        table_content,
                        notes=notes,
                        references=references,
                    )
            return

        for content_item in section["content"]:
            if content_item["type"] == "table":
                notes_text = None
                notes = section.get("notes", [])
                if notes or references:
                    notes_parts = list(notes) if notes else []
                    if references:
                        notes_parts.append(self._format_references(references))
                    notes_text = "\n".join(notes_parts)
                if hasattr(self.template_reader, "add_table_slide"):
                    self.template_reader.add_table_slide(
                        section["title"],
                        content_item["data"],
                        notes_text=notes_text,
                    )
                else:
                    table_content = self._format_table_for_slide(content_item["data"])
                    self._add_slide(
                        "content",
                        section["title"],
                        table_content,
                        notes=notes,
                        references=references,
                    )
            elif content_item["type"] == "list":
                list_content, item_notes = split_lecture_slide("\n".join(content_item["data"]))
                notes = list(section.get("notes", [])) + item_notes
                self._add_slide(
                    "content",
                    section["title"],
                    list_content,
                    notes=notes,
                    references=references,
                )
            else:
                text_content, item_notes = split_lecture_slide(content_item["data"])
                notes = list(section.get("notes", [])) + item_notes
                self._add_slide(
                    "content",
                    section["title"],
                    text_content,
                    notes=notes,
                    references=references,
                )

    def generate_ppt(self):
        # Title Slide
        self._add_slide("title", self.title, self.subtitle)

        # Get all sections
        sections = [
            section for section in self.markdown_reader.get_sections()
            if not self._is_structural_section(section)
        ]
        
        # Generate Table of Contents
        toc_content = "\n".join(
            [f"{i+1}. {strip_leading_number(section['title'])}"
             for i, section in enumerate(sections)]
        )
        self._add_slide("toc", "目录", toc_content)

        # Process each section
        for section in sections:
            # Add section title slide
            self._add_slide(
                "section",
                strip_leading_number(section["title"]),
                "",
                references=section.get("references", []),
            )

            self._emit_section_slides(section)

        # Save the presentation
        if not os.path.exists(self.output_dir):
            os.makedirs(self.output_dir)

        # Generate timestamp for versioning
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        
        # Create filename
        markdown_filename = os.path.basename(self.markdown_reader.markdown_path)
        markdown_name = os.path.splitext(markdown_filename)[0]
        sanitized_title = remove_non_alphanumeric(self.title)
        sanitized_markdown_name = remove_non_alphanumeric(markdown_name)
        filename = f"{timestamp}-{sanitized_markdown_name}-{sanitized_title}.pptx"
        
        output_path = os.path.join(self.output_dir, filename)
        self.template_reader.save_presentation(output_path)
        return output_path