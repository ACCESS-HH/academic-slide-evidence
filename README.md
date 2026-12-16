# academic-slide-evidence

A text-only **Agent Skill** that builds and edits evidence-traceable academic `.pptx` decks inside a supplied master/layout template. Written for the Agentic Science Playground task **「学术 PPT 生成与编辑」 / "Academic Presentation Generation and Editing" (challenge `ppt-6ad93034`, ARMI:2611.000074v3)**.

- Public repo: https://github.com/ACCESS-HH/academic-slide-evidence
- Runtime entry point: `SKILL.md` (valid `name`/`description` frontmatter)
- Evaluation install path assumed by the commands: `/skills/weekly-skill`
- Inputs: `/input/case.json` + actual files; work under `/app/work`; results under `/app/output`

> This repository contains the skill and its **synthetic** examples only. It contains no official hidden-case material, prepared answers, credentials, or binary documents. Local validation artifacts mentioned below are generated at runtime and are not checked in.

## Why this skill

Turning a paper into a talk is mostly editorial work: deciding what earns a slide, what gets cut, which number or figure belongs on which page, and how to keep the talk inside a house template. General assistants often fail at the checkable parts:

- overfull slides copied from the abstract or body;
- numbers rounded or taken from memory;
- captions/figure labels that do not match the source;
- template fonts, colors, masters, or footers overwritten;
- untouched slides damaged by a local edit;
- fonts substituted, text overflowing, or images cropped after export;
- no honest evidence map, no speaker notes, and no reproducible version/change record.

`academic-slide-evidence` makes those parts deterministic and reviewable. The agent authors the scientific narrative and claims; the skill handles intake, template-aware assembly, surgical edits with byte-level preservation, evidence/number verification, render checks, and output-contract mirroring.

## Features

- **Two routes**
  - *generate*: outline -> template-aware deck using real masters/layouts/placeholders, native tables, original figures, notes.
  - *edit*: local operations against a starting deck; untouched slides, notes, masters, layouts, and themes are restored byte-for-byte from the source package.
- **Evidence first**: every slide is mapped to a locator + page + verbatim quote. The verifier searches the actual parsed source and reports quote/page and numeric-token mismatches.
- **Numbers checked**: visible numeric tokens are compared with cited evidence/pages and the source; unsupported tokens are flagged for correction.
- **Template preservation**: uses the supplied master/layouts/theme; generation checks canonical preservation, edits prove raw preservation of untouched parts.
- **Renderer safety**: avoids empty PICTURE-placeholder layouts because some office renderers draw “Double-click to add an Image” prompts on them.
- **Real export check**: page count, titles present in the rendered PDF, font list, and optional PNGs. Never fabricates a PDF.
- **Contract-complete result**: every original `output_contract` field is mirrored at top level and under `output_contract`, with explicit null reasons and an honest `complete`/`partial` status.
- **Review artifacts**: `evidence_map.json`, `speaker_notes.md`, `page_gold_standard.json`, `page_diff.json`, `change_log.json`, `run.log`, versioned deck, verification and render reports.
- **Recovery**: documented failure playbook for missing deps, scanned/flawed PDFs, missing figures, renderer gaps, edit-target misses, and contract gaps.

## Requirements

Tested with Python 3.12.14 and:

| Package | Tested | Notes |
|---|---|---|
| `python-pptx` | 1.0.2 | Required for editable deck assembly/editing. |
| `lxml` | 6.1.3 | Required. |
| `Pillow` | 12.3.0 | Required for image inspection. |
| `pypdf` | 7.4.0 | PDF fallback backend. |
| `PyMuPDF` | optional | Preferred PDF parser (text/captions/tables/page renders); the pypdf path is used when absent. |

`requirements.txt` lists installable minimums. Runtime office conversion uses the platform's presentation/office tool (for example `office_convert`/`office_render`) or LibreOffice if installed.

## Quick start

The evaluation runtime installs the skill; commands use `/skills/weekly-skill`. The full minimal example, including a synthetic fixture and invocation, is in [`examples/README.md`](examples/README.md).

```bash
# 1. Intake the case.
python /skills/weekly-skill/scripts/intake.py \
  --input /input/case.json --workdir /app/work --output-dir /app/output

# 2A. Generation: author /app/work/outline.json, then:
python /skills/weekly-skill/scripts/build_deck.py \
  --outline /app/work/outline.json --template "<template.pptx>" \
  --out /app/output/deck.pptx --report /app/work/assembly_report.json --workdir /app/work

# 2B. Edit: author final_outline.json and ops.json, then:
python /skills/weekly-skill/scripts/edit_deck.py \
  --deck "<starting.pptx>" --ops /app/work/ops.json \
  --out /app/output/deck.pptx --report /app/work/edit_report.json --workdir /app/work

# 3. Render with the runtime office tool, copy the PDF to /app/output/render/deck.pdf, then:
python /skills/weekly-skill/scripts/render_preview.py \
  --pptx /app/output/deck.pptx --pdf /app/output/render/deck.pdf --outdir /app/output/render

# 4. Verify (generation uses built_outline.json; edit uses final_outline.json).
python /skills/weekly-skill/scripts/verify_deck.py \
  --deck /app/output/deck.pptx --outline /app/work/built_outline.json \
  --workdir /app/work --out /app/output/verification.json \
  --render-report /app/output/render/render-report.json

# 5. Finalize and check the contract.
python /skills/weekly-skill/scripts/finalize_result.py \
  --case /input/case.json --deck /app/output/deck.pptx \
  --outline /app/work/built_outline.json --workdir /app/work --output-dir /app/output
python /skills/weekly-skill/scripts/check_result.py \
  --result /app/output/result.json --case /input/case.json
```

