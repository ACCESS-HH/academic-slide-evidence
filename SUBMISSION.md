# 学术 PPT 生成与编辑 — 提交说明（v2）

- 题目：Agentic Science Playground「学术 PPT 生成与编辑」（challenge `ppt-6ad93034`，ARMI:2611.000074v3）
- 作品名：`academic-slide-evidence`
- 入口：`SKILL.md`（运行时把技能根安装为 `/skills/weekly-skill`）
- 公开仓库：https://github.com/ACCESS-HH/academic-slide-evidence
- 许可：MIT（见 `LICENSE`）
- 版本：v2.1（2026-12-17）；相较首版重构了真实模板、模板适配、原生图表/数据核验、容量与全册审计，并把提交包收敛回 38 个 Skill 文件 / 41 个输出文件，以规避 v2 的 45 文件提交在外部评估阶段出现的 `evaluation_error`。

> 本提交包只含文本文件。本地验证使用公开演示材料和合成夹具；作者没有取得官方 3 个固定案例/白板，也不声称或编造官方 A/B 分数。本文中的效果数据均可由包内脚本在本地复现，属于作者环境的技术验证；官方效果由平台 Worker 运行并评分。

## 好任务

把一篇论文或研究材料做成能讲、能改、能复核的学术汇报，是组会、开题/中期、答辩、项目评审和基金申请中反复出现的工作。难点不只是“把文字放进幻灯片”，而是六件事同时成立：

1. **主线与页序**：从研究问题、方法、结果到限制，每一页承担明确叙事角色；页面数量、受众和时间约束要被尊重；
2. **可编辑与模板**：在真实的母版、版式、占位符和主题下成稿，页脚/页码等风格不丢，模板不被改写；
3. **证据与结果正确性**：每页的说法定位到论文图、表、章节或数据；数字、图注、表号、单位、引用与源材料一致；图表/表格数据可追溯到源值，不能编造或按印象取整；
4. **图表插入**：能重绘的图表要真正建成可编辑图表，不能只放张图；不能取数的图则保留原图并记录限制；
5. **局部编辑与迭代**：压缩、扩写、换受众/语言、插入图表、增删页时，不能改坏未触碰页、母版和主题，并能说清源稿到终稿改了什么；
6. **导出与复核**：渲染后的 PDF 不塌版、不裁图、不出现空占位符；源文件、页级金标准、讲稿、证据、逐页 diff、运行日志和版本记录齐全。

通用 Agent 在这些“可检查、可验收”的环节常失手：整段摘要灌页、标题过长/正文溢出、数字取整、图表/图注不匹配、模板字体配色被覆盖、局部编辑顺手改坏其他页、导出后字体或图片异常、迭代后说不清版本。`academic-slide-evidence` 选择其中最可迁移、最可复核的一段：**在真实模板和真实研究材料上，生成/适配/编辑可编辑演示稿，并把页级证据、数字与图表数据、模板继承、局部编辑保留和导出质量做成可运行、可复跑、可审计的流程。**

## 好作品

### 怎么用

运行时由平台安装到 `/skills/weekly-skill`，输入为 `/input/case.json` 和实际材料。最小流程：

```bash
python /skills/weekly-skill/scripts/intake.py \
  --input /input/case.json --workdir /app/work --output-dir /app/output
```

`intake.py` 会解析 case、文件角色、约束、材料、模板和起始稿；写出 `case_brief.md`、紧凑 `template_brief.md`、`template_manifest.json`、`materials_index.json`、`case-parsed.json`，并在有起始稿时写出 `outline_from_deck.json`、`source_deck_content.json` 与提取资产。

路由由输入与措辞共同决定，`intake` 记录 `template_relation`（`same_file` / `same_design` / `different_design`），但以 `task.md` 为准：

- **generate**：目标模板 + 材料，无起始稿。写 `/app/work/outline.json`，用 `build_deck.py --template <target> --manifest ...` 在目标模板中成稿。
- **adapt**：目标模板 + **不同设计**的起始稿；或同设计目标模板但题面明确要求“适配/迁移/重排/重建”。读 `outline_from_deck.json` / `source_deck_content.json`，把源稿内容（文本、图、表、原生图表数据、备注、`[evidence]`）编辑成最终页序和证据，再用 `build_deck.py` 重建到目标模板；不保留源模板风格。
- **edit**：局部编辑。目标模板与起始稿**同一设计或同一文件**且要求局部修改（retitle/replace/leave untouched/add chart/局部修改），或没有目标模板的局部改写。用 `inspect_deck.py` / `outline_from_deck.json` 得到最终页级计划，写 `ops.json`，用 `edit_deck.py` 施加操作；未触碰的 slides/母版/版式/主题/备注按原始 ZIP 字节恢复。
- 三条路线之后都用运行环境 office 工具真实渲染 PDF，最后交给 `finalize_result.py`；它会自动重跑验证、全册审计、PDF 审计、契约映射和产物写出，`check_result.py` 做最终契约复核。`check_deck.py` / `verify_deck.py` 也可单独提前跑。

