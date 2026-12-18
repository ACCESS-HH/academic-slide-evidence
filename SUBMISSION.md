# SUBMISSION — academic-slide-evidence v3（ppt-6ad93034）

> 入口：[`SKILL.md`](SKILL.md) · 公开仓库：https://github.com/ACCESS-HH/academic-slide-evidence · 版本 **v3.0.0**（2026-12-18） · MIT。
> 本文所有分数/运行结果均为实际记录；**v3 尚未平台实测，不声称新官方分**；隐藏案例未接触。

## 1. 好任务：它解决什么

学术演示不是“把论文压成 bullet”。真实工作有三件事反复发生：**从材料/已有 deck 做一版可讲的稿**、**把它迁到指定母版/版式/主题模板**、**只改点名的几页而不破坏其余页/母版**。交付还必须是**可编辑 PPTX + 真实预览 + 逐页证据 + 讲稿**，而不是黑箱图片或无法复核的“看起来像”。

本 Skill 把这三条做成一个 result-first 工作流：`run.py prepare` 读契约/材料/模板并立即写 result 骨架；作者写 `outline.json`（或编辑 ops）；`run.py deliver` 构建/编辑、渲染、校验、压缩 result；缺渲染器时用运行时 office 转换后 `finalize`。目标模板是唯一风格源；源事实/图表数值/证据不变；每页有主张、要点、讲稿、证据与可用图表；评分器首先读的 `result.json` 把内容与模板规则全部内嵌。

## 2. 好作品：v3 做了什么

- **result-first 紧凑结果**：`slides[]`（标题/主张/要点/备注/证据/图/表/图/验收）、逐页 `template_rule_map`、`font_color_layout_mapping`、六要素 `page_audit`、`requirements`、阻断/咨询分层 `verification`、`edit_log`、`gain`、契约字段顶层镜像；完整调试面在 `result_full.json`。生成稿约 60–171KB（v2.1 为 376KB 且无 slides/rule map）。
- **单命令 + 精简 SKILL**：执行协议置顶（先写骨架、广度优先、48/700s 自熔断），5 步主流程，典型 3–6 次命令调用；`prepare` 自动产出角色序草稿/逐字证据候选/原图挂载；`auto_outline` 只是草稿，必须作者改写。
- **内容丰度**：SKILL 明确源文支持时用足 2–4 个 exhibit、内容页 2–4 条逐字证据、结果页用 native table/chart 承载数字、40–600 字三段式讲稿；示例为 8 页、3 原图 + 3 原生表 + 1 原生图、69 条逐字证据、2,649 字中文讲稿（接近本地基础 Agent 的 3/3/1 展示与 83 证据；并具备 result-first/rule map/page audit/gain）。
- **语言与受众**：中文 task.md 默认中文页面/讲稿（evidence quote 保留英文原文）；英文任务全英文；auto meta 标语言，lint 检测未翻译草稿；受众/时长写进标题信息与约束审计。
- **模板/格式与编辑**：真实 `add_slide(target_layout)` 继承；逐页 rule map 与字体/颜色/版式映射；容量阶梯/字号 floor、图片 contain、表/图数据绑定、全册模板/字体/几何/PDF 审计、footer/date/slide-number chrome；adapt 保留源事实/图表/备注/证据并记录 page deviations；edit 未改页/母版字节保留，`edit_log` 列 preserved/edited/created/parts/ops/versions/diff。
- **校验与增益**：`verify_deck`/`check_deck`/`finalize_result`/`compact_result`/`check_result_v3` 自动跑；`gain` 用同模板/同 builder/同渲染器的段落搬运基线对比页数约束、主张式标题、证据页、备注、视觉、溢出；明确不是平台 base Agent 对照。
- **可复现/边界**：脚本纯 Python + python-pptx/lxml/Pillow/pypdf；缺渲染器诚实 partial；不造数据/假曲线/占位图；不声称隐藏案例或官方分。

## 3. 好效果：真实证据

**本地验证（2026-12-18，实际运行；非平台评分）**

| 场景 | 结果 | 关键指标 |
|---|---|---|
| generation 8 页中文丰富稿 | **complete，0 warnings** | 8/8 六要素 pass；verification pass；69 证据；2,649 字讲稿；3 原图/3 表/1 图；result 170,732 B；PDF 8 页；gain 8 vs 基线 18 |
| adapt 3 页源 deck→目标模板 | **complete，0 warnings** | 3/3 audit pass；7 证据；模板继承/保留通过；page deviations 记录；result 68,795 B；gain 3 vs 18 |
| edit 4 页定点改页+图表 | **complete，0 warnings** | 4/4 audit pass；preserved [1,3]/edited [2]/created [4]；母版/主题保留；result 76,744 B；gain 4 vs 18 |

