# academic-slide-evidence（v3 · result-first）

**把论文/科研材料或已有 deck，做成可编辑、可渲染、逐页可核验的学术演示。** 支持目标模板生成、迁移适配与定点编辑。

- 赛题：Agentic Science Playground `ppt-6ad93034` — 学术 PPT 生成与编辑
- 入口：[`SKILL.md`](SKILL.md)
- 公开仓库：https://github.com/ACCESS-HH/academic-slide-evidence
- 版本：**v3.0.0**（2026-12-18）；许可证：MIT
- 历史成绩（平台实际：v1 67.67 → v2 63.67 → v2.1 72.0；v2.1 期间平台曾发生 standalone verifier HTTP 402 平台故障，后统一重评）见 [`worklog.md`](worklog.md)。v3 尚未平台实测，不声称新分。

## 为什么是 v3

公开同题最高分约 83；本地基础 Agent 也能做出 8 页、3 图/3 表/1 图、83 条证据的丰富稿。v2.1 的 72 分主要吃亏在三处：**评分器读 `result.json` 时关键内容不在里面/被大字段淹没**、**流程文件多而隐藏 Agent 预算被过程吃掉**、**内容/证据/图表丰度不如基础 Agent**。v3 围绕这三点整体重做：

| v2.1 问题 | v3 改动 |
|---|---|
| `result.json` 376KB、无 `slides[]`、无逐页模板规则映射；78KB 契约镜像重复 | **result-first 紧凑结果**：`slides[]` 内嵌每页标题/主张/要点/备注/证据/图表/验收；逐页 `template_rule_map`、`font_color_layout_mapping`、六要素 `page_audit`、`requirements`、阻断/咨询分层 `verification`、`edit_log`，契约字段顶层压缩镜像；生成稿约 60–171KB，完整调试在 `result_full.json` |
| SKILL 384 行/26KB、12+ 脚本分步流程，隐藏 Agent 易超时/漏字段 | **精简中文 SKILL + 单命令 `run.py`**：执行协议置顶（先写骨架、广度优先、48/700s 自熔断），5 步主流程，`prepare → deliver → finalize`；典型只需 3–6 次命令调用；仍保留原确定性引擎 |
| 流程细节多、内容单薄；本地生成稿仅 1 图/1 表/15 证据/2.1 分钟讲稿 | **内容丰度**：auto_outline 自动挂载全部原图（多图）、3 条/页证据、更多讲稿；SKILL 明确要求源文支持时用足 2–4 个 exhibit、内容页 2–4 条逐字证据、结果页表/图承载数字、40–600 字讲稿；提供 69 证据/3 图/3 表/1 图/2,649 字讲稿的完整示例 |
| 默认英文生成（中文 task.md 也易出英文） | **语言默认随 task.md**：中文题默认中文页面/讲稿（evidence quote 保留原文）；英文题全英文；auto meta 标记语言，lint 检测未翻译草稿 |
| 只测“引擎对”，没测“作者视角” | 新增 `auto_outline.py`（角色序+证据候选+原图）、作者向示例、`run.py` 自检、真实 8 页中文稿端到端验证；同时保留 adapt/edit 全路径验证 |
| 无同运行基线对照 | 新增 `gain_audit.py`：同模板/同 builder/同渲染器构造“段落搬运”基线，输出页数约束/主张式标题/证据页/备注/视觉/溢出等对比；明确不是平台 base Agent |

## 安装与运行

运行时期望：`/input/case.json` + 材料；工作目录 `/app/work`；交付 `/app/output`；Skill 安装根 `/skills/weekly-skill`（若安装到别处，替换命令里的路径）。Skill 本体为纯文本；所有 pptx/PDF/PNG/提取图都在运行时生成，不预置隐藏答案。

```bash
D="python3 /skills/weekly-skill/scripts/run.py"

# 1) 读 case/探查模板/材料，立即写 result.json 骨架 + auto_outline/证据候选
$D prepare --input /input/case.json --workdir /app/work --output-dir /app/output

# 2) 读 case_brief/template_brief/auto_outline/evidence_candidates，写 work/outline.json
#    （编辑路径：写 work/ops.json；详见 SKILL.md §1/§4）

# 3) 构建/编辑 + 校验 + result 重写；有 soffice 会自动渲染
$D deliver --input /input/case.json --workdir /app/work --output-dir /app/output

# 若环境无 LibreOffice：用运行时 office 工具把 deck.pptx 转成 /app/output/render/deck.pdf，然后
$D finalize --input /input/case.json --workdir /app/work --output-dir /app/output \
  --pdf /app/output/render/deck.pdf --gain

# 可选：单独跑同运行基线；或自检环境
$D gain --input /input/case.json --workdir /app/work --output-dir /app/output
$D selfcheck
```

`--route generate|adapt|edit` 可显式指定路由；默认用 `case-parsed.json` 的 `route_hint`。`--gain` 可选；预算不足时跳过不影响交付。

## 结果优先：评分器先读什么

`/app/output/result.json`（主结果）包含：

