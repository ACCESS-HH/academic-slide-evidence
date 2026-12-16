# 学术 PPT 生成与编辑 — 提交说明

- 题目：Agentic Science Playground「学术 PPT 生成与编辑」（challenge `ppt-6ad93034`，ARMI:2611.000074v3）
- 作品名：`academic-slide-evidence`
- 入口：`SKILL.md`（技能根目录；运行时命令按 `/skills/weekly-skill` 写绝对路径）
- 公开仓库：https://github.com/ACCESS-HH/academic-slide-evidence
- 许可：MIT（见 `LICENSE`）

> 本提交包只含文本文件。示例均为合成测试夹具，不含正式测试答案、隐藏案例材料、二进制文档或任何账号凭证。作者环境未取得隐藏测试集/官方白板，因此本文中的效果数据全部来自本地可复现测试；官方 3 案例 A/B 分数以平台评测为准，本提交不声称或编造该分数。

## 好任务

把一篇科研材料做成一版**可讲、可编辑、可复核**的学术汇报，是组会、开题/中期、答辩、项目评审和基金申请里反复发生的工作。真正的难点不是“把段落放进幻灯片”，而是：

- 取舍与页序：什么值得独占一页，方法压到几条，结果按什么顺序讲；
- 证据与数字：页面上的数值、单位、图注、表号、引用必须与原文/数据表一致，不能按印象取整或编造；
- 模板约束：不能覆盖既有母版、版式、字体、配色、页脚；
- 局部编辑：改一页时不能顺手改坏母版和未改动的页；
- 导出质量：PDF 中字体不能替错、文字不能溢出、图片不能被裁；
- 可复核：要留下源文件、页级证据、讲稿、页面金标准、导出件、逐页 diff、运行日志和版本记录；
- 诚实：材料缺失、图表不可取数、渲染失败、字段无法填写，都要明确说明而不是硬编。

现有通用 Agent 常在这些**可检查、可验收**的环节失手：整段摘要灌页、数字取整、图注与图号不对应、占位图和凭空曲线、模板被重写、编辑破坏未改动页、导出后文字/图片异常、多轮迭代说不清版本。这些失败让“看起来像 PPT”的产物无法进入真实科研汇报流程。

本题的价值在于把“学术 PPT 生成与编辑”从一个主观的排版任务，转成一个有明确输入、输出、证据链和验收边界的工作流。`academic-slide-evidence` 选择其中最可迁移、最可验证的一段：**在真实模板和真实研究材料上，生成或局部编辑可编辑演示稿，同时保证页级证据映射、数字/引文可追溯、模板/未改动页不被破坏，并输出结构化的可复核结果**。它不声称覆盖论文精读、文献综述、科研数据分析或 PPT 软件实现；这些边界在 SKILL.md 和 references 中明确写出。

## 好作品

### 怎么用

运行时由平台把本技能安装到 `/skills/weekly-skill`，输入为 `/input/case.json` 和实际材料。推荐的最小流程（完整版见 `SKILL.md`）：

```bash
python /skills/weekly-skill/scripts/intake.py \
  --input /input/case.json --workdir /app/work --output-dir /app/output
```

然后按案例意图走两条路线之一：

- **生成路线**：基于实际论文/材料写 `/app/work/outline.json`（页级主张、证据、讲稿、图表、叙事、取舍记录）→ `build_deck.py` 在模板中成稿。
- **编辑路线**：`inspect_deck.py` 查看起始稿 → 写最终版 `final_outline.json` 和 `ops.json` → `edit_deck.py` 做局部修改。未改动的页、母版、版式、主题通过 ZIP 级合并恢复原始字节。
- 之后：用运行环境的 office 工具真实导出 PDF → `render_preview.py` 登记并检查页码/字体/标题 → `verify_deck.py` 做证据、数字、模板、渲染核对 → `finalize_result.py` 生成完整 `result.json` 和所有复核产物 → `check_result.py` 复核契约。

最小调用示例在 `examples/README.md`，含合成材料、case、outline、ops、示意 result 和命令；示例明确标注为合成，不冒充正式案例。

### 关键流程与设计

