---
name: academic-slide-evidence
description: "Build or edit an editable academic presentation from real research material inside a supplied master/layout template, with per-slide evidence mapping, verbatim quotes, speaker notes, template preservation, rendered preview checks, and a contract-complete result.json. Use for paper-to-slides, fixed-template academic decks, local edits that must preserve untouched slides, and evidence-traceable PPT deliverables."
---

# Academic Slide Evidence

Turn a paper or research material into an **editable** academic deck that stays inside the supplied template, keeps a truthful per-slide evidence map, and produces a reproducible result. For edit cases, apply only the requested local changes and prove which original slides and package parts stayed byte-identical.

The agent owns the content decisions (claims, cuts, order, evidence, notes). The scripts handle deterministic assembly, packaged editing, validation, rendering checks, and contract mirroring. Never invent a number, figure, citation, or render.

## Runtime paths

- Input: `/input/case.json` and the case's `task.md` (plus files it references).
- Work: `/app/work`.
- Final artifacts and result: `/app/output`, especially `/app/output/result.json`.
- Skill root in the evaluation runtime: `/skills/weekly-skill`. All commands below use that absolute root. If the runtime installs the skill elsewhere, substitute that root.
- The skill itself is text-only. Runtime decks, PDFs, and images are produced as outputs, never pre-baked into the submission.

## When to use

Use for academic presentation generation or editing where any of these matter:

- the deck must be native, editable `.pptx` inside a provided `.pptx`/`.potx` master and layouts;
- every slide must map to a paper figure, table, section, or data row;
- numbers, figure captions, tables, and citations must be checked against the actual source;
- speaker notes, narrative roles, and a slide-count/time audience constraint matter;
- an existing deck must be edited locally without damaging untouched slides or the template;
- the result must include a source file, page gold standard, preview, per-page diff, run log, and version record.

Covers generation and editing. It does **not** do paper review, scientific data analysis, literature search, or PPT software development.

## Non-negotiables

1. **Read the actual files.** Use `/app/work/materials_index.json`, `case_brief.md`, and the real task wording. Do not trust only labels or filenames.
2. **Evidence is factual.** Each slide needs at least one evidence item with `locator`, `page` when available, a verbatim `quote`, and `supports`. The quote must occur in the source material; the `verify_deck.py` check enforces this.
3. **Numbers are checked.** Numbers on visible slides must exist in the cited evidence/page or the source material. Do not round or silently convert values. The verifier reports numeric tokens that are not tied to a citation.
4. **Do not invent visuals.** Use the paper's original figure (or an explicitly labeled, data-backed native table). Never generate a decorative placeholder curve, fake screenshot, or placeholder image. If a figure cannot be extracted, state the limitation.
5. **Preserve the template.** Do not rewrite masters, layouts, themes, fonts, colors, or footers. For edits, untouched slides and their rels/notes must stay byte-identical. Use `edit_deck.py`, not a re-render.
6. **Preserve exact source text.** Quotes, figure/table labels, and numeric values must be copied, not paraphrased or rounded. Paraphrase is allowed for explanatory bullets, as long as the claim stays faithful.
7. **Speaker notes for every slide**, substantive rather than a copy of the bullet text, and mentioning the evidence locator where useful. The builder appends evidence locators to notes when supplied.
8. **No fabricated rendering.** A real PDF/PNG preview is required when the runtime can produce one. If no renderer is available, record the missing preview and mark the result partial honestly. `render_preview.py` never writes a fake PDF.
9. **Respect the contract.** `result.json` must contain every original `output_contract` field and `case_id`. Unknown fields stay null with a reason in `null_reasons`; do not fill them with guesses.
10. **Save partial work early.** `finalize_result.py` can be run at any time. It will mark status `partial` and list blockers; improve and rerun.

## Preflight

Run this once in a shell:

```bash
python -c "import pptx, lxml, PIL; print('pptx', pptx.__version__)"
```

