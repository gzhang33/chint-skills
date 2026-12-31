---
name: chint-office-suite
description: "CHINT 结构化文档提取与品牌 Office 生成技能。用于从 PDF/Word/Excel 提取带定位的文本和表格，或生成、编辑简单的 CHINT 2026 品牌 Word 通知、Excel 清单和 Markdown/TXT 文稿。样本册/办公文档勘误、GB/IEC 合规、拼写检查和 PDF 批注使用 chint-catalogue-annotation；CHINT PPT 生成、改版和套壳使用 chint-ppt。用户要求反馈问题、报错、提工单、补充规则或提出技能改进建议时，也按本技能反馈流程记录。"
---

# 办公文档提取与生成

将 `<SKILL_DIR>` 解析为本文件所在目录；macOS/Linux 使用 `python3`，Windows 使用 `python` 或 `py -3`。

## 反馈与持续改进

遇到结果错误、规则/术语缺失、脚本异常或改进建议时，按 [反馈上报指南](references/feedback-loop.md) 生成 JSON，并执行 `python3 "<SKILL_DIR>/scripts/chint_feedback.py" submit-json -`。脚本执行失败时优先用 `python3 "<SKILL_DIR>/scripts/chint_feedback.py" run -- <原命令>` 自动捕获；不连续追问；失败自动入队、重复按指纹去重，成功后只告知工单编号。未实际创建 Git PR 时，不得声称已提交 PR。

## 1. 能力路由

| 用户目标 | 必读流程 | 主要入口 |
| :--- | :--- | :--- |
| 提取 PDF/Word/Excel 文本、页码、单元格或表格 | [文档提取与轻量生成流程](references/workflows/office_authoring.md) | `extract_doc.py` |
| 新建品牌 Word 通知、备忘录、规格表或 Excel 清单 | [文档提取与轻量生成流程](references/workflows/office_authoring.md) | `brand_office.py` |
| 生成中文（国内）/ 英文（国外 PCN）产品上市通知、变更告客户书 `.docx` | [产品上市通知工作流](../chint-pm-copywriter/references/workflows/product_launch_notice.md) | `brand_office.py create-launch-notice --lang cn\|en` |
| 编辑 Markdown/TXT 或生成简单文稿 | [写作表面门禁](references/writing_humanizer.md) | 原生文件工具 |
| 勘误、错别字、GB/IEC、参数矛盾、拼写检查 | `chint-catalogue-annotation` | `audit_catalog.py` |
| PDF 批注写入、旧批注复核、截图线索定位 | `chint-catalogue-annotation` | `annotate_pdf.py` / `annotation_recheck.py` / `locate_targets.py` |
| PPT 新建、改版、局部编辑或换壳 | `chint-ppt` | `pptx/scripts/chint_pptx_engine.py` |

本技能不再承载审校规则库和 PPT 引擎；收到对应请求时直接路由到上述独立技能。

## 2. 核心规则

1. **源文件只读、新副本输出**：生成或转换结果写入新版本路径；临时文件放系统临时目录并及时清理。
2. **复杂 Excel 不全量回写**：含透视表、图表、宏或复杂公式链的工作簿，不直接用 `openpyxl` load+save；只读提取或做定向 XML 修改并回读验证。
3. **事实不臆造**：日期、参数、价格、人员、指标和来源必须来自用户材料；缺失项进入待确认清单。
4. **品牌生成走固定脚本**：新建 Word/Excel 使用 `brand_office.py` 和本技能 `spec/brand_tokens.json`；告客户书/上市通知按语言选模板——中文 `assets/templates/product_launch_notice_template.docx`（`--lang cn`，默认，红蓝 VI 浮动抬头框），英文 `assets/templates/product_launch_notice_template_en.docx`（`--lang en`，CHINT ELECTRIC 信函体：File No. + 灰底 To/From + 藏蓝 Subject 块 + 五列对比表）。**两版不得互用模板**；该 JSON 是随技能分发的运行时副本，不在本技能内独立改色值，技能仓库中由 `chint-ppt` 快照统一同步。
5. **交付前过写作门禁**：生成 `.docx`、`.xlsx`、`.md`、`.txt` 前读取 [写作表面门禁](references/writing_humanizer.md)；完整 B2B 文案方法论由 `chint-pm-copywriter` 承担。

## 3. 环境检查

```bash
python3 "<SKILL_DIR>/scripts/extract_doc.py" --check-env
python3 "<SKILL_DIR>/scripts/brand_office.py" --help
```

核心依赖为 Python 3.9+、`pymupdf` 和 `openpyxl`。缺失时使用：

```bash
python3 -m pip install --user -r "<SKILL_DIR>/requirements.txt" \
  -i https://pypi.tuna.tsinghua.edu.cn/simple
```

旧版 `.doc`/`.xls` 先转换为 `.docx`/`.xlsx`；需要勘误或合规检查时路由到 `chint-catalogue-annotation`。

## 4. 自测

```bash
python3 "<SKILL_DIR>/tests/test_office_suite.py" all
```

完成后返回可点击的新文件链接、回读验证结果和未处理的复杂格式限制；不得覆盖源文件。
