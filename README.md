# PPT Agents

A Python tool that converts Markdown files into editable PowerPoint (`.pptx`) decks.

The current implementation is a deterministic Markdown-to-PPTX generator. It does not call an LLM or run an agent loop.

## What works today

- Convert a Markdown file or a directory of Markdown files into `.pptx`
- Split slides by standalone `---` lines or by `#` / `##` / `###` headings
- Render titles, subtitles, bullets, numbered lists, and native tables
- Keep speaker notes when a slide contains a `Notes:` block
- Generate with built-in 16:9 layouts, or reuse layouts from a `.pptx` template
- Batch-process lecture notes, course outlines, and business-plan Markdown already in this repo
- Rewrite lecture outlines so the topic `#` heading becomes the title slide, with the stage name as subtitle
- Keep lecture talking points on the slide and move briefs, references, and figure captions into speaker notes
- Export instructor handouts that keep slide talking points and speaker notes in one Markdown file
- Build a **Lecture Kit** in one command: editable deck + handout + quality report (`python main.py kit`)

## Installation

```bash
git clone https://github.com/chenxingqiang/ppt-agents.git
cd ppt-agents
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

## Quick start

```bash
python main.py check
python main.py generate -i examples/quickstart.md -o output
python main.py handout -i llm-lecture-md/1.md -o output/handouts
python main.py kit -i llm-lecture-md/1.md -o output/lecture-kit-demo
./examples/lecture-kit/run-demo.sh
```

The generate command writes an editable deck to `output/`. The handout command writes a Markdown teaching script with slide points and speaker notes.

### Generate from the bundled corpora

```bash
python main.py generate -i llm-course-md -o llm-course-ppt
python main.py generate -i llm-lecture-md -o llm-lecture-ppt
python main.py generate -i iechor-bp-md -o iechor-bp-ppt
```

`llm-lecture-md/326.md` through `llm-lecture-md/350.md` are empty placeholders. The CLI reports those files as failures and continues with the rest.

### Detailed mode

```bash
python main.py generate -i llm-course-md -o llm-course-ppt --mode detailed
```

Detailed mode builds a title slide, a table of contents, a section slide, and one content slide per parsed block. It needs a template file with slide layouts. If the default template path is missing, the CLI creates a blank 16:9 template automatically.

### Custom templates

```bash
python main.py generate -i examples -o output --template /path/to/company.pptx
```

Templates do not need layouts named `toc` or `closing`. Missing categories fall back to the closest available title, section, or content layout. Sample slides inside the template file are removed before generation; layouts and masters are kept.

### Theme preview files

```bash
python main.py template --theme modern
python main.py template --all
```

These commands write preview `.pptx` files. They are optional. Generation itself uses slide layouts, not the preview slides.

## CLI

```
usage: ppt-agents [-h] {generate,handout,kit,template,check} ...
```

| Command | Purpose |
|---------|---------|
| `generate` | Convert a Markdown file or directory to PPTX |
| `handout` | Export slide talking points and speaker notes as Markdown |
| `kit` | One-shot Lecture Kit: PPTX + handout + `*-kit-report.json` |
| `template` | Write theme preview PPTX files |
| `check` | Verify runtime dependencies |

### Generate options

| Option | Description |
|--------|-------------|
| `-i, --input` | Input Markdown file or directory |
| `-o, --output` | Output directory for PPTX files |
| `-t, --template` | Optional template path |
| `-m, --mode` | `simple` (default) or `detailed` |
| `-c, --clean` | Delete existing PPTX files in the output directory first |
| `-j, --jobs` | Parallel workers for directory batch generation (default `1`) |
| `--collapse-sections` | Detailed mode only: merge blocks inside each section |

### Handout options

| Option | Description |
|--------|-------------|
| `-i, --input` | Input Markdown file or directory |
| `-o, --output` | Output directory for handout Markdown |
| `-c, --clean` | Delete existing handout files in the output directory first |

## Markdown conventions

- `#` title, `##` / `###` section headings
- `-` / `*` bullets and `1.` numbered lists
- Pipe tables
- Standalone `---` slide breaks
- `Notes:` blocks become speaker notes

A single trailing `---` in lecture notes is treated as a horizontal rule, not as a slide deck delimiter.

## Programmatic usage

```python
from src.ppt_generator import PPTGenerator
from src.slide_compiler import compile_markdown_file, render_handout

generator = PPTGenerator()  # built-in 16:9 layouts
generator.process_markdown_file("examples/quickstart.md", "output/quickstart.pptx")

slides = compile_markdown_file("llm-lecture-md/1.md")
handout = render_handout(slides, source_name="1.md")
```

## Tests

```bash
pip install -r requirements-dev.txt
pytest -q
```

## Project structure

```
ppt-agents/
├── src/                 # parser, slide compiler, generators, template helpers
├── examples/            # runnable Markdown example
├── tests/               # unit and CLI tests
├── llm-lecture-md/      # lecture Markdown corpus
├── llm-course-md/       # course Markdown corpus
├── iechor-bp-md/        # business-plan Markdown corpus
├── main.py              # CLI
└── requirements.txt
```

## Known limits

- Images, charts, and freeform visual layouts are not generated yet
- `LayoutAnalyzer` is present in `src/` but is not on the generation path
- Theme preview files do not restyle generated decks
- Handout export uses the simple-mode slide compiler; detailed mode still builds its own slide sequence
- Output quality still depends on how consistently the source Markdown is structured

## License

MIT. See [LICENSE](LICENSE).
