---
name: chint-translation
description: "Translate and localize CHINT ACB/MCCB technical documents (NXA, NA8, NA1, NXM, NXS, NM8, NM8N, NM5; annexes CBR/MRCD/CBI/ICB/PV/CBAR/IT/Al/EMC) between ZH→EN (IEC 60947-2:2024 Ed. 6.0 British English) and EN→ZH (GB/T 14048.2—2020 statutory Chinese), decode legacy/competitor accessory codes into CHINT codes (SHT/CEM/SPC/MOD/KL/DD), flag two-tier parameter & IEC table-limit anomalies without altering source values, and sync the bundled Excel/Feishu Bitable term bank. Use whenever the user asks to 翻译/中译英/英译中/本地化断路器样本、规格书、说明书或附件说明, check 双标术语对照 or GB/T 14048.2 vs IEC 60947-2 differences, decode ERP/competitor terms (MX/XF/MN), or run 术语表更新/飞书多维表格同步. Not for: full-document PDF/Word/Excel/PPT typo proofreading or PDF 批注 (use chint-doc-proofi), executive copywriting/FAB/PPT layout (use chint-pm-copywriter/chint-pm-fabe/chint-pptx), or sales/market data analysis (use chint-data-analysis/chint-data-review)."
---

# CHINT Circuit-Breaker Translation & Terminology Standard

Resolve `<SKILL_DIR>` from the directory containing this `SKILL.md` and run scripts via `python3 "<SKILL_DIR>/scripts/..."` on macOS/Linux (or `python` / `py -3` on Windows).

- **Dual-Standard Statutory Anchors**: `ZH→EN` outputs one canonical **`IEC 60947-2:2024`** (Ed. 6.0) English term and clause; `EN→ZH` outputs one statutory **`GB/T 14048.2—2020`** Chinese term and clause, so overseas bids and domestic reviews maintain regulatory alignment (noting IEC 2024-only additions: $I_{cu1}$, `CBI Class W`, `protective separation`, `tripped position` leakage).
- **Overseas English House Style**: Default to **IEC British English** (`moulded-case`, `aluminium`, `catalogue`; US spelling only via `regions/`) and **international decimal point** (`0.05 s`, `-5 °C to +40 °C`, `kA RMS`) to prevent CJK formatting nits from cluttering engineering review. Use present indicative for catalogue/datasheet specs and reserve `shall` for mandatory safety, installation, or operating limits.
- **CHINT Accessory Ordering Codes**: Overseas buyers order SKUs directly from catalogues—always map accessories to **`Canonical IEC Term (CHINT Code)`** (e.g. `Shunt release (SHT)`, `Closing release (CEM)`, `Ready-to-close contact (SPC)`) and strip competitor codes (`MX`/`XF`/`MN`) to prevent mis-ordering and IP exposure.
- **Verbatim Source Numbers**: Translators cannot verify whether an anomalous rating is a print typo or a special test rating; modifying numbers silently creates certification liability, so keep every figure verbatim and escalate anomalies in the Pending Verification List.
- **Catalogue Proofreading & PDF Annotation**: For full PDF/Word/Excel/PPT error audits, threshold gating (`L1`/`L2`/`L3`), or PDF review annotations, route to `chint-doc-proofi` (and `chint-office-suite`).

## Fast-Path — Quick Term Lookup, Standard Dispute, or Term-Bank Sync

- **Single term / clause lookup or GB-vs-IEC comparison**: Run `glossary_lookup.py` or read [edition_divergences_and_errata.md](references/edition_divergences_and_errata.md) directly; skip the full Step 1–3 deliverable format.
- **Excel term bank / Feishu Bitable update**: Jump directly to `## Term Bank Maintenance` (`sync_terms.py` / `feishu_sync.py`).

## Step 1 — Lock Scope & Load Active References

1. Lock **Direction** (`ZH→EN` / `EN→ZH`), **Department** (`ACB` or `MCCB`), and **Jurisdiction** (default `IEC 60947-2:2024 ⟷ GB/T 14048.2—2020`).
2. Load only files matching the active task:
   - **Core Base & Table Limit Checklist**: [iec_60947_2_standard.md](references/iec_60947_2_standard.md).
   - **Annexes (`CBR`/`MRCD`/`CBI`/`ICB`/`PV`/`CBAR`/`IT`/`Al`/EMC only)**: [iec_annexes.md](references/iec_annexes.md).
   - **Single Department**: [acb.md](references/departments/acb.md) (`NXA`, `NA8`, `NA1`) OR [mccb.md](references/departments/mccb.md) (`NXM`, `NXS`, `NM8`, `NM8N`, `NM5`).
   - **Legacy Decoding & Redlines (`EN` audit / legacy decoding / `EN→ZH` statutory redlines)**: [audit_blacklist.md](references/audit_blacklist.md) (also serves as the live SSOT parsed by `lint_text.py`).
   - **Edition Divergences & Print Errata (standard-audit / `GB`-vs-`IEC` disputes only)**: [edition_divergences_and_errata.md](references/edition_divergences_and_errata.md).
   - **Regional Override (Isolated)**: Load concrete `references/regions/<country>.md` only when targeting another jurisdiction (e.g. US spelling).
3. *Done when*: Scope is locked and source text is ready.

## Step 2 — Deterministic Script Pass

