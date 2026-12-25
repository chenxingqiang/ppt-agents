# Technical Ceiling Review

Date: 2026-12-25  
Base: `main` after PR #5 (handout export and shared slide compiler).

## Industry benchmark (external)

| Tool | Editable native PPTX | Speaker notes | Lecture-outline schema | Batch scale |
|------|---------------------|---------------|-------------------------|-------------|
| **ppt-agents** (this repo) | Yes (`python-pptx` DrawingML) | Yes (notes pane + handout export) | Yes (325-file corpus) | Serial directory batch |
| **Marp CLI 4.1+** | Experimental (`--pptx-editable` via LibreOffice PDF import; lower fidelity, no presenter notes in editable mode) | Yes in raster PPTX | No (Marp/Marpit syntax) | `--parallel` batch |
| **md2pptx** | Yes (mature `python-pptx` path) | Yes | Generic Markdown headings | External shell loop |
| **Pandoc pptx** | Yes (native shapes with `-s`; limited layout set; template fragility) | Limited propagation from reference doc | No domain normalizer | External |

Sources: [Marp CLI `--pptx-editable`](https://github.com/marp-team/marp-cli/), [Marp experimental warning](https://github.com/marp-team/marp-cli/blob/7b82f120/src/converter.ts), [md2pptx](https://github.com/MartinPacker/md2pptx/), [Pandoc PowerPoint writer](https://pandoc.org/MANUAL.html#powerpoint-layout-choice), [Stack Overflow on Pandoc editable pptx](https://stackoverflow.com/questions/79153809/how-to-create-editable-powerpoint-from-markdown-preferably-using-pandoc).

**Positioning today:** ppt-agents already leads on **editable OOXML + lecture-outline normalization + handout export**. It does not lead on theme fidelity (Marp), ecosystem breadth (Pandoc), or md2pptx-level template metadata maturity.

## Fundamental limits in this codebase

| Layer | Limit | Evidence |
|-------|-------|----------|
| Architecture | Two generators (`slide_compiler` + `DetailedPPTGenerator` / `MarkdownReader`) | Simple/handout share IR; detailed still parses HTML sections separately |
| Parsing | No document AST; string/heuristic splitting + BeautifulSoup sections | Cannot losslessly round-trip arbitrary Markdown |
| Layout | `LayoutAnalyzer` not connected; no two-column renderer | `layout_analyzer.py` drops plain paragraphs |
| Visuals | No images/charts; corpus has captions only | No assets to validate |
| Throughput | Serial file loop in CLI | 325 lectures ~20s single-process on prior runs |
| Dependencies | `python-pptx` imperative API | Hard to inject raw OOXML like Pandoc filters |
| Dead code paths | `PPTTemplateGenerator`, unused `apply_theme` | Theme preview ≠ generated deck |

These are **structural** caps on “generic slide design system” ambition. They are **not** caps on “lecture outline → teachable deck + notes” if the IR stays narrow.

## Local optimization vs structural breakthrough

| Opportunity | Type | Expected gain | Cost |
|-------------|------|---------------|------|
| Fix `239.md` wrapped label | Local | 1 slide / corpus hygiene | Low |
| `pip install` packaging | Local | Lower adoption friction | Low |
| CI benchmark gate | Local | Regression safety | Low |
| **Parallel batch (`--jobs`)** | Structural (ops) | ~3–4× wall clock on 4 vCPU | Low (shipped prototype) |
| **Detailed section collapse (`--collapse-sections`)** | Structural (product) | ~43% fewer detailed slides on lecture `1.md` | Low (shipped prototype) |
| Unify detailed on `slide_compiler` | Structural (architecture) | One truth for titles/notes; enables all backends | Medium |
| LLM rewrite of thin bullets | Structural (quality) | Unknown; needs human eval | High; falsify first |
| Wire `LayoutAnalyzer` | Structural (layout) | Uncertain without renderers | High risk |
| Native OOXML template engine | Structural (visual) | Pandoc-level flexibility | Very high |

## Falsifiable hypotheses

### H1 — Parallel batch (throughput)

**Claim:** Directory generation with `--jobs=4` is ≥3× faster than serial on 50 lecture files without changing slide counts.

**Falsify if:** Speedup < 2× on the same machine, or any slide count differs between serial and parallel.

**Result (2026-12-25, this VM, 4 vCPU):**

| Metric | Serial | `--jobs=4` |
|--------|--------|------------|
| 50 lecture files | 4.161 s | 1.145 s |
| Speedup | — | **3.63×** |

**Verdict:** H1 **supported** on CPU-bound batch; not 10× until multi-machine sharding.

### H2 — Section collapse (detailed-mode density)

**Claim:** `--collapse-sections` reduces detailed deck length ≥35% on `llm-lecture-md/1.md` while keeping core viewpoint strings on slides.

**Falsify if:** Reduction < 20%, or any golden viewpoint string disappears from slide bodies.

**Result:**

| Mode | Slides |
|------|--------|
| Detailed baseline | 65 |
| Detailed + collapse | 37 |
| Reduction | **43%** (28 slides removed) |

Golden strings `异构图包含多种类型的节点和边` and `Heterogeneous Graph Transformer` remain in collapsed output (see `tests/test_ceiling_prototype.py`).

**Verdict:** H2 **supported** for density; not yet 3× because MarkdownReader still emits many structural sections.

### H3 — Unified IR (architecture)

**Claim:** Routing detailed mode through `slide_compiler` eliminates title/note drift between simple, handout, and detailed.

**Status:** **Not implemented.** Current drift risk remains in detailed-only paths.

**Next experiment:** Generate detailed via compile → render without changing slide count; measure diff rate across 10 corpus files.

## Prototype controls (baseline preserved)

| Feature | Baseline (default) | Prototype flag |
|---------|-------------------|----------------|
| Batch generation | Serial (`--jobs 1`) | `--jobs N` |
| Detailed density | One slide per content block | `--collapse-sections` |
| Simple/handout | Unchanged | — |

Examples:

```bash
# Throughput experiment (baseline: omit -j)
python main.py generate -i llm-lecture-md -o output --jobs 4

# Density experiment (baseline: omit --collapse-sections)
python main.py generate -i llm-lecture-md/1.md -o output \
  --mode detailed --collapse-sections
```

Reproduce numbers:

```bash
python scripts/benchmark_ceiling.py
```

## What would justify a 10× product jump

1. **Single IR → {pptx, handout, marp, pandoc}** with lecture schema as a filter pack (ecosystem play).
2. **Section-aware packing** across both modes with bullet budget + overflow slides (target 3× slide reduction corpus-wide).
3. **Optional LLM pass** only after deterministic compile, measured by instructor review on a 30-slide sample (not deployed by default).

Until H3 passes, treat Marp/Pandoc as export targets, not replacements for native lecture compilation.