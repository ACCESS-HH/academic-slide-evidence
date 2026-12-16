# Input, resources, and route

## What the runtime gives you

`/input/case.json` is the structured case. The case directory normally also has `task.md` and the actual material, template, or starting deck. The task text is part of the contract; read it, not just the JSON.

Typical `case.json`:

```json
{
  "case_id": "example-case",
  "instruction": "Create an 8-slide academic presentation for a graduate seminar...",
  "materials": ["paper.pdf"],
  "constraints": {
    "audience": "graduate ML seminar",
    "duration_minutes": 10,
    "slide_count": 8,
    "template": "template.pptx"
  },
  "output_contract": {
    "editable_pptx": "Path to the editable .pptx deck",
    "slide_count": "Final slide count",
    "slide_evidence_map": "Per-slide evidence with locator and verbatim quote",
    "speaker_notes": "Speaker notes for every slide",
    "rendered_preview": "Rendered PDF preview path",
    "narrative_summary": "Problem/method/results/limitations summary",
    "uncertainty": "Honest uncertainties",
    "changes": "Version/change records"
  }
}
```

Real cases can vary:

- `case_id` / `id` / `caseId`.
- `materials` as a list of paths or objects; the case directory is also scanned for files.
- `constraints` field names such as `slide_count`, `target_slides`, `max_slides`, `min_slides`, `audience`, `duration_minutes`, `duration_min`, `language`, `template`.
- A template can be a zero-slide `.pptx`, a styled deck to clean, or a starting deck; a separate starting deck can also be present.
- `output_contract` can be a dict of field descriptions, a list of field objects/names, a string, or absent. The intake also recognizes metadata wrappers such as `{"schema_version": 1, "fields": {...}}`. Unknown/missing fields are recorded honestly; they are never guessed.

## Intake

```bash
python /skills/weekly-skill/scripts/intake.py \
  --input /input/case.json --workdir /app/work --output-dir /app/output
```

`intake.py` reads the case, discovers files under the input directory (excluding `/app/work` and `/app/output` so reruns do not re-ingest their own outputs), classifies roles, analyzes presentations, parses materials, and writes:

- `case_brief.md`: route, constraints, template/deck inventory, parsed material summary, captions/tables, warnings, and next steps. **Read this first.**
- `case-parsed.json`: normalized fields, `route_hint`, `route_evidence`, `constraints`, `constraint_evidence`, `keyword_scan`, `output_contract_fields`, `output_contract_spec`, file roles, instruction sources, warnings.
- `materials_index.json`: each material with pages, headings, `title_guess`, `abstract`, captions (figures/tables), images, extracted tables, and warnings.
- `template_map.json`: templates and presentation analysis (slide count, layouts, placeholders, theme fonts/colors, sizes).
- `deck_inventory.json` and, for edit routes, `outline_from_deck.json`: detailed slide-level starting-deck inventory and a skeleton final outline.
- `case_brief.md` is also copied to the output directory.
- `/app/output/result.json`: a contract-complete skeleton (`status: partial`) that finalize will replace with the real result.

## Route classification

The classifier uses the presence and role of presentations plus the task wording:

| Inputs | Wording | Route |
|---|---|---|
| Template with zero slides only | generate / create / rebuild | generate |
| Starting deck with slides | edit / revise / compress / change / add / remove / preserve | edit |
| Starting deck and template | generate intent | generate (template may be the starting deck) |
| Starting deck and template | edit intent | edit (template may be a style reference) |
| Ambiguous presentations | unknown | `edit-or-generate`; read task.md and decide |

`case-parsed.json` includes `route_evidence.presentation_files`, `.templates`, `.starting_decks`, `.ambiguous_presentations`, edit/generate keyword flags, instruction sources, and an explanatory note. These are evidence for the decision, not a substitute for reading the instruction.

For edits, the existing slides are the source of truth for untouched content. Do not rebuild them just because a template is also present.

## Constraint handling

1. Explicit case fields win.
2. If no explicit target exists, the instruction can provide a slide count, max, min, range, duration, audience, or language hint. The intake records these as `*_hint` or evidence alongside `constraint_evidence`; use them only when they are unambiguous.
3. The outline's `meta` can restate the target; it must not contradict the case.
4. If no count is available, choose a defensible count from the narrative and record the assumption in `decisions`.
5. Enforce slide budget during planning: each slide must earn its place. The builder can drop excess slides if a `target_slides`/`max_slides` is supplied, but agent-authored cuts are better and should be explained.

