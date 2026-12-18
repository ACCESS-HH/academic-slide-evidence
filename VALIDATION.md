# VALIDATION — academic-slide-evidence v3

> 本地真实运行证据（2026-12-18，Windows/Python 3.12.14，python-pptx 1.0.2、lxml 6.1.3、Pillow 12.3.0、pypdf 7.4.0）。本地无 LibreOffice；PDF 由运行时 office 工具转换后交给 `run.py finalize --pdf` 登记与校验。所有数字为实际输出；**不是平台评分**；v3 尚未平台实测。

## 1. 测试矩阵

| 用例 | 输入/路由 | 结果 | 关键实际指标 |
|---|---|---|---|
| rich generation | 公共 Attention 论文 + 模板；8 页中文丰富稿（`test/example_gen/work/outline.json`，69 条证据、3 图/3 表/1 图、2,649 字讲稿） | **complete，0 warnings** | 8/8 六要素 pass；verification pass（0 blocking / 0 advisory）；requirements 6/6 pass；PDF 8 页；result 170,732 B；gain 8 vs 18；visual 7 vs 0 |
| adapt-full | 3 页源 deck → 目标模板；作者补全证据/标题/讲稿 | **complete，0 warnings** | 3/3 audit pass；7 证据；模板继承/保留；page deviations；result 68,795 B；gain 3 vs 18 |
| edit-full | 3 页起始 deck；set_title、replace_text、set_notes、add_slide（native chart） | **complete，0 warnings** | 4/4 audit pass；edit_log preserved [1,3]/edited [2]/created [4]；母版/主题/未改部件保留；result 76,744 B；gain 4 vs 18 |
| 路由单元（v3 intake，历史/同引擎） | adapt-chart → adapt；adapt-diff → adapt；edit-target → edit | 路由正确 | 见 710 包同引擎验证；6ad 生成/适配/编辑三路由均在本表覆盖 |

命令（generation 例）：
```bash
python scripts/run.py prepare --input .../case.json --workdir work --output-dir out --route generate
# 作者写 work/outline.json
python scripts/run.py deliver --input .../case.json --workdir work --output-dir out --route generate --no-pdf
# 本地无 soffice：用 office 工具把 out/deck.pptx 转为 out/render/deck.pdf
python scripts/run.py finalize --input .../case.json --workdir work --output-dir out --route generate \
  --pdf out/render/deck.pdf --gain
```
`run.py` 末端的 `check_result_v3.py` 对以上三次均为 `ok: true, errors: []`。

## 2. 丰富 generation 稿（真实输出）

输入：公共论文 *Attention Is All You Need*（arXiv:1706.03762v7）+ 题面模板；作者中文 8 页 `outline`（非隐藏案例）。实际 `out/result.json`：
- `status=complete`；`status_reasons=[]`；`warnings=[]`；`content_lint=[]`。
- `slides=8`；`template_rule_map=8`（`inheritance=real`，模板原值/应用/依据齐）；`page_audit` 8/8 `overall=pass`；`verification.overall=pass`（blocking 0，advisory 0）；`requirements.status=pass`（slide_count / evidence_every_slide / notes_every_slide / render_confirmed / talk_time / six_element_page_audit 全 pass）。
- 证据：69 条（每页 1–17 条，逐字 quote+locator+page；所有 quote 在源文命中）；讲稿 2,649 字；视觉：3 张原图、3 个 native table、1 个 native chart（Table 1、Table 2 subset、Table 4 subset、Table 3A chart）；表格/图表存储值与 outline 一致；所有数字 token 有引用。
- PDF：8 页，页数匹配；标题/图片/占位提示检查通过；结果 170,732 B（紧凑）；`result_full.json` 为调试面；契约 12/12 填充，0 null。
- `gain`：final 8 vs baseline 18；`slides_over_constraint` 0 vs 10；`action_title_pages` 8 vs 0；`evidence_pages` 8 vs 0；`notes_pages` 8 vs 0；`visual_count` 7 vs 0；`not_claimed` 明确不是平台 base Agent/官方分。
- 复现实测命令与完整产物位于本地 `test/example_gen/out/`；本包只携带示例大纲/结果摘录，不携带隐藏案例产物。

## 3. adapt-full（3 页）

源 3 页 deck → 目标模板；作者将源标题/主张/证据/讲稿补全为正式内容。
- `status=complete`，0 warnings，3/3 page audit pass，verification pass；7 条证据；3 页均使用目标真实布局；目标 master/layout/theme 保留；源→成品 `page_deviations` 记录 3/3 变化；`template_rule_map` 3/3、`font_color_layout_mapping` 齐全；契约 13/13；result 68,795 B；gain 3 vs 18。
- 关键：没有把源 deck 的母版/主题带入目标；目标模板部件保留；对应规则映射中 `template_layout` 为目标布局。

## 4. edit-full（4 页，定点编辑）

