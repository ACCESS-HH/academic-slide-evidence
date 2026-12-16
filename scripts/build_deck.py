#!/usr/bin/env python3
"""Generate an editable deck from /app/work/outline.json inside a template.

The agent owns content decisions (claims, order, evidence, notes, cuts).
The builder only places that content into real slide-level placeholders,
places original figures without cropping, adds native editable tables,
writes notes, and records every adaptation it had to make.

CLI:
  python build_deck.py --outline /app/work/outline.json \
      --template /input/template.pptx --out /app/output/deck.pptx \
      [--report /app/work/assembly_report.json] [--workdir /app/work] \
      [--max-slides N] [--target-slides N] [--allow-fallback-template]
"""
from __future__ import annotations

import argparse
import csv
import json
import os
import re
import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import core as C  # noqa: E402
import pptx_common as P  # noqa: E402

try:
    from pptx import Presentation  # type: ignore
    from pptx.util import Pt  # type: ignore
    from pptx.oxml.ns import qn  # type: ignore
    from lxml import etree as LET  # type: ignore
except Exception as _exc:  # pragma: no cover
    Presentation = None  # type: ignore
    print(json.dumps({"status": "error",
                      "reason": "python-pptx/Pillow/lxml are required for build_deck.py: %s" % _exc},
                     ensure_ascii=False))
    raise SystemExit(4)

EMU_PER_INCH = 914400
EMU_PER_PT = 12700

TITLE_ROLES = {"title", "cover", "title_slide", "opening"}
SECTION_ROLES = {"section", "divider", "chapter"}
CLOSING_ROLES = {"closing", "summary", "conclusion", "takeaways", "thanks", "acknowledgement"}
FIGURE_ROLES = {"figure", "image", "chart", "diagram"}
TABLE_ROLES = {"table", "data"}
TWO_COL_ROLES = {"two_column", "two-column", "comparison", "twocol"}

HINT_KEYWORDS = {
    "title": ("title slide", "cover", "封面", "标题幻灯片", "标题页", "opening"),
    "section": ("section", "章节", "过渡", "divider"),
    "content": ("title and content", "title & content", "content", "正文", "内容", "bullets"),
    "two_column": ("two content", "comparison", "two column", "two-column", "two_column",
                   "两栏", "双栏", "对比"),
    "figure": ("picture", "image", "figure", "photo", "图片", "图像", "插图", "图表"),
    "table": ("table", "表格"),
    "closing": ("closing", "ending", "thank", "致谢", "结尾", "结束"),
    "title_only": ("title only", "title-only", "仅标题"),
    "blank": ("blank", "空白"),
}


def _rect(shape: Any) -> list[int] | None:
    try:
        if shape is None:
            return None
        vals = [shape.left, shape.top, shape.width, shape.height]
        if any(v is None for v in vals):
            return None
        return [int(v) for v in vals]
    except Exception:
        return None


def _rect_area(r: list[int] | None) -> int:
    if not r:
        return 0
    return max(0, r[2]) * max(0, r[3])


def _rect_union(rects: list[list[int]]) -> list[int]:
    return [min(r[0] for r in rects), min(r[1] for r in rects),
            max(r[2] + r[0] for r in rects), max(r[3] + r[1] for r in rects)]


def _content_safe_rect(prs: Any) -> list[int]:
    w, h = int(prs.slide_width), int(prs.slide_height)
    m = int(w * 0.06)
    top = int(h * 0.14)
    return [m, top, w - 2 * m, h - top - int(h * 0.06)]


def _title_rect(prs: Any, slide: Any) -> list[int] | None:
    tph = P.find_placeholder(slide, "title")
    return _rect(tph) if tph is not None else None


def _safe_rect_below_title(prs: Any, slide: Any) -> list[int]:
    w, h = int(prs.slide_width), int(prs.slide_height)
    t = _title_rect(prs, slide)
    if t:
        top = t[1] + t[3] + int(h * 0.035)
        left = max(int(w * 0.05), t[0])
        right = w - int(w * 0.05)
        return [left, top, max(0, right - left), max(0, h - top - int(h * 0.05))]
    base = _content_safe_rect(prs)
    if t:
        base = [base[0], max(base[1], t[1] + t[3]), base[2], base[3]]
    return base


def all_layouts(prs: Any) -> list[dict[str, Any]]:
    out = []
    idx = 0
    for mi, master in enumerate(prs.slide_masters, 1):
        for layout in master.slide_layouts:
            idx += 1
            types = [P.ph_type_name(ph) for ph in layout.placeholders]
            out.append({
                "layout": layout,
                "index": idx,
                "master_index": mi,
                "name": getattr(layout, "name", "") or "",
                "types": types,
                "has_title": any(t in P.TITLE_TYPES for t in types),
                "center_title": any(t == "CENTER_TITLE" for t in types),
                "has_subtitle": any(t in P.SUBTITLE_TYPES for t in types),
                "bodies": sum(1 for t in types if t in P.BODY_TYPES),
                "picture": any(t in P.PICTURE_TYPES for t in types),
                "table": any(t == "TABLE" for t in types),
                "chart": any(t == "CHART" for t in types),
                "suggested_roles": P.suggested_layout_roles(layout),
            })
    return out


def _normalize_bullets(value: Any) -> list[dict[str, Any]]:
    if value is None:
        return []
    if isinstance(value, str):
        value = [value]
    out = []
    for item in value if isinstance(value, list) else [value]:
        if isinstance(item, str):
            text, level = item, 0
        elif isinstance(item, dict):
            text = item.get("text") or item.get("content") or item.get("bullet") or item.get("label") or ""
            level = item.get("level", 0) or 0
        else:
            text, level = str(item), 0
        text = str(text).strip()
        if text:
            try:
                level = max(0, min(8, int(level or 0)))
            except Exception:
                level = 0
            out.append({"text": text, "level": level})
    return out


def _normalize_side(value: Any) -> dict[str, Any]:
    if value is None:
        return {"title": "", "bullets": [], "figures": [], "tables": []}
    if isinstance(value, str):
        return {"title": "", "bullets": _normalize_bullets([value]), "figures": [], "tables": []}
    if isinstance(value, list):
        return {"title": "", "bullets": _normalize_bullets(value), "figures": [], "tables": []}
    if isinstance(value, dict):
        return {
            "title": str(value.get("title") or "").strip(),
            "bullets": _normalize_bullets(value.get("bullets") or value.get("points") or []),
            "figures": value.get("figures") or value.get("images") or [],
            "tables": value.get("tables") or [],
        }
    return {"title": str(value), "bullets": [], "figures": [], "tables": []}


def _normalize_evidence(value: Any) -> list[dict[str, Any]]:
    if value is None:
        return []
    if isinstance(value, (str, dict)):
        value = [value]
    out = []
    for item in value if isinstance(value, list) else []:
        if isinstance(item, str):
            out.append({"type": "quote", "locator": item, "quote": "", "supports": ""})
        elif isinstance(item, dict):
            ev = dict(item)
            ev["type"] = ev.get("type") or ev.get("kind") or "quote"
            ev["locator"] = ev.get("locator") or ev.get("loc") or ev.get("location") or ev.get("source") or ""
            ev["quote"] = ev.get("quote") or ev.get("verbatim") or ev.get("text") or ""
            ev["supports"] = ev.get("supports") or ev.get("note") or ""
            if ev.get("page") is None and ev.get("p"):
                ev["page"] = ev.get("p")
            out.append(ev)
    return out


def _resolve_asset(p: str | None, outline_dir: Path, workdir: Path, input_dir: Path | None) -> str | None:
    if not p:
        return None
    raw = str(p)
    cand = [Path(raw)]
    for base in (outline_dir, workdir, input_dir, Path.cwd()):
        if base is not None:
            cand.append(Path(base) / raw)
    for c in cand:
        try:
            if c.is_file():
                return str(c.resolve())
        except OSError:
            continue
    return None


