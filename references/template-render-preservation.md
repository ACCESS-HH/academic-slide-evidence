# Template, rendering, and preservation

## Template inheritance

An academic deck is judged partly on whether it stays inside the supplied template. Rebuilding a look-alike deck is not the same thing.

`build_deck.py` opens the template, removes its existing slides by default (unless `--keep-template-slides`), and adds new slides using the template's own slide layouts and placeholders. It inherits:

- slide size and margins;
- master shapes, footer/date/slide-number placeholders;
- layout geometry and placeholder hierarchy;
- theme fonts, colors, and effects;
- title/body/subtitle placeholder styles;
- notes master.

It does not rewrite the theme, copy fonts by name only, or recreate a style from a screenshot. The assembly report records template hashes, the layout chosen for each slide, slides removed, warnings, and a raw/canonical preservation comparison for masters, layouts, and themes. Generation verification uses canonical preservation as the primary check because python-pptx can reserialize XML while preserving meaning.

Use `template_map.json` to inspect available layouts, placeholder roles, and theme fonts/colors before authoring an outline. If you set an explicit `layout`, use a real layout name from that file; otherwise let the builder choose by `role` and content.

### Template vs starting deck

- A zero-slide `.pptx` is a style template.
- A deck with slides is a starting deck; for edits it is the source of truth. For an explicit rebuild, it may also serve as the template.
- A picture already in a master/layout is template chrome; do not mistake it for the case's scientific figure.
- If the template is unreadable, the builder can fall back to a default style and records a warning. That is a last resort. If the case supplied a template and it cannot be opened, mark the result partial; do not claim template compliance.

### Picture-placeholder safety

Some office renderers (notably the LibreOffice path used in our local tests) draw a "Double-click to add an Image" prompt on **empty PICTURE placeholders**, and can leave that prompt overlapping an inserted image even after filling the placeholder. The builder therefore avoids picture-placeholder layouts by default. It uses content/two-content layouts and adds source images as free pictures with captions.

- Do not pass `--allow-picture-placeholders` unless visual inspection in the target runtime proves the prompt is not rendered.
- If a template's only layouts use picture placeholders, prefer a content layout and a free picture; record any resulting style deviation in `assembly_report.json` and uncertainty.
- A picture must be a real raster image (PNG/JPEG). Convert SVG/EMF to raster with the runtime's tools first; do not fake an image.

## Images

- Use the actual source figure from `materials_index.json`: the caption's `region_image` (best for vector figures) or an appropriate `embedded_images` entry.
- Inspect the extracted image. Verify it contains the intended figure and not just body text from a caption region. Do not use an unviewed crop.
- The builder fits images with **contain** inside the available rectangle; it does not stretch or crop. The verifier checks for `srcRect` crop rectangles and aspect-ratio distortion and warns.
- Keep the source label, caption, and page/section locator with every figure. Evidence should cite the caption and the claim it supports.
- Do not redraw a qualitative figure from memory. If you create a chart/table from data, label it "presenter-compiled from ..." and include source rows/values.
- If a figure cannot be extracted, say so. Do not use a decorative placeholder image or invent a curve.

## Tables

- Tables are native PowerPoint tables (editable cells), not screenshots. `rows`/`csv` are normalized by the builder; the first row is a header by default.
- Values must match the source exactly. A presenter-compiled table must be labeled and cite all source values.
- Wide/long tables are compacted to fit; prefer fewer rows/columns or split the content across slides. Very small table fonts are a quality issue.
- If a table exists only as an unreadable image/vector region, use the original table image as a figure and cite the table label/page rather than typing guessed values.

## Text fitting and practical limits

The builder computes regions below titles, reserves space for captions, and sizes text/tables within slide/layout boundaries. It is an estimate, not a renderer. Text can still overflow with long titles, bullets, or ambiguous layouts.

- Use action titles that fit (roughly a few words plus a result; avoid paragraphs in title placeholders).
- Keep content slides to a handful of bullets; the verifier warns above five and on note-text overlap.
- Inspect rendered pages for title wrapping, bullet overflow, caption clipping, table compression, and image overlap.
- The verifier reports title/slide text in the rendered PDF and checks PDF page count; it does not measure exact PDF glyph boxes. Visual inspection is still required when a renderer is available.

## Fonts and export

- `render_preview.py` records declared fonts from the PPTX and PDF fonts from the rendered PDF. Subset prefixes (e.g. `ABCDEE+Calibri`) are normal.
- A declared font not seen in the PDF is a heuristic warning for substitution; inspect the rendered pages. Do not silently substitute a random font. Prefer the template's fonts; if the runtime lacks them, note the limitation rather than embedding unknown fonts.
- Use the runtime's office tool for real conversion/rendering (`office_convert`, `office_render`, or equivalent). `render_preview.py` can invoke LibreOffice if `soffice` is installed; otherwise pass the PDF produced by the office tool with `--pdf`.
- `render_preview.py` checks:
  - PDF page count vs slide count;
  - presence of each slide title's text in the corresponding rendered page (a blank/missing-glyph sanity check);
  - PDF font list and declared-font heuristic;
  - optional PNG export if PyMuPDF/poppler is available.
- No renderer → `render_status: unavailable`, no fake PDF, result partial. Do not claim "rendered successfully".

## Preservation and versioning

### Generation

The builder's assembly report records `masters_untouched_*`, `layouts_untouched_*`, `themes_untouched_*` (raw and canonical), existing template slides removed, and every adaptation. The verifier compares the final package's masters/layouts/themes with the template and reports raw/canonical results. Keep the template's style intact; do not intentionally rewrite master/layout XML.

### Edit

`edit_deck.py` writes a new PPTX with python-pptx, then merges original ZIP bytes back for all untouched parts:

- untouched slides and their rels;
- untouched notes and their rels;
- masters, layouts, themes;
- other package parts not affected by the edit.

Touched/created parts use the new bytes. The edit report records `untouched_slides_expected`, raw-identical count, master/layout/theme preservation, created/deleted parts, and the merge info. This is the evidence that a local edit did not damage the rest of the deck. `finalize_result.py` also writes a source-vs-final `page_diff.json` (titles, body text, notes, added/removed/changed slides) plus the op-level `version_diff.json`.

### Version records

- finalize copies the final deck to `/app/output/versions/deck_v1.pptx` for generation or `deck_v2.pptx` for an edit route (source = version 1 when identifiable).
- `version_records` includes path, sha256, slide count, kind, version, and timestamp.
- `change_log.json` includes changes and version records; `run.log` includes pipeline events and key artifacts.
- The source deck is never modified. Roll back by rerunning `edit_deck.py` from the source with a revised `ops.json`; keep candidates/tags if doing multiple rounds.

## Acceptance checks this supports

The final output should make it possible for a reviewer to verify:

1. slide count, order, roles, title/claim, speaker notes, and export exist;
2. every slide's evidence locator/quote is accurate; no invented numbers/citations/figures;
3. the template's master/layout/theme/fonts/colors/footer are preserved (and untouched slides for edits);
4. the rendered PDF matches the slide count and has visible titles/fonts; visual inspection is recorded in the report/limitations;
5. source file, page gold standard, export, per-page diff, run log, and version records are present and linked from `result.json`.