1. Run `python3 "<SKILL_DIR>/scripts/glossary_lookup.py" <src_or_-> --dir <zh2en|en2zh> --dept <acb|mccb> [--region <path>]` to lock matched terms and `万次` cycle conversions.
2. Draft target text with verified `{{param_name: unit}}` slots, then run `python3 "<SKILL_DIR>/scripts/lint_text.py" - --dept <acb|mccb> --mode <en|zh> --json` (reads rules directly from `audit_blacklist.md`, zero symbol checks) until `finding_count == 0` for translation defects (`exit 1` flags substantive mistranslations, competitor codes, obsolete Ed. 5 clauses, technical contradictions, unresolved slots, or Tier-1 `PARAM_HARD_ERROR` unit/logic defects).
3. *Done when*: All translation/terminology defects are resolved (`0` unintended findings) and any `PARAM_HARD_ERROR` hits are preserved verbatim in text and logged to the Pending Verification List.

## Step 3 — Two-Tier Parameter Audit & Deliverable

Check parameters against [iec_60947_2_standard.md §5](references/iec_60947_2_standard.md#5-overseas-english-house-style--two-tier-parameter--iec-table-limit-checklist) and deliver directly in chat using this fixed 3-part structure:
1. **Clean Target Text**: Zero unresolved `{{...}}`, all source numbers/units kept verbatim.
2. **Key Term Mapping Table** (`中文原词 | 英文目标词 | 标准条款/依据`):
   - Example: `分励脱扣器 | Shunt release (SHT) | IEC 60947-2:2024 Cl. 3.1.29 / CHINT Code`
3. **Pending Verification List (`待确认清单`)** (`分级 | 原文参数 | 异常说明与核实建议`), split into:
   - **一级【疑似错数硬伤】**: Breaking/withstand currents in `A` (`Icu`/`Ics`/`Icw`/`Icm`/`Icu1`/`Is`/`Isu`/`Icc`), `Uimp <= 25 V` or `>= 1000 kV`, `Ui`/`Ue >= 100 kV`, `Ics > Icu`, `Ui < Ue`, `Cat A` + `Isd`/`tsd` without `Icw` (`IEC 5.4`), or `Type F/B+` under `60947-2` only.
     - Example: `一级【疑似错数硬伤】 | Icu = 10 A | 疑似漏写单位 k（应核实是否为 10 kA），译文暂按原值保留`
   - **二级【标准偏离提示】**: Table 1 ($I_{cm} \ge n \times I_{cu}$, $I_{cs} \ge 25\%\,I_{cu}$), Table 2 (Cat B min $I_{cw}$; exempt Cat A + Seq IV), Table 5 (`1.05`/`1.30`, `±10 %`/`±20 %`), Table 6 (temp-rise), Table 7 (cycles; **exempt Annex P PV DC Table P.3 `300/200/200/100/100`**), Cl. 1 voltage (`≤ 1 000 V AC` / extended `1 500 V AC`, `≤ 1 500 V DC`).
     - Example: `二级【标准偏离提示】 | Cat B, In = 1600 A, Icw = 15 kA | IEC 表 2 最小 Icw 应 ≥ 19.2 kA (12×In)`

## Term Bank Maintenance (maintainers only)

The reference tables and `audit_blacklist.md` are generated from the portable built-in workbook **`assets/翻译术语对照表.xlsx`** (zero external dependencies; version tracked in sheet `00_版本说明`). Full standard PDFs (`GB/T 14048.2—2020`, `IEC 60947-2:2024`) stay in the private main repo/drive outside this skill repo. Edit the workbook (or sync with Feishu Bitable), not the generated Markdown tables:

- `python3 "<SKILL_DIR>/scripts/sync_terms.py" --check --verify` — pure-stdlib read-only check (`MATCH` / `DIFF` across all 13 core + blacklist sections) and runs `glossary_lookup.py` & `lint_text.py` `--self-test`.
- `--coverage` — show which reference rows have no workbook entry yet.
- `--write --verify` — rewrite `<!-- AUTO:BEGIN <loc> -->` / `<!-- AUTO:END <loc> -->` blocks (core Cols 1–3 + Sheet `08` blacklist) and run self-tests.
- `python3 "<SKILL_DIR>/scripts/feishu_sync.py" status | pull | push-pr | init-base` — optional Feishu Bitable 3-table collaboration (`主术语表`, `翻译禁忌与防呆表`, `变更提案（PR）表`). Simply pass `--base-url <feishu_base_url>` (or set `CHINT_FEISHU_BASE_TOKEN` / `~/.config/chint-translation/feishu.json`) and it auto-discovers all 3 tables (zero secrets in repo). `pull` performs a local-first 3-way incremental merge without overwriting local edits or creating duplicates; `push-pr` submits deduplicated deltas only to `变更提案（PR）表`.
  - *Internal Feishu Bitable Portal (CHINT staff only)*: request the internal Bitable URL from the team owner and save it locally via `feishu_sync.py --base-url <url> status`.

For core tables, only the first three columns are generated; every later column (clause notes, value slots, functions) is human-maintained and preserved by Chinese-term key. Workbook lookup order: `--xlsx`, `$CHINT_TERM_XLSX`, built-in `assets/翻译术语对照表.xlsx`, legacy main-repo path.