def _normalize_figure(fig: Any, plan: dict[str, Any], outline_dir: Path, workdir: Path,
                      input_dir: Path | None) -> dict[str, Any]:
    if isinstance(fig, str):
        fig = {"image": fig}
    if not isinstance(fig, dict):
        fig = {}
    image = fig.get("image") or fig.get("path") or fig.get("src") or fig.get("file")
    image_path = _resolve_asset(image, outline_dir, workdir, input_dir)
    caption = str(fig.get("caption") or fig.get("caption_note") or fig.get("label") or "").strip()
    source_loc = str(fig.get("source_loc") or fig.get("source") or fig.get("locator") or "").strip()
    paper_ref = str(fig.get("paper_ref") or fig.get("ref") or fig.get("figure_ref") or "").strip()
    if not caption and paper_ref:
        caption = paper_ref + ((" (" + source_loc + ")") if source_loc else "")
    if not caption and source_loc:
        caption = source_loc
    return {
        "kind": "figure",
        "image": image_path or (str(image) if image else None),
        "requested_image": image,
        "caption": caption,
        "source_loc": source_loc,
        "paper_ref": paper_ref,
        "page": fig.get("page"),
        "alt": fig.get("alt") or fig.get("alt_text") or "",
        "missing": image_path is None,
        "notes": fig.get("notes") or "",
    }


def _read_csv_rows(path: str) -> list[list[str]]:
    with open(path, "r", encoding="utf-8-sig", newline="") as f:
        return [[("" if c is None else str(c)) for c in row] for row in csv.reader(f)]


def _normalize_table(tab: Any, plan: dict[str, Any], outline_dir: Path, workdir: Path,
                     input_dir: Path | None) -> dict[str, Any]:
    if isinstance(tab, str):
        tab = {"csv": tab}
    if not isinstance(tab, dict):
        tab = {}
    csv_path = tab.get("csv") or tab.get("path") or tab.get("file")
    csv_resolved = _resolve_asset(csv_path, outline_dir, workdir, input_dir)
    rows = tab.get("rows") or tab.get("data") or tab.get("values")
    if rows is None and csv_resolved:
        try:
            rows = _read_csv_rows(csv_resolved)
        except Exception:
            rows = None
    if rows is not None:
        rows = [[("" if c is None else str(c)) for c in row] for row in rows]
    caption = str(tab.get("caption") or tab.get("caption_note") or "").strip()
    source_loc = str(tab.get("source_loc") or tab.get("source") or tab.get("locator") or "").strip()
    if not caption and source_loc:
        caption = source_loc
    return {
        "kind": "table",
        "csv": csv_resolved,
        "requested_csv": csv_path,
        "rows": rows,
        "caption": caption,
        "source_loc": source_loc,
        "page": tab.get("page"),
        "header": tab.get("header", True),
        "missing": rows is None,
        "notes": tab.get("notes") or "",
    }


def _normalize_slide(raw: dict[str, Any], idx: int, meta: dict[str, Any],
                     outline_dir: Path, workdir: Path, input_dir: Path | None) -> dict[str, Any]:
    role_raw = raw.get("role") or raw.get("type") or raw.get("slide_type") or ""
    role = str(role_raw).strip().casefold().replace(" ", "_")
    if not role:
        if raw.get("left") or raw.get("right"):
            role = "two_column"
        elif raw.get("figures") or raw.get("image") or raw.get("images"):
            role = "figure"
        elif raw.get("tables") or raw.get("table"):
            role = "table"
        else:
            role = "content"
    if role in TITLE_ROLES:
        role = "title"
    elif role in SECTION_ROLES:
        role = "section"
    elif role in CLOSING_ROLES:
        role = "closing"
    elif role in TWO_COL_ROLES:
        role = "two_column"
    elif role in FIGURE_ROLES:
        role = "figure"
    elif role in TABLE_ROLES:
        role = "table"
    elif role in ("two_column", "two-column"):
        role = "two_column"
    title = str(raw.get("title") or raw.get("headline") or raw.get("claim") or "").strip()
    claim = str(raw.get("claim") or raw.get("message") or title).strip()
    if not title:
        if role == "title":
            title = str(meta.get("title") or meta.get("paper_title") or "").strip()
        if not title:
            title = "Untitled slide"
    bullets = _normalize_bullets(raw.get("bullets") or raw.get("points") or [])
    sides = None
    if raw.get("left") is not None or raw.get("right") is not None:
        sides = {"left": _normalize_side(raw.get("left")), "right": _normalize_side(raw.get("right"))}
    subs = raw.get("subtitles")
    subtitle = raw.get("subtitle") or raw.get("subhead") or ""
    if not subtitle and isinstance(subs, list):
        subtitle = " / ".join(str(x) for x in subs if x)
    figures_raw: list[Any] = []
    for k in ("figures", "images"):
        v = raw.get(k)
        if isinstance(v, list):
            figures_raw.extend(v)
        elif v:
            figures_raw.append(v)
    if raw.get("image"):
        figures_raw.append(raw.get("image"))
    if raw.get("figure"):
        figures_raw.append(raw.get("figure"))
    figures = []
    for fr in figures_raw:
        fig = _normalize_figure(fr, raw, outline_dir, workdir, input_dir)
        if not fig.get("caption") and len(figures_raw) == 1 and raw.get("caption"):
            fig["caption"] = str(raw.get("caption")).strip()
        figures.append(fig)
    tables_raw: list[Any] = []
    tv = raw.get("tables")
    if isinstance(tv, list):
        tables_raw.extend(tv)
    elif tv:
        tables_raw.append(tv)
    if raw.get("table"):
        tables_raw.append(raw.get("table"))
    tables = [_normalize_table(t, raw, outline_dir, workdir, input_dir) for t in tables_raw]
    if sides:
        for side_name in ("left", "right"):
            side = sides[side_name]
            for fr in side.get("figures") or []:
                fig = _normalize_figure(fr, raw, outline_dir, workdir, input_dir)
                fig["side"] = side_name
                figures.append(fig)
            for tr in side.get("tables") or []:
                tab = _normalize_table(tr, raw, outline_dir, workdir, input_dir)
                tab["side"] = side_name
                tables.append(tab)
            side["figures"] = []
            side["tables"] = []
    notes = str(raw.get("notes") or raw.get("speaker_notes") or "").strip()
    qa = raw.get("qa") or raw.get("questions") or []
    if isinstance(qa, dict):
        qa = [qa]
    evidence = _normalize_evidence(raw.get("evidence") or raw.get("sources"))
    priority = str(raw.get("priority") or "").strip().upper()
    if priority not in ("P0", "P1", "P2", "P3"):
        priority = {
            "title": "P0", "closing": "P0", "summary": "P0",
            "backup": "P3", "section": "P2", "agenda": "P2",
        }.get(role, "P1")
    explicit_layout = raw.get("layout") or raw.get("layout_name") or raw.get("template_layout")
    layout_hint = raw.get("layout_hint") or raw.get("layout_type") or ""
    return {
        "index": idx,
        "role": role,
        "title": title,
        "claim": claim,
        "subtitle": str(subtitle).strip(),
        "bullets": bullets,
        "sides": sides,
        "figures": figures,
        "tables": tables,
        "notes": notes,
        "qa": qa,
        "evidence": evidence,
        "priority": priority,
        "layout": explicit_layout,
        "layout_index": raw.get("layout_index"),
        "layout_hint": str(layout_hint or "").strip(),
        "source": raw.get("source") or raw.get("source_loc") or "",
        "original": raw,
    }


def _priority_rank(p: str) -> int:
    return {"P0": 1, "P1": 2, "P2": 3, "P3": 4}.get(str(p).upper(), 2)


