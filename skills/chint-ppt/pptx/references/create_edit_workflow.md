# Create, Restructure, and Improve a Presentation

## Read the request and sources

Identify the intended audience, decision or communication outcome, source files, and any required presentation length. Treat these as inputs, not a fixed deck type.

Build a short fact inventory before layout work. Include product/model identifiers, ratings, units, applicable conditions, standards, dates, cited comparisons, and quantitative evidence. Track where each fact came from. Separate confirmed facts, calculations with visible methods, and missing evidence. Never reuse the generator's old sample data as a business claim.

If required input is missing, continue with the parts supported by evidence. Ask one focused question only when the gap changes the recommendation, product selection, safety claim, or numeric conclusion.

*Done when*: Audience, decision outcome, source-backed fact inventory, and blocking evidence gaps are recorded.

## Create from a brief

Draft the story for the particular request. Give each slide one job, then pick its form from what the reader has to do with the information — scan a list of values, or read a change over time. Only the archetypes in [content_contract.md](content_contract.md) exist; there is no process, roadmap, architecture, or case-study layout to select, so a request shaped like one of those becomes a table page whose columns carry the sequence or the comparison. Keep every slide title, bullet, and table cell terse, fact-anchored, and distinct from adjacent tables; apply [../../references/writing_humanizer.md](../../references/writing_humanizer.md) before delivery.

Create a cover, one contents page, chapter dividers where useful, editable body pages, and a closing page from the CHINT template. Cover, chapter divider and closing are built on their template layouts (`标题幻灯片`, `节标题`, `末尾幻灯片`), so their artwork stays native; contents reuses the template's original contents page. Adapt contents row spacing and title font sizes to the entry count; shorten or group section names when they cannot fit legibly. The engine rejects lists past `TOC_MAX_ENTRIES` instead of creating a second contents page. Use native PowerPoint charts for supported chart types and supply the complete categories, series, and units.

The current JSON engine accepts an object with a `slides` array. Each slide supplies an explicit `archetype` and required source-backed fields for that layout. Read [content_contract.md](content_contract.md) for the supported archetypes and payload fields. The engine rejects unknown archetypes and missing required data rather than filling in sample facts.

Cover `date` and `author` are optional and render when supplied. `ARCH_11_CLOSING` takes no payload fields: its layout already carries the KV, THANKS, the group mark and the copyright line, and the engine draws nothing on top. A radar chart needs the category count the engine validates and one finite numeric value per category and series. Every retained chart (bar-trend, donut, radar) is a native editable PowerPoint chart; there is no raster chart path.

*Done when*: Generated deck passes compliance validation on the CHINT template, rendered preview confirms clean text fit, every fact traces to sources, `writing_humanizer.md` checks pass, and the saved deck link is returned.

## Restructure an existing deck

Keep an untouched source copy. Extract editable text, table cells, native chart categories and values, notes, links, and slide order before redesigning. Identify embedded objects or complex visuals whose contents cannot be recovered reliably; retain those source objects unless the user provides editable source data.

Map source facts to their destination slides before changing page order. Keep model-rating-unit relationships, qualifiers, and comparison periods intact. Cite added conclusions to supplied material; label calculations with their basis. Flag image-only charts as unrecoverable unless editable source data is supplied; do not infer numeric chart values from an image. The engine does not import arbitrary source-slide objects, so plan around that limitation rather than assuming a page survives the rebuild; when source pages and their objects must remain unchanged, use the preserve-content shell workflow.

Rebuild the deck from the source-backed payload on the included CHINT template. The engine carries forward only what the payload describes; report any source objects it could not carry. Apply the shared CHINT font, colors, page furniture, and interior logo. Save to a new output file.

*Done when*: Untouched source copy stays intact, recoverable facts are mapped and uncarried source objects disclosed, compliance and rendered previews pass, and the new output path is returned.

## Improve an existing deck

Keep its page order and message unless the user asked to change them. Correct copy, text fit, typography, color, paragraph alignment, supported text-box or table geometry, category chart data, and top-level images. Keep unsupported complex objects unchanged; report requested edits outside the supported scope.

Scope edits to the user's request. Verify every edited value against the user-supplied source and log it in the review manifest; do not restate current metrics, product claims, or recommendations from memory.

For local edits, use the existing edit mode in `scripts/chint_pptx_engine.py` instead of creating a task-specific generator script or hand-editing OOXML. First run `scripts/inspect_pptx.py <source.pptx> --edit-targets` and use its source hash, slide part, shape ID, name, and text as edit-manifest guards.

