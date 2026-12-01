# Legacy Decoding & Substantive Mistranslation Blacklist (`audit_blacklist.md`)

> **Single Source of Truth**: Loaded on demand for `EN` audits / `EN→ZH` statutory redlines and parsed directly at runtime by [lint_text.py](../scripts/lint_text.py) (zero hardcoded duplicate tables in Python).

## 1. Substantive IEC & Anti-Chinglish Blacklist (Common)

<!-- AUTO:BEGIN blacklist/common -->
| Forbidden EN Pattern (comma/slash-separated) | Defect Category | Canonical Replacement |
| :--- | :--- | :--- |
| shunting release, shunt opening release, excitation release | Substantive IEC mistranslation | Shunt release (SHT) |
| lack voltage | Literal Chinglish | Undervoltage release (UVT) |
| ten thousand times | Chinglish numeric unit | Plain integer operating cycles (mechanical endurance / electrical endurance) |
| installation and debugging | Chinglish engineering phrase | installation and commissioning |
| matters need attention | Chinglish heading | operating precautions |
| wrong action, error work | Chinglish fault term | unwanted tripping (B.7.2.8) / unintentional tripping (F.3.2) (industry: false tripping) |
| no tolerance specified | Chinglish drawing note | unspecified linear tolerance |
| use class, use classes | Conflated IEC category (Cl. 4.1 vs L.4.1) | selectivity category / utilization category (L.4.1) |
| drawer type, drawer box, drawer seat, drawer cradle, drawer base | Chinglish / legacy manual noun | Withdrawable / Withdrawable cradle (draw-out cradle per Fig. J.1 Note) |
<!-- AUTO:END blacklist/common -->

> **Advisory (Preferred Term — Not Flagged as Error)**:
> - `shunt trip` appears 5× descriptively in `IEC 60947-2:2024` (`N.1.2`, `N.2.1.3 b)`, `N.3.1`, `R.8.3`). Prefer **`Shunt release (SHT)`** for CHINT catalogue consistency, without flagging `shunt trip` as Chinglish.
> - `ordering instruction(s)` is valid international English (`ordering information` is preferred).
> - Bare `drawer` (e.g. cabinet drawer) is exempted unless paired with `type` / `box` / `seat` / `cradle` / `base`.

## 2. Competitor Accessory Codes (Common & ACB)

<!-- AUTO:BEGIN blacklist/competitor -->
| Scope | Forbidden Code Token | Replacement |
| :--- | :--- | :--- |
| common | MX | SHT (Shunt release) |
| common | MN (skip torque MN·m / MN m) | UVT (Undervoltage release) |
| common | SDE | AL (Alarm switch) |
| common | (OF) | (AX) (Auxiliary contact) |
| common | (YO) | (SHT) (Shunt release) |
| acb | XF | CEM (Closing release) |
| acb | (PF), PF contact | SPC (Ready-to-close contact) |
| acb | MCH | MOD (Motor-operator) |
| acb | KLC | KL (Key lock) |
<!-- AUTO:END blacklist/competitor -->

## 3. `GB/T 14048.2—2020` Statutory Chinese Redlines (`EN→ZH` / `--mode zh`)

