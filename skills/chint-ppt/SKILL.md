---
name: chint-ppt
description: "创建、重构、局部编辑或保留原页换壳 CHINT 2026 VI 中文 PPTX 演示文稿。用户要求产品介绍 PPT、销售汇报幻灯片、2026 模板套壳、改版、换视觉模板、修改指定页文字/表格/样式，或在保留原内容的前提下换壳时使用。不负责 PPT 文案方法论、错别字与参数审校、PDF 批注、Excel 透视表或通用品牌视觉规范。"
---

# 正泰幻灯片制作

将 `<SKILL_DIR>` 解析为本文件所在目录；PPT 引擎、模板、字体和校验器均位于 `<SKILL_DIR>/pptx/`。

## 1. 三条主流程

| 用户目标 | 必读流程 | 验收重点 |
| :--- | :--- | :--- |
| 从资料、大纲或 brief 新建/重构演示文稿 | [PPT 工作流](references/workflows/pptx_deck.md)、[创建与重构说明](pptx/references/create_edit_workflow.md)、[内容契约](pptx/references/content_contract.md) | 模板、原生表格/图表、事实可追溯、渲染无溢出 |
| 只修改现有 PPT 的文字、表格、样式或几何位置 | [创建与重构说明](pptx/references/create_edit_workflow.md) 的局部编辑流程 | 先 inspect 取目标指纹，再用 edit manifest 改新版本 |
| 保留每一页原内容，只更换为 2026 视觉外壳 | [原页保留换壳 SOP](pptx/references/preserve_source_pages_sop.md) | 源页内容/对象保真门禁通过，不把换壳当成重构 |

字体、渲染、预览、PowerPoint/WPS 兼容问题见 [质量与环境说明](pptx/references/quality_and_environment.md)。

## 2. 运行环境与常用命令

PPT 模块要求 Python 3.11+。首次运行或环境异常时执行：

```bash
cd "<SKILL_DIR>/pptx"
python3 scripts/check_environment.py
python3 -m pip install -r requirements.txt
```

缺少 `CHINTinno` 字体时停止生成，并按质量与环境说明引导安装；不要用其他字体静默替代。

```bash
cd "<SKILL_DIR>/pptx"

# 从结构化 payload 生成
python3 scripts/chint_pptx_engine.py --config "<payload.json>" --output "<输出.pptx>"

# 查看可局部编辑对象
python3 scripts/inspect_pptx.py "<源文件.pptx>" --edit-targets

# 按编辑清单局部修改并生成新副本（默认只做包完整性、源哈希、目标守卫和可打开校验）
python3 scripts/chint_pptx_engine.py --edit-config "<edits.json>"

# 仅当目标本身就是 CHINT 标准成稿、需要额外跑完整品牌结构门禁时
python3 scripts/chint_pptx_engine.py --edit-config "<edits.json>" --brand-gate
```

完整 payload、编辑清单、换壳配置和校验参数以对应 reference 为准；不要另写一套并行 PPT 生成器。普通存量 PPT 的局部编辑不得强制套用封面、目录、尾页和品牌表格门禁；需要时可在清单顶层设置 `"brand_gate": true`。品牌门禁失败时不会替换正式输出，失败包会保留为隔离文件。

## 3. 能力边界与缺口处理

当前稳定支持：

1. 基于 2026 模板生成封面、目录、章节页、尾页、表格页和受支持的原生图表页。
2. 对文本框、表格单元格、文字样式、对齐和允许范围内的几何位置做受控局部编辑。
3. 按保真 SOP 对原 PPT 做视觉换壳，并运行源页保留检查。

当前编辑引擎支持组合形状内部文本替换与文字样式、分类图表数据更新、顶层图片替换和按坐标插入图片；同一文本目标的多个互不重叠替换可共用原始 `expected_text` 顺序执行。暂不支持组合几何/解组、组合内图片或表格单元格编辑、图片裁剪滤镜、图表类型转换、SmartArt、OLE 对象和合并单元格。生成 payload 也没有图片、图标或地图字段。

遇到缺口时：

- 不声称已经完成，不把未验证的手工 OOXML 修改说成稳定引擎能力。
- 能转人工处理的，明确指出页码、对象和建议操作；图标/地图等品牌资产可引用 `chint-brand-design`。
- 同一缺口被反复要求时，应先补可复现夹具、引擎能力和回归测试，再把它写入支持清单。

## 4. 文案、审校与内容方法边界

- 交付前只执行 [幻灯片表面门禁](references/writing_humanizer.md)：结论式标题、单页任务清晰、术语一致、文字不溢出、表格与正文不重复。
- QBR、FABE、RAT、上市通知等完整内容结构和 B2B 文案方法由 `chint-pm-copywriter` 负责；本技能不复制整套写作方法论。
- 错别字、参数矛盾、GB/IEC 合规、旧批注复核和 PDF 批注由 `chint-catalogue-annotation` 负责；PPTX 文本可作为其输入，但不属于本技能的排版生成流程。

## 5. 不可越过的规则

1. **源文件只读**：始终输出新版本文件，不覆盖用户上传的 PPT。
2. **事实可追溯**：型号、参数、日期、价格、客户和指标只能来自用户资料；缺口列入待确认，不自行补数。
3. **局部修改不扩面**：只改用户指定页和对象；未要求重构时保留其余页面、母版、图表和资源。
4. **原生可编辑优先**：图表和表格使用 PPT 原生对象；复杂图片、地图或图标按现有资源流程处理，并说明需人工放置的内容。
5. **输出在技能目录外**：成品、预览和临时 payload 不写入本技能目录；默认输出到任务指定路径或系统文档目录。
6. **交付前验证**：运行结构合规、局部编辑或原页保真门禁，并在必要时渲染页面检查溢出、遮挡和字体替换；未验证项必须明确说明。

## 6. 完成汇报

说明输出文件、生成或修改页数、未完成的人工放置项、校验结果和源文件未修改状态。无法通过门禁时，报告具体失败页、原因和可复现命令，不声称已完成可交付版本。