If the import fails, find the runtime's scientific-Python or use the provided office/deck tools. Do not pretend an editable deck was produced. The scripts in `/skills/weekly-skill/scripts` need `python-pptx`, `lxml`, and `Pillow`; PyMuPDF (`fitz`) and `pypdf` are optional PDF backends. `requirements.txt` lists the versions used.

## Workflow

### 1. Intake

```bash
python /skills/weekly-skill/scripts/intake.py \
  --input /input/case.json --workdir /app/work --output-dir /app/output
```

This writes a source-grounded `case_brief.md`, `case-parsed.json`, `materials_index.json`, `template_map.json`, and a `result.json` skeleton. Read the brief and the actual `task.md`. Confirm the route and constraints:

- **generate**: no starting deck, or an explicit full rebuild from a template.
- **edit**: a starting deck with slides and local-edit wording; preserve untouched slides. `intake.py` writes `outline_from_deck.json` for the final evidence plan.

Constraint values in `case-parsed.json` take priority over keyword hints. If the route or slide count is ambiguous, read the task wording and record your decision in the outline's `decisions` field.

### 2A. Generation route

1. Read `case_brief.md`, and the relevant pages in `materials_index.json`. Use the actual source, not the abstract alone, for numeric claims and captions.
2. Write `/app/work/outline.json`. Use `references/outline-schema.md` for the full schema. Minimum shape:

```json
{
  "meta": {"title": "Deck title", "target_slides": 8, "max_slides": 8, "duration_min": 10, "audience": "seminar"},
  "narrative": {"problem": {"statement": "...", "evidence": []}, "method": {}, "results": {}, "limitations": {}},
  "slides": [
    {"role": "title", "title": "...", "subtitle": "...", "claim": "...", "bullets": [], "evidence": [], "notes": "..."},
    {"role": "content", "title": "...", "claim": "...", "bullets": ["..."], "figures": [], "tables": [], "evidence": [], "notes": "..."}
  ],
  "decisions": [{"action": "keep", "item": "...", "reason": "..."}],
  "open_issues": []
}
```

In the final delivery, every slide—including the title and closing—needs at least one evidence item and non-empty notes. The snippet above shows the outer shape only.

3. Build the deck:

```bash
python /skills/weekly-skill/scripts/build_deck.py \
  --outline /app/work/outline.json \
  --template "<template from template_map.json or the case>" \
  --out /app/output/deck.pptx \
  --report /app/work/assembly_report.json --workdir /app/work
```

The builder picks layout roles from the template, uses real placeholders, places original figures with aspect-preserving contain, adds native tables, writes notes, and records every adaptation. Pass `--target-slides`/`--max-slides` only to override the case constraints; use `--allow-picture-placeholders` only if visual inspection proves a picture-placeholder layout is safe in that runtime.

### 2B. Edit route

1. Inventory the starting deck and author the final evidence plan:

```bash
python /skills/weekly-skill/scripts/inspect_deck.py \
  --deck "<starting deck>" --out /app/work/deck_inventory.json \
  --brief /app/work/deck_brief.md --outline /app/work/final_outline.json \
  --workdir /app/work
```

`final_outline.json` must describe the **final** slide order and have evidence for every final slide. Start from `outline_from_deck.json`, fill evidence from the paper, and add any newly requested slides at the correct positions. Evidence must come from the paper/materials, not from the old deck alone.

2. Write `/app/work/ops.json`. Ops are applied in order; slide indices are 1-based in the deck state at that moment. See `references/edit-operations.md` for every field and example. Minimal shape:

```json
{"ops": [
  {"op": "set_title", "slide": 2, "title": "New action title"},
  {"op": "replace_text", "slide": 2, "target": "body",
   "bullets": [{"text": "Point one", "level": 0}, {"text": "Point two", "level": 1}]},
  {"op": "set_notes", "slide": 2, "notes": "Speaker notes, incl. evidence locator."},
  {"op": "add_slide", "after": 3, "role": "result", "title": "...", "bullets": ["..."],
   "tables": [{"caption": "...", "source_loc": "Table 2, p.8", "rows": [["...", "..."], ["...", "..."]]}],
   "notes": "..."}
]}
```

