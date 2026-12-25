# Product Wedge: Lecture Kit

Date: 2026-12-25  
Status: **MVP shipped in CLI** (`python main.py kit`)

## One-line pitch

Turn a **lecture-outline Markdown** file into an **editable PowerPoint deck**, an **instructor handout** (slide talking points + hidden notes in one Markdown file), and a **machine-readable quality report** — in one command.

## Minimal complete wedge (why this, not “generic md→pptx”)

| Criterion | Lecture Kit | Generic converters (Marp / Pandoc / md2pptx) |
|-----------|-------------|-----------------------------------------------|
| **Job-to-be-done** | Teach from outline: slides + spoken script + citations on notes | Author pretty slides from Marp/CSS or heading rules |
| **Core loop** | One MD → {pptx, handout.md, report.json} | One MD → pptx (notes optional / weaker for our schema) |
| **Evidence in repo** | 325 lectures, notes:text **2.47×** on bodies (measured compile) | N/A |
| **Delivery** | Open-source CLI today; hosted batch later | Already crowded |

We **do not** lead with LLM slide writing (high validation cost, commoditizing). We lead with **deterministic compilation of instructor knowledge** that is already trapped in outline Markdown.

## High-value users (ICP)

| Segment | Pain | Evidence strength | Uncertainty |
|---------|------|-------------------|-------------|
| **University instructors / lecturers** | Splitting outline → slides vs speaker notes; updating decks each term | **Medium**: faculty time on “developing new content” ~3.4 h/week in largest courseware course ([Tyton Time for Class 2025](https://4213961.fs1.hubspotusercontent-na1.net/hubfs/4213961/Publications/Time%20for%20Class/Tyton%20Partners_Time%20for%20Class%202025.pdf)); new-lecture prep often **9–17+ h** in one medical-faculty sample n=21 ([PMC8638641](https://pmc.ncbi.nlm.nih.gov/articles/PMC8638641/)) | Specialty / sample size; not slide-tool specific |
| **Teaching assistants** | Inconsistent formatting; retyping notes into PPTX | **Low** (inferred from workflow) | Needs interviews |
| **Corporate L&D (technical training)** | Same outline→deck+trainer guide | **Low** | Competes with Rise/Articulate; migration unclear |
| **Maintainers of this repo’s corpora** | Batch rebuild 325 decks + handouts | **High** (internal) | Not a market |

**Primary wedge ICP:** instructor or TA with **structured lecture-outline Markdown** (like `llm-lecture-md/`) who needs **editable pptx + printable/script handout**.

## Key scenarios

1. **New term refresh** — Edit MD, rerun kit, diff handout, tweak pptx (migration from manual PowerPoint).
2. **TA handoff** — Handout MD is the teaching script; pptx is classroom display.
3. **Batch rebuild** — Department template change → regenerate directory with `kit` or `generate --jobs`.
4. **Quality gate** — `kit-report.json` flags thin slides, missing notes, title drift before class.

## Alternatives and migration

| Alternative | Strength | Weakness vs Lecture Kit | Migration cost |
|-------------|----------|-------------------------|----------------|
| Manual PowerPoint | Full WYSIWYG | Notes/slides duplicate work; no single source | **High** sunk habit; **Low** if starting from MD |
| [md2pptx](https://github.com/MartinPacker/md2pptx) | Mature python-pptx, templates | No lecture-outline normalizer; no bundled handout+metrics | Retarget headings/metadata |
| [Pandoc pptx](https://pandoc.org/MANUAL.html#powerpoint-layout-choice) | Ecosystem | Template fragility; no domain schema | Rewrite MD to Pandoc divs |
| [Marp](https://github.com/marp-team/marp-cli/) | Themes, PDF/HTML | Editable pptx experimental; weak on our notes schema | Learn Marp; lose table-heavy lecture MD |
| LLM “slide generators” | Fast first draft | Factual drift; not deterministic | Prompt + review time |

**Migration cost for wedge user:** If they already have `llm-lecture-md`-style files → **hours** (install CLI, run kit). If only PowerPoint → **days–weeks** (reverse outline or rewrite MD).

## Paid motivation (hypotheses — not validated revenue)

| Motivation | Willingness signal | Evidence | Uncertainty |
|------------|-------------------|----------|-------------|
| Save prep time on updates | Medium | Pathology educators: median **2.5 h** to update one lecture ([2011 survey, n=114](https://discovery.researcher.life/article/preparation-time-for-preclinical-pathology-educational-activities-in-medical-schools-a-survey-of-pathology-educators/299dfac8f8503275a1254c59724d9e47)) | Our tool’s share of that time unknown |
| Compliance / accreditation (documented materials) | Medium in medical programs | Faculty adequacy models include prep time ([PMC8638641](https://pmc.ncbi.nlm.nih.gov/articles/PMC8638641/)) | Does handout export satisfy auditors? Unknown |
| Avoid LLM hallucination in teaching | Medium-high for determinism buyers | — | Niche size unknown |
| Institutional branding (templates) | Medium if IT mandates template | — | Sales cycle long |

**We have no pricing experiments yet.** Plausible packaging:

- **Free:** CLI, single-file kit, OSS corpus examples.
- **Paid (future):** Hosted batch + template packs + SSO — *hypothesis only*.

## Delivery cost

| Mode | Marginal cost | Notes |
|------|---------------|-------|
| OSS CLI (current) | ~0 infra; user CPU | Support burden on maintainer |
| CI batch for 325 files | ~seconds–minutes on 4 vCPU ([TECH_CEILING.md](./TECH_CEILING.md)) | Internal |
| Hosted SaaS | Compute + storage + support | **Not built**; cost model **uncertain** |

## Long-term moat (defensible if executed)

1. **Domain IR** — Lecture-outline normalization + notes extraction (hard to copy without corpus + tests).
2. **Parity guarantees** — Same compiler for pptx, handout, metrics (`kit-report.json` title parity).
3. **Corpus-as-test** — 325 files as regression assets (competitors rarely ship this).
4. **Optional LLM layer last** — Only after deterministic path trusted (aligns with instructor risk aversion).

**Not a moat today:** raw md→pptx (commodity), theme beauty (Marp wins).

## Market size (explicit uncertainty)

| Number | Source | What it is **not** |
|--------|--------|---------------------|
| ~**1.53M** faculty (US degree-granting, fall 2023) | [NCES Table 315.10](https://nces.ed.gov/programs/digest/d24/tables/dt24_315.10.asp) | **Not** addressable market; not all use lecture-outline MD |
| ~**1.39M** instructional staff (IPEDS fall 2023) | [NCES IPEDS table](https://nces.ed.gov/ipeds/search/viewtable?tableId=36736) | Overlaps faculty; global TAM not estimated here |

**Honest SAM for this wedge (assumption):** instructors who already maintain Markdown/Google-Docs outlines for STEM lectures — **unknown %** of 1.5M; could be **1–5%** (**speculative**) until funnel data exists.

**We do not claim revenue TAM.**

## Technical closed loop (shipped)

```bash
python main.py kit -i llm-lecture-md/1.md -o output/lecture-kit-demo
```

Outputs:

- `*-handout.md` — slide points + `### 讲稿` sections  
- `*.pptx` — editable deck (simple mode / shared compiler)  
- `*-kit-report.json` — metrics below  

### Validation metrics (product KPIs)

| Metric | Definition | Target for pilot (n≥5 users) | Current on `1.md` (machine) |
|--------|------------|------------------------------|-----------------------------|
| **Title parity** | IR titles ⊆ PPTX titles (`title_parity_ratio`) | ≥ **0.95** mean | Run kit locally |
| **Notes coverage** | Content slides with speaker notes | ≥ **0.85** on lecture corpus | **~0.84** corpus-wide (4375/5186 slides have notes; content-only ratio in report) |
| **Time to kit** | Wall clock one file | ≤ **30 s** on laptop | Sub-second compile + pptx |
| **Update time saved** | Self-reported vs manual pptx+notes | ≥ **30 min** per lecture update | **Unmeasured** — needs user study |
| **Would recommend** | Post-pilot survey | ≥ **4/5** | **Unmeasured** |

Report fields: `quality_score` (0–100 heuristic), `warnings` (drift, thin slides, missing notes).

## User validation plan (next 4–6 weeks)

1. **Recruit** 5 instructors/TAs with existing outline-style notes (not necessarily this repo format).
2. **Task** — Run kit on one real lecture; teach one session using handout + pptx; log edit time in PowerPoint.
3. **Instrument** — Collect `kit-report.json`; optional screen recording of first edit pass.
4. **Interview script (15 min)** — Prior workflow; trust in notes; would pay for hosted batch/templates; blockers.
5. **Success / kill criteria**
   - **Continue productizing** if ≥4/5 complete task without support and median update time drops ≥30 min vs baseline self-report.
   - **Pivot** if parity <0.9 or users abandon handout MD (format wrong for them).

## Runnable example

See [`examples/lecture-kit/README.md`](../examples/lecture-kit/README.md) and `run-demo.sh`.

## Roadmap after wedge

1. Template pack marketplace (institutional) — *revenue hypothesis*.
2. Hosted “sync folder → kit” — *ops cost TBD*.
3. Unify detailed mode on `slide_compiler` (H3 in TECH_CEILING) before upselling detailed kit.
4. DO **not** default-enable LLM rewrite until validation plan passes.