---
name: chint-translation
description: "Generic low-voltage circuit-breaker (ACB/MCCB) bidirectional technical translation between ZH→EN (IEC 60947-2:2024 British English) and EN→ZH (GB/T 14048.2—2020 statutory Chinese), recognizing bilingual aliases and flagging substantive mistranslations via the 03 blacklist SSOT, optionally mapping CHINT department ordering codes (embedded in department sheets 04–12) or decoding legacy/competitor terms when requested, flagging two-tier parameter anomalies verbatim, and applying North America UL 489/1066 overrides. 用户要求反馈问题、报错、提工单、补充规则或提出技能改进建议时，也按本技能反馈流程记录。"
---

# Low-Voltage Circuit-Breaker Translation & Terminology Standard

Resolve `<SKILL_DIR>` from the directory containing this `SKILL.md` and run scripts via `python3 "<SKILL_DIR>/scripts/..."` on macOS/Linux (or `python` / `py -3` on Windows).

## 反馈与持续改进

遇到结果错误、规则/术语缺失、脚本异常或改进建议时，按 [反馈上报指南](references/feedback-loop.md) 生成 JSON，并执行 `python3 "<SKILL_DIR>/scripts/chint_feedback.py" submit-json -`。脚本执行失败时优先用 `python3 "<SKILL_DIR>/scripts/chint_feedback.py" run -- <原命令>` 自动捕获；不连续追问；失败自动入队、重复按指纹去重，成功后只告知工单编号。未实际创建 Git PR 时，不得声称已提交 PR。

- **Dual-Standard Statutory Anchors**: `ZH→EN` → `IEC 60947-2:2024` (Ed. 6.0) canonical English + clause; `EN→ZH` → `GB/T 14048.2—2020` statutory Chinese + clause (noting IEC 2024-only additions: $I_{cu1}$, `CBI Class W`, `protective separation`, `tripped position` leakage).
- **Generic Output by Default**: Output clean canonical `IEC 60947-2:2024` / `GB/T 14048.2—2020` terms by default **without** injecting brand-specific ordering codes or blocking peer/competitor codes. Only attach CHINT department ordering codes (`acb.md §4` / `mccb.md §4`, maintained directly in department sheets `04_框架断路器_ACB` / `05_塑壳断路器_MCCB`) when the user explicitly requests CHINT codes or CHINT product-line localization.
- **Single Source of Truth for Clean Deliverables**: Core standard references (`iec_60947_2_standard.md`, `iec_annexes.md`, `acb.md §2–3`, `mccb.md §2–3`, `us.md`) hold **only** each standard's canonical terms. Combinatorial parameter/type families use aligned `{v1|v2|...}` generative templates (`iec_60947_2_standard.md §1.5`, `acb.md`, `mccb.md`) expanded automatically at lookup time, while statutory exceptions (`适合隔离—CBI` → `isolation suitability – CBI classes X and Y`, `单极短路分断能力`, IEC 60947-2 `AC/A/B` CBR types only) remain locked verbatim. Bilingual synonyms (`中文别名` and `英文别名`, e.g. `withdrawable` / `draw-out` / `drawout`) live separately in [term_aliases.md](references/term_aliases.md) strictly for recognition and reference, with `[禁用]` markers driven exclusively by the `03` substantive-error blacklist ([audit_blacklist.md](references/audit_blacklist.md)) — **formal deliverables output only the target standard's unique canonical term**.
- **Overseas House Style**: Default to **IEC British English** (`moulded-case`, `aluminium`, `catalogue`), international decimal point (`0.05 s`, `-5 °C to +40 °C`, `kA RMS`), present indicative for specs, and `shall` for mandatory safety/operating limits. Use US spelling & UL terms strictly via [us.md](references/regions/us.md).
- **Verbatim Source Numbers**: Never silently alter source figures; escalate unit/logic/standard-limit anomalies in the Pending Verification List.

## Branch A — Quick Term Lookup or Standard Dispute

- Run `python3 "<SKILL_DIR>/scripts/glossary_lookup.py" <src_or_-> --dir <zh2en|en2zh> --dept <acb|mccb> [--region <path>]` and/or load [term_aliases.md](references/term_aliases.md) / [edition_divergences_and_errata.md](references/edition_divergences_and_errata.md).
- **Deliver**: Direct canonical term/clause answer PLUS matching Chinese/English aliases for reference (flagging `03`-blacklist `[禁用]` items as substantive errors; skip Branch C Steps 1–3).