3. Apply the edits:

```bash
python /skills/weekly-skill/scripts/edit_deck.py \
  --deck "<starting deck>" --ops /app/work/ops.json \
  --out /app/output/deck.pptx --report /app/work/edit_report.json \
  --workdir /app/work
```

`edit_deck.py` restores untouched original parts byte-for-byte after python-pptx writes the package: masters, layouts, themes, untouched slides, their rels, and untouched notes. Read `edit_report.json` and fix any op failure. Do not rebuild the deck to simulate an edit.

### 3. Render a real preview

If the runtime has the office tool family (for example `office_convert` and `office_render`):

1. Convert `/app/output/deck.pptx` to PDF and save it to `/app/output/render/deck.pdf`.
2. Register and check it:

```bash
python /skills/weekly-skill/scripts/render_preview.py \
  --pptx /app/output/deck.pptx --pdf /app/output/render/deck.pdf \
  --outdir /app/output/render
```

If `soffice`/LibreOffice is installed, the script can also run the conversion itself. It records page count, PDF fonts, and title-text presence; it does not silently fake a preview. If no renderer exists, keep the honest `render_status: unavailable` and mark the result partial.

Use the office rendering/inspection tool when available to look at representative pages, especially title slides, dense result slides, figures, and tables. Check for text overflow, clipping, font substitution, and picture-placeholder prompts. If a picture-placeholder layout shows a prompt or cannot be filled safely, rebuild with a non-picture layout rather than shipping the prompt.

### 4. Verify

```bash
python /skills/weekly-skill/scripts/verify_deck.py \
  --deck /app/output/deck.pptx \
  --outline /app/work/built_outline.json \
  --workdir /app/work --out /app/output/verification.json \
  --render-report /app/output/render/render-report.json
```

For edit cases use `/app/work/final_outline.json` instead of `built_outline.json`. The verifier exits non-zero only on hard failures; warnings are advisory but should be addressed. It checks:

- slide count vs constraints;
- title/notes on every slide;
- evidence present for every slide, quote found in the source, and page consistency;
- numeric tokens on visible slides tied to cited evidence/page or source;
- expected figures/tables actually present, plus image crop/aspect warnings;
- generic action-title and note-overlap warnings;
- template/master/layout/theme preservation;
- edit preservation (untouched slides raw-identical);
- rendered PDF page count and title text presence.

Fix hard failures before finalizing. Treat unsupported-number warnings as defects to investigate: add a verbatim quote in `evidence`, correct the number, or remove the unsupported claim.

### 5. Finalize and contract-check

```bash
python /skills/weekly-skill/scripts/finalize_result.py \
  --case /input/case.json --deck /app/output/deck.pptx \
  --outline /app/work/built_outline.json \
  --workdir /app/work --output-dir /app/output

python /skills/weekly-skill/scripts/check_result.py \
  --result /app/output/result.json --case /input/case.json
```

Use `final_outline.json` for edit cases. `finalize_result.py` re-runs verification, registers an available preview, maps every `output_contract` field, writes `evidence_map.json`, `speaker_notes.md`, `page_gold_standard.json`, `page_diff.json`, `change_log.json`, `run.log`, version records, and mirrors contract fields both at top level and under `output_contract`. It also writes `/app/output/verification.json`.

`check_result.py` should exit 0. It checks the baseline fields, every contract field, null reasons, artifact paths, slide map coverage, and status consistency. Do not finish while it has hard errors.

## Output contract behavior