See `SKILL.md` for the complete step-by-step protocol and the non-negotiables. Read only the references you need from `references/`.

## Repository map

| Path | Role |
|---|---|
| `SKILL.md` | Loadable skill entrypoint (workflow, rules, commands). |
| `references/` | Detailed schemas and playbooks (route, outline, edit ops, evidence/numbers, template/render, result contract, failures, quick prompt). |
| `scripts/intake.py` | Case/file/template/material intake; route/constraints; case brief; skeleton result. |
| `scripts/parse_sources.py` | PDF/text/DOCX/PPTX/CSV/XLSX/image extraction, captions, figures, tables, page renders. |
| `scripts/pptx_common.py` | Low-level python-pptx/XML/template helpers. |
| `scripts/core.py` | Shared contract/text/json/log helpers. |
| `scripts/inspect_deck.py`, `build_deck.py`, `edit_deck.py`, `page_diff.py` | Inventory, template-aware assembly, surgical edits, and per-page diffs. |
| `scripts/verify_deck.py` | Evidence/number/template/render verification. |
| `scripts/render_preview.py` | Honest PDF registration/rendering checks. |
| `scripts/finalize_result.py` | Contract mapping, evidence map, notes, gold standard, diff, version/run logs. |
| `scripts/check_result.py` | Mechanical result/contract/artifact check. |
| `scripts/selftest.py` | Reproducible synthetic generation+edit self-test (no binaries shipped). |
| `examples/` | Synthetic fixture, case, outline, ops, illustrative result, invocation. |
| `SUBMISSION.md` | Required task submission narrative (好任务/好作品/好效果). |
| `VALIDATION.md` | Detailed local validation record and A/B protocol. |
| `requirements.txt` | Tested/minimum Python dependencies. |
| `LICENSE` | MIT license. |
| `GITHUB_URL.txt` | Public work link (first line) and skill entrypoint (second line). |
| `references/failure-playbook.md` | Known failure modes and recovery. |

## Validation snapshot

Full details and commands are in [`VALIDATION.md`](VALIDATION.md). Summary from the authoring environment:

| Test | Result |
|---|---|
| **Real paper, generation** (`Attention Is All You Need`, real PDF via office tool) | 8 slides; 8/8 notes; 8/8 evidence; verification **19 pass / 0 warn / 0 fail**; original template master/layout/theme parts preserved (raw+canonical); rendered PDF 8 pages; contract **8/8**; `status: complete`; `check_result` pass. |
| **Real PDF, edit** (synthetic fixture, office-rendered) | 4 slides; 4/4 notes/evidence; verification **16 pass / 1 advisory warn / 0 fail** (generic title on an intentionally untouched slide); **1/1 untouched slide raw-identical**; masters/layouts/themes raw preserved; page diff: changed 1,2, added 4; 2 version records; contract 8/8; `status: complete`; `check_result` pass. |
| **Packaged selftest, no external renderer** | Generation 3 slides (3/3 notes/evidence), edit 4 slides (4/4 notes/evidence); 0 hard verification failures; template/edit preservation and page diff pass; `check_result` pass. Result is `partial` with only `rendered_preview` null because the authoring environment has no PDF renderer for the selftest; this is the designed honest behavior. |

The local real-paper test is **not** an official hidden-case result and no benchmark score is claimed here. The Playground worker runs the fixed 3-case A/B and records the official comparison.

The reason `rendered_preview` can be null in the selftest: the skill package is text-only and the authoring DSH Python had no LibreOffice; the outer authoring environment's office conversion tool was used to validate the full-complete paths. The rendered preview is the only contract field that becomes null when no renderer exists; all evidence/notes/template/edit checks still run.

## Design boundaries

- The agent, not the scripts, decides what the paper's main message is and which claims deserve slides. The scripts do not generate scientific content.
- Only raster figures are placed; SVG/EMF must be converted by runtime tools. Charts are not redrawn from memory.
- No web search, literature review, or scientific data analysis.
- Text overflow/layout checks are estimate-based; visual inspection of rendered pages is required when a renderer exists.
- PDF extraction can miss vector tables or interleave columns; the failure playbook explains OCR/sidecar/region-render recovery.
- No prepared answers, hidden-case data, or credentials are included.

## License

MIT — see [`LICENSE`](LICENSE).

## Related work and acknowledgement

The task prompt and the Agentic Science Playground interface conventions inspired this work. Public academic-slide skill packages and the challenge's published reference attempts were reviewed for problem framing and interface expectations; this implementation, documentation, synthetic fixtures, and tests were written independently. No third-party code, hidden case data, or prepared answers were copied.
