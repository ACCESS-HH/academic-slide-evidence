# Local validation record — v2.1

This records what was actually run in the authoring environment for
`academic-slide-evidence` v2.1. It uses **public demo material and synthetic
fixtures**. The official three fixed cases, whiteboard and A/B scores were not
available; no official score is claimed here.

## Environment

- Python 3.12.14; python-pptx 1.0.2; lxml 6.1.3; Pillow 12.3.0; pypdf 7.4.0
- PDF conversion: the authoring runtime's office tool (real exported PDFs; not
  fabricated by the skill)
- No access to official hidden cases or the official whiteboard

## Fixtures

- **Public demo target/source**: the public `pku-efficiency3-skills` demo target
  template (4 sample slides, 11 layouts, 1 master) and `deck_edit.pptx` starting
  deck, plus the public Attention paper (arXiv:1706.03762).
- **Synthetic**: case/outline/evidence/ops fixtures created for generation,
  target-template adaptation, chart data binding and two local-edit routes. These
  are not official cases.

## Final results (v2 scripts, fresh PDFs)

| Fixture | Route | Slides | Verification | Consistency | Contract | Outcome |
|---|---|---:|---|---|---|---|
| `generation-full`: Attention paper + public target template; 12 fields | generate | 8 | pass | pass | 12/12 | complete; 18 artifacts; 0 warnings |
| `adapt-full`: public starting deck + target template + paper; 13 fields | adapt | 3 | pass | pass | 13/13 | complete; 20 artifacts; target preserved true; source v1 + adapted v2; 0 warnings |
| `chart-full`: synthetic target-template case with native chart; 12 fields | generate | 3 | pass | pass | 12/12 | complete; 18 artifacts; stored chart data matched; 0 warnings |
| `edit-target`: same-design target template + starting deck; 11 fields | edit | 4 | pass | pass | 11/11 | complete; 19 artifacts; 2/2 untouched slides raw-identical; target preserved true; source v1 + edited v2; 0 warnings |
| `edit-full`: local edit with no target template; 9 fields | edit | 4 | pass | pass | 9/9 | complete; 18 artifacts; source v1 + edited v2; 0 warnings |
| `selftest.py` (packaged self-test) | generate + edit | 3 / 4 | warn (no renderer) | n/a | 0.929 each | exit 0, no errors; `partial` only because the selftest environment has no PDF renderer; `check_result` exit 0 |

All `check_result.py` runs exited 0. The deck/result self-check summaries reported
`ready_for_delivery=true`, missing_artifacts `[]` and template preservation where
applicable.

### PDF/render and evidence checks

- Every final case above has a real rendered PDF whose page count matches the
  deck; `check_deck` reported no empty-placeholder prompts and no missing image
  pages. The public target template's sample slides were removed; its masters,
  layouts and themes were retained.
- `generation-full`: notes and evidence on 8/8 slides; 15 evidence items;
  four-part narrative present; `source_coverage` 8/8; target template
  preserved.
- `adapt-full`: 3/3 slides with evidence; source-deck→final page diff changed
  titles/notes/body as expected; version records source v1 + adapted v2;
 4 evidence items; narrative derived and marked `derived_from_slides`.
- `chart-full`: 2 series × 3 categories, values 78.2/84.5/91.0 and
  70.1/73.4/77.8; actual stored chart data matched the outline; chart values
  appeared in the cited evidence; `chart_data` and `numeric_tokens_overall`
  passed; data labels were suppressed because a dense multi-series chart causes
  overlap (recorded adaptation), and the page was visually inspected.
- `edit-target`: 2/2 untouched slides raw-identical; masters/layouts/themes raw
  preserved; target template preservation true; chart added via `add_slide`;
  page diff changed slide 2 and added slide 4.
- `edit-full`: same local-edit evidence with no target template; output complete
  and no warnings.
- `verify_deck.py` now also compares stored table rows against the outline. The
  generation table (two BLEU rows) matched; table/caption/source checks produced
  no warnings in the final generation run.

### Constraint/time audit

Each final local case includes `constraint_audit` (audience, target slide count,
duration and a rough notes-based talk-time estimate). For the synthetic fixtures
the speaker notes are short cues, so the estimates are below the target duration
(e.g. 2.09 min of notes for the 10-min generation fixture). The audit is
informational (stored and shown), not a fabricated claim that the talk fits the
budget. `SKILL.md` and `references/outline-schema.md` now tell the agent to budget
notes by `D/N` minutes per slide (2–4 sentences is only a minimum cue); real case
notes should be authored to fit. No `within_time_budget=true` value was forged.