- `status` is `complete` only when the deck, all contract fields, per-slide notes/evidence, a real preview, and verification has no hard failures (warnings are allowed). Missing preview/evidence/notes/unknown contract values make it `partial`; every partial result lists reasons in `uncertainty`, `status_reasons`, and `null_reasons`.
- `output_contract` mirrors each original field with `{"value": ..., "null_reason": ...}`. Top-level fields use the same mapped values.
- `sources`, `uncertainty`, `changes`, `version_records`, and `case_id` are always present.
- If the case's `output_contract` is missing, the default baseline fields are still filled where possible; the agent may add case-specific fields to the outline/result.
- Contract field descriptions are only hints. The mapping covers common field names and descriptions; any field that cannot be mapped stays null with a reason rather than being guessed.

## Key design choices and boundaries

- **Template inheritance, not recreation.** The builder uses the supplied template's masters, layouts, theme fonts/colors, and placeholders. It does not copy a deck's style by eyeballing. For edits, raw package restoration protects untouched parts.
- **Editable content.** Text, tables, and captions are native objects. Source figures are placed as images with contain geometry; they are not redrawn. Only raster images can be placed; convert SVG/EMF with the runtime's tools first if needed.
- **Evidence over fluency.** If the source does not support a claim, drop or flag it. A fewer-slide, well-supported deck is better than a full deck with invented content.
- **Contain, do not crop.** Images are explicitly sized with their native aspect ratio. The verifier reports crops/distortion.
- **Renderer safety.** Some office renderers draw “Double-click to add an Image” prompts on empty PICTURE placeholders. The builder avoids picture-placeholder layouts by default. Do not opt in unless you have visually checked the runtime output.
- **Known limits.** Text-overflow detection is estimate-based; visually inspect the rendered pages. PDF extraction can interleave columns, hyphenate words, or miss vector tables; use the provided PDF/OCR tools and preserve an honest uncertainty note. The source may not include a limitations section; mark presenter inference as such, never as a paper finding.
- **No official hidden-case assumptions.** The skill was developed without access to hidden cases. Its examples are synthetic. It must run on the runtime's actual files and contract.

## Reference map

Load only what you need:

- `/skills/weekly-skill/references/workflow.md` — route decision tree, file map, end-to-end sequence.
- `/skills/weekly-skill/references/input-and-route.md` — case.json shapes, constraints, route evidence, contract extraction.
- `/skills/weekly-skill/references/outline-schema.md` — full outline/evidence/figure/table/notes/narrative schema and authoring rules.
- `/skills/weekly-skill/references/edit-operations.md` — edit op schema, target resolution, preservation guarantees.
- `/skills/weekly-skill/references/evidence-and-numbers.md` — quote policy, numeric checks, page locators, uncertainty.
- `/skills/weekly-skill/references/template-render-preservation.md` — template/layout safety, images, render checks, fonts, versioning.
- `/skills/weekly-skill/references/result-and-contract.md` — result.json fields, mapping, status, artifacts.
- `/skills/weekly-skill/references/failure-playbook.md` — recovery steps for missing software, PDFs, figures, renderers, edit failures, and contract gaps.
- `/skills/weekly-skill/references/quick-prompt.md` — compact prompt you can paste into a fresh agent session.

Examples (synthetic, clearly labeled): `/skills/weekly-skill/examples/README.md`.

## Minimum end-to-end shape

For a generation case the minimum chain is:

```text
intake.py -> author outline.json -> build_deck.py -> [office convert] -> render_preview.py
-> verify_deck.py -> finalize_result.py -> check_result.py
```

For an edit case it is:

```text
intake.py -> inspect_deck.py / author final_outline.json and ops.json -> edit_deck.py
-> [office convert] -> render_preview.py -> verify_deck.py -> finalize_result.py -> check_result.py
```

If the time/request budget is nearly exhausted, run `finalize_result.py` and `check_result.py` immediately, then report partial results with the missing pieces identified. Never leave a case without `result.json` if the runtime allows writing it.
