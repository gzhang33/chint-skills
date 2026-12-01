---
name: chint-doc-proofi
description: "Audit and proofread CHINT low-voltage electrical catalogues, datasheets, and manuals (参数矛盾, Ics/Icu, Ui/Uimp, IEC 60947-2 / GB/T 14048.2 合规), perform literal and structural proofreading on general office documents (.pdf, .docx/.doc, .xlsx/.xlsm/.xls, .pptx, .md, .txt for 错别字, 编号错漏, 括号/引号配对, 文档内部前后矛盾), and write non-destructive PDF 批注 (either post-audit after user confirmation OR directly via batch annotation when the user supplies a list/table of comments). Use when asked to 勘误/校对/审校/查错样本册或说明书, check parameter contradictions or GB/IEC compliance, proofread office docs for typos/numbering, or batch-annotate a PDF. Not for: cross-source market/sales data forensics (use chint-data-review), ZH<->EN translation or bilingual glossary authoring (use chint-translation), executive copywriting/FAB/PPT redesign (use chint-pm-copywriter/chint-pm-fabe/chint-pptx), or brand VI/font/color audits (use chint-brand-design)."
---

# CHINT Document Proofreading & Batch PDF Annotation

Resolve `<SKILL_DIR>` from the directory containing this `SKILL.md` and run scripts via `python3 "<SKILL_DIR>/scripts/..."` on macOS/Linux (or `python` / `py -3` on Windows).

- **Dependencies & Runtime**: Run `python3 "<SKILL_DIR>/scripts/audit_catalog.py" --check-env [--format <ext>]` before first use.
  - `.pdf` requires `pymupdf`; `.xlsx`/`.xlsm` require `openpyxl`; `.docx`, `.pptx`, `.md`, `.txt`, `.doc`, `.xls` are pure stdlib.
  - Install missing libs via China mirrors: `python3 -m pip install --user --timeout 30 -r "<SKILL_DIR>/requirements.txt" -i https://pypi.tuna.tsinghua.edu.cn/simple` (fallback `-i https://mirrors.aliyun.com/pypi/simple/`).
- **Standalone & Sibling Synergy**: Works 100% standalone.
  - When `chint-office-suite` is installed, `.pdf`/`.docx`/`.xlsx`/`.xlsm` extraction and PDF annotation delegate to it; note `chint-office-suite` requires converting legacy `.doc`/`.xls` for canonical I/O, while this skill provides audit-only best-effort OLE2 reading.
  - `.pptx`, `.md`, `.txt`, `.doc`, and `.xls` always run via built-in extractors.
- **Subject Gating (`electrical` vs `generic`)**: The engine separates content `subject` (`electrical` | `generic`, auto-detected from text signals or overridden via `--subject`) from container `format`. Electrical, IEC/GB, and competitor-code rules are gated off in code when `subject=generic` so office documents stay free of domain noise.

## Fast-Path — Direct Batch PDF Annotation

When the user already has a finalized list/table of revision comments and asks to **batch-write them directly onto a `.pdf`** without running an audit:
- Skip Steps 1–3, read [references/pdf_annotation_handoff.md](references/pdf_annotation_handoff.md) §4, and execute `--batch-annotate -`.

## Step 1 — Lock Profile, Input & Domain Guide

1. Lock **Profile** (`L1` default | `L2` | `L3`), optional **`--with-iec`** + **`--dept`** (`acb` | `mccb` | `all`), **`--subject`** (`auto` default | `electrical` | `generic`), and **Language** (`auto` default | `zh` | `en`):
   - **`L1` (Default — Strict Errors Only)**: Objective hard errors (inverted/equal numeric ranges, duplicated words, container-scoped unbalanced brackets/quotes, numbering duplicates/gaps, out-of-range page refs), Chinese typos, unresolved `{{...}}`, plus electrical hard errors when `subject=electrical`.
   - **`L2` (Publish Consistency)**: `L1` plus cross-page term drift, peer-valid legacy consistency items, and symbol/case/notation normalization.
   - **`L3` (Substantive Compliance)**: Identical code path to `L2 --with-iec` (`subject=electrical` + GB/IEC compliance checks); pass `--with-iec` on `L1` for strict errors plus compliance.
   - **Scope Guardrail**: Restrict findings strictly to the active profile; omit spacing, `℃`, punctuation-style, hyphenation, and UK/US spelling checks across all profiles.