The edit manifest supports unique text replacements across adjacent runs within one paragraph, full-target replacements across paragraphs, table-cell text, text style changes, paragraph alignment, and text-shape or table geometry. Partial replacements cannot cross an existing paragraph or line break; line breaks in their `to` value stay within that paragraph. For a full-target replacement, `\n` creates paragraphs and `\v` creates an in-paragraph line break. Empty `from` is allowed only when the target text is empty, so existing blank text shapes and cells can be filled. Full-target replacements preserve paragraph properties when possible; fields, hyperlinks, and custom paragraph markup are rejected. The engine edits supported text shapes, table cells, text nested inside grouped shapes, category chart data, and top-level images. Grouped text supports exact replacement plus font/paragraph style changes, but not group geometry, membership, z-order, grouped table-cell edits, or grouped images. Image replacement preserves the target box unless a complete `geometry_in` is supplied; new images use `insert_image` with `left`, `top`, and either `width` or `height`, automatically preserving aspect ratio when only one dimension is supplied. Grouped images, image filters/cropping, merged cells, scatter/bubble charts, ambiguous matches, and other unsupported object types are rejected. For overflow corrections, adjust font size or box geometry from the rendered preview, then render and inspect again. Report any unsupported edit limitation directly instead of claiming success.

Run the manifest through the existing engine. Local edit mode defaults to minimal safety validation: source hash, target guards, package CRC, untouched-part comparison, and successful reopening. It does not require an arbitrary legacy deck to contain a CHINT cover, TOC, closing page, badge, or new table styling. Add `--brand-gate` or top-level `"brand_gate": true` only when the requested output must also pass the generated-deck CHINT structural gate. If that gate fails, the requested output path is not replaced and the generated package is moved to a `.gate-failed-*.pptx` quarantine file.

Output location, Windows Documents resolution, and the `CHINT_PPTX_OUTPUT_DIR` override are defined once in [quality_and_environment.md](quality_and_environment.md) Runtime; with no override the edited deck lands there under `<source-name>_edited.pptx`. Close an existing destination deck in PowerPoint before replacing it; a locked destination fails safely and leaves the source untouched.

```bash
python3 scripts/chint_pptx_engine.py --edit-config <edit-manifest.json>
python3 scripts/chint_pptx_engine.py --edit-config <edit-manifest.json> --brand-gate
```

The manifest contains `source`, `source_sha256`, and an `edits` array; `output` and `brand_gate` are optional. Relative `source` and image paths resolve from the manifest directory. Copy the source hash and each target's `slide`, `slide_part`, `shape_id`, `shape_name`, and `target_type` from the inventory. For text shapes, use the inventory's original `text` as `expected_text`; for a table-cell edit, use that cell's original text. Multiple operations may target the same text cell/shape when each `from` remains uniquely matchable after earlier replacements; every operation still repeats the original `expected_text`, not the intermediate text. Each edit may include `replace_text` with exact `from`/`to` strings, `cell` with zero-based `row`/`column`, `style`, `geometry_in` in inches, `chart_data`, or `image_path`. A partial `from` must occur exactly once inside one paragraph; a full-target `from` must equal `expected_text` and may span paragraphs. `style` accepts `font_family`, `font_size_pt`, six-digit RGB `font_color`, `alignment`, `bold`, and `italic`. Chart targets use `target_type: "chart"` and `chart_data: {"categories": [...], "series": [{"name": "...", "values": [...]}]}`; `expected_text` may be omitted, and every series must have one value per category. Image targets use `target_type: "image"` and a local `image_path`; `expected_text` may be omitted. Insert a new top-level image without a shape ID using `insert_image: {"path": "...", "left": 0, "top": 0, "width": 1}` or supply `height` instead. Geometry must stay within slide bounds. The engine rejects stale hashes, mismatched original target text, ambiguous matches, invalid image/data files, and unsupported objects before replacing the output.

Keep the source deck unchanged; if a requested change needs SmartArt/OLE edits, grouped image replacement, grouped table-cell edits, chart-type conversion, or group geometry changes, stop and explain the missing capability rather than creating a parallel generator.

*Done when*: Edit manifest targets match `inspect_pptx.py` hashes, `--edit-config` completes cleanly with source intact, rendered preview confirms fit, and unsupported edits (SmartArt/OLE, grouped images/cells, chart-type conversion, group geometry changes) are disclosed. Run `--brand-gate` only for decks intended to satisfy the full CHINT generated-deck contract.

## Preserve-content shell rebuild

Use the analyzer and shell engine only when the user asks to keep all content pages unchanged. Follow [preserve_source_pages_sop.md](preserve_source_pages_sop.md). Report content preservation only after the source-fidelity gate passes; that gate does not validate a full restructure or a content edit.

*Done when*: Source-fidelity gate passes on the re-shelled copy and the clickable output path is returned.
