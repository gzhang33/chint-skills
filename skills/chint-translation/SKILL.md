---
name: chint-translation
description: "Translate and localize low-voltage circuit-breaker (ACB/MCCB) technical documents between ZH→EN (IEC 60947-2:2024 British English) and EN→ZH (GB/T 14048.2—2020 statutory Chinese), decode legacy or competitor accessory codes into CHINT codes (SHT/CEM/UVT/MOD/AX/AL/SPC), flag two-tier parameter anomalies verbatim, and apply North America UL 489/1066 overrides. Use when translating or localizing breaker datasheets, manuals, or accessory specs, checking dual-standard terminology or GB-vs-IEC/UL differences, or decoding legacy/competitor terms."
---

# CHINT Circuit-Breaker Translation & Terminology Standard

Resolve `<SKILL_DIR>` from the directory containing this `SKILL.md` and run scripts via `python3 "<SKILL_DIR>/scripts/..."` on macOS/Linux (or `python` / `py -3` on Windows).

- **Dual-Standard Statutory Anchors**: `ZH→EN` → `IEC 60947-2:2024` (Ed. 6.0) canonical English + clause; `EN→ZH` → `GB/T 14048.2—2020` statutory Chinese + clause (noting IEC 2024-only additions: $I_{cu1}$, `CBI Class W`, `protective separation`, `tripped position` leakage).
- **Overseas House Style**: Default to **IEC British English** (`moulded-case`, `aluminium`, `catalogue`), international decimal point (`0.05 s`, `-5 °C to +40 °C`, `kA RMS`), present indicative for specs, and `shall` for mandatory safety/operating limits. Use US spelling & UL terms strictly via [us.md](references/regions/us.md).
- **CHINT Accessory Ordering Codes**: Always map accessories to **`Canonical IEC Term (CHINT Code)`** (e.g. `SHT`, `CEM`, `UVT`, `MOD`, `AX`, `AL`, `SPC`) and strip competitor codes (`MX`/`XF`/`MN`/`OF`/`SDE`/`PF`/`MCH`).
- **Verbatim Source Numbers**: Never silently alter source figures; escalate unit/logic/standard-limit anomalies in the Pending Verification List.

## Branch A — Quick Term Lookup or Standard Dispute

- Run `python3 "<SKILL_DIR>/scripts/glossary_lookup.py" <src_or_-> --dir <zh2en|en2zh> --dept <acb|mccb> [--region <path>]` or load [edition_divergences_and_errata.md](references/edition_divergences_and_errata.md).
- **Deliver**: Direct canonical term/clause answer (skip Branch C Steps 1–3 deliverable).

## Branch B — Competitor or Internal Legacy Decoding & Comparison

- Load [schneider.md](references/competitors/schneider.md) (competitor ACB comparison) and/or [internal_catalog_comparison.md](references/internal_catalog_comparison.md) (internal legacy-to-standard comparison) only when explicitly requested. Map all legacy/competitor terms back to canonical standard + CHINT codes (never carry legacy typos or competitor codes into new deliverables).
- **Deliver**: Comparison table (`原样词 | 标准/正泰规范词 | 差异与合规红线`) plus clean target text if translation is also requested.

## Branch C — Standard Translation & Localization SOP

### Step 1 — Lock Scope & Load Active References

1. Lock **Direction** (`ZH→EN` / `EN→ZH`), **Product Category** (`ACB` or `MCCB`), and **Jurisdiction** (default `IEC 60947-2:2024 ⟷ GB/T 14048.2—2020`).
2. Load only matching reference pointers:
   - **Core Base & Two-Tier Limit Checklist**: [iec_60947_2_standard.md](references/iec_60947_2_standard.md).
   - **Special Derivative Annexes (`CBR`/`MRCD`/`CBI`/`ICB`/`PV`/`CBAR`/`IT`/`Al`/EMC only)**: [iec_annexes.md](references/iec_annexes.md).
   - **Product Category (load one)**: [acb.md](references/departments/acb.md) (air circuit-breakers) OR [mccb.md](references/departments/mccb.md) (moulded-case circuit-breakers).
   - **Legacy Decoding & Substantive Redlines (`EN` audit / legacy decoding / `EN→ZH` statutory redlines)**: [audit_blacklist.md](references/audit_blacklist.md) (live SSOT for `lint_text.py`).
   - **Edition Divergences & Print Errata (`GB`-vs-`IEC` disputes only)**: [edition_divergences_and_errata.md](references/edition_divergences_and_errata.md).
   - **Regional Override (isolated, target jurisdiction only)**: [us.md](references/regions/us.md) (North America `UL 489` / `UL 1066`, US spelling) or another `references/regions/<country>.md`.
3. *Done when*: Direction, product category, and jurisdiction are locked and only matching references are loaded.

### Step 2 — Deterministic Script Pass

1. Run `python3 "<SKILL_DIR>/scripts/glossary_lookup.py" <src_or_-> --dir <zh2en|en2zh> --dept <acb|mccb> [--region <path>]` to lock matched terms and `万次` cycle conversions.
2. Draft target text with verified `{{param_name: unit}}` slots, then run `python3 "<SKILL_DIR>/scripts/lint_text.py" - --dept <acb|mccb> --mode <en|zh> --json` until `finding_count == 0` for translation defects.
3. *Done when*: Zero unintended translation/terminology findings remain and any Tier-1 `PARAM_HARD_ERROR` hits are kept verbatim and queued for Step 3.

### Step 3 — Two-Tier Parameter Audit & Deliverable

1. Audit all ratings against [iec_60947_2_standard.md §5](references/iec_60947_2_standard.md#5-overseas-english-house-style--two-tier-parameter--iec-table-limit-checklist) (including Tier-1 hard-error rules and Tier-2 IEC table limits + exemptions).
2. Deliver in chat using this fixed 3-part structure:
   - **Clean Target Text**: Zero unresolved `{{...}}`, all source numbers/units verbatim.
   - **Key Term Mapping Table** (`中文原词 | 英文目标词 | 标准条款/依据`): e.g. `分励脱扣器 | Shunt release (SHT) | IEC 60947-2:2024 Cl. 5.7.1, 8.2.1.2.3 / CHINT Code`.
   - **Pending Verification List (`待确认清单`)** (`分级 | 原文参数 | 异常说明与核实建议`): classify strictly into `一级【疑似错数硬伤】` and `二级【标准偏离提示】` per [iec_60947_2_standard.md §5](references/iec_60947_2_standard.md#5-overseas-english-house-style--two-tier-parameter--iec-table-limit-checklist).
3. *Done when*: All 3 parts are complete and every parameter anomaly is logged without altering source values.
