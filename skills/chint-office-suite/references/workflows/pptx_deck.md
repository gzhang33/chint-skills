# CHINT Product Presentation (2026 VI PPTX) Workflow

Build editable Chinese-first presentations for product managers in CHINT's electrical-distribution team using the PPTX module (`<SKILL_DIR>/pptx/`), the 2026 template, CHINT brand assets, and `CHINTinno` fonts (`正泰拓新体`). Keep product facts anchored to the user's source material.

## 1. Route Each Request

For native CHINT PowerPoint work, reuse the most specific existing CHINT generator under `<SKILL_DIR>/pptx/`; do not create a parallel generation script.

Generated body pages use one table archetype (`ARCH_TABLE`) and native charts (`ARCH_16_CHART_BAR_TREND`, `ARCH_17_CHART_PIE_DONUT`, `ARCH_16_RADAR`), alongside native template cover, contents, divider, and closing layouts (details in [../../pptx/references/create_edit_workflow.md](../../pptx/references/create_edit_workflow.md)); unknown archetypes fail payload validation.

Read [../../pptx/references/content_contract.md](../../pptx/references/content_contract.md) before composing pages: choose table versus chart from what the reader needs (look up numbers in a table, read a trend in a chart); the compliance gate checks structure only and will not catch a poor choice.

| User request | Workflow |
| :--- | :--- |
| Create a deck from a brief, product materials, or an outline | Read [../../pptx/references/create_edit_workflow.md](../../pptx/references/create_edit_workflow.md). Compose pages per [../../pptx/references/content_contract.md](../../pptx/references/content_contract.md). |
| Restructure an existing deck or rebuild its narrative and page order | Read [../../pptx/references/create_edit_workflow.md](../../pptx/references/create_edit_workflow.md). Inspect the source, map its facts and objects, then reorganize pages. |
| Improve an existing deck while retaining its structure | Read [../../pptx/references/create_edit_workflow.md](../../pptx/references/create_edit_workflow.md). Inspect targets via `scripts/inspect_pptx.py <source.pptx> --edit-targets` and run `--edit-config` (supported text, table-cell, style, and geometry edits). |
| Change the visual shell while preserving every source content page | Read [../../pptx/references/preserve_source_pages_sop.md](../../pptx/references/preserve_source_pages_sop.md). Run the source-fidelity gate. |

## 2. Engine Commands & Environment

Run all commands from `<SKILL_DIR>/pptx/` with **Python 3.11+** and `pptx/requirements.txt` installed:

```bash
cd "<SKILL_DIR>/pptx"
python3 scripts/check_environment.py
python3 scripts/chint_pptx_engine.py --config <payload.json> --output <absolute-output-path>
```

The engine runs `scripts/check_deck_compliance.py` before returning and raises instead of passing silently if the structural gate fails. For environment setup, rendering, and PowerPoint/WPS checks, read [../../pptx/references/quality_and_environment.md](../../pptx/references/quality_and_environment.md).

For supported local edits, use `scripts/inspect_pptx.py <source.pptx> --edit-targets` and `scripts/chint_pptx_engine.py --edit-config` (local edit mode uses the default output directory when `--output` is omitted). Keep the source deck unchanged; if an existing route lacks a requested operation, report the gap rather than adding a parallel generator.

## 3. Content Rules

- Anchor every product name, rating, standard, price, date, and metric to user-supplied sources with its unit, condition, and comparison basis; ask a focused question only when an evidence gap blocks the requested decision (fact-inventory mechanics live in [../../pptx/references/create_edit_workflow.md](../../pptx/references/create_edit_workflow.md)).
- Scope edits to the request: keep unrequested pages and assets intact during local edits, while a full restructure may reorganize story and slide boundaries around carried-forward source facts.
- Lead slide titles and bullets with short conclusions or facts in direct verbs, keeping every cell and bullet distinct from adjacent tables; apply [../writing_humanizer.md](../writing_humanizer.md) before delivery.

## 4. Brand, Font & Editing Rules

- New and fully restructured decks use `assets/templates/26年模板拓新体.pptx` as their canvas; a local optimization keeps the source canvas.
- Use template positions for the cover and closing marks. Keep one CHINT mark in the upper-right on contents and body slides; omit it on chapter dividers.
- Keep contents on one slide within `TOC_MAX_ENTRIES` per [../../pptx/references/create_edit_workflow.md](../../pptx/references/create_edit_workflow.md).
- Use `正泰拓新体` for editable presentation text, including tables, grouped shapes, charts, and chart labels. The receiving computer must have the CHINT fonts installed (the engine refuses to start otherwise).
- Before creating, restructuring, or editing a deck, run `scripts/check_environment.py` and follow font setup in [../../pptx/references/quality_and_environment.md](../../pptx/references/quality_and_environment.md). If fonts are missing, stop and hand the manual installation steps in `quality_and_environment.md` to the user.
- Keep supported data charts as native editable PowerPoint charts (preserving series, category labels, units, and source data); keep product photography and complex graphics as images only when a native editable representation would materially reduce clarity, and disclose that limitation.
- Keep the uploaded file unchanged. Save generated payloads, decks, previews, reports, and scratch files outside `<SKILL_DIR>` (`chint-office-suite/`). Pass an absolute output path when creating or restructuring decks (or use the default output folder in local edit mode), and return a clickable link to the saved deck.

## 5. What the Engine Cannot Do

`scripts/chint_pptx_engine.py` renders text, native tables, and native charts; it has no payload path for inserting pictures, SVG icons, or maps (`--edit-config` rejects image objects). Icon and map files live in sibling skill `chint-brand-design/assets/` (`icons/` and `maps/`) for manual insertion after generation — generate the page and tell the user which asset to place, or report the gap, without claiming the deck already contains it.

## 6. Deep References & Support Dirs

- [../../pptx/references/create_edit_workflow.md](../../pptx/references/create_edit_workflow.md): creation, restructuring, scoped edits, and fact protection.
- [../../pptx/references/quality_and_environment.md](../../pptx/references/quality_and_environment.md): font installation, runtime, editable-content, structural, visual, PowerPoint/WPS, and module maintenance checks.
- [../../pptx/references/content_contract.md](../../pptx/references/content_contract.md): allowed archetypes, `ARCH_TABLE` payload, fixed table styling, validation rules.
- [../../pptx/references/vi_and_typography.md](../../pptx/references/vi_and_typography.md): rationale and token names (`spec/brand_tokens.json` holds numeric values).
- [../../pptx/references/preserve_source_pages_sop.md](../../pptx/references/preserve_source_pages_sop.md): strict Mode B source-page preservation contract and runbook; use only for explicit preserve-content requests.
- [../../pptx/references/asset_library_guide.md](../../pptx/references/asset_library_guide.md): selecting map, icon, or media assets for manual placement.
- [../../pptx/references/delivery_editability_checklist.md](../../pptx/references/delivery_editability_checklist.md): troubleshooting opening, editing, or saving issues on macOS or Windows.

*Done when*: The chosen workflow (`create_edit_workflow.md` or `preserve_source_pages_sop.md`) passes `check_deck_compliance.py` (or the source-fidelity gate), rendered previews confirm clean fit with no text overflow, every claim traces to supplied sources, `writing_humanizer.md` self-audit passes, the output `.pptx` sits outside `<SKILL_DIR>` leaving the source untouched, and a clickable file link (plus any manual icon/map placement notes) is returned.
