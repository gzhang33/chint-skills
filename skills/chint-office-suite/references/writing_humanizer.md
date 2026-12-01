# Human-Authored Document & Copy Guide (`writing_humanizer.md`)

CHINT industrial PM writing standard for `.docx`, `.pptx`, `.xlsx` narrative notes, `.md`, `.txt`, audit tables, and PDF comments. Target registers: conclusion-first executive prose, concrete ground-truth metrics, active voice, direct action verbs, and ASD-STE100 Simplified Technical English (for English technical docs).

## 1. Scope, Precedence, Context Gate & Run-Once Rule

- **Applies everywhere**: Use when drafting or editing `.docx`, `.pptx`, `.xlsx` narrative notes, `.md`, `.txt`, audit tables, and PDF comments.
- **Context gate & precedence**: Judge patterns by meaning and genre rather than surface tokens. Mandatory CHINT templates, spec tables, regulatory clauses, verbatim source quotes, genuine engineering terms (`闭环反馈`), real N-item spec constraints, and informative causal connectors (`首先/其次`, `随着负载增加，温升提高`) remain intact.
- **Minimum effective edit & run-once surgical fix**: When polishing a user draft, preserve authentic voice, cadence, and strong human sentences; refine only tangles, errors, and unclear phrasing. Run the edit or STE pass **once** — when the pre-delivery audit flags a leftover sentence, patch that exact sentence directly instead of looping full rewrites (prevents term drift and voice flattening).

| Hard Guardrail (Do Not Cross) | Positive Target Habit |
| :--- | :--- |
| Never invent facts, specs, sources, or escalate certainty (`可能/计划` ≠ `确定/已完成`) | Anchor every claim to verified source numbers, units, baselines, and timeframes; isolate gaps in `待核实清单` |
| Never leave chat residue, emojis, or stray Markdown in rendered/plain deliverables | Start directly on the title or first conclusion; keep only native format markers and technical symbols (`°`, `±`, `µ`, `Ω`) |
| Never use progressive/perfect verbs, verbified nouns (`grease` -> `apply grease`), or semicolons in EN STE docs | Write active imperative, simple-present, or simple-past sentences (`<= 20` words procedural, `<= 25` words descriptive) |
| Never cycle synonyms for the same part or concept (`sensor`/`probe`/`detector`) | Lock one glossary term per concept, one connector per relation, and one heading-case style per document |
| Never run repeated full-pass rewrites | Execute one edit/STE pass, audit once, and patch failing sentences surgically |

## 2. Pre-Draft Alignment & Scoping

Before drafting a substantial `.docx`, `.pptx`, or `.md` deliverable when key inputs are missing:

1. Align upfront on five essentials: **doc type & template**, **primary audience**, **desired reader action/decision**, and **source material & scope limits**.
2. Build the section scaffold first, draft the highest-unknown core section first, and keep missing specs, dates, or owners blank in `待核实清单`.

## 3. Pass 1 — Clean Surface & Deliverable Adaptation

- **Direct opening**: Begin immediately on the document title or first conclusion/fact.
- **Explicit scope boundary**: State the exact sample window, baseline, region, and attribution certainty (`2026 Q1 华东区样本`); move unconfirmed items to `待核实清单`.
- **Target-native formatting**: Use plain text inside Word and PPTX cells; apply bold strictly to standalone headings or labels; prefer 2 plain sentences over `- **Label:** text` lists where clearer; prefer commas and periods over em-dashes (at most 1–2 em-dashes in long drafts); hold one quote convention (`“...”` in Chinese prose, `"..."` in EN `.txt`, format-native in code/JSON) and one heading-case style throughout.
- **Format adaptation**:
  - `.pptx`: Ultra-short noun phrases, single-line bullets, conclusion-first slide titles, one visual view per point (distinct from adjacent tables).
  - `.docx`: Clear section hierarchy, plain declarative/procedural prose, explicit model/version scope, and `WARNING`/`CAUTION` blocks where safety applies.
  - `.xlsx`: Scannable short headers; cell and commentary notes anchored to `[Delta] + [Margin] + [Period/Source]`.
  - `.md`: Preserve existing anchors, headings, code blocks, file paths, URLs, and front matter during edits.
  - `.txt`: Single straight-quote convention (`"..."`) for EN, plain text formatting, and intact technical symbols (`°`, `±`, `µ`, `Ω`).

## 4. Pass 2 — ZH & EN Industrial Prose & Discourse Canon

