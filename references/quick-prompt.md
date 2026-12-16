# Quick prompt for a fresh agent session

Paste this after the skill is installed and `/input/case.json` is available. It assumes the evaluation runtime root `/skills/weekly-skill`; substitute if different.

```text
Use the academic-slide-evidence skill to complete this case end-to-end.

Inputs: /input/case.json and the actual files under /input. Work under /app/work;
final artifacts go under /app/output. The skill root is /skills/weekly-skill.

1. Run intake.py with the case. Read /app/work/case_brief.md and the actual
   task.md. Confirm generate vs edit, the slide-count/time/audience constraints,
   the template/starting deck, and the output_contract.
2. Generate route: author /app/work/outline.json with exact evidence quotes,
   action titles, notes, figures/tables, narrative, decisions and open issues,
   then build_deck.py into the supplied template.
   Edit route: inspect_deck.py -> author /app/work/final_outline.json for the
   FINAL slide order and evidence for every final slide -> author ops.json ->
   edit_deck.py. Never rebuild a starting deck to fake an edit.
3. Read the actual parsed source. Never invent a number, citation, figure, or
   render. Use original figures; if one cannot be extracted, drop it or record
   the limitation. Do not use picture-placeholder layouts unless visually safe.
4. Render a real preview with the runtime office tool; register it with
   render_preview.py. If no renderer exists, keep an honest partial result.
5. Run verify_deck.py. Fix hard failures; investigate numeric/quote warnings.
   Run finalize_result.py and check_result.py. Make sure result.json has every
   output_contract field and case_id, with honest status, sources, uncertainty,
   changes, page evidence map, speaker notes and version records.
6. If the budget is short, finalize early as partial and improve incrementally.
   Never stop without result.json if the runtime allows writing it.
```

The detailed schemas and recovery steps are in this skill's `references/` directory.
