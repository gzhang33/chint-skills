# Deliverable Surface & Technical Prose Gate (`writing_humanizer.md`)

> **Scope & Convergence**: Chinese B2B industrial PM copywriting methodologies, business narrative frameworks (QBR / FABE / RAT / launch notices), and prose polishing are owned by `chint-pm-copywriter`. This file acts strictly as `chint-office-suite`'s lightweight **deliverable surface & formatting hygiene gate** before saving `.pptx`, `.docx`, `.xlsx`, `.md`, `.txt`, or PDF annotations, plus the English technical-documentation subset (ASD-STE100).

## 1. Deliverable Surface & Fact Guardrails

- **Source-backed facts only**: Never invent ratings, specs, dates, or owners; isolate unconfirmed gaps in `待核实清单`.
- **Clean native formatting**:
  - `.pptx`: Conclusion-first slide titles, terse non-redundant phrases distinct from adjacent tables, zero filler summaries.
  - `.docx`: Clear heading hierarchy, plain cell text, bold reserved for standalone labels/headings, intact safety blocks (`WARNING`/`CAUTION`).
  - `.xlsx`: Scannable headers; commentary cells concise and anchored to `[Delta] + [Margin] + [Period/Source]`.
  - `.md` / `.txt` / PDF comments: Preserve code/anchors/paths; keep PDF comments terse (`替换为：...`, `核实：...`); strip emojis and chat residue.
- **Portability & single-pass audit**: Start on the title or first conclusion, use direct active verbs, lock one glossary term per concept, close on the final decision/fact/action without fluff, and run one surgical fix pass (never loop full rewrites).

## 2. English Technical Documentation Subset (ASD-STE100)

Classify text type first for English manuals, datasheets, and maintenance procedures:

| Text Type | Max Words/Sent | Voice & Verb Form | Structural Target |
| :--- | :--- | :--- | :--- |
| **Procedural** (Sec. 5) | `<= 20` | Active imperative (`Set`, `Install`); `must` for safety/conditions | 1 action/sentence; condition before command (`When X, set Y.`) |
| **Descriptive** (Sec. 6) | `<= 25` | Simple present/past/future; passive only if agent unknown | Topic sentence first; 1 topic/paragraph (`<= 6` sentences) |
| **Safety** (`WARNING`/`CAUTION`) | `<= 20` | Imperative/condition + simple present consequence | `WARNING` = injury/death; `CAUTION` = equipment damage |
| **Note** (Rule 5.5) | `<= 25` | Declarative only (no commands, limits, or tolerances) | Explanatory context only; procedure executes identically if removed |

- **Syntax rules**: Keep multi-word nouns `<= 3` words; use uncontracted words, single-word verbs (`use`, `remove`, `extinguish`, `release`), periods instead of semicolons, and one invariant term per component/concept.