<!-- AUTO:BEGIN blacklist/zh -->
| Rule Type | Forbidden ZH Regex | Canonical GB/T 14048.2—2020 Replacement |
| :--- | :--- | :--- |
| STD_CONCEPT_ERROR | `相间对中性线` | 相-中性线 (IEC 60947-2:2024 Cl. 5.3.6.2.3) |
| STD_CONCEPT_ERROR | `(?<![单两二三四多])极极限` | 单极极限 |
| STD_CONCEPT_ERROR | `隔离开关断路器` | 隔离开关 (IEC 60947-3 / GB/T 14048.3) |
| STD_CONCEPT_ERROR | `使用类别\s*[AB](?![A-Za-z0-9\-])` | 选择性类别 A / B (GB/T 14048.2—2020 Cl. 3.1 / 4.4；使用类别 AC-22 属 L.4.1 合法项) |
| STD_CONCEPT_ERROR | `抽出式断路器` | 抽屉式断路器 (GB/T 14048.2—2020 Cl. 2.5 / 3.7) |
| STD_CONCEPT_ERROR | `结构差异` | 结构段 (GB/T 14048.2—2020 Cl. 2.1.2 / 7.1.6) |
| STD_CONCEPT_ERROR | `合闸涌流脱扣器` | 接通电流脱扣器 (GB/T 14048.2—2020 Cl. 2.10) |
| GB_STATUTORY_ZH | `闭合电磁铁\|合闸电磁铁\|释能电磁铁` | 闭合脱扣器 (GB/T 14048.2—2020 Cl. 2.23) |
| GB_STATUTORY_ZH | `万能式断路器` | 空气断路器（分类：万能式） (GB/T 14048.2—2020 Cl. 2.7 / 3.3) |
| GB_STATUTORY_ZH | `(?<!塑料外壳式)塑壳断路器` | 塑料外壳式断路器 (GB/T 14048.2—2020 Cl. 2.6 / 3.3) |
| GB_STATUTORY_ZH | `功率损耗` | 功耗 (GB/T 14048.2—2020 附录 G) |
| GB_STATUTORY_ZH | `(?<![\"“])分离位置\|“分离”\s*位置` | 隔离位置 (GB/T 14048.2—2020 Cl. 7.1.2；Cl. 2.5 称抽出位置) |
| GB_STATUTORY_ZH | `\bInm\b` | 壳架等级（GB/T 14048.2—2020 Cl. 2.1.1 / IEC 3.1.1 未定义 Inm 符号） |
| GB_STATUTORY_ZH | `漏电保护` | 剩余电流保护 (GB/T 14048.2—2020 附录 B/R) |
| GB_STATUTORY_ZH | `漏电互感器` | 电流传感器（GB/T 14048.2—2020 附录 B/M；产品扩展可用「剩余电流互感器」） |
<!-- AUTO:END blacklist/zh -->

## 4. ACB Substantive Blacklist

<!-- AUTO:BEGIN blacklist/acb -->
| Forbidden EN Pattern | Defect Category | Canonical Replacement |
| :--- | :--- | :--- |
| closed electromagnet, close electromagnet, closing electromagnet, closing magnet | Raw ERP/legacy manual grammar error | Closing release (CEM) (Cl. 3.19) |
| earch current transformer | Raw ERP typo in local SKU sheet | Earth current transformer (ECT) |
| interphased, inter phased, phase space plate | Raw ERP Chinglish & non-word interphased | Withdrawable / Fixed interphase barrier (DD / FD) |
| under voltage delay release-zero | Raw ERP literal string | Loss-of-voltage time-delay release (UVTZ) |
| closing preparation contact | Raw ERP literal translation | Ready-to-close contact (SPC) |
| separation position, connection position | Legacy manual non-IEC position names | Disconnected position (Cl. 8.1.2) / Connected position (Industry) |
| hole opener | Legacy Chinglish | panel hole saw |
| face mask (skip PPE / arc-flash context) | Legacy Chinglish | Door escutcheon |
| storage hole | Legacy Chinglish | Racking handle storage slot |
| body key lock | Legacy Chinglish | Key lock (KL) |
| refuses to open | Legacy manual Chinglish syntax | does not trip / cannot be opened |
| is forbidden to open | Legacy manual Chinglish syntax | cannot be opened |
| irrelevant to | Legacy manual Chinglish syntax | independent of |
| pulse energization working mode | Legacy manual Chinglish syntax | operate on a pulse-energization duty |
| universal circuit-breaker, universal circuit breaker, lvpcb | Literal Chinglish / non-IEC acronym | Air circuit-breaker (ACB) |
| intelligent air circuit-breaker, intelligent air circuit breaker | Non-standard alias | Air circuit-breaker with electronic trip unit |
<!-- AUTO:END blacklist/acb -->

## 5. MCCB Substantive Blacklist

