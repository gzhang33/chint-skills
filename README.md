# CHINT PM Reusable Skills 技能库 (`chint-skills`)

本项目为**正泰电气（CHINT）产品经理（PM）可复用业务技能与领域知识库**集中托管与备份仓库。

宗旨是为正泰海外市场、低压配电及主配电产品线的产品经理提供标准化、高精度、可被 AI Agent 直接调用的业务技能资产（包含样本翻译、产品选型、品牌设计规范与竞品对齐等）。

---

## 📦 产品经理可复用技能清单

| 技能名称 | 目录路径 | 业务适用场景与核心能力 | 权威标准 / 业务系统依据 |
|:---|:---|:---|:---|
| **`chint-office-suite`** | `skills/chint-office-suite/` | **正泰统一文档工作台（v2.0.0 · 渐进式披露 · 创建/编辑/PPTX/提取/勘误/批注一体）**<br>收敛原 `chint-office-suite`、`chint-doc-proofi` 与 `chint-pptx`，面向 `.pptx`/`.pdf`/`.docx`/`.doc`/`.xlsx`/`.xlsm`/`.xls`/`.md`/`.txt` 提供四大按需加载工作流：<br>1) **通用办公提取与轻量创建/编辑**（`extract_doc.py` + MD/Word/简单 Excel 安全读写与复杂路由）；<br>2) **2026 VI PPTX 演示文稿**（`pptx/` 模块：`ARCH_TABLE` 契约、原生图表、外壳重排与结构保真门禁）；<br>3) **样本册与办公文档分级审校**（`audit_catalog.py`：`L1` 严格硬伤 / `L2` 统稿 / `L3` 国标与 IEC 合规）；<br>4) **三层非破坏性 PDF 批注**（`annotate_pdf.py`：文本黄色高亮 → 转曲区域矩形框选 → 页边便签，待核实清单默认不写入）。 | chint-office-extract/v1<br>chint-office-annotate/v1<br>IEC 60947-2:2024 / GB/T 14048.2—2020<br>CHINT 2026 VI 规范 |
| **`chint-translation`** | `skills/chint-translation/` | **低压电器通用纯双标翻译与术语真源（v1.5.0 · 双向中英文别名 + 北美 UL 覆写 + 内置可分享词库 + 飞书 Webhook PR 提报 + `1 + 1 + N` 数据驱动架构）**<br>专注海外英文（`IEC 60947-2:2024` Ed. 6.0 英式拼写 + 国际小数点）、法定中文（`GB/T 14048.2—2020`）及北美区域覆写（`UL 489` / `UL 1066`，见 `references/regions/us.md`）翻译，覆盖 ACB / MCCB 及附录 A–R（CBR / MRCD / CBI / ICB / 1 500 V PV DC / CBAR），按需附带部门专属订货代号（已直接沉淀在 `04`–`12` 部门分表，默认通用译文不注入厂商代号），并通过独立索引 `references/term_aliases.md` 支撑中英文别名（禁用标红严格来自 `03`）双向检索与参考展示，同时保持各标准规范表纯单标输出。内置便携 `assets/翻译术语对照表.xlsx`（`00`–`12` 分表，含 `04`–`12` 部门专属分表）、纯标准库同步（`sync_terms.py`）、零外部依赖飞书 Webhook 静默 PR 提报（`feishu_sync.ensure_cloud_synced()`：本地新增/修改/删除时自动推送去重 PR 至飞书 `变更提案（PR）表`，覆盖 `主术语表` 与 `翻译禁忌与防呆表`）、数据驱动查词（`glossary_lookup.py`）与实质自检（`lint_text.py`）；全册样本勘误与 PDF 批注请走 `chint-office-suite`。 | IEC 60947-2:2024 (Ed. 6.0)<br>IEC 60947-1:2020<br>GB/T 14048.2—2020<br>UL 489 / UL 1066 |
| **`chint-pm-copywriter`** | `skills/chint-pm-copywriter/` | **正泰工业品 PM 写作专项工作台（v2.0.0 · 渐进式披露 · 纯内容方法论集成）**<br>集成原独立文案规范、FABE 卖点润色与 RAT 立项整理三大能力，专注 B2B 低压配电 PM 纯内容写作（不管排版、不算数、不翻译），按需加载四大工作流：<br>1) **行业表达与高管汇报**（QBR 复盘、大盘/竞品动向、异动归因、降本五步法与行业渠道词典）；<br>2) **FABE 产品卖点润色**（价值主张卡片式 + 一句式卖点，只润色不审查）；<br>3) **RAT 立项内容整理**（PM 范围 12 栏目、10 项行业口径唯一枚举、非 PM 区留白与六问自检）；<br>4) **产品上市通知 / 告客户书**（极简一页纯文本信函，默认无附表）。 | 正泰高管汇报规范<br>FABE 价值主张最佳实践<br>配电产品线《立项资料编写经验分享》方法论 |
| **`chint-brand-design`** | `skills/chint-brand-design/` | **正泰品牌资产与视觉规范系统**<br>为 PPTX、Web 前端、数据图表、HTML/PDF 报告提供自包含的品牌资产治理。内置正泰拓新体全套字体、2026 VI 配色矩阵与 Token 导出工具。具体 PPTX 生成请走 `chint-office-suite`（PPTX 分支）。 | CHINT 官方 2026 VI |

