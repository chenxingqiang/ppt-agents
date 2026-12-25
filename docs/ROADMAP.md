# Roadmap

This roadmap follows the current evidence: the converter now produces editable decks from the in-repo Markdown, and the next value is reliability plus a narrower product surface.

## Now

- Keep the Markdown → PPTX path green in CI
- Treat empty or slide-less outputs as failures
- Document actual capabilities, not aspirational agent features

## Next

1. Handle the remaining lecture slides whose outline labels are broken across lines
2. Collapse detailed-mode output so one section becomes one or two slides instead of one slide per paragraph
3. Point detailed mode at the shared slide compiler used by simple mode and handout export
4. Package the CLI (`pip install`) so users do not need to clone the repo
5. Add image embedding only after the corpus actually contains image files

## Later, only with evidence of demand

- Optional LLM rewrite of lecture outlines into slide copy
- Chart generation from tables
- Plugin layouts

Do not add distributed services, multi-tenant hosting, or a plugin framework until the local converter is the tool people actually run.