2. **Input Routing & Universal Boundaries**:

   | Input | Extraction | Locator shape |
   | :--- | :--- | :--- |
   | `.pdf` | sibling or built-in PyMuPDF | `P<page>:L<line>`; tables `P<page>:Table` |
   | `.docx` | sibling or built-in OOXML | `<part>:P<para>` (e.g. `document:P12`, `header1:P3`) |
   | `.xlsx` / `.xlsm` | sibling or openpyxl | `<sheet>!<col><row>` (e.g. `测算需求!B17`) |
   | `.pptx` | built-in stdlib | `S<slide>:T<shape>:P<para>` (e.g. `S7:T2:P3`) |
   | `.md` | built-in (code spans/blocks skipped) | `M<line>` (source line number) |
   | `.txt` | built-in | `Line <n>` |
   | `.doc` / `.xls` | built-in OLE2 (audit-only best-effort) | `D<para>` / `X<sheet>:R<row>` |
   | `chint-office-extract/v1` JSON | read as-is | as supplied |

   - **Never report "0 errors" when unaudited**: Exit code `2` signals an unreadable binary, Git LFS pointer, or zero-text blind pass — report the error and conversion/visual fix honestly.
   - **Non-PDF outputs end at the errata table**: `--write-pdf`, `--emit-annotate`, and `--batch-annotate` work only on `.pdf`.
3. **Domain Guide Routing** — match on **subject domain**, not container format alone:
   - Electrical catalogue, datasheet, or technical manual (even in `.md`, `.doc`, or pasted text), or `--with-iec` / `L3` → read [references/domains/electrical_catalogue.md](references/domains/electrical_catalogue.md).
   - Non-catalogue general office doc, presentation, spreadsheet, Markdown, or legacy binary → read [references/domains/office_generic.md](references/domains/office_generic.md) (also load its §2 for `.pptx`/`.md`/`.doc`/`.xls` locator caveats).
   - Standard citations or extending [references/catalog_rules.json](references/catalog_rules.json) → read [references/sources.md](references/sources.md).
4. *Done when*: Active profile, input path (`--pages <range>` only for batching PDFs > 20 pages after `--summary`), and domain guide are selected.

## Step 2 — Deterministic Audit Pass

1. Run the audit script directly on the source file (zero workspace sidecar files):
   - `python3 "<SKILL_DIR>/scripts/audit_catalog.py" "<input_file>" --profile <L1|L2|L3> [--with-iec --dept <acb|mccb|all>] [--subject <auto|electrical|generic>] [--pages <range>] --mode <auto|zh|en> --report-md --exit-zero`
   - For pasted inline snippets, stage a temporary `/tmp/<name>.md` (or `/tmp/<name>.json` as `chint-office-extract/v1` when page numbers are stated), run `audit_catalog.py`, and delete the `/tmp` file immediately after.
2. Scan the full document in one pass so cross-page detectors see complete context. Use `--summary` for large PDF batches and `--chunks-info` / `--chunk-size 50 --chunk-index <k>` only to paginate large outputs.
3. Read the summary line above `--report-md` (`[<profile>] Scanned <scanned>/<total> containers, <N> text units | doc_type=… | subject=… | office=… | ssot=… | low_text_pages=… | findings=…`), confirm `subject` (`electrical` vs `generic`), and log every `low_text_pages` entry for visual inspection.
4. *Done when*: Full pass completes (or exits `2` cleanly), `subject` is confirmed, and every `low_text_pages` entry is logged.

## Step 3 — Semantic Verification & Chat Deliverable

1. If Step 2 exits `2`, stop cleanly and report the unaudited error (example: `未完成审校（退出码 2）：文件为扫描件/OLE2 损坏/未还原 LFS 指针，请先另存为可读文本格式或人工目视核查，不输出空勘误表。`) — never emit an empty Errata Table.
2. Otherwise apply only the semantic checks matching the active profile from the loaded domain guide, and inspect every `low_text_pages` page/slide visually.
3. Output directly in chat using terse Markdown tables (example formats below):
   - **Errata Table** (`页码 | 级别 | 维度 | 原文 | 替换为 | 依据` — use native locator for non-PDF, and quote surrounding context for `.doc`/`.xls`):
     - `P44:L1 | HIGH | 错别字 | 海拨不超过2000m | 海拔不超过2000m | 内部口径`
     - `S7:T2:P1 | HIGH | 区间倒挂 | 63~32A | 32~63A | 数值区间上下限`
   - **Coverage Ledger** (`总容器(页/片/表) | 已扫描 | 文本单元 | 视觉页 | 机械命中 | 语义命中`)
   - **Pending Verification List** (ambiguous numbers, prose-vs-table conflicts, unverified specs — e.g. `P18:Table | Icw=50kA 与正文 65kA 不一致 | 待产品经理核实数据源后确认`)
4. *Done when*: Every finding, visual page, and pending item is accounted for. **End the turn here**: for PDFs, await explicit user confirmation in a subsequent message before writing annotations; for all other formats, this errata table completes delivery.

## Step 4 — Confirmed Post-Audit PDF Annotation Handoff

Only after explicit user confirmation arrives in a subsequent message on a `.pdf`, read [references/pdf_annotation_handoff.md](references/pdf_annotation_handoff.md) (§1–§3) and execute it.
