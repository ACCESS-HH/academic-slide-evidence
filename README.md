# academic-slide-evidence

**Evidence-traceable academic slide generation, target-template adaptation, native chart/table data binding, and surgical editing.**

- Challenge: Agentic Science Playground `ppt-6ad93034` — 学术 PPT 生成与编辑 (Academic Presentation Generation and Editing)
- Skill entry: [`SKILL.md`](SKILL.md)
- Public repository: https://github.com/ACCESS-HH/academic-slide-evidence
- License: MIT
- Version: **v2.1** (2026-12-17), a corrected optimization of the first scored submission. The earlier v2 bundle (45 outputs) failed the external evaluator with `evaluation_error`; v2.1 keeps the improved engine while returning the bundle to the previously scored footprint (41 outputs, 38 Skill files) and removes non-required extras.

The skill turns real research material or an existing deck into an **editable** academic `.pptx` that follows the supplied master/layout template, keeps per-slide evidence and speaker notes, builds native tables and charts from real data, audits the rendered result, and returns a contract-complete `result.json`. It is designed for the three things academic presenters actually do repeatedly: **making a deck, migrating a deck to a target template, and making a local revision without breaking the rest.**

---

## v2 at a glance

The initial (v1) submission already had evidence maps, native tables, image contain, byte-preserving local edits and structured artifacts. v2 closes the gaps most relevant to this task and its rubric:

| Gap in v1 | v2 improvement |
|---|---|
| No real target-template capability chain | `analyze_template.py` reads masters/layouts/placeholders/theme/type ladders/chrome/anomalies/safe roles; `template_manifest.json`, `layout_mapping.json`, and `check_deck.py` verify real inheritance including footer/date/slide-number sample chrome. |
| No adapt route | `intake.py` detects target-template + starting-deck; `extract_deck.py` extracts source text, figures, tables, native chart data, notes and `[evidence]` blocks; `build_deck.py` rebuilds the content inside the target template. |
| Native charts absent | Native column/bar/line/pie/doughnut/area charts from real categories/series; `add_slide` on the edit route now accepts charts too. |
| Chart/table data only at placement level | `verify_deck.py` compares actual stored table rows and chart categories/series to the outline, includes chart values in numeric-support checks, and checks source provenance for each visual. Captions and `source_loc` are warned when missing/unrendered. |
| Layout overflow / title/table/caption issues | Word/CJK-aware fit ladder with bullet indentation, template-aware effective floors, caption height estimation, minimum table column widths and dense-chart data-label suppression. |
| Target+starting always treated as edit (or always adapt) | Route fidelity: master/layout/theme digest comparison plus separate migration (`adapt/migrate/reformat`) and local-edit (`retitle/replace/leave untouched/add chart`) signals: different design => adapt; same design + migration => adapt; same design + local edit => edit; same file => edit. |
| Structural weak spots in verification | Independent ticket/PDF audit now also checks table/chart data, captions, effective floors, wrapped PDF titles, talk-time estimate and source coverage; target-template preservation is checked for same-design local edits. |
| Narrative/constraint/source coverage gaps | Derived narrative fallback, `constraint_audit` (audience/duration/talk-time estimate), `source_coverage`, and complete source/deck version records. |

The v2 engine was re-run on the same public paper/template/outline used in v1: the v1 final deck fails the new whole-deck audit with **4 `OVERFLOW_EST` errors + 6 `TITLE_TOO_LONG` warnings**; the v2 build is **0 errors / 0 warnings** with the same target template preserved. See [`VALIDATION.md`](VALIDATION.md).

---

## Use it

Runtime layout expected by Playground: input at `/input/case.json` + real materials, work directory `/app/work`, final artifacts `/app/output`, skill installed at `/skills/weekly-skill`. Substitute paths in another runtime.

### 1. Intake and route check

```bash
python /skills/weekly-skill/scripts/intake.py \
  --input /input/case.json --workdir /app/work --output-dir /app/output
```

This writes:

- `case_brief.md` and compact `template_brief.md` (safe role mapping, effective floors, theme fonts, sample chrome, anomalies)
- `case-parsed.json`, `materials_index.json`, `template_map.json`, `template_manifest.json`
- for a starting deck: `outline_from_deck.json`, `source_deck_content.json`, and extracted source assets
- `result.json` skeleton and all per-slide/page data

Read the actual `task.md` and `case_brief.md`; confirm the route (the intake hint is not a verdict):

| Inputs | Route |
|---|---|
| target template + material, no starting deck | **generate** |
| target template + starting deck with a different master/layout/theme | **adapt** (rebuild into target) |
| target template + starting deck with the same design, but explicit adapt/migrate/reformat/rebuild/适配/迁移 wording | **adapt** (follow the migration instruction; rebuild into target) |
| target template + starting deck already using that design, or the same file, with local-edit wording | **edit** (preserve untouched slides) |
| starting deck only, local-edit/rewrite wording | **edit** |

`case-parsed.json` records `route_evidence.template_relation` (`same_file`, `same_design`, `different_design`), plus separate migration and local-edit terms. A same-design target is an edit reference only when the task asks for local changes; explicit migration wording still means rebuild.