最小示例见 `examples/README.md`，含合成输入、调用方式、示意结果和局部编辑示例（均明确标注为合成，不冒充正式案例）。原生图表/表格的数据绑定能力由脚本与验证记录覆盖，不另附夹具。

### 关键能力与设计

1. **真实目标模板能力链**：`analyze_template.py` 读取母版、版式、占位符几何/类型、主题字体与配色、master/layout 字号阶梯、页脚/日期/页码占位符、样例页使用情况、字体与版式异常，输出 `template_manifest.json` 和安全角色映射；`template_brief.md` 提供 Agent 够用的紧凑摘要，避免为了选版式吞下整份大 JSON。`build_deck.py` 移除目标样例页、保留母版/版式/主题、使用真实占位符，并捕获/回放目标样例页的 footer/date/slide-number chrome（同步页码缓存）。`check_deck.py` 独立读回 PPTX/PDF，核对模板部件、版式使用、主题/字体/颜色覆盖、页脚页码、标题位置、空占位符和页面渲染。
2. **内容保持型容量阶梯**：标题/正文/说明使用词与 CJK 感知的换行估算（含项目符号缩进），超限时沿模板字号阶梯缩小，但不低于有效下限；下限是 `min(默认值, 模板自身基准字号)`，不会为了套默认值而把密排模板强行放大。仍放不下时标记 `needs_split`，不静默删证据。标题最多两行、表头列宽有最小值、图注按真实换行估高、密集多系列图表自动关闭重叠数据标签并记录适配。
3. **原生图表与数据绑定**：支持 column/bar/line/pie/doughnut/area，按真实 categories/series 数据建立原生可编辑图表；`add_slide` 的局部编辑也支持 charts。`verify_deck.py` 读回实际存储的表格单元格和图表 categories/series，与 outline 逐项比较；图表数值进入数字支持检查，按图/表核对来源引用；caption 与 `source_loc` 缺失或未渲染会告警。图/表不可取数或图表类型不支持时要求保留源图或记录限制，不能造数。
4. **证据、数字与图注**：每页至少一条 `{locator, page, quote, supports}`；`verify_deck.py` 在真实解析文本中检查逐字引文、页码、数字 token、图/表数据、caption、图片几何、讲稿覆盖与页面标题。数值需要能在被引证据/页、case 约束或源材料中找到；找不到就给出警告，要求在证据、数值或删除上修正。`source_coverage` 汇总证据覆盖，`narrative_summary` 在 outline 只有 slides 时从页级 claim 派生并显式标记 `derived_from_slides`，不留下空字段；`constraint_audit` 报告受众、页数、时长与基于讲稿的讲话时间估算；讲稿指导按 `D/N` 分钟/页预算（2–4 句只是最低 cue，不是固定时长演讲的目标）。
5. **局部编辑可证明**：`edit_deck.py` 在 python-pptx 保存后把原始 ZIP 中未触碰的 slide/关系/备注/母版/版式/主题逐字节恢复；`edit_report.json` 记录期望与实际，`page_diff.json` 记录源稿到终稿的逐页差异，`version_records` 记录 source v1 + edited v2；`verify_deck.py` 与 `check_deck.py` 独立验证保留。若同时提供同一设计的目标模板，最终审计以目标模板为保留参照；若目标模板不同设计，则走 adapt，避免把源模板当目标。
6. **局部内容编辑**：`replace_text` / `set_title` / `append_bullets` / `find_replace` / `set_notes` 支持压缩、扩写、换受众/语言、改备注；`add_slide` 支持原生表格、图片和图表；`delete_slide`/`move_slide`/`duplicate_slide` 改变页序。op 按顺序施加，失败可读，不改未指定对象；术语、数字和引用在最终验证中仍会被检查。
7. **导出与全册审计**：`check_deck.py` 读回最终 PPTX 和真实 PDF，报告 `OVERFLOW_EST`、`FONT_SIZE_FLOOR`、字体/颜色/项目符号覆盖、图片变形、表格字体、模板/主题/版式差异、标题位置、页脚页码、PDF 页数/标题/图片/空占位符提示等，带修复提示。标题不会再被重复计为正文溢出；PDF 标题匹配可处理正常换行。
8. **结构化结果与完整契约**：`finalize_result.py` 把 case 的每个 `output_contract` 字段逐一映射到 `result.json` 顶层和 `output_contract` 嵌套结构；没有值就 null 并写 `null_reasons`。结果包含 `status`、`route`、`case_id`、页级证据、讲稿、叙事、来源、不确定性、变更、版本、模板清单、布局映射、模板继承、全册/字体/图片审计、页面偏差、约束审计、来源覆盖与 artifacts；预览/PDF 必须来自真实渲染，缺渲染器时如实 `partial`。
9. **可复核产物链**：`deck.pptx`、真实 PDF、`render-report.json`、`verification.json`、`consistency_scan.json`、`template_manifest.json`、`layout_mapping.json`、`evidence_map.json`、`speaker_notes.md`、`page_gold_standard.json`、`page_diff.json`、`version_diff.json`、`change_log.json`、`run.log`、版本化 deck、assembly/edit 报告、提取的源内容等。

