# Changelog

## v2 — 2026-12-17 (optimization of the scored evidence skill)

- **Route fidelity**: detect target-template/starting-deck relation by
  master/layout/theme digests; different-design target => adapt, same-design
  target (or same file) + local-edit wording => first-class edit with byte-preserved
  untouched slides. `intake` records `template_relation`.
- **Real target-template chain**: `analyze_template.py` capability manifest
  (masters/layouts/placeholders/theme/type ladders/chrome/anomalies/safe roles);
  sample-slide removal; footer/date/slide-number chrome capture and replay;
  `check_deck.py` whole-deck/PDF theme, layout, font, image, table, title and
  template audit.
- **Adapt route**: `extract_deck.py` migrates an existing deck's text, figures,
  tables, native chart data, notes and `[evidence]` blocks into the target
  template; optional paper/material evidence completion.
- **Native charts and data binding**: `build_deck.py` creates native editable
  column/bar/line/pie/doughnut/area charts; `edit_deck.py add_slide` also forwards
  charts. `verify_deck.py` compares stored table/chart data to the outline,
  includes chart values in numeric-support checks, checks per-visual source
  citations and caption/source_loc, and suppresses overlapping dense chart labels.
- **Readable layout**: word/CJK-aware text fitting with bullet indentation,
  template-aware effective floors (`min(default, template base)`), caption height
  estimation, minimum table column widths, aspect-true images, and a content-
  preserving ladder that flags `needs_split` instead of trimming evidence.
- **Audits and result completeness**: effective reference to `template_brief.md`;
  narrative fallback if the outline only has slides; `constraint_audit`
  (talk-time estimate from notes); `source_coverage`; full contract mirror;
  target-template check for same-design local edits.
- **Fixes**: title no longer counted twice as body overflow; PDF title matching
  handles line-wrapped titles; finalize re-registers a newer supplied PDF instead
  of trusting a stale render report.
- **Docs/examples**: broader generation/editing positioning; chart data-binding
  example; related-work boundaries; local v1→v2 audit comparison.

## v1 — initial evidence skill

- Evidence-mapped generation inside supplied templates; per-slide quotes/numbers;
  native tables and original images; ZIP-level local editing with byte-preserved
  untouched slides; page gold standard, page diff, run log, version records and
  contract mirroring. Best local tests: 8-slide Attention generation and 4-slide
  local edit.
