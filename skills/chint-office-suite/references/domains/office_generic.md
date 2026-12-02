# General Office, Markdown & Legacy Binary Guide

Load this reference when auditing non-catalogue documents (`subject=generic`, `doc_type` = `office-generic` | `markdown` | `legacy-binary` | `text`) — meeting notes, internal notices, product intro decks, quote sheets, Markdown files, or legacy `.doc`/`.xls` files. If an office file is actually an electrical catalogue or manual (or `--subject electrical` is passed), load [electrical_catalogue.md](electrical_catalogue.md) for domain rules and keep §2 below for container locator caveats.

## 1. Subject Gating & Clean Generic Proofreading

- **Why the Same Engine Runs**: Universal defects (expanded ~400-rule Chinese typo & context-warning bank in `zh_typo_rules.json` plus `海拨`/`润滑酯` in `catalog_rules.json`, duplicated words, inverted/equal numeric ranges, unbalanced brackets/quotes, duplicate or skipped numbering, out-of-range cross-references) break accuracy in any office document. Running one rule set avoids splitting maintenance across separate detectors.
- **Layer 2 & Layer 3 Assistance**: Optional offline `--spellcheck <auto|zh|en|both>` (`spellcheck_layer.py`) catches open-vocabulary typos with CHINT whitelists; `--chunk-by container --semantic-pack` pre-extracts headings, stated-count declarations, and cross-container numeric/date variants so Layer 3 focuses cleanly on logic contradictions.
- **Electrical Noise Gated Off in Code**: When `subject=generic`, `audit_catalog.py` automatically suppresses CHINT electrical rating checks (`Ics/Icu`, `Ui/Uimp`), English electrical blacklists (`wrong action`, `face mask`, `drawer`), competitor accessory codes (`MX`/`XF`/`MN`), and `domain="electrical"` entries in `catalog_rules.json`. Only literal, structural, and generic notation defects run — no manual false-positive triage is needed unless the file actually discusses electrical specs (override with `--subject electrical`).

## 2. Format Extraction & Delivery Boundaries

- **PowerPoint (`.pptx`)**: Extracted via pure-stdlib `zipfile` + ElementTree. Locators `S<slide>:T<shape>:P<para>` index text-bearing shapes (`p:sp`, `p:graphicFrame`) in document order and walk group shapes (`grpSp`) recursively so locators map to real text boxes; speaker notes are excluded by default. Slides with no extractable text enter `low_text_pages` (treat image-only slides as visual inspection gaps, not clean passes).
- **Markdown (`.md`)**: Fenced code blocks (` ``` ` / `~~~`) and inline backtick spans are stripped before scanning so shell commands, URLs, and code identifiers do not trigger prose errors. Locators use source line numbers (`M<line>`).
- **Legacy Binary (`.doc` / `.xls`)**: Extracted via pure-stdlib OLE2 best-effort parsing (`D<para>` for Word paragraphs; `X<sheet>:R<row>` for Excel rows). Because `.doc` streams carry no page breaks and merged `.xls` cells collapse onto one row, always quote the surrounding sentence or full row text in the errata table. Complex encryption or broken OLE2 streams exit `2` with `.docx`/`.xlsx` re-save guidance (`SKILL.md` enforces honest unaudited reporting).
- **Non-PDF Delivery**: Deliver the errata table directly to the document owner (`--write-pdf` / `--emit-annotate` in `SKILL.md` apply to `.pdf` only).

## 3. Generic Office Semantic Verification Checklist

Sweep only items matching the active profile:

- **Count & Header Integrity**: Stated item counts matching actual lists ("三项要求" followed by 4 bullets); table captions matching header columns; summary-slide totals matching detail slides.
- **Numbering & Sequencing**: Skipped agenda or step numbers, duplicate section headings, prose ordering ("第一步/第二步") contradicting actual body order, figure/table callouts never defined.
- **Prose vs Table / Prose vs Slide Contradictions**: Dates, quantities, or KPIs in prose disagreeing with an accompanying table cell or chart claim.
- **Stated vs Actual Lists**: Declared vendor/owner counts disagreeing with listed rows, blank owners in assigned columns, or agenda topics missing corresponding slides/sections.
- **Internal Identifier Consistency (`L2`)**: Product codes, part numbers, department names, or project tags spelled inconsistently across slides, sheets, or sections.
- **Visual Slides (`low_text_pages`)**: Inspect image-only slides or embedded screenshots visually for legible defects and log them in the Coverage Ledger.
- **Pending Verification List**: Isolate contradictory metrics, missing owners/dates, or unclear phrasing without guessing values.

### Layout Checks Excluded Here

Skip catalogue-specific layout assumptions unless clearly relevant:
- Running per-section frame/box headers (flag a slide title only when it contradicts its own slide content).
- Exploded-view callout legends (verify illustrative slide diagrams visually rather than cross-checking part tables).
- Incidental electrical rating vocabulary on non-technical quote sheets or administrative memos.
