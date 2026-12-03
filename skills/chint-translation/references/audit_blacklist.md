# Legacy Decoding & Substantive Mistranslation Blacklist (`audit_blacklist.md`)

> **Single Source of Truth**: Loaded on demand for `EN` audits / `EN→ZH` statutory redlines and parsed directly at runtime by [lint_text.py](../scripts/lint_text.py) (zero hardcoded duplicate tables in Python).

## 1. Substantive IEC & Anti-Chinglish Blacklist (Common)

<!-- AUTO:BEGIN blacklist/common -->
| Forbidden EN Pattern (comma/slash-separated) | Defect Category | Canonical Replacement |
| :--- | :--- | :--- |
| lack voltage | Literal Chinglish | Undervoltage release |
| ten thousand times | Chinglish numeric unit | Plain integer operating cycles (mechanical endurance / electrical endurance) |
| shunting release, excitation release | Substantive IEC mistranslation | Shunt release |
| error work | Chinglish fault term | unwanted tripping (B.7.2.8) / unintentional tripping (F.3.2) (industry: false tripping) |
| drawer box, drawer seat, drawer cradle, drawer base | Chinglish / legacy manual noun | Withdrawable cradle (draw-out cradle per Fig. J.1 Note) |
| closed capacity | Substantive IEC mistranslation | Rated short-circuit making capacity (Icm) |
| rated heating current | Substantive IEC mistranslation | Conventional free air thermal current (Ith) |
<!-- AUTO:END blacklist/common -->

> **Advisory (Preferred Term — Not Flagged as Error)**:
> - `shunt trip` appears 5× descriptively in `IEC 60947-2:2024` (`N.1.2`, `N.2.1.3 b)`, `N.3.1`, `R.8.3`). Prefer **`Shunt release`** for canonical IEC consistency (attach `(SHT)` only when CHINT ordering codes are requested), without flagging `shunt trip` as Chinglish.
> - `ordering instruction(s)` is valid international English (`ordering information` is preferred).
> - Bare `drawer` (e.g. cabinet drawer) and `drawer type` are exempted unless paired with `box` / `seat` / `cradle` / `base`.

## 2. Competitor Accessory Codes (Common & ACB)

> **Decoupled 21-Rule Linting Policy**: Runtime text linting enforces only the 21 severe hard-error rules below (§1, §3 `STD_CONCEPT_ERROR`, §4, §5). Competitor accessory codes (`MX`/`XF`/`MN`/`OF`/`SDE`/`PF`/`MCH`/etc.) are decoupled from the runtime blacklist and handled only when competitor decoding or optional CHINT mapping is requested.

<!-- AUTO:BEGIN blacklist/competitor -->
| Scope | Forbidden Code Token | Replacement |
| :--- | :--- | :--- |
<!-- AUTO:END blacklist/competitor -->

## 3. `GB/T 14048.2—2020` Statutory Chinese Redlines (`EN→ZH` / `--mode zh`)

> **Decoupled Chinese Redlines**: Runtime text linting enforces the 3 severe `STD_CONCEPT_ERROR` rules below; common Chinese industry synonyms (`万能式断路器`, `抽出式断路器`, `闭合电磁铁`, `分离位置`, etc.) are retained as normal recognition aliases in [term_aliases.md](term_aliases.md) (without `[禁用]` tags), while canonical `GB/T 14048.2—2020` deliverables output only the statutory term.

<!-- AUTO:BEGIN blacklist/zh -->
| Rule Type | Forbidden ZH Regex | Canonical GB/T 14048.2—2020 Replacement |
| :--- | :--- | :--- |
| STD_CONCEPT_ERROR | `相间对中性线` | 相-中性线 (IEC 60947-2:2024 Cl. 5.3.6.2.3) |
| STD_CONCEPT_ERROR | `隔离开关断路器` | 隔离开关 (IEC 60947-3 / GB/T 14048.3) |
| STD_CONCEPT_ERROR | `合闸涌流脱扣器` | 接通电流脱扣器 (GB/T 14048.2—2020 Cl. 2.10) |
<!-- AUTO:END blacklist/zh -->

## 4. ACB Substantive Blacklist

<!-- AUTO:BEGIN blacklist/acb -->
| Forbidden EN Pattern | Defect Category | Canonical Replacement |
| :--- | :--- | :--- |
| earch current transformer | Raw ERP typo in local SKU sheet | Earth current transformer |
| under voltage delay release-zero | Raw ERP literal string | Loss-of-voltage time-delay release |
| face mask (skip PPE / arc-flash context) | Legacy Chinglish | Door escutcheon |
| universal circuit-breaker, universal circuit breaker | Literal Chinglish | Air circuit-breaker (ACB) |
| phase space plate | Raw ERP Chinglish | Withdrawable / Fixed interphase barrier |
| statu door interlock | Raw ERP typo in local SKU sheet | Status door interlock |
<!-- AUTO:END blacklist/acb -->

## 5. MCCB Substantive Blacklist

<!-- AUTO:BEGIN blacklist/mccb -->
| Forbidden EN Pattern | Defect Category | Canonical Replacement |
| :--- | :--- | :--- |
| plastic shell breaker, plastic case breaker | Literal Chinglish | Moulded-case circuit-breaker (MCCB) |
| rotate handle | Literal Chinglish | Rotary handle |
| wire cover | Literal Chinglish | Terminal shield |
| motor hand | Literal Chinglish | Motor-operator |
| leakage plastic shell | Literal Chinglish | Circuit-breaker incorporating residual current protection (CBR) (Annex B) |
<!-- AUTO:END blacklist/mccb -->

