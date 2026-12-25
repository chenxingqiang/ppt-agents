# Scaling Opportunity Review

Date: 2026-12-25  
Base: `main` after PR #2 and PR #3.

## Current ceiling

The converter can turn the in-repo Markdown into editable PPTX files. The unique asset is the lecture corpus: 325 non-empty outlines. Before this experiment, 4375 of 5186 lecture slides still showed outline labels such as `主要内容简述` and `主要观点`, and none of those slides had speaker notes.

The repository contains no image files. Figure references are captions only.

## Seven dimensions

| Dimension | 10× opportunity | 100× opportunity | Evidence now |
|-----------|-----------------|------------------|--------------|
| Technical scale | Batch the 325 lecture files in about 20 seconds | Parallel generation | File count is not the bottleneck |
| Capability scale | Turn outline labels into teachable slides and notes | LLM rewrite of thin bullets | 324/325 lecture files use the outline schema |
| Architecture scale | One parser for simple and detailed modes | Installable library API | Two generators still diverge |
| User scale | `pip install` and single-file input | Hosted conversion | Users must clone the repo |
| Ecosystem scale | Pandoc/Marp-compatible notes and slide breaks | Become a lecture-outline adapter | Generic converters already exist |
| Research value | Publish the outline-to-notes transformation and corpus stats | A labeled lecture-outline benchmark | Corpus is structured but unpublished as a dataset |
| Commercial value | Instructor tooling for existing outlines | Paid rewrite/service | No external demand evidence |

## Three directions

1. Lecture slide cleanup: move outline metadata into notes. Highest feasibility and corpus-specific value.
2. Installable CLI: lowers first-use cost, but does not improve the unique lecture asset.
3. Detailed-mode collapse: lecture 1 is 14 slides in simple mode and 65 in detailed mode.

## Experiment

Implement direction 1 without an LLM.

Success criteria:

- Lecture slides still contain the viewpoint bullets
- Outline labels leave the slide body
- References and figure captions appear in speaker notes
- Course decks stay unchanged

## Result

| Metric | Before | After |
|--------|--------|-------|
| Lecture slides with outline labels | 4375 / 5186 | 1 / 5186 |
| Lecture slides with speaker notes | 0 / 5186 | 4375 / 5186 |
| Course slides with speaker notes | 0 / 288 | 0 / 288 |

The remaining labeled slide is `llm-lecture-md/239.md`, where a wrapped citation line runs into `主要观点:`.

Continue the deterministic cleanup. Do not start an LLM rewrite until the remaining label edge cases are closed and a human review of slide thinness is done.
