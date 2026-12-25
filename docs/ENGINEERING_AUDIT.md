# Engineering Audit

Date: 2026-12-25  
Repository: `chenxingqiang/ppt-agents`  
Evidence: source inspection, CLI runs, and pytest on this revision.

## What the repository actually is

`ppt-agents` is a Markdown-to-PowerPoint converter plus three Markdown corpora:

- `llm-lecture-md/`: 350 lecture files, 325 non-empty
- `llm-course-md/`: 10 course outlines
- `iechor-bp-md/`: 3 business-plan / research decks

The GitHub description mentions AI agents. The code has no model client, prompt, or agent runtime.

## End-to-end path

1. `python main.py generate -i <md-dir> -o <ppt-dir>`
2. Each `.md` file is split into slide chunks
3. Simple mode: `PPTGenerator` writes titles, body text, tables, and notes
4. Detailed mode: `MarkdownReader` → `DetailedPPTGenerator` → `PPTTemplateReader`
5. Output is a native `.pptx` with editable text

## Baseline before this change

Verified on `main` (`07efaee`):

- `src/ppt_generator.py` failed to import: `IndentationError` at line 329
- Both CLI modes failed because `src/__init__.py` imported that module
- `templates/` was absent; `*.pptx` is gitignored
- Issue #1 (open since 2024-12-27): missing templates and custom templates could not generate decks
- No tests, no CI

## After this change

Measured locally with Python 3.12 and python-pptx 1.0.2:

| Corpus | Mode | Result |
|--------|------|--------|
| `examples/` | simple | 1/1 file, 5 slides |
| `llm-course-md/` | simple | 10/10 files, 288 slides |
| `iechor-bp-md/` | simple | 3/3 files, 78 slides |
| `llm-lecture-md/` | simple | 325/325 non-empty files, 5186 slides; 25 empty files reported as failures |
| `llm-course-md/` | detailed | 10/10 files |
| `iechor-bp-md/` | detailed | 3/3 files |

`pytest -q`: 24 passed.

Lecture outlines previously opened on the course header (`大模型算法工程入门与进阶课程`) and spent the first slides on empty stage/part headings. After outline normalization, all 325 non-empty lecture decks start with a Title Slide whose title is the topic `#` heading.

## Remaining gaps

- No image or chart placement; the lecture corpus contains figure captions, not image files
- Detailed mode still emits one slide per content block, so long files become long decks
- Theme preview generation and deck generation are separate code paths
- Lecture corpus quality is uneven; some notes are outlines rather than slide-ready copy
