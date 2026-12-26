# SUBMISSION — academic-slide-evidence v4（ppt-6ad93034）

> Entry: [`SKILL.md`](SKILL.md) · Repository: https://github.com/ACCESS-HH/academic-slide-evidence · Tag `v4.0` · MIT.
> This is an independent rebuild from this challenge's own best-scoring package (v2.1, 72.0), not the shared v3 experiment. v4 has not been platform-scored yet; historical scores below are actual attempt records.

## 1. What this challenge needs

The task is academic presentation **generation and editing** inside the supplied contract: real source evidence and numbers, an editable deck, a real rendered preview, target-template fidelity, and a complete `result.json` that a reviewer can inspect without opening every artifact. Editing must preserve untouched slides and the template while changing only what was asked.

The v2.1 package already satisfied this at the highest score this challenge has received from this account (**72.0**, attempt 167799). The v3 experiment replaced its flow and scored **63.6667** (attempt 169022). v4 goes back to the v2.1 base and makes only additive, testable changes.

## 2. Why v4 — comparison-driven, not another rewrite

| version | score | what was learned |
|---|---|---|
| v1 `166720` | 67.6667 | initial working evidence/template/edit pipeline |
| v2 `167455` | 63.6667 | bigger feature set alone did not raise the result |
| **v2.1 `167799`** | **72.0** | proven best: original engine, English SKILL, manual five-step flow, complete result schema |
| v3 `169022` | 63.6667 | result-first compression + Chinese SKILL + auto-outline + single-command flow lost 8.33 points; reverted |
| v4 | pending | v2.1 base + additive review fields + edit-route hand-off fix + content/language guidance |

v4 deliberately **keeps** the v2.1 SKILL, workflow, engine, complete result and English wording. It adds:

1. **Full per-slide review surface** in `result.json`: `slides[]` with title/claim/bullets/notes/evidence/figures/tables/charts/acceptance; `template_rule_map[]` with target layout, template original values, applied values, rationale and inheritance; `font_color_layout_mapping` for fonts/colors/layout. These are **added near the top** and no old field is removed or compressed.
2. **Edit-route fix**: `finalize_result.py` now defaults to `final_outline.json` on edit (the old generic finalize example passed `built_outline.json`, which edit runs do not have). This is visible in the local edit test: edit results went from partial/no evidence to `complete` with all 6 evidence items.
3. **Additive `edit_log`** on edit results: preserved/edited/created/removed slides, ops, version records, template preservation and page diff.
4. **Content completeness guidance**: when the source supports it, 2–4 exhibits and 2–4 verbatim evidence items per content page, tables/charts for key numbers, substantive notes; use `task.md`'s language for visible text while keeping quotes verbatim.
5. **No new flow, no automatic outline draft, no forced language switch, no result compression.** The manual five-step path and all v2.1 scripts remain.

## 3. Local evidence (actual; not an official score)

| case | result | evidence |
|---|---|---|
| generation, 8 slides | **complete**, 0 warnings | verification pass; 12/12 contract fields; `check_result.py` exit 0; 447,191 B result; 8 slides + 8 rule maps |
| adapt-full, 3 slides | **complete**, 0 warnings | verification pass; 13/13 contract; check exit 0; 353,202 B |
| edit-full, 4 slides | **complete**, 0 warnings | verification pass; 9/9 contract; check exit 0; 240,985 B; `edit_log` preserved [1,3], edited [2], created [4] |

The edit result was **partial/no evidence** when finalized with the old `built_outline.json` path and became complete after the route-specific `final_outline.json` selection — a concrete fix. See `VALIDATION.md` for commands and details. These are local fixtures, not the hidden cases; the platform's own base/skill comparison determines the new score.

## 4. Contract and footprint

- Output root: `GITHUB_URL.txt` (repo + `submission/SKILL.md`), `README.md`, `SUBMISSION.md`; Skill under `submission/`.
- 39 Skill files (38 v2.1 files + `scripts/augment_result.py`); 42 output files; text-only; each file well under 500 KB; total under 2 MB.
- `result.json` retains the complete v2.1 schema and adds `slides`, `template_rule_map`, `font_color_layout_mapping`, and (on edit) `edit_log`. The old checker still exits 0.
- No credentials, binaries, hidden-case answers, invented evidence or claimed new scores.

## 5. Honest limits

- v4 is not yet platform-scored. The 72.0 history is from v2.1, not a guarantee for v4.
- LLM/harness scoring varies; public attempt scores on this challenge range widely.
- Hidden cases may use layouts/content not covered by the local fixtures; the Skill instructs the agent to inspect the actual template, evidence and contract rather than assume labels.
- The additive fields necessarily increase `result.json` size; local results remain under 500 KB. The old complete fields are preserved for reviewers/schemas that read them.