## Before/after: v1 final engine vs v2 on the same input

To isolate the engine change, the final v1 builder and the v2 builder were run on
the same public Attention outline and public target template (the v2 build is
`generation-full` above).

- **v1 final deck** audited by the v2 whole-deck checker:
  - 4 `OVERFLOW_EST` errors (body/text boxes ranging from about 138pt to 356pt in height),
  - 6 `TITLE_TOO_LONG` warnings,
  - target template preservation itself was true.
- **v2 deck** audited by the same checker: 0 errors, 0 warnings; target template
  preserved.
- This is an **engine-level before/after on the same outline/material/template**,
  not the official base-Agent comparison. The platform runs that comparison.

## Visual QA and bugs fixed during v2

Representative pages (title, figure, table, chart, edited slide) were rendered
and inspected. The review found and corrected:

- body text clipped on the 8-slide architecture page under the first estimator
  (switched to word/CJK-aware wrapping with bullet indentation; rebuilt page
  fits);
- a two-column table header wrapping mid-word (minimum column width; `BLEU`
  header stays intact);
- overlapping labels on a two-series chart (dense-chart label suppression);
- titles counted twice as body overflow (title is now audited only by the
  title check);
- PDF title matching for titles that wrap across lines (normalization fixed);
- stale PDFs being used by finalize when a fresh `--render-pdf` was supplied
  (finalize now re-registers a newer/different PDF);
- caption boxes estimated from raw character counts (now use the same
  word/CJK-aware line estimation);
- route misclassification of target-template + same-design starting deck (now
  uses master/layout/theme digests plus separate migration/local-edit signals:
  same-design migration stays adapt, local changes become edit and preserve
  untouched slides);
- effective floors forcing dense templates upward (floors are
  `min(default, template base)`; template bases and requested/effective values
  are recorded);
- native charts/table data previously only checked for placement; v2 reads back
  the stored chart/table data, checks citations for visual values and warnings
  for missing captions/source metadata.

## v2.1 resubmission fixes (bundle/compliance)

- The v2 submission (45 output files / 42 Skill files) and the sibling 710 v2
  submission both returned `evaluation_error` from the external Harbor verifier;
  their ARM bundles reported **103 entries**, while the scored 710 v1 bundle had
  **95 entries**. The exact verifier cause is not visible to the author, but
  103 > 100 is the concrete common difference in the bundle metadata.
- v2.1 removes the non-required `CHANGELOG.md` and the three synthetic chart
  example files, returning the package to **38 Skill files / 41 output files**
  and expecting an ARM bundle of about **95 entries**. No engine capability or
  validation fixture was removed; chart/table data binding and tests remain in
  `scripts/` and this validation record.
- v2.1 also ports the corrected migration/local route signals and the `D/N`
  speak-note budget guidance from the 710 v2 work, and removes previous-score
  claims from the submission documents. These changes do not claim a new
  official score.

## What was not validated

- Official three-case × repetition A/B, custom scoring breakdown and hidden
  whiteboard: not available to the author.
- A real base-Agent vs Skill-Agent local A/B: not run; the before/after above is
  v1 engine vs v2 engine, and the platform owns the official comparison.
- Scan/OCR-heavy PDFs, non-Latin templates, 12pt template bodies, and every
  renderer/font combination: the engine handles the visible fixtures; additional
  runtime-specific inspection is still required. The effective-floor logic and
  unsupported-chart handling are implemented but not exhaustively matrix-tested.
- Exact talk-time/audience fit: `constraint_audit` is a rough notes estimate, not
  a proof of presentation duration.
- Source-level image identity against the original page beyond aspect/crop and
  citation checks; figures are kept as source images, but a formal image
  provenance classifier is out of scope.

## Reproduction

The packaged `scripts/selftest.py` runs generation and local-edit checks without
a PDF renderer and reports honest `partial` when no render is available. The
public `examples/README.md` gives the minimal generate/adapt/edit calls. For
full validation, provide real material/template/starting-deck inputs, produce a
real PDF with the runtime office tool, then run:

```text
intake.py -> [build_deck.py | edit_deck.py] -> render_preview.py
-> finalize_result.py (auto verify + check_deck) -> check_result.py
```

Do not treat this document as an official score. The official score is assigned
by the Playground worker from its own fixed cases and comparison.