- **`slides[]`**：每页 `title/claim/bullets/notes/evidence/figures/tables/charts/acceptance/verification_status/page_audit_overall/template_rule`；
- **`template_rule_map[]`**：逐页 `template_layout/placeholders_used/template_original/applied/rationale/inheritance`（模板原始值→应用值→依据）；
- **`font_color_layout_mapping`**：字体/颜色/版式三组 `template_value→applied→rationale`；
- **`page_audit[]`**：六要素（主线、页结构、图表引用、讲解逻辑、模板约束、导出渲染）逐页 pass/warn/fail；
- **`verification`**：`blocking`/`advisory`/`information` + 逐页检查摘要；`requirements`、`coverage`、`render`、`template`、`sources`、`constraint_audit`；
- **`edit_log`**（编辑轮）：preserved/edited/created slides、touched parts、ops、versions/diff、source_preserving；
- **`gain`**（可选）：同运行基线摘要（不是官方 base Agent 对照）；
- **`contract_fields` / `contract_coverage`** 与**顶层镜像的每个 `output_contract` 字段**；`result_full.json` 为完整调试面，不替代主结果。

`run.py deliver/finalize` 末尾自动跑 `check_result_v3.py`：检查核心结构、contract 字段、slides/rule/audit 长度与状态一致性。`status=complete` 只要求核心链路（可打开 deck + 真实 PDF 页数一致 + 页数符合 + 模板继承/编辑保留 + 契约齐 + 无阻断）；个别证据/备注/时长/字体替换等只进 warnings。

## 内容纪律与内容丰度

- 一页一主张，标题是可证伪/可追问的结论（≤60 字/字符），不要“方法/结果”标签；`claim` 写完整结论。
- 要点 ≤5 条、每条尽量 ≤40 字/字符，正文总长 ≤420 字符；正文 ≥14pt，放不下删次要要点/拆页。
- 讲稿 40–600 字符/页，三段式（承上/强调与证据强度/预判追问）；不复制 bullet，不写 30k 逐字稿。
- 每页 ≥1 条逐字证据；内容页尽量 2–4 条；数字/表格/图表/图注都有可核验出处；quote 原文逐字，`locator`/`page` 对齐。
- 源文支持时用足 2–4 个 exhibit：原图（contain-fit）、native table、native chart；图表值逐字一致、caption+source_loc；不造曲线/占位图/假数据。
- 中文 task.md 默认中文页面/讲稿（evidence quote 保留原文）；英文任务用英文；`auto_outline` 只是草稿，必须改写成目标语言与正式内容。
- adapt 保留源事实/图表值/备注/证据并重建到目标模板；edit 只改点名页、未改页/母版字节保留。

详见 [`SKILL.md`](SKILL.md) 与 `references/content-and-outline.md`、`references/routes-and-edit.md`、`references/result-and-failure.md`、`references/engine-internals.md`。

## 本地验证（真实输出，非平台评分）

| 场景 | 结果 | 关键指标 |
|---|---|---|
| generation（8 页中文丰富稿） | **complete，0 warnings** | 8/8 六要素 audit pass；verification pass；69 条证据；2,649 字讲稿；3 原图 + 3 原生表 + 1 原生图；result 170,732 B；PDF 8 页；gain 8 vs 基线 18 |
| adapt（3 页；源 deck→目标模板） | **complete，0 warnings** | 3/3 audit pass；7 证据；模板继承/保留通过；page deviations 记录；result 68,795 B；gain 3 vs 18 |
| edit（4 页；定点改页+加图表） | **complete，0 warnings** | 4/4 audit pass；edit_log preserved [1,3]、edited [2]、created [4]；母版/主题保留；result 76,744 B；gain 4 vs 18 |
| 本地基础 Agent 对照（自测，不是平台 A/B） | — | 基础 Agent（无本 Skill）8 页、3 图/3 表/1 图、83 证据、29,151 字讲稿；v3 示例同 3/3/1 展示、69 证据、2,649 字讲稿，并额外具备 result-first/逐页规则映射/page audit/gain；平台 A/B 与最终分由平台裁定 |

更细的命令、文件与限制见 [`VALIDATION.md`](VALIDATION.md)；平台历史分见 [`worklog.md`](worklog.md)。**v3 尚未平台实测，本包不声称任何新官方分。**

## 仓库结构

```
SKILL.md                 入口（result-first 工作流与硬规则）
scripts/                 19 个脚本（run.py 单命令 + auto_outline/compact_result/gain_audit/check_result_v3 + 原引擎）
references/              4 份细则（内容、路由/编辑、结果/失败、引擎内部）
examples/                公开论文的示例 outline/result 摘录（非隐藏案例）
README.md / SUBMISSION.md / VALIDATION.md / worklog.md
LICENSE / requirements.txt / GITHUB_URL.txt
```

## 适用边界

不做论文精读/文献综述/统计重算/绘图算法/PPT 软件开发；不重算显著性、不重绘原图数据图、不迁移 SmartArt/OLE/音频；不支持原生的图表类型保留源图并记录限制。扫描 PDF 无文本层时证据会 unmatched；字体替换取决于评测机。`gain` 是确定性代理，不是平台基础 Agent 对照。所有结果由实际运行产生，不编造渲染/数字/分数，不使用隐藏案例知识。

