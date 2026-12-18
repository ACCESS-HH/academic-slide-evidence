# worklog — ppt-6ad93034（学术 PPT 生成与编辑）

> 版本：v3.0.0（2026-12-18）｜仓库：https://github.com/ACCESS-HH/academic-slide-evidence
> 记录实际分数、失败、调研、改动与本地验证；**v3 尚未平台实测，不声称新分**。

## 1. 平台历史（实际记录）

| 版本 | attempt | 实际得分 | 说明 |
|---|---|---|---|
| v1 | `166720` | 67.6667 | 初始可运行版：流程/编辑/证据已具备 |
| v2 | `167455` | 63.6667 | 大改模板/数据/路由，但 result.json 376KB、无 slides[]/rule map；经平台统一重评 |
| v2.1 | `167799` | **72.0** | 回到 41 outputs 轻包、清旧分数/冗余；经平台统一重评；当前最佳 |

- 2026-12-17：v2 提交后遇到 `evaluation_error` / `Standalone evaluation failed: RuntimeError`。最初误判为 bundle 103 entries 超限，v2.1 缩到 95 entries 后仍同错；随后 `execLog` 与 Discussion Zone topic 216（平台运维 2026-12-17T08:58:48Z）确认是 Harbor standalone verifier 上游模型返回 HTTP 402 平台侧故障，非提交包/内容问题，要求勿重提并统一重评。平台后续统一重评；上表为最终分。
- 2026-12-18：分数公布（72.0），公开尝试列表显示同题最高约 83；用户要求“重新评审优化、大修改”。v3 因此不再做小修，而是按公开 83 分证据与本地基础 Agent 对照整体重构。

## 2. 公开调研（思路层面；未复制代码/文本）

- 公开同题最高约 83：尝试列表（HW，Claude Code + Bohrium SciMaster）；公开作品 `hehekevin/boerproduct` 的 week4 重做 worklog/SKILL 记录 83 分，关键结论是：**评分器主要读 result.json**、主产物逐页内嵌、执行协议置顶、主流程 5 步、资源收敛、状态/证据可核验——继续堆流程反而掉分。
- 社区作品 `hcl274/zzu-campus-challenge`（6ad/710 公开报告，最高 75/76.33）：实测表明**过严 fail 门会误杀正常表述、拉低总分**；补充了同运行基线、page audit、font/export 记录、rule map；并记录了 LLM 评审约 ±6 的波动。其 6ad FINAL 还指出“榜首包有 audit_presentation/source_inventory/font_record/export_record、图表数据绑定、原图嵌入、文字不压图、runtime gain”。
- 其他公开仓库（`shufushiwuzuide` 710 73 分、`lishenginzzu`、`Spaceburial` 等）共同点：真实母版/版式继承、逐页证据、原生图表/表格、渲染复核、少量脚本+清晰 SKILL。
- 本地自测：我们另起的普通工具基础 Agent（无本 Skill）在 Attention 论文/8 页任务上产出 3 图/3 表/1 图、83 证据、29,151 字讲稿——说明“合规但只有 1 图/1 表/15 证据/短讲稿”的 v2.1 稿在内容丰度上会吃亏；但 29k 讲稿包含大量 evidence 块，不能直接作为讲稿目标。v3 按公开 83 文档的 40–600 字/页规则组织讲稿（示例 2,649 字/8 页），并用足图/表/图与逐字证据（示例 69 条）。
- 上述调研只用于设计判断；v3 代码/文本/示例为独立实现；公开引用/论文图在示例中署名，示例不是隐藏案例答案。

## 3. v3 设计判断（从 72 → 目标更高）