<!-- AUTO:BEGIN blacklist/mccb -->
| Forbidden EN Pattern | Defect Category | Canonical Replacement |
| :--- | :--- | :--- |
| plastic shell breaker, plastic case breaker | Literal Chinglish | Moulded-case circuit-breaker (MCCB) |
| leakage plastic shell, earth leakage breaker, elcb | Chinglish / obsolete acronym | Circuit-breaker incorporating residual current protection (CBR) (Annex B) |
| motor circuit protector | North American UL 489 term | Instantaneous trip circuit-breaker (ICB) (Annex O) |
| non-automatic breaker | Vague literal | CBI (Annex L) / switch-disconnector (IEC 60947-3) |
| double breaking point | Literal Chinglish | Rotary double-break contact system |
| back wiring | Literal Chinglish | Rear connection (HR / VR) |
| insert installation | Literal Chinglish | Plug-in base |
| rotate handle | Literal Chinglish | Rotary handle |
| wire cover | Literal Chinglish | Terminal shield |
| motor hand | Literal Chinglish | Motor-operator (MOD) |
| closing magnet | Literal Chinglish | Closing release |
<!-- AUTO:END blacklist/mccb -->

> **Technical Contradictions (Checked Mechanically + Semantically)**:
> - Claiming `Type F` or `Type B+` compliance under `IEC 60947-2` without citing `IEC 62423` / `VDE 0664-400` (`B.3.4` covers `Type AC / A / B` only).
> - `Category A` combined with `Isd` / `tsd` short-time delay without declared $I_{cw}$ (`IEC 5.4 / GB 4.4`: requires declared $I_{cw}$ verified by Test Sequence IV, or `Selectivity category B` + Table 2 $I_{cw}$).

## 6. Legacy Chinese Alias Mapping (ZH→EN Lookup SSOT)