1. **不预置答案，只确定性装配**：脚本不生成科学主张。Agent 负责内容判断；`build_deck.py` 负责把主张填入模板的真实版式/占位符、按 contain 放原图、生成原生可编辑表格、写讲稿，并记录每次适配。
2. **证据是一等公民**：每页至少一条 `{locator, page, quote, supports}`；`verify_deck.py` 在真实解析文本中检索逐字引文（对 PDF 换行/连字符/标点有容错），同时检查引用页、数字 token 是否能在被引证据/页面或原文中找到。无依据的数字会给出警告并要求修正。
3. **模板优先**：生成稿继承提供的母版、版式、主题字体/配色、占位符层级；编辑稿证明未改动部分原始字节保留。核验输出 raw/canonical preservation 矩阵。
4. **图片不重绘、不裁切**：来源图来自原 PDF 的图像/区域渲染（PyMuPDF 或 pypdf 路径）；builder 按原生宽高比 contain 放置；核验会报告裁剪矩形和宽高比异常。无图可提取时宁可删除/改为有出处的文本或表格，也不生成占位图或假曲线。
5. **渲染器安全**：本地测试发现部分 office 渲染器会在空 PICTURE 占位符上画“双击添加图片”的提示，甚至与已插入图片重叠；builder 默认避开 PICTURE 占位符版式，改用内容/双栏版式中的自由图片。该已知问题写入 SKILL.md 和 template/render 参考。
6. **局部编辑可证明**：`edit_deck.py` 在 python-pptx 保存后，把原始 ZIP 中未触碰的幻灯片/关系/备注/母版/版式/主题逐字节恢复；`edit_report.json` 记录期望与实际、创建/删除/触碰部件；`finalize_result.py` 生成 `page_diff.json`（源稿 vs 终稿的标题/正文/备注逐页差异）和版本记录。
7. **契约完整映射**：`finalize_result.py` 读取 case 的 `output_contract`（dict/list/string/`fields`/`properties` 包装等），把原始字段逐一写到 `result.json` 顶层和 `output_contract` 嵌套结构中；不能确定的字段用 null 并在 `null_reasons` / `unanswered` 说明；`check_result.py` 检查字段、null 原因、产物路径、页证据覆盖和状态一致性。
8. **诚实状态**：没有真实 PDF 预览、缺少逐页证据/讲稿、硬验证失败或契约字段缺失时，结果会如实标为 `partial`，并在 `uncertainty` 中列出具体原因。`render_preview.py` 在没有渲染器时返回 unavailable，绝不伪造 PDF。
9. **可复核产物齐全**：除 `deck.pptx` 和 `result.json` 外，输出 `evidence_map.json`、`speaker_notes.md`、`page_gold_standard.json`、`page_diff.json`、`change_log.json`、`run.log`、`verification.json`、`render-report.json`（如有 PDF）、版本化 deck、build/edit 报告和原 outline。
10. **异常与边界**：缺失依赖、扫描 PDF/文本抽取失败、图表/表格不可提取、模板不可读、渲染器缺失、页数超限、编辑目标不存在、图片与文字重叠、契约字段未知等，均有 `references/failure-playbook.md` 的具体处置；不编造软件状态或科学数据。

### 输入/输出与适用条件

- 输入：`/input/case.json`（含 instruction、materials、constraints、output_contract）和实际材料/模板/起始稿；运行时工作目录 `/app/work`、输出 `/app/output`。
- 适用：单篇论文/研究材料生成学术汇报；在已有母版/版式模板中成稿；对已有 deck 做局部改写、增删页、插图、改讲稿；需要页级证据与数字可核验的评审/答辩/组会场景。
- 不适用：需要从头做文献综述/科学发现、数据分析/建模、复杂科学绘图算法，或把 PPT 当视频/交互网页制作；也不替代作者对科学结论的判断。
- 限制：需要 python-pptx/Pillow/lxml；PDF 文本/图/表抽取质量依赖原文（扫描件需要 OCR/侧车文本）；文字溢出与视觉美观依赖 estimate + 真实渲染后的目视检查；只放栅格图；不提供隐藏测试答案。

### 最小示例

见 `examples/README.md`：
- 输入：`examples/example_case.json`、`examples/example_material.md`（合成 spaced-repetition fixture）、`examples/example_outline.json`；
- 调用：`intake.py` → `build_deck.py` →（office 导出）`render_preview.py` → `verify_deck.py` → `finalize_result.py` → `check_result.py`；
- 示意输出：`examples/example_result.json`（明确标注 illustrative，非正式结果）。编辑示例 `examples/example_ops.json` 用于另一份合成起始稿。

## 好效果

### 本地可复现验证（非官方评分）

作者环境：Python 3.12.14、python-pptx 1.0.2、lxml 6.1.3、Pillow 12.3.0、pypdf 7.4.0；office 转换由作者环境的 office 工具完成；没有访问隐藏测试集。完整明细与命令见 `VALIDATION.md`。

