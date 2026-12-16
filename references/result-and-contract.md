# Result, contract, and artifacts

The runtime requires `/app/output/result.json` with every original `output_contract` field and `case_id`. The result must also preserve the input identifier, main result, evidence/source locators, run status, and uncertainty.

## Top-level shape

`finalize_result.py` writes a rich result. The main fields:

| Field | Meaning |
|---|---|
| `case_id` | From case.json (or the deck fallback). |
| `status` | `complete`, `partial`, or `failed`. See status rules below. |
| `generated_at` | UTC timestamp. |
| `route` | `generate` or `edit`. |
| `title` | Deck title when identifiable. |
| `constraints` | Effective slide/time/audience constraints. |
| `sources` | Input materials/template/starting deck: path, sha256, role, kind. |
| `uncertainty` | Specific unresolved limitations and blockers. |
| `changes` | Step/change/why records from plan, assemble, edit, render, finalize. |
| `decisions` | Outline-level cuts/choices. |
| `version_records` | Version path/sha256/slide count/kind/timestamp (source and final). |
| `presentation` / `deck_path` | Final editable PPTX path. |
| `deck_info` | Path, slide count, sha256, template, fonts. |
| `slide_count` / `page_count` | Final slide count. |
| `slide_evidence_map` / `page_evidence_map` | Per-slide map with title, claim, role, evidence, figures/tables, notes, status. |
| `speaker_notes` | Summary of notes coverage (the contract field when requested). |
| `speaker_notes_by_slide` | Full notes per slide. |
| `speaker_notes_path` | `/app/output/speaker_notes.md`. |
| `rendered_preview` / `render_preview` | `/app/output/render/deck.pdf` when produced. |
| `render` | Render status, page count, fonts, issues (summary; full report separate). |
| `narrative_summary` / `narrative` | Problem/method/results/limitations summary. |
| `verification` / `quality_checks` | Verification summary; full report at `/app/output/verification.json`. |
| `template` | Template/source-deck path/hash, preservation, verification comparison. |
| `fonts` | Declared/PDF fonts and declared-not-seen heuristic. |
| `page_gold_standard` | Per-slide acceptance/gold-standard list. |
| `page_diff` / `page_diff_summary` | Per-page reconciliation or source-vs-final diff. |
| `version_diff` | Edit script's version diff, when present. |
| `artifacts` | Map of all produced artifacts. |
| `deliverables` | Key deliverables subset. |
| `outline` / `outline_path` | Built/final outline path. |
| `run_log` | `/app/output/run.log`. |
| `output_contract_spec` | Raw contract spec from the case (or previous skeleton). |
| `contract_fields` | Field names mirrored. |
| `output_contract` | Nested mirror of each contract field. |
| `null_reasons` / `unanswered` | Fields with no defensible value and why. |
| `contract_coverage` / `self_check` | Coverage and delivery-readiness summary. |
| `warnings` | Status and verification warnings summary. |
| `toolchain` | Python, python-pptx, skill name. |

Actual results may include additional keys; they are preserved for transparency.

## Contract mirroring

For every original contract field `F`, finalize:

1. maps a real value using field-name/description aliases;
2. writes it at `result[F]`;
3. writes `result.output_contract[F] = {"value": ..., "null_reason": ...}`.

If no defensible value exists, `result[F]` is `null`, and `null_reasons[F]` plus `unanswered` explain why. Never fill a field with a placeholder or guessed value. The mapping recognizes common names/descriptions for deck path, slide count, title, case id, status, evidence map, speaker notes, preview, narrative, sources, uncertainty, changes, decisions, versions, template, fonts, verification, gold standard, artifacts, outline, page/version diff, constraints, and their Chinese equivalents.

If the case has an unusual field that is clearly identifiable but unmapped, you may add that field to `result.json` after finalize using the actual value, then rerun `check_result.py`. Keep the null-with-reason behavior for fields that are genuinely undetermined.

## Status rules

- **complete**: an editable deck exists; verification has no hard failures; every slide has notes and at least one evidence mapping; a real render preview exists and its PDF page count matches the slide count; the required artifacts are present; and all contract fields have values.
- **partial**: a required artifact is missing (especially the rendered preview), verification has a hard failure, notes/evidence are missing, the outline was derived rather than authored, the builder had to use fallback notes/evidence, or a contract field is null. The result lists reasons in `uncertainty`, `status_reasons`, `warnings`, and `null_reasons`.
- **failed**: no editable deck exists (or the task could not be started). `result.json` is still written when possible, with the reason.

`self_check.ready_for_delivery` is true only for a `complete` result with no missing artifacts. Warnings from numeric/quote checks do not by themselves make a result partial; they are carried into `verification`/`uncertainty` for review. If an unresolved warning affects correctness, fix it rather than celebrating a higher status.

