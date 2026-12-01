# Document & Electrical Catalogue Proofreading Workflow

Load this workflow when auditing or proofreading `.pdf`, `.docx`/`.doc`, `.xlsx`/`.xlsm`/`.xls`, `.pptx`, `.md`, or `.txt` documents.

## Step 1 — Lock Profile, Input & Domain Guide

1. Lock **Profile** (`L1` default | `L2` | `L3`), optional **`--with-iec`** + **`--dept`** (`acb` | `mccb` | `all`), **`--subject`** (`auto` default | `electrical` | `generic`), and **Language** (`auto` default | `zh` | `en`):
   - **Subject gating**: `--subject auto` separates content `subject` from container `format`; electrical, IEC/GB, and competitor-code rules auto-gate off when `subject=generic`.
   - **`L1` (Default — Strict Errors Only)**: Objective hard errors (inverted/equal numeric ranges, duplicated words, container-scoped unbalanced brackets/quotes, numbering duplicates/gaps, out-of-range page refs), Chinese typos, unresolved `{{...}}`, plus electrical hard errors when `subject=electrical`.
   - **`L2` (Publish Consistency)**: `L1` plus cross-page term drift, peer-valid legacy consistency items, and symbol/case/notation normalization.
   - **`L3` (Substantive Compliance)**: Identical code path to `L2 --with-iec` (`subject=electrical` + GB/IEC compliance checks); pass `--with-iec` on `L1` for strict errors plus compliance.
   - **Scope Guardrail**: Restrict findings strictly to the active profile; omit spacing, `℃`, punctuation-style, hyphenation, and UK/US spelling checks across all profiles.
2. **Input Routing & Universal Boundaries**:

   | Input | Extraction | Locator shape |
   | :--- | :--- | :--- |
   | `.pdf` | local `extract_doc.py` | `P<page>:L<line>`; tables `P<page>:Table` |
   | `.docx` | local `extract_doc.py` | `<part>:P<para>` (e.g. `document:P12`, `header1:P3`) |
   | `.xlsx` / `.xlsm` | local `extract_doc.py` | `<sheet>!<col><row>` (e.g. `测算需求!B17`) |
   | `.pptx` | built-in stdlib (`audit_catalog.py`) | `S<slide>:T<shape>:P<para>` (e.g. `S7:T2:P3`) |
   | `.md` | built-in (`audit_catalog.py`, code skipped) | `M<line>` (source line number) |
   | `.txt` | built-in (`audit_catalog.py`) | `Line <n>` |
   | `.doc` / `.xls` | built-in OLE2 (audit-only best-effort) | `D<para>` / `X<sheet>:R<row>` |
   | `chint-office-extract/v1` JSON | read as-is | as supplied |

   - **PDF-only annotation flags**: `--write-pdf`, `--emit-annotate`, and `--batch-annotate` apply only to `.pdf`; non-PDF audits conclude at Step 3.
3. **Domain Guide Routing** — match on **subject domain**, not container format alone:
   - Electrical catalogue, datasheet, or technical manual (even in `.md`, `.doc`, or pasted text), or `--with-iec` / `L3` → read [../domains/electrical_catalogue.md](../domains/electrical_catalogue.md).
   - Non-catalogue general office doc, presentation, spreadsheet, Markdown, or legacy binary → read [../domains/office_generic.md](../domains/office_generic.md) (also load its §2 for `.pptx`/`.md`/`.doc`/`.xls` locator caveats).
   - Standard citations or extending [../catalog_rules.json](../catalog_rules.json) → read [../sources.md](../sources.md).
4. *Done when*: Active profile, input path (`--pages <range>` only for batching PDFs > 20 pages after `--summary`), and domain guide are selected.

## Step 2 — Deterministic Audit Pass

1. Run the audit script directly on the source file (zero workspace sidecar files):
   - `python3 "<SKILL_DIR>/scripts/audit_catalog.py" "<input_file>" --profile <L1|L2|L3> [--with-iec --dept <acb|mccb|all>] [--subject <auto|electrical|generic>] [--pages <range>] --mode <auto|zh|en> --report-md --exit-zero`
   - For pasted inline snippets, stage a temporary `/tmp/<name>.md` (or `/tmp/<name>.json` as `chint-office-extract/v1` when page numbers are stated), run `audit_catalog.py`, and delete the `/tmp` file immediately after.
2. Scan the full document in one pass so cross-page detectors see complete context. Use `--summary` for large PDF batches and `--chunks-info` / `--chunk-size 50 --chunk-index <k>` only to paginate large outputs.
3. Read the summary line above `--report-md` (`[<profile>] Scanned <scanned>/<total> containers, <N> text units | doc_type=… | subject=… | office=… | ssot=… | low_text_pages=… | findings=…`), confirm `subject` (`electrical` vs `generic`), and log every `low_text_pages` entry for visual inspection.
4. *Done when*: Full pass completes (or exits `2` cleanly), `subject` is confirmed, and every `low_text_pages` entry is logged.

## Step 3 — Semantic Verification & Chat Deliverable

1. If Step 2 exits `2`, stop cleanly and report the unaudited blocker (example: `未完成审校（退出码 2）：文件为扫描件/OLE2 损坏/未还原 LFS 指针，请先另存为可读文本格式或人工目视核查，不输出空勘误表。`) instead of emitting an empty Errata Table.
2. Otherwise apply only the semantic checks matching the active profile from the loaded domain guide, and inspect every `low_text_pages` page/slide visually.
3. Output directly in chat using terse Markdown tables only, starting straight on the Errata Table and ending after the Pending Verification List:
   - **Errata Table** (`页码 | 级别 | 维度 | 原文 | 替换为 | 依据` — use native locator for non-PDF, and quote surrounding context for `.doc`/`.xls`):
     - `P44:L1 | HIGH | 错别字 | 海拨不超过2000m | 海拔不超过2000m | 内部口径`
     - `S7:T2:P1 | HIGH | 区间倒挂 | 63~32A | 32~63A | 数值区间上下限`
   - **Coverage Ledger** (`总容器(页/片/表) | 已扫描 | 文本单元 | 视觉页 | 机械命中 | 语义命中`).
   - **Pending Verification List** (ambiguous numbers, prose-vs-table conflicts, unverified specs — e.g. `P18:Table | Icw=50kA 与正文 65kA 不一致 | 待产品经理核实数据源后确认`).
4. *Done when*: Every finding, visual page, and pending item is accounted for. **End the turn here**: for PDFs, ask the user to confirm annotation scope (default: confirmed errata only; explicitly ask whether to also include Pending Verification items) before reading [pdf_annotation.md](pdf_annotation.md); for all other formats, this errata table completes delivery.
