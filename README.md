# Playground submission — academic-slide-evidence v4（ppt-6ad93034）

Academic slide generation and editing, built from the **v2.1 package that scored 72.0** (the best score for this challenge so far), not from the v3 result-first experiment (63.67). v4 keeps the proven v2.1 engine, English SKILL, manual five-step workflow and complete result schema, and adds only low-risk review fields and a route fix. It is independent of the sibling 710 package.

- Challenge: Agentic Science Playground `ppt-6ad93034` — 学术 PPT 生成与编辑
- Skill entry: `SKILL.md` (installed as `/skills/weekly-skill`)
- Public work: https://github.com/ACCESS-HH/academic-slide-evidence (branch main; tag `v4.0`)
- Submission notes: `SUBMISSION.md`
- Local validation: `VALIDATION.md`
- Examples/references: `examples/`, `references/`
- GitHub pointer: `GITHUB_URL.txt` (line 1 repo; line 2 `SKILL.md` in the repository, `submission/SKILL.md` in the output bundle)

## Honest score history

| version | attempt | actual score | note |
|---|---|---|---|
| v1 | 166720 | 67.6667 | initial scored package |
| v2 | 167455 | 63.6667 | platform re-evaluated after the 402 verifier outage |
| v2.1 | 167799 | **72.0** | best score so far; this is v4's base |
| v3 | 169022 | 63.6667 | result-first/compact/Chinese/auto_outline experiment; lower, so reverted |

v4 has not been scored yet. Historical scores are recorded for comparison only; no new score is claimed.

## Why v4

v3 tried to replace the workflow with a single-command, result-first, Chinese, auto-outline pipeline. Its actual score dropped from 72.0 to 63.6667. The comparison points to what worked and what did not:

- **Keep** the v2.1 engine, English SKILL, explicit manual steps, complete `result.json`, and original contract/status semantics.
- **Do not** force the result-first compressed schema, automatic outline drafts, or a new language policy. The v2.1 full result was not a problem in practice.
- **Add, without removing**, the review fields that the public 83-score worklogs found useful: full `slides[]`, per-page `template_rule_map[]`, and `font_color_layout_mapping`. They are inserted near the top of `result.json`; every original v2.1 key remains.
- **Fix the edit hand-off**: `finalize_result.py` now selects `final_outline.json` by default on the edit route (the old generic example passed `built_outline.json`, which does not exist on edit cases). Edit results also receive an additive `edit_log` (preserved/edited/created slides, ops, version records, template preservation).
- **Improve content completeness and language guidance** in the SKILL: when the source supports it, use 2–4 exhibits and 2–4 verbatim evidence items per content page, use tables/charts for key numbers, write substantive notes, and follow `task.md`'s language for visible text while keeping quotes verbatim.

## What the Skill does

The v2.1 engine is retained in full:

- target-template analysis (masters/layouts/placeholders/theme/type ladders/chrome), route-faithful generation/adaptation/local editing, source-preserving edits;
- original figures with aspect-true contain, native tables and native charts bound to real values, captions and source locators;
- evidence and numeric support checks, speaker notes, whole-deck template/format/PDF audit, `constraint_audit`, source coverage, page gold standard, version/page diffs, contract mapping;
- explicit render step and auto verify + check in finalize.

The new `scripts/augment_result.py` is called automatically at the end of `finalize_result.py`; it is additive and idempotent. A reviewer can read `slides[]` for the complete per-slide content and `template_rule_map[]` for the template original → applied record without unpacking every artifact.

## Workflow (unchanged v2.1 path)

```bash
# 1. Intake / route / template scan; generate or extract source material.
python scripts/intake.py --case /input/case.json --workdir /app/work --output-dir /app/output
# author work/outline.json (or final_outline.json + ops.json on edit)

# 2. Build / edit; render the real PDF with the runtime office tool.
# 3. Verify + finalize (auto audit); outline is selected by route:
python scripts/finalize_result.py \
  --case /input/case.json --deck /app/output/deck.pptx \
  --workdir /app/work --output-dir /app/output \
  --render-pdf /app/output/render/deck.pdf

# 4. Contract check.
python scripts/check_result.py --result /app/output/result.json --case /input/case.json
```

See `SKILL.md` for the full five-step protocol, outline schemas, references and failure handling. Pass `--outline` only when deliberately overriding the route-specific default (`built_outline.json` for generate/adapt, `final_outline.json` for edit).

## Local validation (actual output; not a platform score)

All six route fixtures were finalized with the v4 scripts and checked with the packaged `check_result.py`:

| case | status | result size | slides / rule maps | notes | edit_log | checks |
|---|---|---|---|---|---|---|
| generation (8 slides) | complete, 0 warnings | 447,191 B | 8 / 8 | 1,711 chars | — | verification pass; 12/12 contract; check exit 0 |
| adapt-full (3 slides) | complete, 0 warnings | 353,202 B | 3 / 3 | 366 chars | — | verification pass; 13/13 contract; check exit 0 |
| edit-full (4 slides) | complete, 0 warnings | 240,985 B | 4 / 4 | 679 chars | preserved [1,3], edited [2], created [4] | verification pass; 9/9 contract; check exit 0 |

These are local fixtures, not the official hidden cases. Full details and the test commands are in `VALIDATION.md`. v4 has not been submitted or scored at the time of this README.

## Package footprint

- 39 Skill files (38 v2.1 files + additive `augment_result.py`), plus `GITHUB_URL.txt` / `README.md` / `SUBMISSION.md` at the output root.
- Text only; no binaries, credentials, hidden-case answers or benchmark claims.
- The full v2.1 result schema is preserved; the additive fields are the only schema change.

## Boundaries

No paper-comprehension/statistics/plotting engine, no SmartArt/OLE/audio migration, no reconstruction of unsupported chart types, no fabricated previews or numbers. Follow the source and the runtime contract; report uncertainty honestly. Historical scores are real attempt records; v4's score will be whatever the platform evaluates.
