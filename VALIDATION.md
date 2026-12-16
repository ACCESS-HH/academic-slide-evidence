# Validation record

This document records local, reproducible validation of `academic-slide-evidence`. It is **not** the official 3-case Playground A/B evaluation, and no official score is claimed. The hidden test cases/whiteboard were not accessible in the authoring environment.

## Environment

- Python 3.12.14
- `python-pptx` 1.0.2, `lxml` 6.1.3, `Pillow` 12.3.0, `pypdf` 7.4.0
- `PyMuPDF` is optional; the pypdf path is used when it is absent. The PyMuPDF path was also exercised with a separate interpreter that has `fitz` (9 captions, 4 tables, 15 page renders on the test PDF).
- PDFs for the full-complete tests were produced by the authoring environment's office conversion tool. The packaged selftest does not assume a particular office tool and records `unavailable` when none is available.
- No hidden case material was used. The real-paper test used the public **Attention Is All You Need** paper (arXiv 1706.03762v7); the other fixtures are explicitly synthetic.

## 1. Synthetic self-test (`scripts/selftest.py`)

The selftest generates a synthetic fixture, a template, a starting deck, an edit case, and runs the actual scripts as subprocesses. It ships no binary test artifacts.

```bash
python /skills/weekly-skill/scripts/selftest.py
```

Result in the authoring environment (no LibreOffice in the DSH Python, so the external office tool was not used inside the selftest):

| Metric | Generation | Edit |
|---|---|---|
| Result status | partial (no PDF renderer) | partial (no PDF renderer) |
| Slide count | 3 / 3 | 4 / 4 |
| Speaker-note coverage | 3/3 | 4/4 |
| Page-evidence coverage | 3/3 | 4/4 |
| Verification | 0 hard failures; only render-unavailable warning | 0 hard failures; generic-title warning on an intentionally untouched slide + render-unavailable warning |
| Template preservation | masters/layouts/themes raw+canonical true for original parts | masters/layouts/themes raw+canonical true |
| Edit preservation | n/a | 1/1 untouched slide raw-identical |
| Page diff | plan-vs-final, no changed slides | changed [1,2], added [4], removed [] |
| Contract fields | 7 filled, 1 null with reason (`rendered_preview`) | 7 filled, 1 null with reason (`rendered_preview`) |
| Version records | 1 | 2 (source + edited) |
| `check_result.py` | pass | pass |
| Overall selftest | `status: ok`, exit 0 | |

Before/after for the synthetic edit route:

| | Starting deck | Final edited deck |
|---|---|---|
| Slides | 3 | 4 |
| Titles | `SweetSpot (draft)`, `Problem`, `Method` | `SweetSpot: a synthetic spaced-repetition study`, `Fixed schedules ignore forgetting curves`, `Method` (untouched), `Recall rises from 61% to 78% in the synthetic fixture` |
| Slides with speaker notes | 1/3 | 4/4 |
| Page-evidence mappings | none in the starting deck | 4/4 |
| Template preservation | baseline | masters/layouts/themes raw-identical |
| Untouched method slide | baseline | 1/1 raw-identical |

The only null contract field in this selftest is `rendered_preview`, because the authoring DSH Python had no renderer. The finalize logic correctly marks such results partial and the checker accepts the explained null. This is the intended honest behavior, not a pipeline failure.

## 2. Real-paper generation test (authoring environment, office-rendered)

- Input: public Attention Is All You Need PDF (15 pages) parsed by the pypdf path.
- Template: a locally generated zero-slide template (the real challenge templates are supplied at runtime).
- Outline: 8 slides authored by the agent with exact quotes, original figures, a native table, notes, and narrative.
- PDF: produced by the office conversion tool; registered with `render_preview.py`.
- Final run:

| Check | Result |
|---|---|
| Slide count | 8 |
| Speaker notes | 8/8 |
| Page evidence | 8/8 |
| `verify_deck.py` | **19 pass / 0 warn / 0 fail** |
| Template masters/layouts/themes | original parts raw+canonical preserved; new theme2 part created for added content |
| Rendered PDF | 8 pages, page count matches, all title text present |
| Contract fields | 8/8 |
| `result.json` status | **complete** |
| `check_result.py` | pass |
| Visual spot-check | title slide, architecture figure slide, results table slide inspected via office render; no placeholder prompts or cropped figures observed |

During the first local run the verifier reported two advisory numeric issues: a venue year in a figure caption was not covered by the cited page, and closing-slide numbers (28.4/41.8) were repeated without re-citing the abstract. The outline was corrected (caption cleaned; abstract quotes added to the closing slide), the deck rebuilt, re-rendered, and the final run was 0 warnings. This demonstrates the intended corrective loop rather than suppressing warnings.