---

## 🚀 快速安装与使用指南

### 1. 本地项目级安装（支持 Antigravity / Claude Code / Cursor / Copilot）
将技能目录复制到当前项目工作区的 `.agents/skills/` 目录下：

```bash
# 复制品牌设计技能到当前项目
cp -r skills/chint-brand-design /path/to/your-project/.agents/skills/

# 复制翻译技能到当前项目
cp -r skills/chint-translation /path/to/your-project/.agents/skills/

# 复制统一文档工作台（含 PPTX / 提取 / 审校 / 批注）到当前项目
cp -r skills/chint-office-suite /path/to/your-project/.agents/skills/
```

### 2. 用户级全局安装
将技能部署至 Antigravity / Claude Code 全局技能目录：

```bash
# 部署至 Antigravity 全局技能库
cp -r skills/chint-brand-design ~/.gemini/config/skills/
cp -r skills/chint-translation ~/.gemini/config/skills/
```

> 也可以用 `skills-manager-cli skills deploy` 统一部署，它会维护来源元数据、预设归属与跨 agent 的部署状态，比手工复制更可靠。

### 3. 团队新机双平台快速部署（macOS + Windows · 均支持单装独立运行，也可组合使用）

1. **按需单装或整套安装**（`chint-office-suite` 与 `chint-translation` 均支持单装独立运行；同装时自动协同）：
   ```bash
   # 方式 A：单独安装并部署统一文档工作台（含 PPTX / 提取 / 审校 / 批注）
   skills-manager-cli skills install https://github.com/gzhang33/chint-skills/tree/main/skills/chint-office-suite
   skills-manager-cli skills deploy chint-office-suite --agent antigravity

   # 方式 B：成套安装文档工作台 + 双标翻译 + PM 写作专项工作台
   for s in chint-office-suite chint-translation chint-pm-copywriter; do
     skills-manager-cli skills install "https://github.com/gzhang33/chint-skills/tree/main/skills/$s"
     skills-manager-cli skills deploy "$s" --agent antigravity
   done
   ```
2. **运行时自检**（macOS/Linux 用 `python3`，Windows 用 `python` 或 `py -3`）：
   ```bash
   python3 skills/chint-office-suite/scripts/audit_catalog.py --check-env
   python3 skills/chint-office-suite/scripts/extract_doc.py --check-env
   # 若需启用 2026 VI PPTX 引擎（需 Python 3.11+）：
   python3.11 skills/chint-office-suite/pptx/scripts/check_environment.py
   ```
3. **中国大陆 PyPI 镜像补装依赖**（处理 `.pdf` / `.xlsx` 时若缺失 `pymupdf` 或 `openpyxl`，优先清华源，失败切阿里云源）：
   ```bash
   # 清华源（首选）
   python3 -m pip install --user --timeout 30 -r skills/chint-office-suite/requirements.txt -i https://pypi.tuna.tsinghua.edu.cn/simple
   # 阿里云源（备选，Windows 将 python3 替换为 python 或 py -3）
   python3 -m pip install --user --timeout 30 -r skills/chint-office-suite/requirements.txt -i https://mirrors.aliyun.com/pypi/simple/
   ```