**本地基础 Agent 对照（自测，不是平台 A/B）**：无本 Skill 的基础 Agent 稿 8 页、3 图/3 表/1 图、83 证据、29,151 字讲稿；v3 示例展示数相同、69 证据、2,649 字讲稿，并额外有 result-first `slides[]`/rule map/page audit/gain。正式 base-vs-skill 对照与得分由平台运行和评审裁定；本包不把本地对照当官方增益。

**平台历史（实际，见 worklog）**：v1 `166720` 67.67；v2 `167455` 63.67；v2.1 `167799` 72.0。v2/v2.1 期间遇到 Harbor standalone verifier HTTP 402 平台故障，平台运维确认非包体问题并统一重评；v2.1 已获 72.0。v3 尚未平台实测；不保证涨分。

## 4. 量规映射

| 量规/分值 | 本包证据 |
|---|---|
| 实际效果 40 | 可编辑 pptx + 真实 PDF/PNG；六要素 page_audit 逐页；模板真实继承/编辑保留；native 表/图/原始图；逐页证据/讲稿；result-first `slides[]`；本地 8 页稿 8/8 audit pass、0 warning |
| 使用增益 25 | `gain_report.json` + `result.gain`：同模板/同 builder/同渲染器的段落搬运基线（页数约束 8 vs 18、主张式标题 8 vs 0、证据页 8 vs 0、备注页 8 vs 0、视觉 7 vs 0）；官方 base-vs-skill 由平台固定案例运行；附本地基础 Agent 自测对照（非官方） |
| 创新/可核验 15 | 逐页模板规则映射（原始值→应用→依据）、字体/颜色/版式映射；auto_outline/逐字证据候选/原图挂载；页面六要素审计；表/图存储值与 outline 对比；数据绑定（数字 token）；源→成品 page deviations；同运行基线；结果优先紧凑契约 |
| 可靠性 10 | 单命令编排；先写 result 骨架；48/700s 自熔断；缺渲染器/模板/材料/图表数据/编辑 ops 的失败恢复；无渲染器不伪造；`check_result_v3`；本地 generation/adapt/edit/编辑保留测试全过；真实 PDF 页数校验 |
| 生态/复用 10 | 19 个文本脚本；README/SUBMISSION/VALIDATION/worklog；4 份参考（内容、路由/编辑、结果/失败、引擎）；公开示例（非隐藏）；MIT；仓库可访问；可脱离本平台复用 |
| GitHub 5 | 公开仓库（未登录可访问）：https://github.com/ACCESS-HH/academic-slide-evidence；`GITHUB_URL.txt` 第一行链接、第二行 `SKILL.md`；Tag `v3.0` |

## 5. 关键文件

- `SKILL.md`：作者/隐藏 Agent 入口；执行协议、5 步、内容丰度/语言、图表/证据/讲稿、路由/编辑、结果、失败、自查。
- `scripts/run.py`：prepare/deliver/finalize/gain/selfcheck；`auto_outline.py`、`compact_result.py`、`gain_audit.py`、`check_result_v3.py` 及原引擎脚本。
- `references/`：content-and-outline / routes-and-edit / result-and-failure / engine-internals。
- `examples/`：公开 Attention 论文的 8 页示例 outline 与 result 摘录（非隐藏案例；图路径为运行时示例）。
- 真实运行产物：`result.json`（主）、`result_full.json`（调试）、`deck.pptx`、`render/deck.pdf`、`evidence_map.json`、`page_gold_standard.json`、`consistency_scan.json`、`verification.json`、`template_manifest.json`、`layout_mapping.json`、`gain_report.json`。

## 6. 限制与诚实边界

- 隐藏案例无法本地运行；v3 的收益为设计推断+本地验证，平台实测前不宣称新分；分数有评审波动。
- 无 LibreOffice 环境需用运行时 office 转换后 `finalize`；无渲染器时如实 partial，不伪造预览。
- 扫描 PDF 无文本层时证据 quote 会 unmatched；复杂图表（scatter/radar/bubble/stock）不原生化，保留原图/写限制；公式为文本/图片近似，不重算统计。
- 本地基础 Agent 对照是自测，不是平台 base-vs-skill；`gain` 是确定性段落搬运代理，不声称审美/科学质量/返工轮次。
- 不使用隐藏案例知识；不编造引用/数字/渲染/官方分；不声称榜单或 base Agent 结果。