| Scope | Legacy Chinese Term | Canonical IEC English | Code | Basis |
| :--- | :--- | :--- | :--- | :--- |
| acb | 闭合电磁铁 | Closing release (CEM) | CEM | IEC 60947-2:2024 Cl. 3.19 / GB/T 14048.2—2020 Cl. 2.23; legacy ZH alias |
| acb | 合闸电磁铁 | Closing release (CEM) | CEM | IEC 60947-2:2024 Cl. 3.19 / GB/T 14048.2—2020 Cl. 2.23; legacy ZH alias |
| acb | 合闸线圈 | Closing release (CEM) | CEM | IEC 60947-2:2024 Cl. 3.19 / GB/T 14048.2—2020 Cl. 2.23; legacy ZH alias |
| acb | 分励线圈 | Shunt release (SHT) | SHT | IEC 60947-2:2024 Cl. 5.7.1, 8.2.1.2.3 / GB/T 14048.2—2020 Cl. 4.7.1, 7.2.1.2.3; legacy ZH alias |
| acb | 欠压脱扣器 | Undervoltage release (UVT) | UVT | IEC 60947-2:2024 Cl. 5.7.1, 8.2.1.2.2 / GB/T 14048.2—2020 Cl. 4.7.1, 7.2.1.2.2; legacy ZH alias |
| acb | 开孔器 | panel hole saw |  | audit_blacklist.md; legacy ZH alias |
| acb | 飞弧距离 | Arcing distance |  | Industry term (ref. IEC 60947-2:2024 Table 4 item 3.7 / GB/T 14048.2—2020 表 13 3.7); acb.md §3.1 |
| acb | 抽屉盒 | Withdrawable cradle |  | IEC Fig. J.1 Note (draw-out cradle); Cl. 3.5 defines withdrawable circuit-breaker; audit_blacklist.md |
| acb | 分离位置 | Disconnected position |  | IEC 60947-2:2024 Cl. 8.1.2; GB statutory: 隔离位置 (7.1.2) / 抽出位置 (2.5); audit_blacklist.md |
| acb | 连接位置 | Connected position |  | Industry term (IEC 8.1.2 only defines disconnected position); audit_blacklist.md |
| mccb | 漏电断路器 | Circuit-breaker incorporating residual current protection (CBR) | CBR | IEC 60947-2:2024 Annex B / GB/T 14048.2—2020 附录 B; audit_blacklist.md |
| mccb | 分励线圈 | Shunt release (SHT) | SHT | IEC 60947-2:2024 Cl. 5.7.1, 8.2.1.2.3 / GB/T 14048.2—2020 Cl. 4.7.1, 7.2.1.2.3; legacy ZH alias |
| mccb | 欠压脱扣器 | Undervoltage release (UVT) | UVT | IEC 60947-2:2024 Cl. 5.7.1, 8.2.1.2.2 / GB/T 14048.2—2020 Cl. 4.7.1, 7.2.1.2.2; legacy ZH alias |
| mccb | 热磁式过电流脱扣器 | Thermal-magnetic overcurrent release (TM) | TM | GB/T 14048.2—2020 Cl. 7.1.6 b), 8.3.3.2.3 b) (statutory: 热磁脱扣器); legacy ZH alias |
| mccb | 板后接线 | Rear connection (HR / VR) | HR / VR | mccb.md §3; audit_blacklist.md |
| common | 闭合电磁铁 | Closing release |  | IEC 60947-2:2024 Cl. 3.19 / GB/T 14048.2—2020 Cl. 2.23; legacy ZH alias |
| common | 合闸电磁铁 | Closing release |  | IEC 60947-2:2024 Cl. 3.19 / GB/T 14048.2—2020 Cl. 2.23; legacy ZH alias |
| common | 合闸线圈 | Closing release |  | IEC 60947-2:2024 Cl. 3.19 / GB/T 14048.2—2020 Cl. 2.23; legacy ZH alias |
| common | 抽出式断路器 | withdrawable circuit-breaker |  | IEC 60947-2:2024 Cl. 3.5; GB statutory: 抽屉式断路器 |
| common | 塑壳断路器 | moulded-case circuit-breaker |  | GB/T 14048.2—2020 Cl. 2.6; GB statutory: 塑料外壳式断路器 |
| common | 万能式断路器 | air circuit-breaker |  | GB/T 14048.2—2020 Cl. 2.7, 3.3 |
| common | 功率损耗 | power loss |  | IEC 60947-2:2024 Annex G; GB statutory: 功耗 |
| common | 合闸涌流脱扣器 | making-current release |  | IEC 60947-2:2024 Cl. 3.6; GB statutory: 接通电流脱扣器 |
| common | 结构差异 | construction break |  | IEC 60947-2:2024 Cl. 3.1.2; GB statutory: 结构段 |
| common | 机械寿命 | mechanical endurance |  | IEC 60947-2:2024 Annex M/R; Cl. 8.2.4.2 operational performance capability without current |
| common | 电寿命 | electrical endurance |  | IEC 60947-2:2024 Annex M/R; Cl. 8.2.4.2 operational performance capability with current |
| common | 电气寿命 | electrical endurance |  | IEC 60947-2:2024 Annex M/R; Cl. 8.2.4.2 operational performance capability with current |
| common | 安装调试 | installation and commissioning |  | audit_blacklist.md |
| common | 注意事项 | operating precautions |  | audit_blacklist.md |
| common | 订货须知 | ordering information |  | audit_blacklist.md |
| common | 误动作 | unwanted tripping |  | IEC 60947-2:2024 B.7.2.8 (unintentional tripping F.3.2; industry: false tripping) |
| common | 未注公差 | unspecified linear tolerance |  | audit_blacklist.md |
| common | 安装面 | mounting surface |  | General engineering legacy ZH alias |
| common | 剩余电流保护 | Residual current protection |  | IEC 60947-2:2024 Annex B, M / GB/T 14048.2—2020 附录 B, M |
| common | 临界直流负载电流 | Critical DC load current |  | IEC 60947-2:2024 Cl. 9.3.10 / GB/T 14048.2—2020 Cl. 8.3.9 |