### 2A. Generate

Author `/app/work/outline.json` (schema in [`references/outline-schema.md`](references/outline-schema.md)), then:

```bash
python /skills/weekly-skill/scripts/build_deck.py \
  --outline /app/work/outline.json \
  --template "<target template>" --out /app/output/deck.pptx \
  --report /app/work/assembly_report.json --workdir /app/work \
  --manifest /app/work/template_manifest.json
```

The builder removes target sample slides, uses real target layouts/placeholders, inherits master/theme, applies the fit ladder, places images with contain, builds native tables and charts, writes notes and captures/replays target sample chrome.

### 2B. Adapt an existing deck to a different target template

Read `outline_from_deck.json` + `source_deck_content.json`, edit the outline for final slide count/order/evidence/narrative, then run the same `build_deck.py --template <target>` command. Do not use `edit_deck.py` to preserve the source template when the target design differs.

### 2C. Local edit (same-design target optional)

```bash
python /skills/weekly-skill/scripts/inspect_deck.py \
  --deck "<starting deck>" --out /app/work/deck_inventory.json \
  --brief /app/work/deck_brief.md --outline /app/work/final_outline.json \
  --workdir /app/work

python /skills/weekly-skill/scripts/edit_deck.py \
  --deck "<starting deck>" --ops /app/work/ops.json \
  --out /app/output/deck.pptx --report /app/work/edit_report.json \
  --workdir /app/work
```

Ops cover rewrite/compression/expansion (`replace_text`, `set_title`, `append_bullets`), notes, find/replace, slide add/delete/move/duplicate, images, tables, and (in `add_slide`) native charts. Untouched slides, masters, layouts, themes and notes are restored byte-for-byte from the source package. `finalize_result.py` writes source-vs-final page diffs, version records and the edit preservation audit.

### 3. Render, audit and finalize

Render with the runtime's office tool (for example `office_convert`) to `/app/output/deck.pdf`, register it, then finalize:

```bash
python /skills/weekly-skill/scripts/render_preview.py \
  --pptx /app/output/deck.pptx --pdf /app/output/deck.pdf \
  --outdir /app/output/render

python /skills/weekly-skill/scripts/finalize_result.py \
  --case /input/case.json --deck /app/output/deck.pptx \
  --outline /app/work/built_outline.json \
  --workdir /app/work --output-dir /app/output \
  --render-pdf /app/output/deck.pdf

python /skills/weekly-skill/scripts/check_result.py \
  --result /app/output/result.json --case /input/case.json
```

`finalize_result.py` re-runs verification, registers a newer supplied PDF, auto-runs `check_deck.py`, maps every contract field, and writes the audit/evidence/version artifacts. `check_deck.py` and `verify_deck.py` can be run separately for earlier diagnosis.

---

## Evidence and data model

- Every slide needs at least one evidence item: `{locator, page, quote, supports}`; `quote` is checked against the parsed source. Numbers—including table cells and chart values—must occur in the cited evidence/page, a case constraint, or the source material.
- Figures are original raster images placed with contain; native tables are editable cells; native charts use real categories/series from the outline and are checked against the stored chart XML. Charts from unsupported source types (scatter/radar/bubble/stock) are reported and should be preserved as source images, not fabricated.
- Captions must be present, rendered, and paired with a `source_loc`. `verify_deck.py` checks caption rendering, source metadata, visual data provenance and actual stored data vs the outline.
- `constraint_audit` reports audience, slide count, duration and a rough talk-time estimate from notes (130 English words/min + 220 CJK chars/min; evidence blocks excluded). Notes are often cues, so this is informational.
- `source_coverage` summarizes slides with evidence, evidence-item count, narrative completeness and source files. It is a coverage summary, not a claim that every source paragraph is quoted.
- Charts/tables can be reproduced from real values; if a source visual cannot be extracted or its values are unavailable, state the limitation or keep the original image.

## Result contract and artifacts

`finalize_result.py` fills every `output_contract` field plus `case_id`, mirrors contract values under `output_contract`, and records null reasons in `null_reasons`/`unanswered`. Artifacts include:

- `deck.pptx`, real `render/deck.pdf` and `render-report.json`
- `verification.json`, `consistency_scan.json` (whole-deck format/template/PDF audit)
- `evidence_map.json`, `speaker_notes.md`, `page_gold_standard.json`
- `page_diff.json` / source→final deviations, `change_diff`/`version_diff.json`, `change_log.json`, `run.log`
- `template_manifest.json`, `layout_mapping.json`, template inheritance evidence
- source assets, `outline.json`/`built_outline.json`, assembly/edit reports, versioned decks
- `result.json` with `constraint_audit`, `source_coverage`, `narrative_summary`, `uncertainty`, `changes`, `version_records` and `artifacts`

`status` is `complete` only when the deck, required artifacts, notes/evidence, real preview, field mapping, target-template checks (when applicable) and consistency audit are all acceptable. Missing pieces are reported honestly as `partial` with reasons.

---

## Local validation (public/synthetic fixtures, not official results)

