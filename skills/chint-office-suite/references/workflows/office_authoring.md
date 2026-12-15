# Office Extraction & Lightweight Document Authoring

Load this workflow when extracting structured text/visual maps from `.pdf`/`.docx`/`.xlsx` or creating/editing everyday office documents (`.md`, `.txt`, `.docx`, simple `.xlsx`).

## 1. Branch A1 — Structured Extraction (`extract_doc.py`)

1. For PDFs exceeding 20 pages, inspect page map and recommended batch ranges first:
   - `python3 "<SKILL_DIR>/scripts/extract_doc.py" "<source_file>" --summary [--json]`
2. Extract structured `chint-office-extract/v1` JSON (`P{n}:L{m}` for PDF, `document:P{n}` / `header1:P{n}` for Word, `Sheet!Cell` for Excel; flags `<50`-char PDF pages in `low_text_pages` and uncached Excel formulas in `uncached_formula_cells`):
   - `python3 "<SKILL_DIR>/scripts/extract_doc.py" "<source_file>" [--pages <range>] --json`
   - For structured PDF rating/comparison tables without screenshotting, extract Markdown/JSON tables directly via `python3 "<SKILL_DIR>/scripts/extract_doc.py" "<source_file>" --tables-pages <range>`.
   - Route `low_text_pages` to OCR if installed, or inspect visually (at most 3 images per turn in main context) before drawing conclusions.
3. *Done when*: For PDFs `> 20` pages, extract only the target `--pages` batches needed by the user (instead of dumping every batch into context), account for `total_units`/`scanned_units`, and surface every `low_text_pages` / `uncached_formula_cells` entry.

## 2. Branch A2 — Lightweight Document Creation & Editing

1. **CHINT 2026 Brand Theme Default (Mandatory for New Word & Excel Deliverables)**:
   - Build every new `.docx` and flat `.xlsx` deliverable via `python3 "<SKILL_DIR>/scripts/brand_office.py"`, which loads all CHINT 2026 tokens directly from `<SKILL_DIR>/spec/brand_tokens.json` (run `brand_office.py show-theme` to inspect live values):
     - **Branded Word (`.docx`)**: `python3 "<SKILL_DIR>/scripts/brand_office.py" create-docx --spec - --output "<out.docx>"` (pure stdlib OOXML, no `python-docx` required; JSON accepts `title`, `subtitle`, `meta`, `sections[].{heading, level, paragraphs, bullets, callout: {tone, text}, table: {headers, rows}}`).
     - **Official Product Launch Notice (`.docx`)**: `python3 "<SKILL_DIR>/scripts/brand_office.py" create-launch-notice --spec - --output "<out.docx>"` (clones `assets/templates/product_launch_notice_template.docx` preserving CHINT header logo, floating `收件人`/`发件人`/`主 题` boxes, `正泰拓新体`, `#1E50E6` service highlight, footer page number, and optional `#00B0F0` 3-column material table).
     - **Branded Clean Excel (`.xlsx`)**: `python3 "<SKILL_DIR>/scripts/brand_office.py" create-xlsx --spec - --output "<out.xlsx>"` (JSON accepts `sheets[].{name, title, headers, rows, status_col}`; automatically sets frozen header, auto column widths, semantic status coloring, and performs read-back verification).
2. **Allowed inline scope**:
   - **Markdown / Plain Text (`.md`, `.txt`)**: Create or edit with native file tools.
   - **Simple Word Documents (`.docx`)**: Create new branded notices, meeting minutes, memos, or spec tables via `brand_office.py create-docx` to a new versioned path (`<stem>_v2.docx` or user-specified target) so the original remains intact.
   - **Simple New Excel Tables (`.xlsx`)**: Create flat tabular checklists or export clean tables via `brand_office.py create-xlsx` when no pivot tables/macros/charts exist, confirming the read-back JSON counts.
3. **Human-Authored Content & Quality Gate**:
   - Read and apply [../writing_humanizer.md](../writing_humanizer.md) before drafting substantive `.docx`, `.md`, `.txt`, or `.xlsx` notes, and pass its pre-delivery self-audit.
4. **Hard Guardrails**:
   - **Large/Complex `.xlsx` files**: Follow `SKILL.md` rule 2 — edit targeted XML parts (`xl/worksheets/sheetN.xml`) instead of full `openpyxl` round-trips, then run read-back verification on row counts, formulas, and pivots.
   - **Legacy `.doc` / `.xls` binaries**: Author only in `.docx` / `.xlsx`;先用 LibreOffice 转换。若需要勘误、规则审校或合规检查，路由到独立的 `chint-catalogue-annotation` 技能。
   - **PPT 请求**: 新建、改版、局部编辑或换壳均路由到独立的 `chint-ppt` 技能，不在本流程生成演示文稿。
5. *Done when*: Deliverable is saved to a new versioned path (source untouched), CHINT 2026 theme is verified (`brand_office.py` read-back JSON or XML read-back on complex `.xlsx`), all checks in [../writing_humanizer.md](../writing_humanizer.md) pass in a single pass with missing items isolated in `待核实清单`, and a clickable file link is returned.
