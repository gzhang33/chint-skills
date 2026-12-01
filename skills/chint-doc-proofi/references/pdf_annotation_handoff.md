# Confirmed PDF Annotation Handoff (Step 4)

> **Gate**: Read and execute this procedure **only after** the user explicitly confirms Step 3's chat errata checklist in a subsequent message.

## 1. Zero-Sidecar Staging Policy

- Keep the user's workspace free of extra `.json`, `.md`, or `.xlsx` sidecar files.
- Any temporary extraction cache goes only to `/tmp` (or `%TEMP%` on Windows) and is deleted immediately on completion.

## 2. Prepare Confirmed Semantic Additions (`chint-office-annotate/v1`)

1. Format any user-confirmed **semantic findings** from Step 3 in memory using `chint-office-annotate/v1`:
   - `{"schema": "chint-office-annotate/v1", "annotations": [{"page": <1-based int>, "search": "<exact PDF phrase>", "comment": "替换为：<修正文本>", "match_mode": "all"}]}`
2. **Copy-Paste Comment Rule**: Every `comment` inside the PDF states solely the actionable fix (`替换为：<修正文本>` or `核实：<待核查项>`). Keep clause citations and long explanations in chat.

## 3. Write Non-Destructive Annotated PDF Copy (Post-Audit)

Run `audit_catalog.py` with `--write-pdf` (automatically delegates to sibling `chint-office-suite` when installed, or uses its built-in non-destructive PyMuPDF yellow-highlight + sticky-note writer when standalone):

- Command:
  `python3 "<SKILL_DIR>/scripts/audit_catalog.py" "<input.pdf>" --profile <L1|L2|L3> [--with-iec --dept <acb|mccb|all>] [--subject <auto|electrical|generic>] --mode <auto|zh|en> --annotate-severity <high|all> --write-pdf [--output "<out.pdf>"] [--extra-annotations -]`
- Default `--annotate-severity high` keeps PDF annotations focused strictly on `HIGH` confirmed defects; pass `--annotate-severity all` when the user asks to annotate `MEDIUM` items too. Note `P<n>:Table` findings cannot be auto-highlighted and are skipped with a warning so you surface them for manual layout edits.
- Saves strictly to `<stem>_annotated.pdf` (or `--output`), preserving pre-existing annotations and leaving the source PDF untouched.
- *Done when*: Annotated PDF copy is written, source PDF is untouched, zero sidecar files remain in the workspace, and any `fallback_items` (unmatched split-run or visual-only notes) or skipped `P<n>:Table` findings are reported back to the user in chat.

## 4. Direct Batch PDF Annotation (`--batch-annotate`, No Audit)

Use this path when the user supplies a batch of finalized review comments (chat list, Markdown table, Excel rows, or JSON) for a `.pdf` and asks to write them directly into the PDF without running an audit:

1. Normalize every user-supplied item into `chint-office-annotate/v1` in memory (keep `comment` concise: `替换为：<修正文本>`, `核实：<待核查项>`, or the user's explicit edit instruction):
   - `{"schema": "chint-office-annotate/v1", "annotations": [{"page": <1-based int>, "search": "<exact PDF phrase>", "comment": "<concise note>", "match_mode": "all"}]}`
   - For multi-hit binding on one comment, use `"searches": [...]` with `"match_mode": "merged"`; for a page-level note with no exact anchor, omit `"search"` (writes a margin sticky note).
2. Pipe JSON via stdin (zero workspace sidecars):
   - `python3 "<SKILL_DIR>/scripts/audit_catalog.py" "<input.pdf>" --batch-annotate - [--output "<out.pdf>"] [--author "<name>"]`
3. Saves strictly to `<stem>_annotated.pdf` (or `--output`), validates page bounds `1..N`, leaves the source PDF untouched, and preserves pre-existing annotations.
4. *Done when*: Summary JSON (`total`, `matched_items`, `sticky_fallback_count`, `fallback_items`) is verified and reported in chat with the output PDF path and any `fallback_items`.