Full details and commands are in [`VALIDATION.md`](VALIDATION.md). The official 3-case A/B score is the platform's and is not claimed here. The synthetic/generation/adapt/chart/edit fixtures below were run with the packaged scripts and real office PDF conversion in the authoring environment.

| Case | Route | Result |
|---|---|---|
| `generation-full`: Attention paper + public target template (4 sample slides), 12 contract fields | generate | **8 slides**, verification **pass**, consistency **pass**, template preserved **true**, contract **12/12**, `check_result` pass, **complete**, 0 warnings |
| `adapt-full`: public starting deck + target template + paper, 13 contract fields | adapt | **3 slides**, target template inherited, source→final page deviations, source v1 + adapted v2, verification **pass**, consistency **pass**, contract **13/13**, **complete**, 0 warnings |
| `chart-full`: synthetic target template case with native chart data, 12 fields | generate | **3 slides**, stored chart categories/series match outline, chart values supported, verification **pass**, consistency **pass**, contract **12/12**, **complete**, 0 warnings |
| `edit-target`: same-design target template + starting deck, local edit, 11 fields | edit | **4 slides**, untouched slides byte-identical (2/2), target template preserved **true**, chart added, version records source v1/edited v2, contract **11/11**, verification **pass**, consistency **pass**, **complete** |
| `edit-full`: local edit with no target template, 9 fields | edit | **4 slides**, untouched slides preserved, chart added, source v1/edited v2, contract **9/9**, verification **pass**, consistency **pass**, **complete** |
| `selftest.py` | generate + edit | exit 0, no errors; final status partial only because the authoring environment has no PDF renderer in selftest |

Before/after engine check (same public 8-slide Attention outline, same public target template): final v1 builder output audited by v2 → **4 `OVERFLOW_EST` errors, 6 `TITLE_TOO_LONG` warnings**; v2 builder output → **0 errors, 0 warnings**; both preserve the target template. This isolates engine improvements, not the official base-Agent comparison.

Representative rendered pages were visually inspected (title, figure, table, chart) for fit, caption, table header, chart label and placeholder-prompt behavior during development.

---

## Boundaries and related work

The skill is deliberately **not** a paper-review, literature-search, data-analysis or scientific-visualization algorithm. It uses the real values, figures, tables and document structure given in the case, and asks the agent to make the content decisions.

Compared with common alternatives:

- **python-pptx** gives editable native objects but no template-capability audit, evidence/number/data checks, surgical edit preservation or contract/result packaging.
- **Marp/Slidev** are productive Markdown-to-slides systems, typically HTML/PDF-first; they do not natively preserve a supplied PowerPoint master/layout/placeholder hierarchy or unchanged-slide byte identity.
- **Gamma/Copilot/Beautiful.ai** generate designed slides; they do not enforce a supplied corporate/academic master with evidence-level source binding, chart/table data comparison, local untouched-slide preservation, and a replayable audit trail.
- **Academic template kits** provide designs; they do not turn a paper's claims into a target-template deck with per-slide evidence and reviewable data binding.

The distinctive contribution is the combination of real target-template execution, source-grounded evidence/number checks, native chart/table data binding, byte-preserving local edits, whole-deck/PDF audits, and a contract-complete, replayable result.

## Package map

- `SKILL.md` — runtime instructions and route/quality rules
- `scripts/` — 16 deterministic scripts (intake, template analysis, extraction, build/edit, render/verify/audit, finalize, result check, selftest)
- `references/` — 9 focused references (workflow, input/route, outline schema, edit ops, evidence/numbers, template/render, result contract, failure recovery, quick prompt)
- `examples/` — synthetic generation, edit and illustrative-result fixtures
- `README.md`, `SUBMISSION.md`, `VALIDATION.md`, `LICENSE`, `requirements.txt`, `GITHUB_URL.txt`

Text-only package: no pre-baked decks, no binary test outputs, no credentials. The Skill has 38 files and the submitted output root 41 files. This keeps the ARM bundle at the previously scored small-package range (bundle entries 95, versus 103 for the failed 45-file v2 bundle; the scored 6ad v1 package was smaller still).

## Known limits

- Native chart reconstruction covers column/bar/line/pie/doughnut/area; scatter/radar/bubble/stock and complex multi-plot charts are flagged and should be preserved as source images. Chart values must originate from real source values.
- Pictures are raster; vector-only figure regions may need the runtime's PDF rendering/OCR tools.
- Text fit is estimate-based (word/CJK-aware); visual inspection of the actual render remains the final check. Office renderers differ in PICTURE-placeholder behavior; the safe role map avoids PICTURE layouts by default.
- PDF title/font checks are heuristic and depend on the renderer's text extraction; wrapped titles are normalized.
- Targets differ by runtime; the effective readability floors never raise a template's own base ladder, but very dense templates may still need page splits.
- The talk-time audit is a rough notes-based estimate, not a timing proof; audience/language fit is not machine-verified.
- This repository and its validation do not contain or claim access to the official hidden cases or official A/B scores.

## Environment

Python 3.12.14; python-pptx 1.0.2; lxml 6.1.3; Pillow 12.3.0; pypdf 7.4.0 (optional PyMuPDF for rendering checks). See `requirements.txt`.