## Main artifacts

| Path | Content |
|---|---|
| `/app/output/deck.pptx` | Editable final deck (native text/tables/shapes; original images). |
| `/app/output/render/deck.pdf` | Real PDF export when a renderer exists. |
| `/app/output/render/render-report.json` | Page count, title-text check, fonts, PNG list, issues. |
| `/app/output/verification.json` | Full deck/evidence/number/template/render checks with per-slide details. |
| `/app/output/evidence_map.json` | `page-evidence-map/v1`: per-slide evidence, figures/tables, notes, status. |
| `/app/output/speaker_notes.md` | Human-readable notes with evidence locators. |
| `/app/output/page_gold_standard.json` | `page-gold-standard/v1`: per-slide requirements/checks/status. |
| `/app/output/page_diff.json` | Plan-vs-final reconciliation for generation, or actual source-vs-final text diff for edits. |
| `/app/output/change_log.json` | Changes + version records. |
| `/app/output/run.log` | Pipeline events and key artifacts. |
| `/app/output/versions/deck_vN.pptx` | Versioned final deck copy. |
| `/app/output/edit_report.json` | Full edit op/preservation report (edit routes). |
| `/app/output/assembly_report.json` | Build/template/adaptation report (generation routes). |
| `/app/output/version_diff.json` | Edit script's before/after title/part diff (edit routes). |
| `/app/output/outline.json` | Copy of the built/final outline. |
| `/app/output/verification.json` | Full verification. |

`artifacts` only lists paths that exist. `deliverables` is the subset of key deliverables. Missing paths are reported in `self_check.missing_artifacts` and `uncertainty`.

## Result-specific caveats

- The contract field `speaker_notes` maps to a **summary string**; the actual per-slide scripts are in `speaker_notes_by_slide`, `speaker_notes.md`, and the PPTX notes pages. If the case's description clearly requires the full notes in that field, use the actual notes from `speaker_notes_by_slide` rather than the summary.
- `speaker_notes`/`slide_evidence_map` values intentionally allow the object forms the field descriptions expect. Do not overwrite the nested detailed data with a summary.
- `uncertainty` includes verification warnings and extraction/render limitations. It is not a claim that every number/quote was perfect; it is the honest list of what remains.
- `sources` lists inputs, not outputs. Outputs are in `artifacts`.
- `status` is a delivery-readiness signal, not a scientific validation of the deck. The verification report and page gold standard are the evidence for that.
- A missing rendered preview is never hidden: `rendered_preview` is null, `render.render_status` is `unavailable`, and the status is partial.

## check_result.py

`check_result.py` performs a mechanical second check:

- baseline fields present (`case_id`, `status`, `sources`, `uncertainty`);
- case_id consistency with the case;
- every contract field present at top level;
- null contract fields have a reason in `null_reasons` or nested `output_contract`;
- nested contract mirror consistency;
- page evidence map covers the slide count and each slide has evidence;
- artifact paths exist;
- status consistency (complete cannot have a missing preview, verification failures, or null contract fields);
- credential-like strings are flagged (should never be present).

Run it after finalizing:

```bash
python /skills/weekly-skill/scripts/check_result.py \
  --result /app/output/result.json --case /input/case.json
```

Exit 0 means no hard errors. Read its warnings too; they often reveal a stale artifact or a status gap. Do not edit the verified deck/result merely to make this check pass without fixing the underlying gap.

## Example (illustrative, not a hidden-case output)

```json
{
  "case_id": "synthetic-selftest",
  "status": "partial",
  "route": "generate",
  "slide_count": 5,
  "presentation": "/app/output/deck.pptx",
  "rendered_preview": null,
  "speaker_notes": "Speaker notes are embedded in the PPTX notes pages for 5/5 slides.",
  "slide_evidence_map": [
    {"slide": 1, "title": "SweetSpot: a synthetic study", "evidence": [{"locator": "Abstract", "quote": "..."}]}
  ],
  "output_contract": {
    "editable_pptx": {"value": "/app/output/deck.pptx", "null_reason": null},
    "rendered_preview": {"value": null, "null_reason": "no rendered PDF preview found"}
  },
  "null_reasons": {"rendered_preview": "no rendered PDF preview found"},
  "uncertainty": ["no rendered PDF preview was found and registered"],
  "artifacts": {"editable_pptx": "/app/output/deck.pptx", "evidence_map": "/app/output/evidence_map.json"}
}
```

The synthetic example shows what a partial result looks like when no renderer exists. A real case with an office renderer should set `rendered_preview` and usually reach complete if all other checks pass.