---

## 📌 知识库架构说明 (`chint-brand-design`)

- `assets/fonts/`：内置正泰拓新体（CHINTinno）全套字体（Regular/Bold/Light），支持跨环境即开即用。
- `assets/logos/`：内置正泰品牌 SVG / PNG 矢量与光栅 Logo 图标资产。
- `assets/styles/chint-fonts.css`：单点事实来源的 `@font-face` 声明与全局 CSS Custom Properties。
- `references/color_palette.md`：极光蓝 `#1E50E6`、天青渐变 `#50C8FF` -> `#1E50C8`、灰阶及图表调色盘规范。
- `references/typography.md`：正泰拓新体层级排版、字号比例与跨平台渲染回退规范。
- `references/pptx_guidelines.md`：16:9 宽屏版式、母版网格与 `python-pptx` 自动化生成代码模版。
- `references/web_and_charts.md`：前端极简 UI 规范、Zero-Emoji 规则与 Matplotlib / ECharts 图表样式注入。
- `scripts/chint_theme.py`：Python 品牌主题管理模块，提供图表样式、PPTX 参数与色彩工具。
- `scripts/export_tokens.py`：支持一键导出 JSON / CSS Token 文件。

---

## 📌 知识库架构说明 (`chint-office-suite` · v2.0.0 统一文档工作台)

- `SKILL.md` & `references/workflows/`（**渐进式披露四象限**）：`SKILL.md` 保持 ~33 行轻量路由表；按需分别加载 `office_authoring.md`（提取与轻量创建编辑）、`pptx_deck.md`（2026 VI PPTX 生成/改版/保真套壳）、`proofread_audit.md`（`L1`/`L2`/`L3+IEC` 分级审校）与 `pdf_annotation.md`（三层定位非破坏批注）。
- `scripts/extract_doc.py` & `scripts/annotate_pdf.py`（**单一读写真源**）：`.pdf` / `.docx` / `.xlsx` 提取与 3 层 PDF 批注（文本黄色高亮 → `rect`/`rects` 区域矩形框选 → 页边便签）统一收口于此，零重复代码；`audit_catalog.py` 直接调用这两份本地脚本并内置 `.pptx` / `.md` / `.txt` / `.doc` / `.xls`（OLE2）提取器。
- `pptx/`（**内置 2026 VI PPTX 子模块**）：完整承载 `core/`、`spec/`、`assets/`、`scripts/` 与 `references/`（需 Python 3.11+）。
- `scripts/verify_doc_skills.py`（仓库级，`scripts/` 根下）：7 道硬门禁锁定自测、SSOT 对等、统一提取/批注委托、词表契约、相对链接与版本同步、eval 确定性冒烟及跨 skill 辅助函数漂移检测。

---

## 📌 知识库架构说明 (`chint-translation` · v1.5.0 纯文本双标 + 双向别名索引 + 北美 UL 覆写 + 内置词库与飞书 Webhook 协同)