def _enforce_budget(slides: list[dict[str, Any]], max_slides: int | None, target_slides: int | None,
                    report: dict[str, Any]) -> list[dict[str, Any]]:
    log = []
    current = list(slides)
    limit = max_slides
    if limit is None and target_slides is not None:
        limit = target_slides
    if target_slides is not None and max_slides is not None and target_slides > max_slides:
        report["warnings"].append("target_slides (%s) exceeds max_slides (%s); using max" % (target_slides, max_slides))
    if limit is not None and len(current) > limit:
        need = len(current) - limit
        # Protect a leading title and a trailing closing/summary if possible.
        protected: set[int] = set()
        if current and current[0]["role"] == "title":
            protected.add(0)
        for i in range(len(current) - 1, -1, -1):
            if current[i]["role"] in ("closing", "summary", "thanks"):
                protected.add(i)
                break
        while need > 0:
            candidates = [i for i in range(len(current)) if i not in protected]
            if not candidates:
                candidates = list(range(len(current)))
            # Drop lowest priority, backups first, later slides first.
            candidates.sort(key=lambda i: (
                -_priority_rank(current[i]["priority"]),
                0 if current[i]["role"] == "backup" else 1,
                -i,
            ))
            drop_i = candidates[0]
            dropped = current.pop(drop_i)
            # indices of protected after the drop shift; recompute protection by role.
            protected = set()
            if current and current[0]["role"] == "title":
                protected.add(0)
            for j in range(len(current) - 1, -1, -1):
                if current[j]["role"] in ("closing", "summary", "thanks"):
                    protected.add(j)
                    break
            need -= 1
            log.append({"slide": dropped.get("index"), "title": dropped.get("title"),
                        "role": dropped.get("role"), "priority": dropped.get("priority"),
                        "reason": "auto-dropped to satisfy slide budget"})
        report["warnings"].append("dropped %d slide(s) to respect the slide budget" % len(log))
    report["budget"] = {
        "input_slides": len(slides),
        "output_slides": len(current),
        "max_slides": max_slides,
        "target_slides": target_slides,
        "within_max": (max_slides is None or len(current) <= max_slides),
        "within_target": (target_slides is None or len(current) == target_slides),
        "under_target": (target_slides is not None and len(current) < target_slides),
        "dropped": log,
    }
    if target_slides is not None and len(current) < target_slides:
        report["warnings"].append("outline has %d slides, below target_slides=%d (builder does not fabricate filler slides)"
                                   % (len(current), target_slides))
    for i, s in enumerate(current, 1):
        s["index"] = i
    return current


def _derive_hint(plan: dict[str, Any]) -> str:
    hint = str(plan.get("layout_hint") or "").strip().casefold()
    if hint:
        return hint
    role = plan["role"]
    if role == "title":
        return "title"
    if role == "section":
        return "section"
    if role == "two_column":
        return "two_column"
    if role == "figure":
        return "figure"
    if role == "table":
        return "table"
    if role == "closing":
        return "closing"
    if plan.get("figures"):
        return "figure"
    if plan.get("tables"):
        return "table"
    if plan.get("sides"):
        return "two_column"
    return "content"


def _score_layout(lf: dict[str, Any], hint: str, ctx: dict[str, Any]) -> tuple[float, list[str]]:
    name = (lf["name"] or "").casefold()
    score = 0.0
    why: list[str] = []
    def add(n: float, r: str = ""):
        nonlocal score
        score += n
        if r:
            why.append(r)
    if "vertical" in name or "竖排" in name:
        add(-8, "vertical-layout")
    if hint in HINT_KEYWORDS:
        for kw in HINT_KEYWORDS[hint]:
            if kw in name:
                add(9, "name:" + kw)
                break
    add(0.5 if hint in (lf.get("suggested_roles") or []) else 0)
    has_title = lf["has_title"]
    bodies = lf["bodies"]
    has_picture = lf["picture"]
    if hint == "title":
        if lf["center_title"]:
            add(5, "center-title")
        if lf["has_subtitle"]:
            add(3, "subtitle")
        if bodies == 0:
            add(2, "no-body")
        if ctx.get("bullets") and bodies == 0:
            add(-2, "no-body-for-bullets")
    elif hint == "section":
        if has_title and bodies == 0:
            add(4, "title-only")
        if has_title and bodies >= 1:
            add(2, "title+body")
        if bodies > 2:
            add(-1, "too-many-bodies")
        if has_picture:
            add(-2, "picture-not-needed")
    elif hint == "two_column":
        if has_title:
            add(3, "title")
        if bodies >= 2:
            add(6, "two-bodies")
        if bodies == 2:
            add(2, "exactly-two-bodies")
        if bodies > 2:
            add(-1, "more-than-two-bodies")
        if has_picture:
            add(-1, "picture-not-needed")
        if ctx.get("bullets") and bodies < 2:
            add(-3, "not-enough-bodies")
    elif hint == "figure":
        if has_picture:
            add(7, "picture-placeholder")
        if has_title:
            add(2, "title")
        else:
            add(-3, "no-title")
        if ctx.get("bullets"):
            if has_picture and bodies >= 1:
                add(4, "picture+text")
            elif bodies >= 2:
                add(3, "two-bodies")
            elif bodies == 1:
                add(2, "one-body")
            if bodies == 0:
                add(-3, "no-text-placeholder")
        else:
            if bodies == 0:
                add(1, "clean-picture")
        if not has_picture and bodies == 0:
            add(-4, "no-exhibit-region")
        if any(k in name for k in ("picture", "image", "figure", "图片", "图像", "插图")):
            add(3, "figure-name")
    elif hint == "table":
        if has_title:
            add(2, "title")
        if bodies >= 1:
            add(4, "body-region")
        if ctx.get("bullets") and bodies >= 2:
            add(3, "text+table-region")
        if has_picture and not ctx.get("bullets"):
            add(1, "picture-region")
        if bodies == 0:
            add(-3, "no-body")
        if any(k in name for k in ("table", "表格")):
            add(3, "table-name")
    elif hint == "content":
        if has_title:
            add(3, "title")
        else:
            add(-3, "no-title")
        if bodies >= 1:
            add(4, "body")
        if bodies == 1:
            add(2, "one-body")
        if bodies > 2:
            add(-1, "too-many-bodies")
        if has_picture:
            add(-2, "picture-distracts")
        if ctx.get("bullets") and bodies == 0:
            add(-5, "no-body-for-bullets")
        if "with caption" in name and not ctx.get("has_exhibits"):
            add(-1, "caption-layout")
    elif hint == "closing":
        if any(k in name for k in ("closing", "ending", "thank", "致谢", "结尾", "结束")):
            add(4, "closing-name")
        if ctx.get("bullets"):
            if has_title and bodies >= 1:
                add(4, "text-layout")
            elif has_title and lf["has_subtitle"]:
                add(1, "subtitle-only")
            else:
                add(-2, "no-text-layout")
        else:
            if has_title and lf["has_subtitle"]:
                add(2, "title-subtitle")
            elif has_title:
                add(1, "title")
    elif hint == "title_only":
        if has_title and bodies == 0:
            add(4, "title-only")
        if has_title and bodies >= 1:
            add(1, "title")
    elif hint == "blank":
        if not has_title and bodies == 0 and not has_picture:
            add(5, "blank")
        else:
            add(-2, "not-blank")
    return score, why