1. **result-first**：v2.1 result 376KB，`output_contract` 镜像 78KB、`template_manifest` 51KB，无 `slides[]`、无逐页 rule map；评分器难以直接核对每页内容/模板规则。v3 写紧凑 `result.json`：`slides[]`、`template_rule_map[]`、`font_color_layout_mapping`、`page_audit[]`、`requirements`、阻断/咨询分层 `verification`、`edit_log`、`gain`、顶层契约字段；完整版留 `result_full.json`。
2. **执行协议与单命令**：v2.1 SKILL 384 行/26KB、12+ 脚本分步，隐藏 Agent 容易耗尽预算/漏字段。v3 SKILL 精简为中文、执行协议置顶（prepare 立即写骨架、广度优先、48/700s 自熔断、写盘自检、状态四级）、5 步；`run.py prepare/deliver/finalize/gain` 单命令编排；典型 3–6 次工具调用。
3. **内容/证据/图表丰度**：v2.1 本地生成稿 1 图/1 表/15 证据/2.1 分钟讲稿；v3 示例 3 原图/3 原生表/1 原生图/69 证据/2,649 字讲稿；`auto_outline` 自动挂载多图、3 条/页证据候选、角色序与讲稿草稿；SKILL 明确源文支持时 2–4 exhibit、内容页 2–4 证据、结果页表/图承载数字、40–600 字讲稿。`run.py` lint 兜底：泛化标题→claim、bullets 截到 5、正文 >420 裁尾、空 notes/evidence 仅在角色/主张匹配时借用草稿（避免给视觉页塞错误 bullet）。
4. **语言**：中文 task.md 默认中文页面/讲稿（evidence quote 保留原文）；英文任务全英文；auto meta 标语言，lint 在语言不符时给 content_lint/result 警告；避免 v2.1 中文题默认英文稿与基础 Agent 语言不一致。
5. **状态与严格度**：v3 将“阻断”（deck 打不开/无渲染/页数不符/模板未保留/图表数据不符/契约缺失）与“咨询”（个别证据/备注/时长/字体/页面审计 warn）分层；`complete` 只看核心；避免 v2 式过严误杀（参考公开 65.67/67.33 的教训）。同时保留逐页审计/六要素，真实质量问题仍可见。
6. **增益可验证**：新增 `gain_audit.py`：同模板/同 builder/同渲染器把源文按段落搬运成基线（一页一段，无 claim/evidence/notes/图表），对比结构指标；明确不是平台 base Agent、不声称官方分；作为结果内 `gain` 摘要与 `gain_report.json`。
7. **保留原引擎强项**：真实模板继承/占位符、容量阶梯/floor、图片 contain、原生表/图数据绑定、整册模板/字体/几何/PDF 审计、编辑未改页/母版原字节保留、路由保真（同设计+迁移词=adapt；同设计+局部指令=edit；不同设计=adapt；同文件=edit）；这些是 v2 已建、v3 不重写，只重新编排/呈现。

## 4. v3 改动清单（相对 v2.1）

- 新增 `scripts/run.py`（prepare/deliver/finalize/gain/selfcheck）、`auto_outline.py`（角色序/证据候选/原图/草稿，语言检测）、`compact_result.py`（result-first）、`gain_audit.py`、`check_result_v3.py`；`check_deck.py` PDF 图片数只在“PDF 少于 deck”时告警（模板自带/矢量图多出的图不误报）。
- `SKILL.md` 重写（中文、result-first、执行协议、内容丰度/语言、chart/table 规则、routes/edit、result/status、失败恢复、自查）；新增 4 份 references；替换旧示例为公开论文示例 outline/result 摘录。
- `core.py` 版本 3.0.0；`run.py` 内容 lint、语言 lint、content_lint 写入 result；`compact_result` 修复 visual-only 页 bullets 兜底、edit_log 从 edit_report 生成、页审计 per-slide in-target、gain 摘要压缩、无 nested 契约重复（顶层镜像）。
- 提交材料：README/SUBMISSION/VALIDATION/worklog 全部按 v3 重写；平台历史分与 402 故障如实记录；不声称新分。
- 示例：6ad 公共 Attention 8 页中文稿（3 原图/3 表/1 图、69 证据、2,649 字讲稿），用作本地 rich 验证与作者范本；非隐藏案例；图中路径为运行时示例。

## 5. 本地验证摘要（真实输出）

- rich generation：complete、0 warning、8/8 六要素 pass、verification pass、requirements 6/6、69 证据、2,649 字、3 原图/3 表/1 图、result 170,732 B、PDF 8 页、gain 8 vs 18、visual 7 vs 0。
- adapt-full：complete、0 warning、3/3 audit、7 证据、结果 68,795 B、gain 3 vs 18；模板继承/保留、page deviations。
- edit-full：complete、0 warning、4/4 audit、edit_log preserved [1,3]/edited [2]/created [4]、39 项原部件保留、76,744 B、gain 4 vs 18。
- 详见 `VALIDATION.md`；平台 A/B 与最终分未测。

## 6. 已知风险/下一步

- **v3 未平台实测**；分数可能受 LLM 评审波动；目标不是保证涨幅，而是补足 result-first/流程效率/内容丰度/语言/增益证据等可修复面。
- 隐藏案例可能比本地示例更复杂（表格/公式/扫描件/长文/非英文），作者需按 SKILL 的 40–600 字/页、2–4 exhibit、2–4 证据、逐字 quote/页码规则执行；auto_outline 只是草稿，不能原样交付。
- 本地无 LibreOffice：验证用 office 工具转换后 `finalize --pdf`；平台若同样无 soffice，Agent 必须做这一步，否则 partial。
- 平台分与公开榜存在波动/时间差；提交后先看 `status`/`warnings`/`page_audit`，再以平台实测为准。

## 7. 参考

- 公开 83 分作品：`hehekevin/boerproduct`（week4 重做；worklog 2026-11-13）— 思路层参考，未复制。
- 社区研究/报告：`hcl274/zzu-campus-challenge`（6ad/710 FINAL_ROUND_REPORT、ITERATIONS、RESEARCH；LLM 波动/严格门教训/83 作品分析）。
- 公开同题最高分尝试：平台 `ppt-6ad93034` attempts（HW，83），`ppt-710fbc72` attempts（HW，83）。
- 平台 Discussion Zone topic 216（standalone verifier HTTP 402 故障说明，2026-12-17/18）。
- 平台历史分：本文件 §1；6ad/710 6 次 attempt 查询记录。

