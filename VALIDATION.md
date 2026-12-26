# VALIDATION — academic-slide-evidence v4（ppt-6ad93034）

> Local tests run 2026-12-26 (Windows, Python 3.12.14, python-pptx 1.0.2, lxml 6.1.3, Pillow 12.3.0, pypdf 7.4.0). These are local fixtures, **not the platform's hidden cases and not a platform score**. v4 has not been scored yet.

## 1. Version comparison that drove v4

Actual platform attempts:

| version | attempt | score |
|---|---|---|
| v1 | 166720 | 67.6667 |
| v2 | 167455 | 63.6667 |
| v2.1 | 167799 | **72.0** |
| v3 | 169022 | 63.6667 |

v3 replaced the v2.1 workflow with a result-first/compact/Chinese/auto-outline/single-command design and lost 8.33 points. The v4 base is therefore the exact **v2.1** submission, with only additive fields and a route fix.

## 2. What was changed and tested

- `scripts/augment_result.py` added; called automatically at the end of `finalize_result.py`.
  - Adds `slides[]`, `template_rule_map[]`, `font_color_layout_mapping` to the existing result.
  - On `edit`, adds `edit_log` (preserved/edited/created slides, ops, version records, page diff).
  - Preserves every original v2.1 key and the contract mirror; moves the review fields near the top of `result.json`.
- `finalize_result.py`: default outline selection for edit is `final_outline.json`; generate/adapt use `built_outline.json`. Passing a nonexistent explicit `--outline` previously returned no outline (hence no evidence) — the SKILL now omits `--outline` by default and explains the route default.
- `SKILL.md`: content-completeness and language guidance; finalize description updated; original five-step workflow, English phrasing and all original scripts kept.
- No auto-outline draft was added; no result compression; no forced language switch.

## 3. Local test matrix (v4 scripts)

Commands use verified fixtures from the v2.1/v3 development trees; a full run is intake → outline/ops → build/edit → render → finalize → check_result. The finalize tests below are the critical v4 path.

| case | status | result | findings |
|---|---|---|---|
| generation, 8 slides | **complete**, 0 warnings | 447,191 B | verification pass; 12/12 contract; 8 slides; 8 rule maps; 15 evidence; 1,711 notes chars; check_result exit 0 |
| adapt-full, 3 slides | **complete**, 0 warnings | 353,202 B | verification pass; 13/13 contract; 3 slides; 3 rule maps; 4 evidence; check_result exit 0 |
| edit-full, 4 slides | **complete**, 0 warnings | 240,985 B | verification pass; 9/9 contract; 4 slides; 4 rule maps; 6 evidence; edit_log preserved [1,3], edited [2], created [4]; check_result exit 0 |

The edit evidence tests are important: with the old generic `--outline /app/work/built_outline.json` on an edit run (that file does not exist), the result had no slide evidence and the checker failed; with the route-specific `final_outline.json` (and the new default), the same deck produced complete, evidence-bearing results. The edit_log's preserved/edited/created lists match the source deck (3 pages) and final deck (4 pages, slide 2 edited, slide 4 created).

## 4. Result shape (example excerpt from the generation fixture)

Top-level key order after augmentation:

```text
case_id, status, generated_at, route, title,
slides, template_rule_map, font_color_layout_mapping, augmentation,
constraints, ... (all original v2.1 fields), output_contract, ...
```

`slides[1]` (example) carries:

- `slide`, `title`, `claim`, `role`, `bullets`, `notes`, `evidence` (locator/page/quote/supports), `figures`, `tables`, `charts`, `acceptance`, `verification_status`, `template_layout`, `template_rule`.

`template_rule_map[1]` carries:

- `template_layout`, `template_master`, `placeholders_used`;
- `template_original` (layout placeholders, theme fonts/colors, base sizes, effective floors, chrome);
- `applied` (layout, title, counts, notes, font/color policy, visual fit, edit preservation);
- `rationale`, `inheritance`.

`font_color_layout_mapping` has `fonts`, `colors`, `layout`, `inheritance` with template value → applied → rationale.

The old full result fields (`slide_evidence_map`, `page_gold_standard`, `template_manifest`, `layout_mapping`, `template_inheritance`, `consistency_scan`, `verification`, `output_contract`, etc.) remain present. The v2.1 `check_result.py` checker exits 0 on all three augmented results.

## 5. Commands

```bash
# generation example (existing validated deck/PDF/work dir)
python scripts/finalize_result.py \
  --case test/generation-full/input/case.json \
  --deck test/generation-full/out/deck.pptx \
  --workdir test/generation-full/work \
  --output-dir test/generation-full/out \
  --render-pdf test/generation-full/out/render/deck.pdf \
  --route generate

# edit example: no --outline; finalize selects final_outline.json
python scripts/finalize_result.py \
  --case test/edit-full/input/case.json \
  --deck test/run-edit2/out/deck.pptx \
  --workdir test/run-edit2/work \
  --output-dir test/run-edit2/out \
  --render-pdf test/run-edit2/out/render/deck.pdf \
  --route edit

python scripts/check_result.py --result .../result.json --case .../case.json
```

(Paths above are development-tree examples; the runtime paths are `/input`, `/app/work`, `/app/output`.)

## 6. Limits / honesty

- The fixtures are local, not the official hidden cases; a platform A/B evaluation and final score remain the authority.
- v3's 63.6667 is a single scored attempt; model/judge variance is real, so the v2.1 → v4 comparison is a design decision, not a guaranteed score.
- The additive fields make result.json larger; the local files remain under 500 KB. All original fields are preserved.
- No hidden-case knowledge, fabricated previews, credentials or score claims are included.
