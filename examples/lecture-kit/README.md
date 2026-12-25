# Lecture Kit demo

Minimal product loop: one lecture Markdown file → editable deck + instructor handout + quality report.

## Run

From repository root:

```bash
source .venv/bin/activate   # if you use a venv
./examples/lecture-kit/run-demo.sh
```

## Expected artifacts

Under `output/lecture-kit-demo/`:

| File | Purpose |
|------|---------|
| `1-handout.md` | Teaching script: slide bullets + speaker notes |
| `*1.pptx` | Editable PowerPoint deck |
| `1-kit-report.json` | Metrics: notes coverage, title parity, warnings |

Open the handout and pptx side-by-side; notes in the handout should match PowerPoint speaker notes for the same slide titles.