| 本地测试 | 结果 |
|---|---|
| **真实论文，生成路线**（Attention Is All You Need，真实 PDF；office 导出） | 8 页；讲稿 8/8；证据 8/8；`verify_deck.py` **19 pass / 0 warn / 0 fail**；模板原始 master/layout/theme 部分 raw+canonical 保留（新增内容只增加生成部分）；PDF 8 页且标题文本齐全；契约 **8/8**；`status: complete`；`check_result.py` pass。 |
| **真实 PDF，编辑路线**（合成 fixture；office 导出） | 4 页；讲稿/证据 4/4；验证 **16 pass / 1 advisory warn / 0 fail**（唯一警告是故意保留未改动的第三页标题仍为 generic `Method`）；未改动页 **1/1 原始字节一致**；母版/版式/主题原始字节一致；`page_diff` 显示 changed [1,2]、added [4]；版本记录 2 条；契约 8/8；`status: complete`；`check_result.py` pass。 |
| **技能自带 selftest（无外部渲染器）** | 生成 3 页（讲稿/证据 3/3），编辑 4 页（4/4）；0 个硬验证失败；模板/编辑保留与 page diff 均通过；`check_result.py` pass。因作者环境无 PDF 渲染器，唯一 null 字段是 `rendered_preview`，结果如实 `partial`；这是设计内的诚实行为。 |

### 对比与增益

- **官方对照**：平台固定 3 个案例、基础 Agent vs 加载 Skill 的 Agent、每种条件 3 次，使用隐藏/固定白板评分。本提交没有运行或声称官方 A/B 分数；这是平台 Worker 的职责。
- **本地编辑前后对照（合成 fixture，同一材料/模板）**：
  - 起始稿：3 页；标题 `SweetSpot (draft)` / `Problem` / `Method`；讲稿 1/3 页有备注；无页级证据映射；无结果页。
  - 使用本 skill 编辑后：4 页；新增结果页；讲稿 4/4；证据映射 4/4；标题改为 action titles；未改动的 Method 页保持原始字节；模板未损坏；输出 page diff、版本记录和 `per-page` 证据。
  - 这是实打实的本地机械指标提升，但**不是**官方基础 Agent 对照；官方对照由平台运行。
- **效率**：intake、模板扫描、材料解析、装配、ZIP 级局部编辑、证据/数字核验、渲染检查和契约映射均由脚本一次完成，Agent 不需要手工改 ZIP 或逐项复制契约字段；具体节省的返工页数/轮次以平台的正式对照为准，本提交不编造效率数值。
- **创新点**：
  - 编辑路线的**原始字节保留矩阵**（未改动幻灯片/母版/版式/主题 + 源稿 vs 终稿逐页 diff），使“局部编辑没有破坏其余部分”成为可验证事实；
  - **证据-数字-页面**三层核验：逐字引文检索 + 页定位校验 + 数字 token 与引用/原文对照；
  - **模板槽位装配 + 渲染器安全**：按版式角色选择真实占位符，避开 PICTURE 占位符提示；图片 contain 不裁切；
  - **契约镜像与诚实 partial**：所有 `output_contract` 字段（含 dict/list/包装形式）逐一镜像，无法填写用 null+reason，不猜值；
  - **可复核产物链**：page gold standard、page diff、change log、run log、版本记录、render report、verification 全部落盘并进入 `result.json` 的 artifacts。

### 诚实限制与未完成项

- 作者环境未取得题目隐藏数据/白板；因此本提交只提供可复现的本地证据，官方效果必须以平台评分为准。
- 作者环境的 selftest 没有 LibreOffice/office 转换器，故 selftest 的最终结果在 `rendered_preview` 上为 null；作者用外层 office 工具额外验证了完整渲染路径（上表“真实论文/真实 PDF”两行）。在隐藏评测环境有 office 工具时，Agent 应按 SKILL.md 生成真实 PDF；没有工具时必须如实 partial。
- 文字溢出/版式审美是 estimate + 渲染目检；不是形式化证明。字体替换、PDF 抽取误差和扫描件需要运行环境实际处理。
- 图片仅支持栅格；原生图表/数据绘图算法不在范围内；页面文字内容仍由 Agent 判断和撰写。
- 本地“好效果”数据来自合成 fixture 与公开 Attention 论文，不是隐藏固定案例。提交中没有预置这三个隐藏案例的任何答案。

---

**提交包结构（文本）**：`SKILL.md`、`README.md`、`SUBMISSION.md`、`VALIDATION.md`、`LICENSE`、`requirements.txt`、`references/`、`examples/`、`scripts/`。公开仓库根目录与本提交目录内容一致；`GITHUB_URL.txt` 第一行指向仓库，第二行指向 `SKILL.md`。
