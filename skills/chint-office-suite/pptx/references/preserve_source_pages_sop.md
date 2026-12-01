# Preserve Source Pages: Contract and Runbook

Use this workflow only when the user explicitly asks to keep source content pages unchanged. A supplied PowerPoint file alone does not select it. For edits to the narrative, body content, layout, or page order, use [create_edit_workflow.md](create_edit_workflow.md).

## Source inspection and output

- Keep the source presentation unchanged and save a separate output file with a name derived from the source, such as `source_CHINT.pptx`, in the user's output directory.
- Read slide text, order, dimensions, notes, links, tables, chart data, embedded objects, and visible artwork from the original file. Treat raster graphics as unreadable source objects; do not reconstruct product data from their pixels.
- Preserve source content pages, data, chart series, tables, wording, images, ordering, and geometry.
- Replace or add only the CHINT cover, contents page, chapter dividers, closing page, and approved interior shell elements.
- Use `assets/media/chapter_26_bg_clean.jpg` for dividers; keep the template cover and closing artwork's existing logo and copyright marks.
- Badge placement and font normalization follow the CHINT assets section of [quality_and_environment.md](quality_and_environment.md); do not restate the rule here.
- If a content object cannot be safely preserved, leave the source presentation unchanged and report the specific blocker.

## Configuration and mapping

The engine (`scripts/shell_rebuild_engine.py`) uses the supplied source deck as its canvas rather than substituting `assets/templates/26年模板拓新体.pptx`, and validates config against `validate_config` before analysis or writing scratch files.

- Infer chapter groupings from source headings and existing divider pages; ask only when more than one plausible grouping would materially change the contents page or divider placement, or when a page's role is ambiguous.
- The analyzer classifies replaceable shell pages; config does not override that classification.
- Do not silently delete source pages, move content, adjust table columns, restyle charts, or rewrite claims. Remove a page only when the user asked for it or its content is clearly a replaceable cover, contents, or divider page. Do not create user-confirmed fact changes in a preserve-pages task.
- Minimum JSON contract: an existing `source` deck, an exact `blank_layout` name available in that deck, and a non-empty `chapters` list (`num`, `name`, `pages` using source-order numbers starting at one). Every source page must appear exactly once: retained pages go in `intro`, `standalone_pages`, or `chapters`, and replaceable shell pages go in `remove_source_pages`.

```json
{
  "source": "/path/to/source.pptx",
  "blank_layout": "仅标题",
  "remove_source_pages": [1, 2, 3, 6],
  "chapters": [
    {"num": "01", "name": "填写原稿章节标题", "pages": [4, 5]}
  ]
}
```

Replace the example page numbers and chapter with the source-backed page map. `source` and `output` must resolve to different files; when `output` is omitted, it follows the default output directory in [quality_and_environment.md](quality_and_environment.md) Runtime. Never write a deck or report inside the skill folder.

Optional fields belong only where needed: `intro` maps one lead page and requires `label`; `standalone_pages` requires `reason` and is limited to source pages before the first chapter; `title_grid.promote_heading_pages` declares headings to promote; `footer.skip_pages` and `no_shift_pages` declare verified page exceptions. Bundled backgrounds and the badge resolve from the skill directory without an `assets` block. For other supported options, inspect `validate_config` in `scripts/shell_rebuild_engine.py`.

Write the validated config and scratch reports outside the skill folder, then run from the PPTX module root (`<SKILL_DIR>/pptx/`) using the same Python interpreter that passed `scripts/check_environment.py`:

```bash
python3 scripts/shell_rebuild_engine.py <config-path> --json <user-output-dir>/run_report.json
```

Keep the generated `.baseline.json` beside the output; it records engine-authorized shell changes.

## Verification and delivery

- Run `scripts/inspect_pptx.py` on the result for CHINT font coverage, interior badge presence, and package structure.
- Run `scripts/verify_preserve_source.py --source <source.pptx> --target <output.pptx> --baseline <output.pptx.baseline.json>`. Require `[PASS]` from both outer-shell inspection and source-fidelity verification before describing source pages as preserved.
- Run `scripts/office/validate.py <output.pptx> --original <source.pptx>` to compare OpenXML findings against the source.
- Render and inspect every output slide for displaced titles, overlapped content, incomplete contents lists, incorrect page numbers, extra logos, placeholder text, missing fonts, and truncation. Open and save a representative file in PowerPoint and WPS with 正泰拓新体 installed.
- If a gate fails, fix the configuration or engine; never turn a failed result into a pass by adding broad page exceptions.

The source-fidelity gate checks page mapping, shape identity, native chart categories, series, values, number formats, axis titles, and embedded workbook cells, along with its documented geometry invariants. It does not prove semantic accuracy or raster interpretation; use `scripts/verify_content.py` and page-by-page source review for a restructure or content edit.

When all gates pass, provide a short Chinese delivery note with the new `.pptx` link, requested changes, and verification performed while keeping the source file intact.