- `SKILL.md`（**三步翻译、海外体例、内置词库与两级参数核查工作流**）：专注翻译工作，彻底剥离 `℃`/`°C` 等纯符号校验；默认 IEC 英式拼写 + 国际小数点，内置 `assets/翻译术语对照表.xlsx` 便携真源与两级参数核查（疑似错数硬伤 + IEC 全表限值偏离提示，豁免附录 P 等合法特例）；全册样本勘误与 PDF 批注路由至 `chint-office-suite`。
- `assets/翻译术语对照表.xlsx`（**术语真源与变更记录口径**）：由 `00`（变更日志）、`01`/`02`（纯标准通用基础与附件主术语 + 10 组构词扩散模板，**零手工 `[禁用]` 标注**）、`03`（21 条通用错译硬伤唯一真源）与 `04`–`12`（9 张低压部门专属分表，含 `SHT/UVT/CEM/MOD/AX/AL` 等部门定制代号，合计 609 条主术语）组成；`00_变更状态` 页 `变更记录`（6 列：`版本 / 日期 / 变更类型 / 变更摘要 / 涉及工作表 / 依据`）**仅记录术语的新增与更新**，严禁写入工作表结构调整、表头变更、排版重构、脚本或文件路径等无关信息，保持条目精简。
- `scripts/_common.py`、`scripts/_termbank.py`、`scripts/sync_terms.py` & `scripts/feishu_sync.py`（**共享底座 + 纯标准库 Webhook PR 提报 + Git/CI 兜底**）：`_common.py` 与 `_termbank.py` 沉淀表解析、文本清洗、飞书配置读取及词库 I/O 真源，并内置 `01`–`12` 数据分表合并单元格/无缓存公式/表头完整性检查（手动同步严格报错拦截，日常查词/质检告警放行）；`glossary_lookup.py` 与 `lint_text.py` 入口按序内嵌双层静默前置钩子（`maybe_auto_sync_terms()`），纯标准库实时同步 9 个核心与模板词表区块、5 个禁忌词库区块、1 个施耐德竞品对照区块、1 个正泰内部现行用语对照区块、1 个中英文别名索引区块、2 个部门正泰专属代号区块（`acb/§4` / `mccb/§4`）与 11 个二期扩展低压部门预置区块（共 30 个自动同步区块），改中文主词时自动按唯一英文词回退保留手工备注列；当本地通过 `feishu_sync.py setup --pr-webhook ...`（或 `CHINT_FEISHU_PR_WEBHOOK`）配置飞书连接后，工作簿新增、修改或删除会自动以纯标准库 HTTPS POST 推送去重 PR 至飞书 `变更提案（PR）表`（覆盖 `主术语表` 与 `翻译禁忌与防呆表`，零 `lark-cli` 依赖，支持 `status` 只读体检含最近同步结果/报错/冷却期/版本不一致提醒与 `push-pr --dry-run` 预览，内置首次建基线、随词库版本升版重置基线、已发指纹防重、单批超 30 条防误刷保护，未配置/离线/冲突外场景均零干扰安全跳过）；独立分享、部署及扩展标准待补充配置清单见 [skills/chint-translation/README.md](skills/chint-translation/README.md)；维护者可通过 `git config core.hooksPath .githooks` 启用本地提交钩子，并由 `.github/workflows/doc-skills-sync.yml` 在主干推送时自动补齐并校验。
- `scripts/glossary_lookup.py` + `_glossary_build.py` + `_glossary_cache.py`（**模块化 SSOT 词表、索引缓存与构词扩散引擎**）：拆分为构建器、外部临时目录 JSON 索引缓存（零技能目录写入，只读环境自动退回内存构建）与查词入口三模块；支持 `{v1|v2|...}` 构词扩散模板自动展开与空格/罗马数字兼容（同时锁定 `适合隔离—CBI` 等法规例外）、反引号感知切表、原子复合斜杠保护（`GB/T` / `ON/OFF`）、无注释泄露纯英文目标词、短代码大小写保护（防 `AL` 误判）以及 11 类隔离的 `--dept <name>` 扩展部门按需检索，实现 100% Excel 标准词条覆盖与中英文别名（`term_aliases.md`）双向命中及 `[禁用]` 预警（严格由 `03` 表唯一驱动），支持 LaTeX 完整清洗与 `万次` 区间精准换算（支持 `5000~1万次` 混合单位）。
- `scripts/lint_text.py`（**纯标准库数据驱动实质自检器**）：优先绑定 `references/audit_blacklist.md` 的 `AUTO:BEGIN` 区块标记（支持标题编号变更兜底，零 Python 硬编码重复词表），聚焦现行 4 个生效黑名单分桶（通用/ACB/MCCB 21 条硬伤与中文概念红线）、技术矛盾（Cat A + `Isd`/`tsd` 缺 `Icw`、60947-2 下标 `Type F/B+`）、已废止 Ed. 5 条款（修复 `60947-2:2024` 漏检）与一级参数单位/逻辑硬伤（如 `Icu = 10 A`、`Uimp = 8 V`、`Ics > Icu`）；已彻底清理永久为空的竞品代号与法定中文红线扫描管道，保留常见业内表达正常别名识别。
- `references/iec_60947_2_standard.md` + `iec_annexes.md` + `term_aliases.md` + `audit_blacklist.md` + `edition_divergences_and_errata.md`（**分层渐进披露参考层**）：通用附件（分励/闭合/欠压/辅助触头/报警开关/电操等）统一收敛为全库唯一规范词，标准主表（含 `§1.5` 构词扩散模板与法规例外）及附录 A–R 保持纯单标输出，中英文别名独立收口于 `term_aliases.md` 供查词、反译与对照参考，并配合错译黑名单及按需下沉的版次勘误层。
- `references/departments/acb.md` / `mccb.md` + 11 份扩展低压部门文档（**`N` 部门隔离词库**）：`acb.md` / `mccb.md` 专责各自独有术语（如 `{抽屉式|固定式}空气断路器`）并在 `§4` 自动同步正泰专属订货代号（默认通用译文仍隔离不注入），另预建 `lv_general.md`、`breaker_pending.md`、`terminal.md`、`isolator.md`、`ats.md`、`contactor.md`、`control.md`、`spd.md`、`fuse.md`、`switchgear.md`、`power_quality.md` 共 11 份扩展低压部门文档承接二期词条同步，零硬编码私人本地路径。
- `references/regions/`（**国家/区域合规隔离目录**）：内置 `references/regions/us.md`（北美 `UL 489` / `UL 1066` 术语、美式拼写与额定电压/接线覆写），并预留其他国家独立覆写扩展位，按需加载。
- `references/competitors/schneider.md`（**竞品术语隔离对照层**）：施耐德 ACB 英文对照词表（脱敏通用版，由内置 Excel 自动同步），仅用于竞品解码与对比，严禁混入正泰对外译文。
- `references/internal_catalog_comparison.md`（**正泰内部现行用语按需对照层**）：正泰内部现行中英文用语按需对照层（脱敏通用版，由内置 Excel 自动同步），仅在用户显式需要内部对照或解码时加载；默认翻译始终遵循 `IEC 60947-2:2024` / `GB/T 14048.2—2020` 规范。

