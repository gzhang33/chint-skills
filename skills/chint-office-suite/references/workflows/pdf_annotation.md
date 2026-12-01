# Non-Destructive PDF Annotation Workflow

> **Post-Audit Gate (§1–§3)**: Read and execute `§1–§3` **only after** the user explicitly confirms Step 3's chat errata checklist in a subsequent message.
> **Direct Batch Fast-Path (§4)**: When the user already supplies a finalized list/table of comments and asks to write them onto a `.pdf` without auditing, skip Step 1–3 and jump directly to [§4 Direct Batch PDF Annotation](#4-direct-batch-pdf-annotation---batch-annotate-no-audit).

## 1. Zero-Sidecar Staging Policy

Pass annotation JSON via stdin (no workspace sidecars); stage any temporary cache solely in `/tmp` (or `%TEMP%`) and delete immediately after completion.

## 2. Prepare Confirmed Semantic Additions (`chint-office-annotate/v1`)

1. Normalize **confirmed** Step 3 errata (or finalized user-supplied batch items for §4) in memory as `chint-office-annotate/v1`:
   - `{"schema": "chint-office-annotate/v1", "annotations": [{"page": <1-based int>, "search": "<exact PDF phrase>", "comment": "替换为：<修正文本>", "match_mode": "all"}]}`
2. **Annotation Forms & 3-Tier Anchoring Priority** (applies to §3 and §4):
   - **Tier 1 — Exact Text Highlight (`search` / `searches`, default & preferred)**: Yellow highlight directly on the phrase; use `"searches": [...]` with `"match_mode": "merged"` to bind multiple phrases to one note. On mixed pages where body text is outlined/curved and no precise region box is available, anchor to an adjacent selectable caption/heading (e.g., `Figure 71`, `Table 40`) before falling back to the margin.
   - **Tier 2 — Region Box Highlight (`rect` / `rects`, for outlined/vector/image pages)**: Translucent yellow rectangle with orange border (`Square`) boxing the exact diagram callout, legend entry, or table cell (`rect: [x0, y0, x1, y1]` or `rects: [...]` in `0..1` page ratios or PDF points, optional `rect_unit: "auto"|"ratio"|"pt"`). Supply alongside `search` as an automatic fallback when text search finds no selectable layer.
   - **Tier 3 — Margin Sticky Note (last resort)**: Omit both `search` and `rect` only for page-wide notes or when neither selectable text nor region coordinates are available; always surface `fallback_items` in chat.
3. **Pending Verification Opt-In**: Exclude Step 3's **Pending Verification List** (`待核实清单`) from PDF annotations by default so unconfirmed conflicts never reach publishing or design teams as approved edits; write `核实：<冲突点>` **only** when the user explicitly confirms inclusion (or provides the confirmed fix).
4. **Concise & Structured Comment Rule**: Keep every PDF `comment` terse and actionable (`替换为：<修正文本>`, `核实：<极简冲突点>`, or the user's explicit edit instruction), keeping rationale, clause citations, and background prose in chat (and following [../writing_humanizer.md](../writing_humanizer.md)).
5. *Done when*: Confirmed Step 3 errata are normalized in memory to `chint-office-annotate/v1` with terse `替换为：...` comments and Tier 1/2/3 anchors, excluding Pending items unless user-approved.

## 3. Write Non-Destructive Annotated PDF Copy (Post-Audit)

Run `audit_catalog.py` with `--write-pdf` (delegates directly to local `scripts/annotate_pdf.py`):

- Command:
  `python3 "<SKILL_DIR>/scripts/audit_catalog.py" "<input.pdf>" --profile <L1|L2|L3> [--with-iec --dept <acb|mccb|all>] [--subject <auto|electrical|generic>] --mode <auto|zh|en> --annotate-severity <high|all> --write-pdf [--output "<out.pdf>"] [--extra-annotations -]`
- Default `--annotate-severity high` keeps PDF annotations focused strictly on `HIGH` confirmed defects; pass `--annotate-severity all` when the user asks to annotate `MEDIUM` items too. Note `P<n>:Table` findings cannot be auto-highlighted and are skipped with a warning so you surface them for manual layout edits.
- Saves strictly to `<stem>_annotated.pdf` (or `--output`), preserving pre-existing annotations and leaving the source PDF untouched.
- *Done when*: Annotated PDF copy is written, source PDF is untouched, zero sidecar files remain in the workspace, and the annotation form breakdown (`text_matched_items`, `area_matched_items`, `sticky_fallback_count`), any `fallback_items`, and skipped `P<n>:Table` findings are reported back to the user in chat.

## 4. Direct Batch PDF Annotation (`--batch-annotate`, No Audit)

Use this path when the user supplies a batch of finalized review comments (chat list, Markdown table, Excel rows, or JSON) for a `.pdf` and asks to write them directly into the PDF without running an audit:

1. Normalize every user-supplied item in memory using the `chint-office-annotate/v1` schema, Tier 1/2/3 anchoring rules, and concise comment format in `§2`.
2. Pipe JSON via stdin (no workspace sidecars):
   - Via audit CLI: `python3 "<SKILL_DIR>/scripts/audit_catalog.py" "<input.pdf>" --batch-annotate - [--output "<out.pdf>"] [--author "<name>"]`
   - Or directly via annotator: `python3 "<SKILL_DIR>/scripts/annotate_pdf.py" "<input.pdf>" --annotations - [--output "<out.pdf>"] [--author "<name>"]`
3. Saves strictly to `<stem>_annotated.pdf` (or `--output`), validates page bounds `1..N`, leaves the source PDF untouched, and preserves pre-existing annotations.
4. *Done when*: Summary JSON (`total`, `matched_items`, `text_matched_items`, `area_matched_items`, `area_annotations`, `sticky_fallback_count`, `fallback_items`) is verified and reported concisely in chat with the output PDF path, annotation form breakdown, and any `fallback_items`.