## 3. Edit test with a real rendered preview (synthetic fixture)

Same synthetic fixture as the selftest, but the final edited deck was converted by the office tool and registered as a real PDF:

| Check | Result |
|---|---|
| Final slides | 4 |
| Speaker notes | 4/4 |
| Page evidence | 4/4 |
| `verify_deck.py` | **16 pass / 1 advisory warn / 0 fail** |
| Advisory warning | untouched page title `Method` is generic; left unchanged to preserve the source page byte-for-byte |
| Untouched slide preservation | **1/1 raw-identical** (`ppt/slides/slide3.xml`) |
| Master/layout/theme preservation | raw true, canonical true |
| Page diff | changed [1,2], added [4], removed [] |
| Rendered PDF | 4 pages, page count matches |
| Contract fields | 8/8 |
| `result.json` status | **complete** |
| `check_result.py` | pass |
| Version records | source v1 + edited v2 |

The untouched-slide warning is reported, not hidden. A real user can decide whether to accept the style of the preserved page or explicitly authorize touching it; the edit pipeline itself does not silently modify it.

## 4. Additional local edit checks

Earlier local edit tests (source deck 3 slides; ops include text replacement, notes, move/duplicate/add, delete, image insert, and figure slide addition) confirmed:

- package raw restoration preserved untouched slides and masters/layouts/themes;
- move/duplicate/add/delete operations produced valid decks that reopened with python-pptx and rendered;
- deleting and then adding a slide with the same part name was handled by created-slide tracking (the new slide bytes were used);
- inserting a picture over existing body text now produces an overlap warning in `edit_report.json` and `result.uncertainty`;
- source-vs-final `page_diff.json` reports changed/added/removed pages and per-page note/text diffs.

These tests are not all included as package selftests because they require binary fixtures; the packaged selftest covers the generation route, an add_slide-with-table edit, preservation, and rendering-unavailable honesty using a runtime-generated fixture.

## 5. Fair comparison protocol

The official comparison is run by the Playground Worker with the fixed 3 cases, fixed inputs/templates, and three repetitions per condition (base Agent vs Skill Agent). This package does not ship hidden cases or whiteboard answers.

For a reproducible comparison, both conditions can be evaluated with the same deterministic checks:

1. **Completion**: deck opens; slide count/order roles; notes coverage; export exists.
2. **Evidence integrity**: every slide has a mapping; quotes found in actual sources; cited page consistent; numeric tokens supported by evidence/page/source; figure/table labels aligned.
3. **Template fidelity**: master/layout/theme content preserved; for edits, untouched slides/parts raw-identical.
4. **Render fidelity**: PDF page count matches; title text present; font list sane; no placeholder prompts in inspected pages.
5. **Contract**: all output_contract fields mirrored; nulls have reasons; status not overstated.
6. **Cost/effort signals**: model requests, tool calls, pages reworked, validation/render rounds, manual edits. These are recorded by the platform/harness, not invented here.

The skill's `verify_deck.py` and `check_result.py` are public and can be applied to both base and skill outputs; `render_preview.py` records the render facts. The local edit before/after table above is a mechanical example, not the official A/B.

## 6. Reproduce the local checks

```bash
# The packaged selftest (no hidden data, no binaries shipped).
python /skills/weekly-skill/scripts/selftest.py

# On a real case, after generating/editing and registering a PDF:
python /skills/weekly-skill/scripts/verify_deck.py \
  --deck /app/output/deck.pptx --outline /app/work/built_outline.json \
  --workdir /app/work --out /app/output/verification.json \
  --render-report /app/output/render/render-report.json
python /skills/weekly-skill/scripts/finalize_result.py \
  --case /input/case.json --deck /app/output/deck.pptx \
  --outline /app/work/built_outline.json \
  --workdir /app/work --output-dir /app/output
python /skills/weekly-skill/scripts/check_result.py \
  --result /app/output/result.json --case /input/case.json
```

## 7. Known limitations of this validation

- No hidden-case access: local tests cannot predict the official fixed-case scores.
- The authoring environment's PDF renderer was external to the DSH Python; the selftest therefore stops at partial when run there. The complete render paths were validated separately with the office tool.
- Public Attention paper and synthetic fixtures are easier to inspect than a random hidden paper; real cases may contain scanned pages, exotic layouts, or missing material. The failure-playbook covers these, but they remain environment-dependent.
- Text overflow and visual quality are checked by layout estimates plus rendered-page inspection, not by formal geometry proof.
- Only raster source figures are supported; vector table/figure extraction depends on the PDF backend and may require the provided PDF/OCR tools.
- The local test template was generated for validation; the official runtime templates were not available. Template preservation logic and raw edit preservation were tested on that template and on multiple synthetic decks, not on the hidden master files.
