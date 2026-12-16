# Workflow

This is the operational map for the `academic-slide-evidence` skill. The evaluation environment installs the skill at `/skills/weekly-skill` and provides `/input/case.json`, `/app/work`, and `/app/output`.

## Route decision

Read `task.md` and `/app/work/case_brief.md`. Use the actual wording, not only filenames:

| Evidence in the case | Route | Action |
|---|---|---|
| No slide-bearing deck, or an explicit "create/rebuild from template" instruction | **generate** | Author an outline, then `build_deck.py` on the supplied template. |
| A deck with slides plus "edit/update/compress/change/add/remove/insert" wording and preserved slides matter | **edit** | Inventory the deck, author `final_outline.json` and `ops.json`, then `edit_deck.py`. |
| Both a template and a slide-bearing deck are present; the instruction is ambiguous | Read the task and `case_brief.md` carefully. If the intent is "rebuild in this style", use generate; if existing slides are the starting point, use edit. | Record the decision in the outline's `decisions` field. |

`case-parsed.json` records `route_hint`, `route_evidence`, `constraints`, and the parsed contract. The hint can be `edit-or-generate`; the instruction text and the presence of a starting deck settle it.

## Files

| Path | Producer | Purpose |
|---|---|---|
| `/app/work/case-parsed.json` | `intake.py` | Normalized case, constraints, route evidence, contract spec, files, warnings. |
| `/app/work/materials_index.json` | `intake.py` | Parsed sources: pages, headings, captions, images, tables, warnings. |
| `/app/work/template_map.json` | `intake.py` | Template/starting-deck inventory (layouts, placeholders, theme, slide count). |
| `/app/work/deck_inventory.json` | `intake.py` / `inspect_deck.py` | Detailed starting-deck inventory for edit targeting. |
| `/app/work/outline_from_deck.json` | `intake.py` (edit routes) / `inspect_deck.py` | Slide-order skeleton to fill with evidence for the final edit deck. |
| `/app/work/case_brief.md` | `intake.py` | Concise human/agent brief: route, constraints, template, materials, captions, warnings, next steps. |
| `/app/work/outline.json` | agent | Generation plan with evidence, narrative, notes, decisions. |
| `/app/work/final_outline.json` | agent (edit routes) | Evidence plan for the **final** edited slide order. |
| `/app/work/ops.json` | agent (edit routes) | Ordered surgical edits. |
| `/app/work/built_outline.json` | `build_deck.py` | Normalized final plan actually assembled (used by verification/finalization). |
| `/app/work/assembly_report.json` | `build_deck.py` | Template source, layout choices, adapted content, warnings, preservation. |
| `/app/work/edit_report.json` | `edit_deck.py` | Op log, touched parts, preservation matrix, warnings. |
| `/app/work/version_diff.json` | `edit_deck.py` | Before/after titles and touched/created/deleted parts for an edit. |
| `/app/work/pipeline_log.jsonl` | all scripts | Timestamped run history; copied into `run.log`. |
| `/app/output/deck.pptx` | builder/editor | Final editable deliverable. |
| `/app/output/render/deck.pdf` | office tool / `render_preview.py` | Real rendered preview when a renderer is available. |
| `/app/output/result.json` | `finalize_result.py` | Contract-mirrored structured result. |
| `/app/output/evidence_map.json` | `finalize_result.py` | Page-level evidence map. |
| `/app/output/speaker_notes.md` | `finalize_result.py` | Human-readable speaker notes with evidence locators. |
| `/app/output/page_gold_standard.json` | `finalize_result.py` | Page-level acceptance/gold-standard reconciliation. |
| `/app/output/page_diff.json` | `finalize_result.py` | Per-page plan-vs-final reconciliation, or actual source-vs-final text diff for edits. |
| `/app/output/change_log.json` | `finalize_result.py` | Changes and version records. |
| `/app/output/run.log` | `finalize_result.py` | Pipeline and artifact log. |
| `/app/output/versions/deck_vN.pptx` | `finalize_result.py` | Versioned copy of the final deck. |
| `/app/output/verification.json` | `verify_deck.py` / finalize | Full verification report. |

