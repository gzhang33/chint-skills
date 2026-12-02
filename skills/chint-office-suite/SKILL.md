---
name: chint-office-suite
description: "CHINT Office/PPTX/PDF workbench. Use when building, editing, or re-shelling CHINT 2026 VI PPT decks (产品PPT/改版/套模板), extracting PDF/Office text or authoring branded .docx/.xlsx/.md/.txt docs, proofreading/GB-IEC auditing catalogues or daily work files (勘误/校对/查错字/顺稿/周报方案检查/逻辑前后矛盾/合规), or writing PDF annotations (批注/高亮/框选)."
---

# CHINT Unified Document Workbench (`chint-office-suite`)

Resolve `<SKILL_DIR>` from the directory containing this `SKILL.md` and run scripts via `python3 "<SKILL_DIR>/scripts/..."` on macOS/Linux (or `python` / `py -3` on Windows).

## Task Routing (Progressive Disclosure)

Read **only** the workflow guide matching the user's request before proceeding:

| User Intent | Workflow Guide to Read |
| :--- | :--- |
| **Extract text/visual map** or **create/edit office documents** (`.md`, `.txt`, `.docx`, simple `.xlsx`) | [references/workflows/office_authoring.md](references/workflows/office_authoring.md) |
| **Create, restructure, edit, or re-shell CHINT 2026 VI PPTX decks** (产品介绍 PPT、改版幻灯片、2026 模板套壳) | [references/workflows/pptx_deck.md](references/workflows/pptx_deck.md) |
| **Proofread, errata-audit, or GB/IEC compliance check** any catalogue, manual, or office doc (`L1`/`L2`/`L3+IEC`) | [references/workflows/proofread_audit.md](references/workflows/proofread_audit.md) |
| **Write non-destructive PDF annotations** (post-audit confirmed `§1–§3`, or direct batch from a supplied list via `§4` fast-path skipping audit) | [references/workflows/pdf_annotation.md](references/workflows/pdf_annotation.md) |

## Core Operating Principles (and Why)

1. **New-Copy Output & `/tmp` Staging**: Write all outputs to a new copy (`<stem>_annotated.pdf`, `_edited.pptx`, or versioned copies) leaving source originals untouched, and stage transient scratch files only in `/tmp` (or `%TEMP%`) before deleting them after use. *Why: Separate copies protect source baselines, and keeping the workspace clean prevents stray sidecars from polluting client folders and Git history.*
2. **Large Excel Protection**: Never run full `openpyxl` load+save on workbooks containing pivot tables, charts, or complex formula chains; use read-only extraction for auditing and apply targeted XML part edits (`xl/worksheets/sheetN.xml`) with read-back verification when modifying complex workbooks. *Why: Full `openpyxl` round-trips silently strip pivot caches, charts, and `calcChain`.*
3. **Honest Unaudited Gate (Exit Code 2)**: When a script returns exit code `2` (unreadable binary, Git LFS pointer, encrypted PDF, or zero-text scan), report the exact blocker and visual/OCR workaround instead of emitting an empty Errata Table. *Why: An empty errata table falsely certifies unread documents as fault-free.*
4. **Source-Backed Facts & Pending Isolation**: Anchor every electrical rating, spec, date, and price to supplied sources; isolate unverified parameter conflicts in a chat **Pending Verification List** (`待核实清单`) and exclude them from PDF annotations unless confirmed by the user (see [references/workflows/pdf_annotation.md](references/workflows/pdf_annotation.md) for anchoring and comment format). *Why: Writing unverified guesses into deliverables misleads publishing and design teams into unapproved edits.*
5. **Human-Authored Content & Concise Output**: Apply [references/writing_humanizer.md](references/writing_humanizer.md) before finalizing any `.docx`, `.pptx`, `.xlsx` notes, `.md`, `.txt`, audit table, or PDF comment so deliverables read cleanly with zero manual rewriting.
6. **CHINT 2026 Brand Theme Default**: Apply the shared CHINT 2026 theme (`pptx/spec/brand_tokens.json`, synced to `chint-brand-design`) via `brand_office.py` or `chint_pptx_engine.py` to every newly created `.pptx`, `.docx`, and `.xlsx` deliverable.

## Dependencies & Runtimes

- **Tier 1 — Base documents (`.pdf`, `.docx`, `.xlsx`, `.pptx` audit/extract, `.md`, `.txt`, `.doc`, `.xls`)**: Python 3.9+. `.pdf` requires `pymupdf`; `.xlsx`/`.xlsm` require `openpyxl`; `.doc`/`.xls` auditing converts temporarily via LibreOffice (`soffice`, and `.xls` also needs `openpyxl`); `.docx`, `.pptx` audit, `.md`, and `.txt` are pure stdlib. Check via `python3 "<SKILL_DIR>/scripts/audit_catalog.py" --check-env [--format <ext>]` or `extract_doc.py --check-env`. Install missing libs via China mirrors: `python3 -m pip install --user --timeout 30 -r "<SKILL_DIR>/requirements.txt" -i https://pypi.tuna.tsinghua.edu.cn/simple` (fallback `-i https://mirrors.aliyun.com/pypi/simple/`). Optional Layer 2 offline spellcheck dependencies live in `requirements-spellcheck.txt`.
- **Tier 2 — CHINT 2026 VI PPTX authoring & re-shelling (`pptx/` module)**: Requires **Python 3.11+**, packages in `pptx/requirements.txt`, and OS-installed bundled `CHINTinno` fonts (`pptx/assets/fonts/`). Optional LibreOffice (`CHINT_PPTX_SOFFICE`, auto-detected across macOS/Windows/Linux) enables visual preview and dark-background checks. Check only when running a PPTX creation/edit task.
