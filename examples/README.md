# Examples（公开论文演示；非隐藏案例）

- `example_outline.json`：以公开论文 *Attention Is All You Need*（arXiv:1706.03762v7）为材料的 8 页中文 rich 作者稿（v3 端到端验证用）。含 69 条逐字证据、2,649 字中文讲稿、3 张原图、3 个 native table、1 个 native chart，展示本 Skill 期望的“内容丰度 + 图表/数据 + 证据/讲稿 + 结果-first”写法。
- `example_result_excerpt.json`：同一真实运行（本地 8 页稿）的 `result.json` 摘录（slide 1/2/7、每页 evidence 截到 3 条、路径脱敏），用于展示 `slides[]`、`template_rule_map[]`、`page_audit[]`、`verification`、`requirements`、`gain` 等字段形状。完整结果在运行时 `/app/output/result.json`。
- 这两个文件**不是隐藏案例答案**，也不是提交时必须使用的内容；论文图/引文仅作公开学术示例并署名（论文 p.1 允许学术引用复制图表）。`figures` 路径写成 `/app/work/figures/...` 表示运行时从材料提取；示例文件不携带图片二进制。
- 复现这条示例的本地结果（非官方分）：`status=complete`、0 warnings、8/8 六要素 page_audit pass、verification pass、69 证据、2,649 字讲稿、3 图/3 表/1 图、result 170,732 B、PDF 8 页、gain 8 vs 18。
- 使用示例：把 `slides` 结构当作作者模板，但**必须**换成当前 case 的材料/模板/页数/受众/语言；`auto_outline` 与 `evidence_candidates` 是草稿/候选，逐字证据与页码需自己核对。
