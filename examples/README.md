# Example: synthetic spaced-repetition fixture

Everything in this directory is **illustrative**. `example_material.md` is an invented fixture, not a real study, and `example_result.json` is a schematic output, not an official test result. Do not copy these values into an official case.

## Files

| File | What it shows |
|---|---|
| `example_case.json` | A 3-slide, 4-minute case with a template constraint and the eight common output-contract fields. |
| `example_material.md` | A clearly synthetic research fixture with an abstract, method, results, and limitations. |
| `example_outline.json` | A valid generation plan with exact evidence quotes, a native table, notes, narrative, decisions, and an open issue. |
| `example_ops.json` | Illustrative edit operations for a separate 3-slide synthetic starting deck; shows title/body/subtitle/notes edits and an added result slide. |
| `example_result.json` | A schematic result shape with the contract mirror and page evidence map. The note explains that a run without a renderer is partial. |

## Minimal generation call

The submission package ships only text files, so it cannot ship a `.pptx` template. Use any real `.pptx` as `template.pptx` to exercise template preservation; if none is supplied, the builder uses its clean fallback style and records a warning.

```bash
mkdir -p /tmp/example-in /tmp/example-work /tmp/example-out
cp /skills/weekly-skill/examples/example_case.json \
   /skills/weekly-skill/examples/example_material.md /tmp/example-in/
# Optional: copy a real template to /tmp/example-in/template.pptx

python /skills/weekly-skill/scripts/intake.py \
  --input /tmp/example-in/example_case.json \
  --workdir /tmp/example-work --output-dir /tmp/example-out

python /skills/weekly-skill/scripts/build_deck.py \
  --outline /skills/weekly-skill/examples/example_outline.json \
  --template /tmp/example-in/template.pptx \
  --out /tmp/example-out/deck.pptx \
  --report /tmp/example-work/assembly_report.json --workdir /tmp/example-work

# Render /tmp/example-out/deck.pptx with the runtime's office tool to a PDF,
# copy it to /tmp/example-out/render/deck.pdf, then register it:
python /skills/weekly-skill/scripts/render_preview.py \
  --pptx /tmp/example-out/deck.pptx --pdf /tmp/example-out/render/deck.pdf \
  --outdir /tmp/example-out/render

python /skills/weekly-skill/scripts/verify_deck.py \
  --deck /tmp/example-out/deck.pptx --outline /tmp/example-work/built_outline.json \
  --workdir /tmp/example-work --out /tmp/example-out/verification.json \
  --render-report /tmp/example-out/render/render-report.json

python /skills/weekly-skill/scripts/finalize_result.py \
  --case /tmp/example-in/example_case.json --deck /tmp/example-out/deck.pptx \
  --outline /tmp/example-work/built_outline.json \
  --workdir /tmp/example-work --output-dir /tmp/example-out

python /skills/weekly-skill/scripts/check_result.py \
  --result /tmp/example-out/result.json --case /tmp/example-in/example_case.json
```

If the optional template is absent, remove `--template` (or leave it pointing at a missing file; the builder records the fallback). If no PDF renderer is available, the preview stays null and the final status is partial—that is the honest path.

## Minimal edit call

`example_ops.json` assumes a synthetic 3-slide starting deck with title/problem/method slides. The documented edit route is:

```bash
python /skills/weekly-skill/scripts/inspect_deck.py \
  --deck /tmp/example-in/starting_deck.pptx \
  --outline /tmp/example-work/final_outline.json \
  --out /tmp/example-work/deck_inventory.json \
  --brief /tmp/example-work/deck_brief.md --workdir /tmp/example-work

# Author final_outline.json for the final 4-slide order (title, problem,
# untouched method, added result) and copy/edit the example ops.
python /skills/weekly-skill/scripts/edit_deck.py \
  --deck /tmp/example-in/starting_deck.pptx \
  --ops /skills/weekly-skill/examples/example_ops.json \
  --out /tmp/example-out/deck.pptx \
  --report /tmp/example-work/edit_report.json --workdir /tmp/example-work
```

Read `edit_report.json` for preservation and overlap warnings, then verify with `final_outline.json`, render, finalize, and check as above. The example does not ship a starting deck because the submission package is text-only.

## What the example demonstrates

- The evidence objects use verbatim sentences from the synthetic fixture.
- The result page: a title, a problem/method page, and a results page with a native table and a limitation caveat.
- Speaker notes are on every slide and do not merely repeat bullets.
- The deck claims only what the fixture states; the synthetic nature is stated repeatedly and in `open_issues`.
- The result schema mirrors all contract fields and keeps the evidence map/page notes explicit.