## Output contract

`core.contract_spec_from_case` finds `output_contract` (and common camelCase/alternative names) at the top level or in a nested object. `contract_fields()` accepts:

- a dict of field names → descriptions;
- a list of fields or field objects (`name`/`field`/`id`/`key`);
- a comma/newline-separated string;
- a metadata wrapper with a single `fields` or `properties` container.

`finalize_result.py` maps common field names and descriptions to real values:

- deck/presentation file path, slide count, title, case id, status;
- page evidence map, speaker notes, rendered preview, verification/self-check;
- narrative summary, sources, uncertainty, changes, decisions, version records;
- page gold standard, template, fonts, page/version diff, artifacts;
- Chinese equivalents of these concepts.

Every contract field is written at the top level and inside `output_contract` as `{"value": ..., "null_reason": ...}`. If a field cannot be mapped, it is `null` and the reason is recorded in `null_reasons` and `unanswered`; status becomes `partial`. Do not hand-invent a value for an unknown field—add a clearer field alias in the mapping only if the meaning is genuinely determined by the case description.

## Material parsing

`parse_sources.py` handles PDFs, text/Markdown, DOCX, PPTX, CSV, XLSX, and images.

- PDF: prefers PyMuPDF (`fitz`) when available for text, images, captions, table extraction, and page renders; falls back to pypdf. It detects figure/table captions, embedded images, and optional region renders. If no text backend is available it can use a sidecar text next to the PDF.
- Other documents: text/paragraph extraction; DOCX tables; CSV/XLSX previews and CSV exports.
- Images: dimensions, mode, OCR-need hints; they can be source figures only when their content is actually inspected.

Useful `materials_index.json` fields:

```json
{
  "path": "paper.pdf",
  "kind": "pdf_document",
  "status": "ok",
  "backend": "pymupdf",
  "pages": [{"page": 1, "text": "..."}],
  "title_guess": "...",
  "abstract": "...",
  "headings": [{"text": "3 Model Architecture", "page": 3}],
  "captions": [
    {"kind": "figure", "label": "Figure 1", "page": 3,
     "caption": "The Transformer - model architecture",
     "region_image": ".../figures/region_p03_Figure_1_1.png",
     "embedded_images": [".../figures/embedded_p03_xref12.png"]}
  ],
  "tables": [
    {"label": "Table 2", "page": 8, "rows": 5, "cols": 4,
     "csv": ".../tables/paper_p08_table1.csv", "preview": [["..."]]}
  ],
  "images": [{"path": "...", "page": 3, "width": 1000, "height": 600}],
  "warnings": []
}
```

- For a paper figure, use the caption's `region_image` when available (it covers the figure area including vector artwork), or a specific `embedded_images` path for a subfigure. Read it to confirm it contains the intended visual.
- For a paper table, prefer `tables[].csv` and a native table in the slide; use the table's page and label for the locator. If PyMuPDF could not extract the table, use the caption/region image and record the limitation instead of typing guessed numbers.
- For text/Markdown materials, page numbers may not exist; use a section locator such as `Abstract` or `Results` and set `page` to null. The evidence check searches the whole material.
- If multiple materials are present, add a `file` (basename or path) to the evidence object so the verifier can scope the search. Without it, all parsed sources are searched.
- OCR/scanning: if `needs_ocr` or extraction quality is poor, use the provided PDF/OCR/text tooling to create a sidecar text file or extracted images, rerun intake, and cite the sidecar/actual page. Never invent page text.

## Template/starting deck roles

- A zero-slide presentation is a **style template**: all generated slides should use its masters, layouts, theme fonts/colors, and footer/chrome conventions.
- A presentation with slides is a **starting deck**: edit cases use the existing slides and preserve untouched ones. It can also serve as a style source for a generate route if the instruction says to rebuild.
- A picture in a template master/layout is style chrome, not evidence of the case's scientific content. Do not map it as a scientific figure.
- The builder removes existing template/starting-deck slides by default when generating; `--keep-template-slides` keeps them. Record this adaptation in `assembly_report.json`.

## Warnings and honesty

The intake records route/contract ambiguities, missing files, extraction errors, missing renderers, and OCR needs in `case_brief.md`/`case-parsed.json`. Carry material limitations into `uncertainty`; do not turn a warning into a factual claim. A result with a missing preview, missing evidence, or an unresolved contract field must be `partial` with reasons.