## Branch B — Competitor or Internal Legacy Decoding & Comparison

- Load [schneider.md](references/competitors/schneider.md) (competitor ACB comparison) and/or [internal_catalog_comparison.md](references/internal_catalog_comparison.md) (internal legacy-to-standard comparison) only when explicitly requested, optionally alongside [term_aliases.md](references/term_aliases.md) and `acb.md §4` / `mccb.md §4` (if CHINT ordering codes are requested). Map legacy/competitor terms back to canonical standard terms.
- **Deliver**: Comparison table (`原样词 | 标准规范词 | 差异与合规说明`) plus clean target text if translation is also requested.

## Branch C — Standard Translation & Localization SOP

### Step 1 — Lock Scope & Load Active References

1. Lock **Direction** (`ZH→EN` / `EN→ZH`), **Product Category** (`ACB` or `MCCB`), and **Jurisdiction** (default `IEC 60947-2:2024 ⟷ GB/T 14048.2—2020`).
2. Load only matching reference pointers:
   - **Core Base & Two-Tier Limit Checklist**: [iec_60947_2_standard.md](references/iec_60947_2_standard.md).
   - **Special Derivative Annexes (`CBR`/`MRCD`/`CBI`/`ICB`/`PV`/`CBAR`/`IT`/`Al`/EMC only)**: [iec_annexes.md](references/iec_annexes.md).
   - **Product Category (load one)**: [acb.md](references/departments/acb.md) (air circuit-breakers; `§4` only if CHINT codes requested) OR [mccb.md](references/departments/mccb.md) (moulded-case circuit-breakers; `§4` only if CHINT codes requested).
   - **Substantive Hard-Error Lint (`03` SSOT for `lint_text.py` & `term_aliases.md`)**: [audit_blacklist.md](references/audit_blacklist.md) (enforces the 21 severe hard-error rules in `lint_text.py`).
   - **Bilingual Alias Lookup Index**: [term_aliases.md](references/term_aliases.md).
   - **Edition Divergences & Print Errata (`GB`-vs-`IEC` disputes only)**: [edition_divergences_and_errata.md](references/edition_divergences_and_errata.md).
   - **Regional Override (isolated, target jurisdiction only)**: [us.md](references/regions/us.md) (North America `UL 489` / `UL 1066`, US spelling) or another `references/regions/<country>.md`.
3. *Done when*: Direction, product category, and jurisdiction are locked and only matching references are loaded.

### Step 2 — Deterministic Script Pass

1. Run `python3 "<SKILL_DIR>/scripts/glossary_lookup.py" <src_or_-> --dir <zh2en|en2zh> --dept <acb|mccb> [--region <path>]` to lock canonical terms, match aliases, flag `03`-blacklist `[禁用]` source errors, and convert `万次` cycles.
2. Draft clean target text (canonical terms only; attach `acb.md §4` / `mccb.md §4` CHINT codes only when requested) with verified `{{param_name: unit}}` slots, then run `python3 "<SKILL_DIR>/scripts/lint_text.py" - --dept <acb|mccb> --mode <en|zh> --json` until `finding_count == 0` for translation defects.
3. *Done when*: Zero unintended translation/terminology findings remain and any Tier-1 `PARAM_HARD_ERROR` hits are kept verbatim and queued for Step 3.

### Step 3 — Two-Tier Parameter Audit & Deliverable

1. Audit all ratings against [iec_60947_2_standard.md §5](references/iec_60947_2_standard.md#5-overseas-english-house-style--two-tier-parameter--iec-table-limit-checklist) (including Tier-1 hard-error rules and Tier-2 IEC table limits + exemptions).
2. Deliver in chat using this fixed 3-part structure:
   - **Clean Target Text**: Zero unresolved `{{...}}`, all source numbers/units verbatim.
   - **Key Term Mapping Table** (`中文原词 | 英文目标词 | 标准条款/依据`): e.g. `分励脱扣器 | Shunt release | IEC 60947-2:2024 Cl. 5.7.1, 8.2.1.2.3`.
   - **Pending Verification List (`待确认清单`)** (`分级 | 原文参数 | 异常说明与核实建议`): classify strictly into `一级【疑似错数硬伤】` and `二级【标准偏离提示】` per [iec_60947_2_standard.md §5](references/iec_60947_2_standard.md#5-overseas-english-house-style--two-tier-parameter--iec-table-limit-checklist).
3. *Done when*: All 3 parts are complete and every parameter anomaly is logged without altering source values.