### 输入/输出、适用条件

- 输入：`/input/case.json` + 实际论文/材料 + 可选目标模板 + 可选起始稿；工作目录 `/app/work`，输出 `/app/output`。
- 适用：指定模板的学术汇报生成；既有演示稿迁入目标模板；以指令压缩/扩写/换受众/换语言/加表加图的局部编辑；需要证据、数字、图表数据、图注和导出质量复核的评审/答辩/组会场景。
- 不适用：论文精读/文献综述、科学发现、数据分析建模、复杂科学绘图算法、PPT 软件开发；不替代作者对科学结论的判断。
- 已知边界：原生图表仅覆盖常见类别图，复杂/不支持类型保留源图并报告；图片仅放栅格图；文字溢出、审美与时间估计属于估算 + 真实渲染/目检，不是形式化证明；PDF 字体/标题抽取依赖渲染器；模板有效下限不会高于模板自身基准，但极密模板仍可能需要拆页；运行时不同 office 渲染器对 PICTURE 占位符提示行为不同，默认避开。

## 好效果

### 本地可复现验证

作者环境：Python 3.12.14、python-pptx 1.0.2、lxml 6.1.3、Pillow 12.3.0、pypdf 7.4.0；PDF 由作者环境的 office 工具真实转换；不访问官方隐藏案例。详细命令/数据见 `VALIDATION.md`。

| 本地测试 | 结果 |
|---|---|
| **generation-full**：公开 Attention 论文 + 公共目标模板（4 张样例页），12 个契约字段 | 8 页；模板抽样页移除/母版版式主题保留；`verify` **pass**、`consistency` **pass**、契约 **12/12**、`check_result` pass、**complete**、0 warnings；8/8 讲稿与证据；叙事完整；18 个 artifacts。 |
| **adapt-full**：公共起始稿 + 目标模板 + 论文，13 个契约字段 | 3 页；目标模板继承 `template_preserved=true`；源稿→终稿页偏差；source v1 + adapted v2；`verify` **pass**、`consistency` **pass**、契约 **13/13**、**complete**、0 warnings；叙事从页级 claim 派生并标记。 |
| **chart-full**：合成数据 + 原生图表，12 个字段 | 3 页；实际图表 categories/series 与 outline 一致（2 个 series 真实值），图表值进入数字检查；`verify` **pass**、`consistency` **pass**、契约 **12/12**、**complete**、0 warnings。 |
| **edit-target**：同设计目标模板 + 起始稿，局部编辑，11 个字段 | 4 页；2/2 未改页原始字节一致，目标模板保留 **true**；图表新增；source v1 + edited v2；`verify` **pass**、`consistency` **pass**、契约 **11/11**、**complete**。 |
| **edit-full**：无目标模板的局部编辑，9 个字段 | 4 页；未改页保留、图表新增、source v1 + edited v2；`verify` **pass**、`consistency` **pass**、契约 **9/9**、**complete**。 |
| **selftest.py** | 生成 3 页、编辑 4 页；0 个硬错误、exit 0；仅因作者环境无 PDF 渲染器在 selftest 中保持如实 partial。 |

### 与上一版（v1）的同输入对照