## Sequence

Common prerequisites:

```bash
python /skills/weekly-skill/scripts/intake.py \
  --input /input/case.json --workdir /app/work --output-dir /app/output
```

Then follow exactly one of the two routes below.

### Generate

```bash
# 1. Author /app/work/outline.json (see outline-schema.md).

# 2. Assemble inside the template.
python /skills/weekly-skill/scripts/build_deck.py \
  --outline /app/work/outline.json \
  --template "$TEMPLATE" --out /app/output/deck.pptx \
  --report /app/work/assembly_report.json --workdir /app/work

# 3. Render with the provided office/PDF tool, then register the PDF.
python /skills/weekly-skill/scripts/render_preview.py \
  --pptx /app/output/deck.pptx --pdf /app/output/render/deck.pdf \
  --outdir /app/output/render

# 4. Verify.
python /skills/weekly-skill/scripts/verify_deck.py \
  --deck /app/output/deck.pptx --outline /app/work/built_outline.json \
  --workdir /app/work --out /app/output/verification.json \
  --render-report /app/output/render/render-report.json

# 5. Finalize and contract-check.
python /skills/weekly-skill/scripts/finalize_result.py \
  --case /input/case.json --deck /app/output/deck.pptx \
  --outline /app/work/built_outline.json \
  --workdir /app/work --output-dir /app/output
python /skills/weekly-skill/scripts/check_result.py \
  --result /app/output/result.json --case /input/case.json
```

### Edit

```bash
# 1. Inventory the deck and get a final-order skeleton.
python /skills/weekly-skill/scripts/inspect_deck.py \
  --deck "$STARTING_DECK" --out /app/work/deck_inventory.json \
  --brief /app/work/deck_brief.md --outline /app/work/final_outline.json \
  --workdir /app/work

# 2. Author final_outline.json (final order + evidence for every final slide)
#    and /app/work/ops.json.

# 3. Apply the edits.
python /skills/weekly-skill/scripts/edit_deck.py \
  --deck "$STARTING_DECK" --ops /app/work/ops.json \
  --out /app/output/deck.pptx --report /app/work/edit_report.json \
  --workdir /app/work

# 4-5. Render/register, verify, finalize, and check as above, using
#      /app/work/final_outline.json instead of built_outline.json.
```

`finalize_result.py` can be run before the preview exists. It will mark the result `partial` and identify the missing preview; rerun it after registering the PDF.

## Decision points

1. **Constraint precedence**: explicit `slide_count`/target/max/min from the case; then verified hints from the instruction; then the outline's `meta`. Never silently exceed the maximum. If no count can be determined, record the assumption.
2. **Starting deck vs template**: a zero-slide presentation is a style template; a presentation with slides is a starting deck. The intake route evidence preserves both roles.
3. **Evidence**: every final slide needs at least one traceable source location. If the paper has no limitations section, the slide may still discuss limitations, but mark that as presenter inference rather than a paper finding.
4. **Renderer**: prefer the runtime's office tool for conversion and visual inspection. `render_preview.py` can use LibreOffice if it is installed; otherwise pass the PDF the office tool produced. Never write a synthetic PDF.
5. **Budget**: if the request/time budget is low, save `result.json` early with `finalize_result.py`, then improve. A documented partial result is better than a missing result.

## Practical efficiency

- Read `case_brief.md` first; use `materials_index.json` for exact page text, captions, and tables.
- Run the scripts rather than manually re-implementing layout, package editing, or contract mapping.
- Read `verification.json` and fix hard failures before finalizing. Warnings about numeric tokens are signals to check the number/evidence, not automatic failures.
- Do not call external services or download anything for the case; all content must come from the provided files.
- Keep `/app/output/deck.pptx` as the canonical deliverable path. The finalize script also creates a versioned copy.