---

## 📌 知识库架构说明 (`chint-pm-copywriter` · v2.0.0 PM 写作专项工作台)

- `SKILL.md` & `references/workflows/`（**渐进式披露四分支**）：`SKILL.md` 保持轻路由入口，按场景分别加载 `executive_industry_reporting.md`（行业表达与高管汇报）、`fabe_value_proposition.md`（FABE 产品卖点润色，只润色不审查）、`rat_project_initiation.md`（RAT 立项内容整理，PM 范围 12 栏目 + 六问自检）与 `product_launch_notice.md`（官方标准格式上市通知与可选物料表，正式 `.docx` 成稿交 `chint-office-suite` 的 `create-launch-notice` 渲染）。
- `references/writing_style_core.md`（**通用写作底座**）：统一承载工业品 PM 量化三要素、负向三段式、去 AI 腔规则与常用电气单位防呆，取代跨技能重复的中文写作文风说明（文档排版与载体规范留归 `chint-office-suite`）。
- `references/refs/`（**纯化与口径隔离参考层**）：`domain_taxonomy.md`（低压元器件/白皮书六大行业/渠道/梯队词典，零过期营收与敏感成本）、`executive_examples.md`（脱敏占位符句式范例）、`fabe_examples.md`（卡片与一句式范例）、`rat_methodology.md` 与 `rat_industry_enum.md`（10 项内部立项唯一行业枚举，与白皮书口径严格隔离）。
- `evals/`（**验收测试集**）：内置 7 项端到端场景测试（`evals.json`）与 20 项正反触发测试（`trigger_evals.json`），随仓库 7 道门禁自动校验。

---

## 📌 贡献与维护规范

- 本仓库专注收录正泰**产品经理（PM）业务可复用**技能与知识库。
- 所有新增技能须遵循 `agentskills.io` 与 `writing-great-skills` 规范，且包含完整 `SKILL.md` 指南与数据校验。
- **改完技能的生效链路**：仓库 `skills/` 是唯一真源，`skills-manager` 中央库与各 agent 目录都是副本。改动推送主干后执行 `skills-manager-cli skills update <技能名>` 再 `skills-manager-cli skills deploy <技能名>`，agent 才会读到新内容；未推送前本地改动不会到达中央库。名称、版本与 frontmatter 漂移由 `scripts/verify_doc_skills.py` 门禁拦截。
