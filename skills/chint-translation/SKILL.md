---
name: chint-translation
description: "Translate and localize CHINT ACB/MCCB technical documents (NXA, NA8, NA1, NXM, NXS, NM8, NM8N, NM5; annexes CBR/MRCD/CBI/ICB/PV/CBAR/IT/Al/EMC) between ZH→EN (IEC 60947-2:2024 Ed. 6.0 British English) and EN→ZH (GB/T 14048.2—2020 statutory Chinese), decode legacy/competitor accessory codes into CHINT codes (SHT/CEM/SPC/MOD/KL/DD), flag two-tier parameter & IEC table-limit anomalies without altering source values, and apply North America UL 489 / UL 1066 regional overrides. Use whenever the user asks to 翻译/中译英/英译中/本地化断路器样本、规格书、说明书或附件说明, check 双标术语对照 or GB/T 14048.2 vs IEC 60947-2 / UL 489 / UL 1066 differences, or decode ERP/competitor terms (MX/XF/MN). Not for: full-document PDF/Word/Excel/PPT typo proofreading, PDF 批注, or PPT/document authoring (use chint-office-suite), executive copywriting, FABE selling points, launch notices, or RAT content (use chint-pm-copywriter), or sales/market data analysis (use chint-data-analysis/chint-data-review)."
---

# CHINT Circuit-Breaker Translation & Terminology Standard

Resolve `<SKILL_DIR>` from the directory containing this `SKILL.md` and run scripts via `python3 "<SKILL_DIR>/scripts/..."` on macOS/Linux (or `python` / `py -3` on Windows).

- **Dual-Standard Statutory Anchors**: `ZH→EN` outputs one canonical **`IEC 60947-2:2024`** (Ed. 6.0) English term and clause; `EN→ZH` outputs one statutory **`GB/T 14048.2—2020`** Chinese term and clause, so overseas bids and domestic reviews maintain regulatory alignment (noting IEC 2024-only additions: $I_{cu1}$, `CBI Class W`, `protective separation`, `tripped position` leakage).
- **Overseas English House Style**: Default to **IEC British English** (`moulded-case`, `aluminium`, `catalogue`; US spelling & UL terms only via [us.md](references/regions/us.md) / `regions/`) and **international decimal point** (`0.05 s`, `-5 °C to +40 °C`, `kA RMS`) to prevent CJK formatting nits from cluttering engineering review. Use present indicative for catalogue/datasheet specs and reserve `shall` for mandatory safety, installation, or operating limits.
- **CHINT Accessory Ordering Codes**: Overseas buyers order SKUs directly from catalogues—always map accessories to **`Canonical IEC Term (CHINT Code)`** (e.g. `Shunt release (SHT)`, `Closing release (CEM)`, `Ready-to-close contact (SPC)`) and strip competitor codes (`MX`/`XF`/`MN`) to prevent mis-ordering and IP exposure.
- **Verbatim Source Numbers**: Translators cannot verify whether an anomalous rating is a print typo or a special test rating; modifying numbers silently creates certification liability, so keep every figure verbatim and escalate anomalies in the Pending Verification List.
- **Catalogue Proofreading & PDF Annotation**: For full PDF/Word/Excel/PPT error audits, threshold gating (`L1`/`L2`/`L3`), or PDF review annotations, route to `chint-office-suite`.

## Fast-Path — Quick Term Lookup or Standard Dispute

- **Single term / clause lookup or GB-vs-IEC comparison**: Run `glossary_lookup.py` or read [edition_divergences_and_errata.md](references/edition_divergences_and_errata.md) directly; skip the full Step 1–3 deliverable format.

## Step 1 — Lock Scope & Load Active References