同一份 8 页 Attention outline、同一目标模板、同一前序内容，仅替换装配/验证引擎：

- **v1 最终装配稿**经 v2 全册审计：**4 个 `OVERFLOW_EST` 错误 + 6 个 `TITLE_TOO_LONG` 警告**；模板保留本身通过。
- **v2 装配稿**：**0 个错误、0 个警告**；模板保留为 true；同时新增真实版式路径、有效字号下限、原生图表、数据绑定、页脚页码回放与模板/PDF 审计。
- 这是**上一版方案 vs 本版方案**的技术前后对照，不是官方基础 Agent 对照；官方 A/B 仍由平台运行。它说明 v2 的改进是可机械复核的，而不是文字自述。
- 源码/产物中保留了 v1/v2 的公开提交记录与仓库历史。

### 效率与创新边界

- **效率**：intake、模板清单/紧凑摘要、材料解析、起始稿提取、容量阶梯、原生表/图、全册/数据审计、证据/数字核验、契约镜像和约 20 个 artifacts 的全套产物由脚本确定性完成；Agent 不需要手工改 ZIP、重算字号层级、抄契约字段或逐页重查。结果中给出页数、讲稿/证据覆盖、数据绑定、模板继承、PDF 审计与 artifacts 计数，可直接复核；具体节省的返工页数/轮次以平台 A/B 为准，本提交不编造数值。
- **创新**：
  - 真实目标模板的**能力清单 + 安全版式映射 + 样例 chrome 回放**；
  - **内容保持型容量阶梯**与模板自身字号基准对齐，溢出标记而不是静默删证据；
  - **原生图表/表格数据绑定**：实际存储数据与 outline/证据/源值对照，图注与来源定位检查，密集图表标签防重叠；
  - **不同设计 adapt、同设计迁移 adapt、同设计局部 edit** 的两层路由信号与字节级未改页保留；最终审计支持同设计目标模板；
  - **全册/PDF 独立审计**、证据/数字/引文核验、契约镜像与完整可复核产物；
  - **显式覆盖率/约束/时间/来源审计**，以及局部编辑的图表插入与可回退版本记录。
- **与现有方案边界**：python-pptx 提供原生可编辑对象，但没有模板能力审计、证据/数字/图表数据绑定、局部未改页字节保留与结果契约；Marp/Slidev 通常以 Markdown→HTML/PDF 为中心，不原生继承 PowerPoint 母版/版式/占位符，也不提供未改页字节保持和逐页证据；Gamma/Copilot 类产品擅长自动设计，但不强制执行给定学术模板、源级证据/数据核对、局部页保持和可复跑审计；学术模板包则只有设计，没有上述流程。

### 诚实限制与未完成项

- 作者环境未取得官方 3 个固定案例/白板；官方效果/分数必须以平台评分为准。本提交没有声称新的官方分数。
- 本地 generation/adapt/chart/edit 测试使用公开论文/公共演示模板和合成夹具；`constraint_audit` 对测试稿的讲稿按 cue 估算低于目标时长，已作为 informative 字段保留，不伪造 `within_time_budget=true`。
- 原始 PDF 的扫描页/矢量图/位图表格可能需要运行环境 OCR/渲染工具；图表类型不支持或数据不可取时必须保留原图或记录限制。
- 文字溢出、视觉审美、时间/受众匹配是估算 + 真实渲染/目检；不是形式化证明。
- 目标模板/起始稿组合的路由以 `task.md` 为准；`intake` 给出 `template_relation`、migration/local 词与 route hint，Agent 需确认并在 `result.route` 记录。若把同设计目标模板误用于 rebuild，会丢失局部保留优势；若题面明确要求迁移却误按局部编辑，则不会重建；v2.1 用两层信号避免这两类误判。
- 本提交包为 38 个 Skill UTF-8 文本文件 / 41 个输出文件（根目录另有 SUBMISSION.md、README.md、GITHUB_URL.txt），无二进制文档、无凭证、无官方隐藏案例答案；符合 50 文件/500KB 每文件/2MB 总计限制。bundle entries 约 95，低于失败 v2 的 103；6ad v1 的包更小，同样成功出分。

---

**提交包结构**：`SKILL.md`、`README.md`、`SUBMISSION.md`、`VALIDATION.md`、`LICENSE`、`requirements.txt`、`GITHUB_URL.txt`、`references/`、`examples/`、`scripts/`。公开仓库根目录与本提交包一致；`GITHUB_URL.txt` 第一行为仓库，第二行为 `SKILL.md`。