def _pick_layout(prs: Any, plan: dict[str, Any], report: dict[str, Any],
                 allow_picture_layouts: bool = False) -> tuple[Any, dict[str, Any]]:
    layouts = all_layouts(prs)
    if not layouts:
        raise RuntimeError("the presentation has no slide layouts")
    non_picture = [lf for lf in layouts if not lf["picture"]]
    if not allow_picture_layouts and non_picture:
        # The office renderer can draw the picture-placeholder prompt even on
        # a filled picture placeholder.  Content/two-content layouts are
        # render-safe and still inherit the template master/theme.
        allowed = non_picture
    else:
        allowed = layouts
    explicit = plan.get("layout")
    if explicit:
        ex = str(explicit).strip()
        for lf in layouts:
            if lf["name"].casefold() == ex.casefold():
                if lf["picture"] and not allow_picture_layouts:
                    report["warnings"].append("requested picture-placeholder layout %r on slide %s was skipped for renderer safety"
                                              % (ex, plan.get("index")))
                    break
                return lf["layout"], {"layout": lf["name"], "layout_index": lf["index"],
                                      "how": "explicit-name", "hint": plan.get("layout_hint") or ""}
        for lf in layouts:
            if ex.casefold() in lf["name"].casefold() and not (lf["picture"] and not allow_picture_layouts):
                return lf["layout"], {"layout": lf["name"], "layout_index": lf["index"],
                                      "how": "explicit-substring", "hint": plan.get("layout_hint") or ""}
        report["warnings"].append("requested layout %r not found (or skipped) on slide %s" % (ex, plan.get("index")))
    if plan.get("layout_index") is not None:
        try:
            n = int(plan["layout_index"])
            for lf in allowed:
                if lf["index"] == n:
                    return lf["layout"], {"layout": lf["name"], "layout_index": lf["index"],
                                          "how": "explicit-index", "hint": plan.get("layout_hint") or ""}
        except Exception:
            pass
    hint = _derive_hint(plan)
    # A layout_hint may itself be a literal layout name.
    if hint:
        for lf in allowed:
            if lf["name"].casefold() == hint.casefold():
                return lf["layout"], {"layout": lf["name"], "layout_index": lf["index"],
                                      "how": "hint-as-name", "hint": hint}
    ctx = {
        "bullets": bool(plan.get("bullets") or plan.get("sides") or plan.get("subtitle")),
        "has_exhibits": bool(plan.get("figures") or plan.get("tables")),
        "has_images": any(f.get("kind") == "figure" for f in (plan.get("figures") or [])),
        "has_tables": any(t.get("kind") == "table" for t in (plan.get("tables") or [])),
        "image_count": sum(1 for f in (plan.get("figures") or []) if f.get("kind") == "figure"),
        "table_count": sum(1 for t in (plan.get("tables") or []) if t.get("kind") == "table"),
    }
    hint_for_score = hint if hint in ("title", "section", "two_column", "figure", "table", "closing", "content", "title_only", "blank") else "content"
    scored = []
    for lf in allowed:
        s, why = _score_layout(lf, hint_for_score, ctx)
        scored.append((s, lf["index"], lf, why))
    if not scored:
        scored = []
        for lf in layouts:
            s, why = _score_layout(lf, hint_for_score, ctx)
            scored.append((s, lf["index"], lf, why))
    scored.sort(key=lambda x: (-x[0], x[1]))
    best_score, _i, best, why = scored[0]
    return best["layout"], {"layout": best["name"], "layout_index": best["index"],
                            "how": "role-match" if hint_for_score == hint else "fallback",
                            "hint": hint, "score": best_score, "why": why[:6]}


def _remove_placeholder(slide: Any, ph: Any) -> None:
    try:
        slide.shapes._spTree.remove(ph._element)
    except Exception:
        pass


def _px_size(path: str) -> tuple[int, int] | None:
    dims = P.image_dimensions(path)
    if dims:
        return dims
    return None


def _add_textbox(slide: Any, rect: list[int], text: str, *, role: str = "caption",
                 report: dict[str, Any] | None = None) -> Any:
    left, top, w, h = [int(x) for x in rect]
    if w <= 0 or h <= 0:
        return None
    tb = slide.shapes.add_textbox(left, top, w, h)
    tf = tb.text_frame
    tf.word_wrap = True
    lines = [x for x in str(text).splitlines() if x.strip()] or [str(text)]
    for i, line in enumerate(lines):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.text = line
        for run in p.runs:
            if role == "caption":
                run.font.size = Pt(10)
            elif role == "heading":
                run.font.size = Pt(18)
                run.font.bold = True
            elif role == "title-fallback":
                run.font.size = Pt(28)
            elif role == "body-fallback":
                run.font.size = Pt(16)
    if report is not None:
        report.setdefault("adaptations", []).append("added free text box (%s)" % role)
    return tb


def _add_bullets_textbox(slide: Any, rect: list[int], bullets: list[dict[str, Any]],
                         report: dict[str, Any] | None = None) -> Any:
    left, top, w, h = [int(x) for x in rect]
    if w <= 0 or h <= 0:
        return None
    tb = slide.shapes.add_textbox(left, top, w, h)
    tf = tb.text_frame
    tf.word_wrap = True
    for i, b in enumerate(bullets):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.text = str(b.get("text", ""))
        level = int(b.get("level", 0) or 0)
        p.level = max(0, min(8, level))
        # Text boxes do not inherit placeholder bullet formatting; add a
        # simple bullet marker so the fallback still reads as a list.
        try:
            pPr = p._p.get_or_add_pPr()
            pPr.set("marL", str(int(228600 * (level + 1))))
            pPr.set("indent", str(int(-228600)))
            buFont = LET.SubElement(pPr, qn("a:buFont"))
            buFont.set("typeface", "Arial")
            buChar = LET.SubElement(pPr, qn("a:buChar"))
            buChar.set("char", "•")
        except Exception:
            pass
        for run in p.runs:
            run.font.size = Pt(16)
    if report is not None:
        report.setdefault("adaptations", []).append("added free bullet text box")
    return tb


def _fit_rect(region: list[int], img_w: int, img_h: int, reserve_bottom: int = 0) -> tuple[list[int], list[int]]:
    """Return (image_rect, caption_rect) using contain (never crop)."""
    x, y, w, h = region
    cap_h = max(0, min(int(reserve_bottom), int(h * 0.45)))
    avail_h = max(1, h - cap_h)
    if img_w <= 0 or img_h <= 0 or w <= 0 or avail_h <= 0:
        return [x, y, w, avail_h], [x, y + avail_h, w, cap_h]
    scale = min(w / float(img_w), avail_h / float(img_h))
    dw = max(1, int(img_w * scale))
    dh = max(1, int(img_h * scale))
    left = x + (w - dw) // 2
    top = y + (avail_h - dh) // 2
    return [left, top, dw, dh], [x, y + avail_h, w, cap_h]