> **Technical Contradictions (Checked Mechanically + Semantically)**:
> - Claiming `Type F` or `Type B+` compliance under `IEC 60947-2` without citing `IEC 62423` / `VDE 0664-400` (`B.3.4` covers `Type AC / A / B` only).
> - `Category A` combined with `Isd` / `tsd` short-time delay without declared $I_{cw}$ (`IEC 5.4 / GB 4.4`: requires declared $I_{cw}$ verified by Test Sequence IV, or `Selectivity category B` + Table 2 $I_{cw}$).

## 6. Legacy Chinese Alias Mapping (ZH→EN Lookup SSOT)

| Scope | Legacy Chinese Term | Canonical IEC English | Code | Basis |
| :--- | :--- | :--- | :--- | :--- |
| acb | 闭合电磁铁 | Closing release |  | IEC 60947-2:2024 Cl. 3.19 / GB/T 14048.2—2020 Cl. 2.23; legacy ZH alias |
| acb | 合闸电磁铁 | Closing release |  | IEC 60947-2:2024 Cl. 3.19 / GB/T 14048.2—2020 Cl. 2.23; legacy ZH alias |
| acb | 合闸线圈 | Closing release |  | IEC 60947-2:2024 Cl. 3.19 / GB/T 14048.2—2020 Cl. 2.23; legacy ZH alias |
| acb | 分励线圈 | Shunt release |  | IEC 60947-2:2024 Cl. 5.7.1, 8.2.1.2.3 / GB/T 14048.2—2020 Cl. 4.7.1, 7.2.1.2.3; legacy ZH alias |
| acb | 欠压脱扣器 | Undervoltage release |  | IEC 60947-2:2024 Cl. 5.7.1, 8.2.1.2.2 / GB/T 14048.2—2020 Cl. 4.7.1, 7.2.1.2.2; legacy ZH alias |
| acb | 开孔器 | panel hole saw |  | audit_blacklist.md; legacy ZH alias |
| acb | 抽屉盒 | Withdrawable cradle |  | IEC Fig. J.1 Note (draw-out cradle); Cl. 3.5 defines withdrawable circuit-breaker; audit_blacklist.md |
| acb | 分离位置 | Disconnected position |  | IEC 60947-2:2024 Cl. 8.1.2; GB statutory: 隔离位置 (7.1.2) / 抽出位置 (2.5); audit_blacklist.md |
| mccb | 漏电断路器 | Circuit-breaker incorporating residual current protection (CBR) | CBR | IEC 60947-2:2024 Annex B / GB/T 14048.2—2020 附录 B; audit_blacklist.md |
| mccb | 分励线圈 | Shunt release |  | IEC 60947-2:2024 Cl. 5.7.1, 8.2.1.2.3 / GB/T 14048.2—2020 Cl. 4.7.1, 7.2.1.2.3; legacy ZH alias |
| mccb | 欠压脱扣器 | Undervoltage release |  | IEC 60947-2:2024 Cl. 5.7.1, 8.2.1.2.2 / GB/T 14048.2—2020 Cl. 4.7.1, 7.2.1.2.2; legacy ZH alias |
| mccb | 热磁式过电流脱扣器 | Thermal-magnetic overcurrent release (TM) | TM | GB/T 14048.2—2020 Cl. 7.1.6 b), 8.3.3.2.3 b) (statutory: 热磁脱扣器); legacy ZH alias |
| mccb | 板后接线 | Rear connection |  | mccb.md §3; audit_blacklist.md |
| common | 闭合电磁铁 | Closing release |  | IEC 60947-2:2024 Cl. 3.19 / GB/T 14048.2—2020 Cl. 2.23; legacy ZH alias |
| common | 合闸电磁铁 | Closing release |  | IEC 60947-2:2024 Cl. 3.19 / GB/T 14048.2—2020 Cl. 2.23; legacy ZH alias |
| common | 合闸线圈 | Closing release |  | IEC 60947-2:2024 Cl. 3.19 / GB/T 14048.2—2020 Cl. 2.23; legacy ZH alias |
| common | 抽出式断路器 | withdrawable circuit-breaker |  | IEC 60947-2:2024 Cl. 3.5; GB statutory: 抽屉式断路器 |
| common | 塑壳断路器 | moulded-case circuit-breaker |  | GB/T 14048.2—2020 Cl. 2.6; GB statutory: 塑料外壳式断路器 |
| common | 万能式断路器 | air circuit-breaker |  | GB/T 14048.2—2020 Cl. 2.7, 3.3 |
| common | 功率损耗 | power loss |  | IEC 60947-2:2024 Annex G; GB statutory: 功耗 |
| common | 合闸涌流脱扣器 | making-current release |  | IEC 60947-2:2024 Cl. 3.6; GB statutory: 接通电流脱扣器 |
| common | 结构差异 | construction break |  | IEC 60947-2:2024 Cl. 3.1.2; GB statutory: 结构段 |
| common | 电寿命 | electrical endurance |  | IEC 60947-2:2024 Annex M/R; Cl. 8.2.4.2 operational performance capability with current |
| common | 安装调试 | installation and commissioning |  | audit_blacklist.md |
| common | 注意事项 | operating precautions |  | audit_blacklist.md |
| common | 订货须知 | ordering information |  | audit_blacklist.md |
| common | 误动作 | unwanted tripping |  | IEC 60947-2:2024 B.7.2.8 (unintentional tripping F.3.2; industry: false tripping) |
| common | 未注公差 | unspecified linear tolerance |  | audit_blacklist.md |
| common | 安装面 | mounting surface |  | General engineering legacy ZH alias |
| common | 剩余电流保护 | Residual current protection |  | IEC 60947-2:2024 Annex B, M / GB/T 14048.2—2020 附录 B, M |
| common | 临界直流负载电流 | Critical DC load current |  | IEC 60947-2:2024 Cl. 9.3.10 / GB/T 14048.2—2020 Cl. 8.3.9 |
