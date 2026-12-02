---
name: chint-pm-copywriter
description: "CHINT B2B industrial Product Manager (PM) specialized pure-content writing workbench for low-voltage power distribution (ACB, MCCB, SSCB, ATS, power quality). Use whenever the user asks to draft or polish executive PPT titles, QBR business reviews, macro/competitor insights, business attribution, or 5-step cost-reduction proposals (高管汇报/QBR复盘/大盘洞察/竞品动向/异动归因/降本五步法); distill or upgrade selling points into FABE value-proposition cards or one-liners for brochures and sales pitches (提炼卖点/FABE/FAB/价值主张卡片/一句话介绍产品/样册卖点/销售话术/改专业去AI腔); structure RAT project-initiation content in the 12-section PM scope (RAT立项/立项评审/立项表PM范围/六问自检); or draft official product launch notices and optional core-SKU tables (产品上市通知/告客户书/新品上市文案)."
---

# 正泰工业品 PM 写作专项工作台（`chint-pm-copywriter`）

专注正泰低压配电及工业品产品经理（PM）的**纯内容写作与方法论工作台**。只负责业务内容结构化、语言升维与逻辑自检，不管文件排版、取数计算或双标翻译。

## 场景路由（按需加载）

先判断当前任务类型，**只读取**对应的一份工作流指南后再动笔。各分支规则严格隔离，避免不同受众的口径互相串味（例如：FABE 面向客户与销售，要求直接给可粘贴成品、绝对不附带审查清单；RAT 面向内部评审，必须按内部 10 项行业口径与非 PM 留白规则输出并附待确认清单）：

| 任务场景 | 加载工作流指南 |
|---|---|
| **行业表达与高管汇报**（QBR 复盘、宏观大盘洞察、竞品动向、异动归因、项目降本五步法） | [references/workflows/executive_industry_reporting.md](references/workflows/executive_industry_reporting.md) |
| **FABE 产品卖点润色**（价值主张卡片式、一句式卖点、样册卖点、销售话术升维） | [references/workflows/fabe_value_proposition.md](references/workflows/fabe_value_proposition.md) |
| **RAT 立项内容整理**（立项评审、立项表 PM 范围 12 栏目、行业枚举、六问自检） | [references/workflows/rat_project_initiation.md](references/workflows/rat_project_initiation.md) |
| **产品上市通知 / 告客户书**（官方标准格式文案、可选核心物料三列表及正式 Word 成稿交接） | [references/workflows/product_launch_notice.md](references/workflows/product_launch_notice.md) |

## 通用写作底座

所有分支共守四条底线（目的在于用可核验的量化工程语言代替空洞形容词，确保交付物无需二次重写即可进入评审或客户传播），详细正反例与术语防呆见 [references/writing_style_core.md](references/writing_style_core.md)：

1. **结论先行与量化三要素**：关键洞察一句话交代 `[绝对量/规模] + [相对幅度/基准] + [核心归因]`，让管理层或客户一眼抓到重点。
2. **去 AI 腔与零空话**：使用直白主动动词、单概念锁定唯一术语、通过可移植性测试（句子必须绑定正泰具体系列/机理/工况），剔除空形容词与战役暗喻。
3. **事实红线（严禁编造）**：参数、日期、份额均以当次输入或源码为准；缺失处理随分支而定（FABE 用 `[X]` 占位且不出审查清单；RAT 追问/占位并入待确认清单）。
4. **常用电气单位防呆**：`kA` 非 `KA`/`kV`、`分断` 非 `分段`、`Icw(1s)`、`65 kA` / `5 μs` 数字与单位留空格、`55%` 不留空格、区分机械寿命与电气寿命。

## 严格能力边界（纯内容，不越界）

- **文档排版与文件读写**：Word/Excel/MD 生成（含调用官方母版输出正式上市通知 `.docx`）、2026 VI PPTX 制作改版、全册勘误与 PDF 批注 → 交 `chint-office-suite`。
- **销售取数与财务口径核定**：原始数据透视、指标计算、大区与未税口径核对 → 交 `chint-data-analysis`。
- **法证级数据溯源**：跨报表/白皮书逐数溯源到页码的稽核清单 → 交 `chint-data-review`。
- **双标技术翻译**：IEC 60947-2 / GB/T 14048.2 / UL 489/1066 翻译与附件解码 → 交 `chint-translation`。