- **Portability Test**: Challenge every sentence with *"Could this move unchanged to another company or breaker?"* Replace generic claims with CHINT specifics (series, frame rating, torque, tolerance, SKU, date, or physical mechanism) or remove them.
- **Ground-truth narrative formula (Conclusion first)**: Open Sentence 1 with `[结论/异动定性] + [绝对增量] + [相对幅度/占比] + [核心根因与口径]`, and close directly on the final decision, constraint, or concrete next action.
- **Direct active verbs & Actor-first voice**: Use concrete verbs (`是 / 有 / 增长 / 下降 / 替换 / 决定 / 可以`; `decided`, `can`, `limits`, `measures`) with real aspect markers (`正在测试`, `计划调整`) when needed. Convert stacked passive clauses to active voice when the actor is known; keep passive only when the actor is genuinely unknown or attribution requires caution (`被认为有关` ≠ `导致`).
- **Shallow modifiers & Single-term lock**: Untangle stacked `的` chains into `主体 + 适用对象/条件` while preserving modifier scope. Hold one invariant term per product, component, or metric across the entire document (`NXA 断路器` stays `NXA 断路器`).
- **Affirmative clarity & Asymmetric rhythm**:
  - Write single-clause affirmative claims directly; reserve colons for labels, lists, or quotes.
  - Close clauses on measurable cause-effect rather than abstract commentary.
  - Pair every operational constraint with its concrete trigger rule (`环境温度高于 40℃ 时按附录 B 降容`).
  - Drop to exact ratings, torque values, error codes, dates, and owners; when sources support one answer, state that single decision.
  - Match bullet and clause counts to real evidence (`1`, `2`, `4`, or `5` items as facts dictate).

## 5. English Technical Documentation Subset (ASD-STE100)

Classify text type first (Step 0) for English manuals, datasheets, maintenance procedures, and specs read by non-native engineers or MT pipelines:

| Text Type | Max Words/Sent | Voice & Verb Form | Structural Target |
| :--- | :--- | :--- | :--- |
| **Procedural** (Sec. 5) | `<= 20` | Active mandatory; imperative (`Set`, `Install`). Reserve `must` for safety/conditions | 1 action/sentence (unless simultaneous or immediate result); condition before command (`When X, set Y.`) |
| **Descriptive** (Sec. 6) | `<= 25` | Simple present/past/future; passive only if agent is truly unknown (`by whom?`) | Topic sentence first; 1 topic/paragraph; `<= 6` sentences/paragraph; gradual information flow |
| **Safety** (`WARNING` / `CAUTION`, Sec. 7) | `<= 20` | Imperative/condition + simple present consequence | `WARNING` = injury/death; `CAUTION` = equipment damage; command + physical risk mechanism + consequence |
| **Note** (Rule 5.5) | `<= 25` | Declarative only (declarative context; omit commands, limits, and tolerances) | Explanatory context only; procedure executes identically if removed |

- **Syntax & word-count mechanics**: Keep multi-word nouns `<= 3` words (split with `of`/`on`/`in`/`for` or approved hyphenated units). Use full uncontracted words, finite single-word verbs (`extinguish`, `release`), past participles as states/adjectives (`is disassembled`), `-ing` only as approved technical nouns/modifiers (`Troubleshooting`, `cooling fan`, `during`), periods instead of semicolons, `refer to` for cross-references, and spelled-out phrases (`for example`, `that is`, `and so on`). Count `10 °C`, abbreviations, hyphenated words, and parenthetical refs as 1 word each (keeping parenthetical text within the 20/25-word limit).
- **Positive Starter Lexicon** (check restricted sense in context):
  - **Preferred verbs**: `use` (over utilize/employ), `start`, `stop`, `do`, `help`, `make sure that`, `find`, `show`, `keep`, `get`, `remove`, `change`, `tell`, `let`, `give`, `supply`, `try`, `send`, `see` (observe physically), `record` (note as verb), `extinguish`, `release`.
  - **Restricted-sense patterns**: `examine` / `do a check of` (over verb `check`); `cause damage to` (over verb `damage`); `put on` / `use` PPE (over verb `wear`); `color changes to` (over `turns`).
  - **Connectors & modifiers**: `before`, `after`, `because`, `if`, `also`, `but`, `necessary`, `must`, `can`, `sufficient`, `same`, `different`, `applicable`, `correct`, `unusual`, `dangerous`, `approximately`, `more than` / `less than`, `person` / `personnel`.

## 6. Pre-Delivery Self-Audit Checklist

1. **Portability**: Every sentence carries CHINT-specific models, numbers, mechanisms, or scope limits.
2. **Clean surface**: Native formatting only, starts on title or first fact, gaps isolated in `待核实清单`.
3. **Direct voice**: Concrete active verbs, declarative single-clause claims, shallow modifiers, proportional item counts.
4. **Precision & consistency**: Single term held per concept; every rating, baseline, date, and owner traces to sources.
5. **Clean ending**: Stops directly on the final decision, concrete fact, or next action.
6. **Natural & STE-compliant rhythm**: Bullet counts match real substance; EN technical docs satisfy Step 0 limits and run-once surgical patching.
7. **Fresh-reader blind-spot check**: Predict 5–10 realistic zero-context reader (and MT/non-native) questions and verify unambiguous answers, expanded codes, and consistent scope, units, and dates (run a fresh-context subagent blind read on critical proposals or specs).
