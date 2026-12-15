# CHINT PPT 工作流

本文件是 `chint-ppt` 的路由与执行入口。具体字段、编辑清单和保真算法以 `../../pptx/references/` 下的专项文档为准，不在本文件复制第二份参数说明。

## 1. 按用户目标选择流程

| 用户请求 | 必读文档 | 执行方式 |
| :--- | :--- | :--- |
| 从资料、大纲、brief 新建或整体重构 deck | [创建、重构与局部编辑](../../pptx/references/create_edit_workflow.md)、[内容契约](../../pptx/references/content_contract.md) | 先整理来源事实和页面任务，再生成 payload，调用现有引擎 |
| 保持页序和版式，只改指定文字、表格、样式或位置 | [创建、重构与局部编辑](../../pptx/references/create_edit_workflow.md) 的局部编辑部分 | 先运行 `inspect_pptx.py --edit-targets`，再用 edit manifest 修改 |
| 保留原有每一页内容和核心对象，只替换视觉外壳 | [原页保留换壳 SOP](../../pptx/references/preserve_source_pages_sop.md) | 使用 analyzer/shell 流程并通过源页保真门禁 |
| 字体、渲染、预览、Office/WPS 兼容或输出目录问题 | [质量与环境说明](../../pptx/references/quality_and_environment.md) | 按环境检查和渲染步骤排查 |

新建内容页前必须读 [内容契约](../../pptx/references/content_contract.md)：当前支持的模板页、表格和原生图表类型以契约为准；未知 archetype 会被引擎拒绝。

## 2. 环境与命令

所有命令从 `<SKILL_DIR>/pptx/` 执行：

```bash
python3 scripts/check_environment.py
python3 scripts/chint_pptx_engine.py --config <payload.json> --output <绝对输出路径.pptx>
```

局部编辑：

```bash
python3 scripts/inspect_pptx.py <源文件.pptx> --edit-targets
python3 scripts/chint_pptx_engine.py --edit-config <edits.json>
# 仅 CHINT 标准成稿需要额外品牌结构门禁：
python3 scripts/chint_pptx_engine.py --edit-config <edits.json> --brand-gate
```

局部编辑默认运行源哈希、目标守卫、包完整性和可打开校验；完整 CHINT 结构门禁仅在 `--brand-gate` 或清单 `brand_gate: true` 时执行。品牌门禁失败时不会替换正式输出，失败包进入隔离文件。

## 3. 事实、文案与跨技能边界

- 型号、额定值、标准、日期、价格、客户、指标和比较结论必须来自用户资料或可追溯计算；缺口进入待确认清单。
- 交付前执行 [幻灯片表面门禁](../writing_humanizer.md)：结论式标题、单页任务清晰、术语一致、表格与洞察不重复、渲染无溢出。
- 完整 B2B 汇报结构和文案方法由 `chint-pm-copywriter` 提供；本技能负责把已确认内容制作成 PPTX。
- 错别字、参数矛盾、标准合规、旧批注复核和 PDF 批注由 `chint-catalogue-annotation` 负责；不要在 PPT 排版流程中临时实现另一套审校规则。

## 4. 品牌、字体与源文件纪律

- 新建和整体重构使用内置 2026 模板；局部编辑保留源文件画布和未指定对象。
- 可编辑文字使用 `CHINTinno` / 正泰拓新体；字体缺失时停止生成并引导安装，不静默替换字体。
- 表格、图表和文本优先保持原生可编辑；复杂图片、图标、地图或无法承载的对象按能力缺口处理。
- 源 PPT 只读，所有成品、预览、payload 和报告写到技能目录外的新路径。

## 5. 当前能力缺口

局部编辑支持组合内文本和文字样式、分类图表数据、顶层图片替换和按比例/坐标插入图片；暂不支持组合几何、组合内图片或表格单元格、图片裁剪、图表类型转换、SmartArt、OLE 对象和合并单元格。生成 payload 不支持直接插入图片、图标或地图。

遇到上述请求时，应明确指出受影响页、对象和可选人工方案，不能声称已自动完成。若该能力属于高频需求，应通过新增夹具、引擎实现和回归测试补齐，而不是为单个文件临时编写不可复用脚本。

## 6. 深度资料

- [创建、重构与局部编辑](../../pptx/references/create_edit_workflow.md)
- [内容契约与 payload](../../pptx/references/content_contract.md)
- [原页保留换壳 SOP](../../pptx/references/preserve_source_pages_sop.md)
- [质量、渲染与兼容性](../../pptx/references/quality_and_environment.md)
- [品牌与字体说明](../../pptx/references/vi_and_typography.md)
- [品牌资产使用说明](../../pptx/references/asset_library_guide.md)
- [可编辑性交付清单](../../pptx/references/delivery_editability_checklist.md)

完成条件：所选流程的结构、编辑或保真门禁通过；必要渲染检查无明显溢出、遮挡和字体替换；事实可追溯；幻灯片表面门禁通过；输出文件位于技能目录外且源文件未被覆盖。