def _caption_height(text: str, width: int, font_pt: float = 10.0) -> int:
    if not text:
        return 0
    # Weighted character count: CJK chars count about twice a Latin glyph.
    weight = 0.0
    for ch in str(text):
        weight += 2.0 if ord(ch) > 0x2E80 else 1.0
    line_capacity = max(1.0, (width / float(EMU_PER_PT)) / (font_pt * 0.55))
    lines = max(1, int((weight + line_capacity - 1) // line_capacity))
    # About 1.35 line-heights at the chosen caption size plus a little padding.
    h = int(lines * font_pt * 1.35 * EMU_PER_PT + 0.06 * EMU_PER_INCH)
    return max(int(0.20 * EMU_PER_INCH), min(int(1.2 * EMU_PER_INCH), h))


def _place_caption(slide: Any, rect: list[int], text: str, report: dict[str, Any]) -> Any:
    if not text or rect[2] <= 0 or rect[3] <= 0:
        return None
    return _add_textbox(slide, rect, text, role="caption", report=report)


def _place_exhibits(slide: Any, exhibits: list[dict[str, Any]], region: list[int],
                    report: dict[str, Any], *, release_placeholder: Any = None) -> list[dict[str, Any]]:
    placed = []
    if not exhibits:
        return placed
    x, y, w, h = [int(v) for v in region]
    if w <= 0 or h <= 0:
        report["warnings"].append("no usable space for exhibits on slide")
        return placed
    # Remove the placeholder that owns this region after overlaying the exhibit.
    if release_placeholder is not None:
        _remove_placeholder(slide, release_placeholder)
    n = len(exhibits)
    shares = []
    cursor = y
    for i, ex in enumerate(exhibits):
        if i == n - 1:
            share_h = max(1, y + h - cursor)
        else:
            share_h = max(1, int(h / n))
        shares.append([x, cursor, w, share_h])
        cursor += share_h
    for ex, sub in zip(exhibits, shares):
        ex = ex or {}
        sx, sy, sw, sh = sub
        kind = ex.get("kind")
        caption = str(ex.get("caption") or "").strip()
        if ex.get("missing"):
            msg = "[%s unavailable] %s" % ("Figure" if kind == "figure" else "Table",
                                           ex.get("requested_image") or ex.get("requested_csv") or caption or "")
            _add_textbox(slide, [sx, sy, sw, min(sh, max(1, sh // 3))], msg, role="body-fallback", report=report)
            err = {"kind": kind, "status": "missing", "caption": caption,
                   "image": ex.get("requested_image"), "csv": ex.get("requested_csv")}
            placed.append(err)
            report["warnings"].append("missing exhibit on slide: %s" % (ex.get("requested_image") or ex.get("requested_csv") or caption))
            continue
        cap_h = _caption_height(caption, sw, 10.0) if caption else 0
        if cap_h > sh * 0.45:
            cap_h = int(sh * 0.45)
        img_rect, cap_rect = _fit_rect(sub, 1, 1, 0)
        if kind == "figure":
            path = ex.get("image")
            dims = _px_size(path) if path else None
            if not path or dims is None:
                _add_textbox(slide, [sx, sy, sw, min(sh, max(1, sh // 3))],
                             "[Figure unavailable: %s]" % (path or caption), role="body-fallback", report=report)
                placed.append({"kind": "figure", "status": "missing", "image": path, "caption": caption})
                report["warnings"].append("figure file unreadable: %s" % path)
                continue
            img_rect, cap_rect = _fit_rect(sub, dims[0], dims[1], cap_h)
            try:
                pic = slide.shapes.add_picture(path, img_rect[0], img_rect[1],
                                               width=img_rect[2], height=img_rect[3])
            except Exception as exc:  # noqa: BLE001
                _add_textbox(slide, [sx, sy, sw, min(sh, max(1, sh // 3))],
                             "[Figure unavailable: %s]" % caption, role="body-fallback", report=report)
                placed.append({"kind": "figure", "status": "error", "error": str(exc), "image": path})
                report["warnings"].append("picture insertion failed: %s" % exc)
                continue
            if caption:
                _place_caption(slide, cap_rect, caption, report)
            placed.append({"kind": "figure", "status": "ok", "image": path,
                           "image_px": list(dims), "rect": img_rect, "caption": caption,
                           "source_loc": ex.get("source_loc"), "paper_ref": ex.get("paper_ref"),
                           "contain": True})
        elif kind == "table":
            rows = ex.get("rows")
            if not rows:
                _add_textbox(slide, [sx, sy, sw, min(sh, max(1, sh // 3))],
                             "[Table unavailable: %s]" % (caption or ex.get("requested_csv") or ""),
                             role="body-fallback", report=report)
                placed.append({"kind": "table", "status": "missing", "csv": ex.get("requested_csv")})
                report["warnings"].append("table data unavailable for slide")
                continue
            # Padding / limit for readability; never silently lose data:
            rows = [[str(c) if c is not None else "" for c in row] for row in rows]
            n_rows = len(rows)
            n_cols = max((len(r) for r in rows), default=0)
            max_rows, max_cols = 14, 8
            trunc_note = ""
            if n_rows > max_rows:
                trunc_note = "Showing first %d of %d rows; full table remains in the source." % (max_rows, n_rows)
                rows = rows[:max_rows]
            if n_cols > max_cols:
                trunc_note = (trunc_note + " " if trunc_note else "") + "Showing first %d of %d columns." % (max_cols, n_cols)
                rows = [r[:max_cols] for r in rows]
            n_rows = len(rows)
            n_cols = max((len(r) for r in rows), default=0)
            if n_cols == 0:
                continue
            for r in rows:
                if len(r) < n_cols:
                    r.extend([""] * (n_cols - len(r)))
            cap_h = _caption_height((caption + (" " + trunc_note if trunc_note else "")), sw, 10.0) if (caption or trunc_note) else 0
            if cap_h > sh * 0.45:
                cap_h = int(sh * 0.45)
            # Give rows a readable height instead of stretching them over the
            # whole candidate region (a common PowerPoint table failure).
            desired_h = int(n_rows * 0.36 * 914400 + 0.08 * 914400)
            table_h = max(int(0.30 * 914400), min(sh - cap_h, desired_h))
            try:
                shape = slide.shapes.add_table(n_rows, n_cols, sx, sy, sw, table_h)
                table = shape.table
                # Proportional column widths based on visible text lengths.
                weights = []
                for ci in range(n_cols):
                    mx = max((len(row[ci]) for row in rows), default=1)
                    weights.append(max(1, min(40, mx)))
                total_w = sw
                base = total_w / float(sum(weights))
                for ci, wgt in enumerate(weights):
                    table.columns[ci].width = int(base * wgt)
                # Header and banding: these are standard PowerPoint table
                # properties, not template overrides.
                try:
                    table.first_row = bool(ex.get("header", True))
                    table.horz_banding = True
                except Exception:
                    pass
                fs = 11 if (n_rows * n_cols) <= 60 else (10 if (n_rows * n_cols) <= 120 else 9)
                for ri, row in enumerate(rows):
                    for ci in range(n_cols):
                        cell = table.cell(ri, ci)
                        cell.text = str(row[ci])
                        for p in cell.text_frame.paragraphs:
                            for run in p.runs:
                                run.font.size = Pt(fs)
                cap_text = (caption + (" " + trunc_note if trunc_note else "")).strip()
                if cap_text and cap_h > 0:
                    _place_caption(slide, [sx, sy + table_h, sw, cap_h], cap_text, report)
                placed.append({"kind": "table", "status": "ok", "rect": [sx, sy, sw, table_h],
                               "rows": n_rows, "cols": n_cols, "caption": caption,
                               "truncated": bool(trunc_note), "truncation_note": trunc_note,
                               "source_loc": ex.get("source_loc")})
            except Exception as exc:  # noqa: BLE001
                report["warnings"].append("table insertion failed: %s" % exc)
                _add_textbox(slide, [sx, sy, sw, min(sh, max(1, sh // 3))],
                             "[Table insertion failed: %s]" % caption, role="body-fallback", report=report)
                placed.append({"kind": "table", "status": "error", "error": str(exc)})
    return placed


def _fill_bullets_into_body(ph: Any, bullets: list[dict[str, Any]], report: dict[str, Any],
                            slide_no: int) -> None:
    if ph is None:
        return
    P.set_body_bullets(ph, bullets)


def _shrink_placeholder(ph: Any, new_rect: list[int]) -> None:
    try:
        ph.left, ph.top = int(new_rect[0]), int(new_rect[1])
        ph.width, ph.height = int(new_rect[2]), int(new_rect[3])
    except Exception:
        pass


def _fill_two_column(prs: Any, slide: Any, plan: dict[str, Any], report: dict[str, Any]) -> None:
    bodies = sorted(P.find_placeholders(slide, "body"), key=lambda s: _rect_area(_rect(s)), reverse=True)
    content = _safe_rect_below_title(prs, slide)
    if len(bodies) >= 2:
        body_left, body_right = bodies[0], bodies[1]
    elif len(bodies) == 1:
        body_left, body_right = bodies[0], None
    else:
        body_left = body_right = None
    if body_left is not None and body_right is not None:
        left_rect = _rect(body_left) or content
        right_rect = _rect(body_right) or content
    elif body_left is not None:
        base = _rect(body_left) or content
        gap = int(prs.slide_width * 0.025)
        left_rect = [base[0], base[1], max(1, (base[2] - gap) // 2), base[3]]
        right_rect = [base[0] + left_rect[2] + gap, base[1], max(1, base[2] - left_rect[2] - gap), base[3]]
    else:
        base = content
        gap = int(prs.slide_width * 0.025)
        left_rect = [base[0], base[1], max(1, (base[2] - gap) // 2), base[3]]
        right_rect = [base[0] + left_rect[2] + gap, base[1], max(1, base[2] - left_rect[2] - gap), base[3]]
    sides = plan.get("sides") or {"left": _normalize_side(None), "right": _normalize_side(None)}
    for side_name, region, body in (("left", left_rect, body_left), ("right", right_rect, body_right)):
        side = sides.get(side_name) or _normalize_side(None)
        heading = str(side.get("title") or "").strip()
        bullets = side.get("bullets") or []
        exhibits = [f for f in plan.get("figures", []) if f.get("side") == side_name] + \
                   [t for t in plan.get("tables", []) if t.get("side") == side_name]
        r = list(region)
        if heading:
            hh = min(int(prs.slide_height * 0.075), max(int(0.28 * 914400), int(r[3] * 0.16)))
            _add_textbox(slide, [r[0], r[1], r[2], hh], heading, role="heading", report=report)
            r[1] += hh
            r[3] = max(1, r[3] - hh)
        if bullets and exhibits:
            text_h = max(1, int(r[3] * 0.44))
            text_rect = [r[0], r[1], r[2], text_h]
            ex_rect = [r[0], r[1] + text_h, r[2], max(1, r[3] - text_h)]
            if body is not None:
                _shrink_placeholder(body, text_rect)
                _fill_bullets_into_body(body, bullets, report, plan.get("index", 0))
            else:
                _add_bullets_textbox(slide, text_rect, bullets, report)
            _place_exhibits(slide, exhibits, ex_rect, report)
        elif bullets:
            if body is not None:
                _shrink_placeholder(body, r)
                _fill_bullets_into_body(body, bullets, report, plan.get("index", 0))
            else:
                _add_bullets_textbox(slide, r, bullets, report)
        elif exhibits:
            _place_exhibits(slide, exhibits, r, report, release_placeholder=body)
        # no bullets/exhibits: leave the placeholder blank; never fabricate.


def _fill_slide(prs: Any, slide: Any, plan: dict[str, Any], report: dict[str, Any],
                slide_report: dict[str, Any]) -> None:
    # --- title -------------------------------------------------------------
    title = str(plan.get("title") or "").strip()
    title_ph = P.find_placeholder(slide, "title")
    if title:
        if title_ph is not None:
            P.set_text_preserving_format(title_ph.text_frame, [(title, 0)])
        else:
            _add_textbox(slide, [int(prs.slide_width * 0.06), int(prs.slide_height * 0.05),
                                 int(prs.slide_width * 0.88), int(prs.slide_height * 0.12)],
                         title, role="title-fallback", report=report)
            report["adaptations"].append("slide %s: free text box title (layout has no title placeholder)" % plan.get("index"))
    # --- subtitle ----------------------------------------------------------
    subtitle = str(plan.get("subtitle") or "").strip()
    if subtitle:
        sph = P.find_placeholder(slide, "subtitle")
        if sph is not None:
            P.set_text_preserving_format(sph.text_frame, [(subtitle, 0)])
        elif plan.get("role") == "title" and P.find_placeholder(slide, "body") is not None:
            bph = P.find_placeholder(slide, "body")
            P.set_text_preserving_format(bph.text_frame, [(subtitle, 0)])
        else:
            # add a small free subtitle under the title
            tr = _title_rect(prs, slide) or [int(prs.slide_width * 0.06), int(prs.slide_height * 0.05),
                                             int(prs.slide_width * 0.88), int(prs.slide_height * 0.12)]
            _add_textbox(slide, [tr[0], tr[1] + tr[3] + 45720, tr[2], int(prs.slide_height * 0.08)],
                         subtitle, role="heading", report=report)
    role = plan["role"]
    bodies = sorted(P.find_placeholders(slide, "body"), key=lambda s: _rect_area(_rect(s)), reverse=True)
    pic_ph = P.find_placeholder(slide, "picture")
    bullets = plan.get("bullets") or []
    figures = plan.get("figures") or []
    tables = plan.get("tables") or []
    exhibits = figures + tables
    sides = plan.get("sides")
    if sides is not None:
        _fill_two_column(prs, slide, plan, report)
        global_exhibits = [x for x in exhibits if not x.get("side")]
        if global_exhibits:
            report["warnings"].append("slide %s: unassigned figures/tables were ignored in a two-column layout; assign them to left/right or use a figure slide"
                                      % plan.get("index"))
        return
    # --- content / figure / table / section / title / closing --------------
    if role in ("title", "section", "closing") and not bullets and not exhibits:
        # Title-type pages rely on title/subtitle only.
        return
    main_body = bodies[0] if bodies else None
    remaining_bodies = bodies[1:] if len(bodies) > 1 else []
    # Title/section pages with bullets but no body: fallback below title.
    if main_body is None and bullets:
        region = _safe_rect_below_title(prs, slide)
        if exhibits:
            text_h = int(region[3] * 0.44)
            _add_bullets_textbox(slide, [region[0], region[1], region[2], text_h], bullets, report)
            _place_exhibits(slide, exhibits, [region[0], region[1] + text_h, region[2], region[3] - text_h], report)
        else:
            _add_bullets_textbox(slide, region, bullets, report)
        return
    # No exhibits: bullets into the largest body.
    if not exhibits:
        if bullets and main_body is not None:
            _fill_bullets_into_body(main_body, bullets, report, plan.get("index", 0))
        elif bullets:
            _add_bullets_textbox(slide, _safe_rect_below_title(prs, slide), bullets, report)
        return
    # Exhibits, with or without bullets.
    if bullets:
        # Prefer picture placeholder for the exhibit, body for text.
        if pic_ph is not None:
            exhibit_region = _rect(pic_ph)
            if main_body is not None:
                _fill_bullets_into_body(main_body, bullets, report, plan.get("index", 0))
            else:
                # No text placeholder: add a text box in the content safe area's
                # lower part; the picture placeholder remains the exhibit area.
                area = _safe_rect_below_title(prs, slide)
                text_h = int(area[3] * 0.32)
                _add_bullets_textbox(slide, [area[0], area[1], area[2], text_h], bullets, report)
            _place_exhibits(slide, exhibits, exhibit_region or _safe_rect_below_title(prs, slide),
                            report, release_placeholder=pic_ph)
            return
        if len(bodies) >= 2:
            text_body, exhibit_body = bodies[0], bodies[1]
            _fill_bullets_into_body(text_body, bullets, report, plan.get("index", 0))
            _place_exhibits(slide, exhibits, _rect(exhibit_body) or _safe_rect_below_title(prs, slide),
                            report, release_placeholder=exhibit_body)
            return
        if len(bodies) == 1:
            base = _rect(bodies[0]) or _safe_rect_below_title(prs, slide)
            # Wide images/tables read better stacked; portrait images beside text.
            first = exhibits[0]
            wide = True
            if first.get("kind") == "figure" and first.get("image"):
                dims = _px_size(first["image"])
                if dims and dims[1] > 0:
                    wide = (dims[0] / float(dims[1])) >= 1.35
            if not wide:
                gap = int(prs.slide_width * 0.025)
                tw = max(1, int(base[2] * 0.43))
                text_rect = [base[0], base[1], tw, base[3]]
                ex_rect = [base[0] + tw + gap, base[1], max(1, base[2] - tw - gap), base[3]]
            else:
                gap = int(prs.slide_height * 0.02)
                th = max(1, int(base[3] * 0.40))
                text_rect = [base[0], base[1], base[2], th]
                ex_rect = [base[0], base[1] + th + gap, base[2], max(1, base[3] - th - gap)]
            _shrink_placeholder(bodies[0], text_rect)
            _fill_bullets_into_body(bodies[0], bullets, report, plan.get("index", 0))
            _place_exhibits(slide, exhibits, ex_rect, report)
            return
        # no bodies, but picture placeholder or safe area
        if pic_ph is not None:
            _place_exhibits(slide, exhibits, _rect(pic_ph) or _safe_rect_below_title(prs, slide),
                            report, release_placeholder=pic_ph)
            _add_bullets_textbox(slide, _safe_rect_below_title(prs, slide), bullets, report)
        else:
            _add_bullets_textbox(slide, _safe_rect_below_title(prs, slide), bullets, report)
            _place_exhibits(slide, exhibits, _safe_rect_below_title(prs, slide), report)
        return
    # Exhibits without bullets.
    if pic_ph is not None:
        _place_exhibits(slide, exhibits, _rect(pic_ph) or _safe_rect_below_title(prs, slide),
                        report, release_placeholder=pic_ph)
        return
    if main_body is not None:
        # Use the largest body region; remove the empty placeholder once overlaid.
        _place_exhibits(slide, exhibits, _rect(main_body) or _safe_rect_below_title(prs, slide),
                        report, release_placeholder=main_body)
        return
    if len(bodies) >= 2 and remaining_bodies:
        _place_exhibits(slide, exhibits, _rect(remaining_bodies[0]) or _safe_rect_below_title(prs, slide),
                        report, release_placeholder=remaining_bodies[0])
        return
    _place_exhibits(slide, exhibits, _safe_rect_below_title(prs, slide), report)


def _notes_text(plan: dict[str, Any]) -> tuple[str, bool]:
    notes = str(plan.get("notes") or "").strip()
    missing = not bool(notes)
    qa = plan.get("qa") or []
    if isinstance(qa, dict):
        qa = [qa]
    if qa:
        parts = []
        for item in qa[:8]:
            if not isinstance(item, dict):
                continue
            q = item.get("q") or item.get("question") or ""
            a = item.get("a") or item.get("answer") or ""
            if q or a:
                parts.append("Q: %s\nA: %s" % (q, a))
        if parts:
            notes = (notes + "\n\n" if notes else "") + "[Q&A backup]\n" + "\n\n".join(parts)
    locs = []
    for ev in plan.get("evidence") or []:
        if isinstance(ev, dict):
            loc = ev.get("locator") or ev.get("loc")
            if loc:
                locs.append(str(loc))
    if locs and "Evidence:" not in notes and "Source:" not in notes:
        notes = (notes + "\n\n" if notes else "") + "Evidence: " + "; ".join(dict.fromkeys(locs))
    if not notes:
        claim = plan.get("claim") or plan.get("title") or ""
        notes = "Key message: %s" % claim
        if locs:
            notes += ". Cite: " + "; ".join(dict.fromkeys(locs))
    return notes, missing


def _remove_existing_slides(prs: Any) -> int:
    n = len(prs.slides)
    if n == 0:
        return 0
    sldIdLst = prs.slides._sldIdLst
    for sldId in list(sldIdLst):
        rId = sldId.get(qn("r:id")) if qn is not None else None
        if rId:
            try:
                prs.part.drop_rel(rId)
            except Exception:
                pass
        sldIdLst.remove(sldId)
    return n


def _resolve_template(args: argparse.Namespace, outline: dict[str, Any], workdir: Path,
                      report: dict[str, Any]) -> tuple[str | None, str]:
    candidates = []
    if getattr(args, "template", None):
        candidates.append(("cli", args.template))
    meta = outline.get("meta") or {}
    if meta.get("template"):
        candidates.append(("outline.meta", meta.get("template")))
    tm_path = workdir / "template_map.json"
    if tm_path.is_file():
        try:
            tm = C.load_json(tm_path)
            if tm.get("primary_template"):
                candidates.append(("template_map", tm["primary_template"]))
        except Exception:
            pass
    cp_path = workdir / "case-parsed.json"
    if cp_path.is_file():
        try:
            cp = C.load_json(cp_path)
            tmpl = (cp.get("route_evidence") or {}).get("templates") or []
            if tmpl:
                candidates.append(("case-parsed", tmpl[0]))
        except Exception:
            pass
    for source, cand in candidates:
        if not cand:
            continue
        p = Path(str(cand))
        if p.is_file():
            return str(p.resolve()), source
        # Try relative to the outline/workdir/case input directory.
        for base in (Path.cwd(), workdir, Path(str(cand)).parent):
            q = base / str(cand)
            if q.is_file():
                return str(q.resolve()), source
    report["warnings"].append("no readable template found; using python-pptx default presentation")
    return None, "default"


def main() -> int:
    C.configure_stdio()
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--outline", default="/app/work/outline.json")
    ap.add_argument("--template", default=None)
    ap.add_argument("--out", required=True)
    ap.add_argument("--report", default=None)
    ap.add_argument("--workdir", default="/app/work")
    ap.add_argument("--max-slides", type=int, default=None)
    ap.add_argument("--target-slides", type=int, default=None)
    ap.add_argument("--keep-template-slides", action="store_true")
    ap.add_argument("--allow-picture-placeholders", action="store_true",
                    help="opt in to layouts with PICTURE placeholders (some office renderers draw their prompts)")
    ap.add_argument("--allow-fallback-template", action="store_true", default=True)
    args = ap.parse_args()
    workdir = Path(args.workdir)
    workdir.mkdir(parents=True, exist_ok=True)
    report_path = Path(args.report) if args.report else workdir / "assembly_report.json"
    report: dict[str, Any] = {
        "schema_version": "assembly-report/v1",
        "generated_at": C.now_iso(),
        "outline": str(Path(args.outline).resolve()),
        "output": str(Path(args.out).resolve()),
        "warnings": [],
        "adaptations": [],
        "slides": [],
        "notes_missing": [],
        "evidence_missing": [],
        "layout_usage": [],
    }
    C.append_log(workdir, "build_deck.py", sys.argv, "start", "build started")
    try:
        outline_path = Path(args.outline)
        if not outline_path.is_file():
            raise FileNotFoundError("outline not found: %s" % outline_path)
        outline = C.load_json(outline_path)
    except Exception as exc:  # noqa: BLE001
        report["warnings"].append(str(exc))
        C.write_json(report_path, report)
        C.append_log(workdir, "build_deck.py", sys.argv, "error", str(exc))
        print(json.dumps({"status": "error", "reason": str(exc)}, ensure_ascii=False))
        return 2
    meta = outline.get("meta") if isinstance(outline, dict) else None
    if not isinstance(meta, dict):
        meta = {}
    if isinstance(outline.get("meta"), dict) is False and outline.get("title"):
        meta.setdefault("title", outline.get("title"))
    raw_slides = outline.get("slides") or outline.get("pages") or []
    if not isinstance(raw_slides, list) or not raw_slides:
        msg = "outline has no slides/pages"
        report["warnings"].append(msg)
        C.write_json(report_path, report)
        print(json.dumps({"status": "error", "reason": msg}, ensure_ascii=False))
        return 2
    # Sort by explicit slide index only when every item has a unique integer index.
    idxs = [s.get("index") for s in raw_slides if isinstance(s, dict)]
    if len(idxs) == len(raw_slides) and all(isinstance(i, int) for i in idxs) and len(set(idxs)) == len(idxs):
        if idxs != sorted(idxs):
            report["warnings"].append("outline slides were sorted by their explicit index")
            raw_slides = [raw_slides[i] for i in sorted(range(len(raw_slides)), key=lambda j: raw_slides[j]["index"])]
    # Case constraints may live in case-parsed.json (written by intake.py).
    case_constraints: dict[str, Any] = {}
    cp_path = workdir / "case-parsed.json"
    if cp_path.is_file():
        try:
            case_data = C.load_json(cp_path)
            case_constraints = case_data.get("constraints") or {}
        except Exception:
            case_constraints = {}
    max_slides = args.max_slides if args.max_slides is not None else meta.get("max_slides")
    if max_slides is None:
        max_slides = case_constraints.get("max_slides")
    target_slides = args.target_slides if args.target_slides is not None else meta.get("target_slides")
    if target_slides is None:
        target_slides = meta.get("slide_count")
    if target_slides is None:
        target_slides = case_constraints.get("target_slides")
    try:
        max_slides = int(max_slides) if max_slides is not None else None
        target_slides = int(target_slides) if target_slides is not None else None
    except Exception:
        max_slides = None
        target_slides = None
    # Normalize all slides (including those later dropped) so each has an index.
    outline_dir = outline_path.resolve().parent
    input_dir = None
    if cp_path.is_file():
        try:
            input_dir = Path((C.load_json(cp_path).get("input_dir") or "")).resolve()
        except Exception:
            input_dir = None
    if input_dir is not None and not input_dir.is_dir():
        input_dir = None
    slides = [_normalize_slide(s, i + 1, meta, outline_dir, workdir, input_dir)
              for i, s in enumerate(raw_slides) if isinstance(s, dict)]
    if not slides:
        msg = "outline contains no valid slide objects"
        report["warnings"].append(msg)
        C.write_json(report_path, report)
        print(json.dumps({"status": "error", "reason": msg}, ensure_ascii=False))
        return 2
    slides = _enforce_budget(slides, max_slides, target_slides, report)
    report["budget"]["source_slides"] = len(raw_slides)
    # --- template ----------------------------------------------------------
    template_path, template_source = _resolve_template(args, outline, workdir, report)
    template_before = None
    if template_path:
        try:
            template_before = {
                "path": template_path, "source": template_source,
                "sha256": C.sha256_file(template_path),
                "raw_digests": P.package_digests(template_path),
                "canonical_digests": P.package_canonical_digests(template_path),
            }
        except Exception as exc:  # noqa: BLE001
            report["warnings"].append("could not digest template: %s" % exc)
    if template_path:
        try:
            prs = Presentation(template_path)
            report["template"] = {"path": template_path, "source": template_source,
                                  "sha256": C.sha256_file(template_path),
                                  "slide_size": {"width": int(prs.slide_width), "height": int(prs.slide_height)}}
            existing_slides = len(prs.slides)
            report["template"]["existing_slides"] = existing_slides
            report["template"]["existing_slides_removed"] = 0
            if existing_slides and not args.keep_template_slides:
                removed = _remove_existing_slides(prs)
                report["template"]["existing_slides_removed"] = removed
                report["adaptations"].append("removed %d existing template slide(s) to build the new deck" % removed)
        except Exception as exc:  # noqa: BLE001
            report["warnings"].append("template could not be opened (%s); using default presentation" % exc)
            prs = Presentation()
            report["template"] = {"path": None, "source": "default-python-pptx", "error": str(exc)}
    else:
        prs = Presentation()
        report["template"] = {"path": None, "source": "default-python-pptx",
                              "slide_size": {"width": int(prs.slide_width), "height": int(prs.slide_height)}}
    # --- build slides ------------------------------------------------------
    for plan in slides:
        slide_report: dict[str, Any] = {
            "index": plan["index"], "role": plan["role"], "title": plan["title"],
            "evidence_count": len(plan.get("evidence") or []),
            "evidence": plan.get("evidence") or [],
            "figures": [], "tables": [], "notes": "", "notes_missing": False,
        }
        try:
            layout, layout_info = _pick_layout(prs, plan, report, args.allow_picture_placeholders)
            slide = prs.slides.add_slide(layout)
            slide_report["layout"] = layout_info
            slide_report["layout_name"] = getattr(layout, "name", "")
            report["layout_usage"].append({"slide": plan["index"], "layout": slide_report["layout_name"],
                                           "how": layout_info.get("how")})
            _fill_slide(prs, slide, plan, report, slide_report)
            # Notes are written after content so notes can include slide text/evidence.
            notes_text, missing = _notes_text(plan)
            ok = P.set_notes(slide, notes_text)
            slide_report["notes"] = notes_text
            slide_report["notes_written"] = bool(ok)
            if missing:
                slide_report["notes_missing"] = True
                report["notes_missing"].append(plan["index"])
            if not plan.get("evidence"):
                report["evidence_missing"].append(plan["index"])
            # collect placed figures/tables from the report? We record after
            # placement via shape inspection below.
            report["slides"].append(slide_report)
        except Exception as exc:  # noqa: BLE001
            report["warnings"].append("slide %s build failed: %s" % (plan.get("index"), exc))
            slide_report["error"] = str(exc)
            report["slides"].append(slide_report)
    # --- save and inspect --------------------------------------------------
    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    try:
        prs.save(str(out_path))
    except Exception as exc:  # noqa: BLE001
        report["warnings"].append("save failed: %s" % exc)
        C.write_json(report_path, report)
        print(json.dumps({"status": "error", "reason": "save failed: %s" % exc}, ensure_ascii=False))
        return 3
    # Re-open the saved deck (the read-back is part of the verification).
    after = None
    try:
        after = P.analyze_pptx(str(out_path), detailed=False)
        report["readback"] = {
            "slide_count": after.get("slide_count"),
            "slide_count_matches_outline": after.get("slide_count") == len(slides),
            "python_pptx": after.get("python_pptx"),
            "declared_fonts": after.get("declared_fonts"),
        }
        # Attach the actual shapes' notes/picture/table counts to slide reports.
        for i, srep in enumerate(report["slides"]):
            if i < len(after.get("slides", [])):
                sdata = after["slides"][i]
                srep["actual_title"] = sdata.get("title")
                srep["actual_shape_count"] = sdata.get("shape_count")
                srep["actual_has_notes"] = sdata.get("has_notes")
                srep["actual_notes_preview"] = sdata.get("notes")
    except Exception as exc:  # noqa: BLE001
        report["warnings"].append("read-back failed: %s" % exc)
    # Preservation comparison against the template.
    if template_path and template_before is not None:
        try:
            after_raw = P.package_digests(str(out_path))
            after_can = P.package_canonical_digests(str(out_path))
            def same(a: dict[str, Any], b: dict[str, Any]) -> bool:
                if not a and not b:
                    return True
                return a == b
            # Compare the intersection of the existing master/layout/theme parts,
            # so adding a notes master (if any) does not mask preservation.
            def shared_same(a: dict[str, Any], b: dict[str, Any]) -> bool:
                keys = set(a) & set(b)
                return all(a[k] == b[k] for k in keys) and bool(keys)
            report["preservation"] = {
                "masters_untouched_raw": same(template_before["raw_digests"].get("masters", {}),
                                              after_raw.get("masters", {})),
                "layouts_untouched_raw": same(template_before["raw_digests"].get("layouts", {}),
                                              after_raw.get("layouts", {})),
                "themes_untouched_raw": same(template_before["raw_digests"].get("themes", {}),
                                             after_raw.get("themes", {})),
                "masters_untouched_canonical": shared_same(template_before["canonical_digests"].get("masters", {}),
                                                           after_can.get("masters", {})),
                "layouts_untouched_canonical": shared_same(template_before["canonical_digests"].get("layouts", {}),
                                                           after_can.get("layouts", {})),
                "themes_untouched_canonical": shared_same(template_before["canonical_digests"].get("themes", {}),
                                                          after_can.get("themes", {})),
            }
        except Exception as exc:  # noqa: BLE001
            report["warnings"].append("preservation comparison failed: %s" % exc)
    report["slide_count"] = len(slides)
    report["notes_missing"] = report.get("notes_missing", [])
    report["evidence_missing"] = report.get("evidence_missing", [])
    # --- write built outline ----------------------------------------------
    built_outline = {
        "schema_version": "outline-built/v1",
        "generated_at": C.now_iso(),
        "case_id": outline.get("case_id") or meta.get("case_id"),
        "meta": dict(meta),
        "narrative": outline.get("narrative") or {},
        "slides": slides,
        "decisions": list(outline.get("decisions") or outline.get("cut_log") or []) + [
            {"action": "auto_dropped", "item": d.get("title"), "reason": d.get("reason")}
            for d in (report.get("budget") or {}).get("dropped", [])
        ],
        "open_issues": outline.get("open_issues") or outline.get("uncertainty") or [],
        "assembly_report": str(report_path.resolve()),
    }
    built_path = workdir / "built_outline.json"
    C.write_json(built_path, built_outline)
    report["built_outline"] = str(built_path.resolve())
    C.write_json(report_path, report)
    C.append_log(workdir, "build_deck.py", sys.argv, "ok", "built %d slides" % len(slides),
                 {"out": str(out_path.resolve()), "report": str(report_path.resolve())})
    summary = {
        "status": "ok", "out": str(out_path.resolve()), "slide_count": len(slides),
        "template": report.get("template"), "budget": report.get("budget"),
        "warnings": report.get("warnings"), "adaptations_count": len(report.get("adaptations", [])),
        "notes_missing": report.get("notes_missing"), "evidence_missing": report.get("evidence_missing"),
        "report": str(report_path.resolve()), "built_outline": str(built_path.resolve()),
    }
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