1. Lock **Direction** (`ZH→EN` / `EN→ZH`), **Department** (`ACB` or `MCCB`), and **Jurisdiction** (default `IEC 60947-2:2024 ⟷ GB/T 14048.2—2020`).
2. Load only files matching the active task:
   - **Core Base & Table Limit Checklist**: [iec_60947_2_standard.md](references/iec_60947_2_standard.md).
   - **Annexes (`CBR`/`MRCD`/`CBI`/`ICB`/`PV`/`CBAR`/`IT`/`Al`/EMC only)**: [iec_annexes.md](references/iec_annexes.md).
   - **Single Department**: [acb.md](references/departments/acb.md) (`NXA`, `NA8`, `NA1`) OR [mccb.md](references/departments/mccb.md) (`NXM`, `NXS`, `NM8`, `NM8N`, `NM5`).
   - **Legacy Decoding & Redlines (`EN` audit / legacy decoding / `EN→ZH` statutory redlines)**: [audit_blacklist.md](references/audit_blacklist.md) (also serves as the live SSOT parsed by `lint_text.py`).
   - **Edition Divergences & Print Errata (standard-audit / `GB`-vs-`IEC` disputes only)**: [edition_divergences_and_errata.md](references/edition_divergences_and_errata.md).
   - **Regional Override (Isolated)**: Load [us.md](references/regions/us.md) for North America (`UL 489` / `UL 1066`, US spelling) or another concrete `references/regions/<country>.md` only when targeting that jurisdiction.
   - **Competitor Benchmarking & Decoding (Isolated, Schneider MVS/EVS)**: Load [schneider.md](references/competitors/schneider.md) only when decoding Schneider Electric ACB catalogues (`EasyPact MVS` / `EVS`) or comparing CHINT vs Schneider terminology; never copy Schneider codes (`MX`/`XF`/`MN`/`OF`/`SDE`/`PF`/`MCH`) into CHINT deliverables.
   - **CHINT NXA Catalog Snapshot (Isolated, On-Demand Only)**: Load [chint_nxa_catalog.md](references/chint_nxa_catalog.md) only when the user explicitly requests comparison against or decoding of current CHINT NXA catalogues (`NXA 2611` / `261114`); default translations strictly output canonical `IEC 60947-2:2024` / `GB/T 14048.2—2020` terms (never copy legacy non-standard catalogue wording into new deliverables).
3. *Done when*: Scope is locked and source text is ready.

## Step 2 — Deterministic Script Pass

1. Run `python3 "<SKILL_DIR>/scripts/glossary_lookup.py" <src_or_-> --dir <zh2en|en2zh> --dept <acb|mccb> [--region <path>]` to lock matched terms and `万次` cycle conversions.
2. Draft target text with verified `{{param_name: unit}}` slots, then run `python3 "<SKILL_DIR>/scripts/lint_text.py" - --dept <acb|mccb> --mode <en|zh> --json` (reads rules directly from `audit_blacklist.md`, zero symbol checks) until `finding_count == 0` for translation defects (`exit 1` flags substantive mistranslations, competitor codes, obsolete Ed. 5 clauses, technical contradictions, unresolved slots, or Tier-1 `PARAM_HARD_ERROR` unit/logic defects).
3. *Done when*: All translation/terminology defects are resolved (`0` unintended findings) and any `PARAM_HARD_ERROR` hits are preserved verbatim in text and logged to the Pending Verification List.

## Step 3 — Two-Tier Parameter Audit & Deliverable

Check parameters against [iec_60947_2_standard.md §5](references/iec_60947_2_standard.md#5-overseas-english-house-style--two-tier-parameter--iec-table-limit-checklist) and deliver directly in chat using this fixed 3-part structure:
1. **Clean Target Text**: Zero unresolved `{{...}}`, all source numbers/units kept verbatim.
2. **Key Term Mapping Table** (`中文原词 | 英文目标词 | 标准条款/依据`):
   - Example: `分励脱扣器 | Shunt release (SHT) | IEC 60947-2:2024 Cl. 5.7.1, 8.2.1.2.3 / CHINT Code`
3. **Pending Verification List (`待确认清单`)** (`分级 | 原文参数 | 异常说明与核实建议`), using the exact thresholds and exemptions in [iec_60947_2_standard.md §5](references/iec_60947_2_standard.md#5-overseas-english-house-style--two-tier-parameter--iec-table-limit-checklist):
   - **一级【疑似错数硬伤】**: Unit/magnitude defects (`A` instead of `kA`, abnormal `Uimp`/`Ui`/`Ue`) or physical/standard contradictions (`Ics > Icu`, `Ui < Ue`, `Cat A + Isd/tsd` without `Icw`, `Type F/B+` under `60947-2` only).
     - Example: `一级【疑似错数硬伤】 | Icu = 10 A | 疑似漏写单位 k（应核实是否为 10 kA），译文暂按原值保留`
   - **二级【标准偏离提示】**: Deviations against IEC Tables 1, 2, 5, 6, 7 or Cl. 1 voltage limits, noting standard exemptions (`Annex P Table P.3`, `Cat A + Seq IV`).
     - Example: `二级【标准偏离提示】 | Cat B, In = 1600 A, Icw = 15 kA | IEC 表 2 最小 Icw 应 ≥ 19.2 kA (12×In)`