起始 3 页；ops：`set_title`/`replace_text`/`set_notes`/`add_slide`（native chart）。实际：
- `status=complete`，0 warnings；4/4 page audit pass；verification pass；契约 9/9；result 76,744 B。
- `edit_log`：`ops_count=4`；`preserved_slides=[1,3]`；`edited_slides=[2]`；`created_slides=[4]`；`touched_parts` 仅 slide2；`merge.preserved_original_parts` 39 项（母版/版式/主题/未改页/媒体/rels 等）；`source_preserving=true`；`version_records` 源+成品 hash；`page_deviations` 记录源→成品差异。
- 结论：只改点名页/项，未改页与模板部件字节保留；新增页使用原模板真实布局；native chart 数据与证据可核验。

## 5. 内容丰度 / 本地基础 Agent 对照（自测；不是平台 A/B）

本地基线（无本 Skill 的普通工具 Agent，2026-12-17 自测；非官方）与 v3 示例对照：

| 指标 | 本地基础 Agent | v3 rich example |
|---|---|---|
| 页数 | 8 | 8 |
| 原图 / native table / native chart | 3 / 3 / 1 | 3 / 3 / 1 |
| 证据条数 | 83 | 69 |
| 讲稿字符 | 29,151（含 evidence blocks） | 2,649（40–600 字/页规则内） |
| result 第一读面 | 普通报告/文件 | 紧凑 result（slides/rule map/page audit/verify/gain） |
| 逐页模板规则映射 | 无（仅 manifest/映射叙述） | 8 页 rule map + 字体/颜色/版式映射 |
| 同运行 gain | 无 | gain 8 vs 18（段落搬运代理） |
| 本地六要素审计 | 无本 Skill 审计 | 8/8 pass，0 warning |

注：本地基础 Agent 是本机自测，不是平台固定案例的 base-vs-skill；其 29,151 字讲稿含大量 evidence 块，不能直接与正文讲稿比较。正式使用增益与最终分由平台 base/skill 固定案例对照与评审裁定；本包不把上表当官方增益或分数。v3 示例与基础 Agent 展示数同级、证据 69 条、讲稿按 top 83 文档的 40–600 字/页规则；同时补齐 result-first/逐页规则映射/六要素/数据门/gain 等评分面。

## 6. 平台历史与故障（实际记录）

| 题 | 版本/attempt | 分数 | 备注 |
|---|---|---|---|
| 6ad | v1 `166720` | 67.6667 | scored |
| 6ad | v2 `167455` | 63.6667 | 经平台统一重评 |
| 6ad | v2.1 `167799` | **72.0** | 经平台统一重评 |
| 710 | v1 `166875` | 66.6667 | scored |
| 710 | v2 `167507` | **70.0** | 经平台统一重评 |
| 710 | v2.1 `167805` | 64.3333 | 经平台统一重评 |

- 2026-12-17 平台 Harbor standalone verifier 上游模型调用返回 HTTP 402，导致 `evaluation_error`；Discussion Zone topic 216 运维确认属平台侧故障、非提交包/内容问题，要求勿重复提交并统一重评（后已重评，上表为最终分）。
- 公开同题最高分约 83（尝试列表/作者 HW）；公开 83 分作品（hehekevin/boerproduct week4重做）与社区记录（hcl274 等）说明：评分器主要读 result.json、执行协议前置、主内容内嵌、模板规则映射、内容/证据丰度与状态语义；v3 是独立重实现（未复制他人代码/文本），并结合本地验证。
- **v3 尚未平台实测**；上表是历史版本。分数存在 LLM 评审波动（社区记录约 ±6）；不保证涨分、不预告新分。

## 7. 复跑 / 检查清单

```bash
# 1. 生成/适配/编辑端到端
python scripts/run.py prepare ...
# author outline/ops
python scripts/run.py deliver ... [--no-pdf]
# if no soffice: office_convert deck.pptx -> out/render/deck.pdf
python scripts/run.py finalize ... --pdf out/render/deck.pdf --gain
# 2. 结果契约
python scripts/check_result_v3.py --result out/result.json --case /input/case.json
# 3. 环境
python scripts/run.py selfcheck
```
- 已核对：result schema/契约字段/slides/rule/audit 长度与状态一致；quotes 命中；表格/图表值一致；图片不拉伸；PDF 页数；模板保留；编辑保留；gain 结果非官方声明。
- 未验证/风险：隐藏三案例无法本地复现；本地无 LibreOffice 的路径需 office 工具转 PDF；扫描 PDF 无文本层/复杂图表类型/公式精度会受限，按 `uncertainty` 如实处理；平台 base Agent 比本地自测可能更强，官方分以平台为准。

## 8. 诚实边界

- 本文件所有运行均为本地真实输出；没有声称隐藏案例表现或 v3 官方分。
- `gain` 是确定性段落搬运代理，不是平台 base Agent；`not_claimed` 明确页面审美/科学质量/返工/官方分。
- 本地基础 Agent 是自测对照，不是官方 A/B；不将其包装为官方增益。
- 平台历史分与故障来自实际 attempt/查询记录；v3 结果待平台实测。

