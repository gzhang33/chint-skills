# IEC 60947-2:2024 ⟷ GB/T 14048.2—2020 Dual-Standard Authoritative Reference

> **Pointers**: Load alongside `SKILL.md`. For full edition clause shifts, test recipes (`8.3.9`), and official standard print errata, see [edition_divergences_and_errata.md](edition_divergences_and_errata.md).

---

## 1. Core Terms & Definitions (`IEC 2024 Cl. 3.1–3.19` ⟷ `GB/T 2020 Cl. 2.1–2.23`)

> **Clause Alignment**: `IEC 60947-2:2024` inserted `Cl. 2` (`Normative references`), shifting `GB 2.x–8.x` to `IEC 3.x–9.x`; non-linear subclause shifts (`IEC Cl. 4` omits `GB 3.2/3.3/3.5`) also apply. Cite `IEC 2024` clauses in English and `GB/T 2020` clauses in Chinese.

<!-- AUTO:BEGIN standard/§1 -->
| IEC 2024 / GB/T 2020 | ✅ Statutory Chinese (`GB/T 14048.2—2020`) | ✅ Unique Canonical IEC English (`IEC 60947-2:2024`) | Symbol / Standard Note |
| :--- | :--- | :--- | :--- |
| IEC 3.1 / GB 2.1 | 断路器 | circuit-breaker | Always hyphenated. |
| IEC 3.1.1 / GB 2.1.1 | 壳架等级 | frame size | Expressed in `A`. Neither standard defines `Inm`. |
| IEC 3.1.2, 8.1.6 / GB 2.1.2, 7.1.6; UL 489 Cl. 26.1.6 | 结构段 | construction break | Construction differences within a `frame size`. |
| IEC 3.2, 5.8 / GB 2.2, 4.8 | 带熔断器的断路器 | integrally fused circuit-breaker | Series fuse per line pole (`IEC 8.2.7` Seq V `9.3.8` / `GB 7.2.8` Seq V `8.3.7`). |
| IEC 3.3 / GB 2.3 | 限流断路器 | current-limiting circuit-breaker | Limits **`let-through current`** / `cut-off current` (`Fig. K.2–K.3`) & $I^2t$ (`Fig. K.4–K.5`). |
| IEC 3.4, 4.4 / GB 2.4, 3.7; UL 489 Cl. 6.4.2.7, 6.4.2.9 | 插入式断路器 | plug-in circuit-breaker | Removable via plug-in contacts. |
| IEC 3.5, 4.4, 8.1.2 / GB 2.5, 3.7, 7.1.2 | 抽屉式断路器 | withdrawable circuit-breaker | Isolating distance in `disconnected position` (`GB 7.1.2` `隔离位置`; `GB 2.5` `抽出位置`). |
| Industry / GB 2.6, 3.3 | 塑料外壳式断路器 | Moulded-case circuit-breaker | Statutory CB design classification in `GB 3.3` (`塑料外壳式` → `塑料外壳式断路器`). |
| IEC 3.6 / GB 2.10 | 接通电流脱扣器 | making-current release | *Industry* abbr. `MCR`; inoperative once closed. |
| IEC 3.7 / GB 2.11 | 短路脱扣器 | short-circuit release | Overcurrent release for short-circuit protection. |
| IEC 3.8 / GB 2.12 | 短延时短路脱扣器 | short-time delay short-circuit release | Operates after intentional short-time delay ($t_{sd}$). |
| IEC 3.9, Table 4 (4.4) / GB 2.13, 表 13 (4.4); IEC 3.9 / GB 2.13; IEC 3.9 / GB 2.13 | 报警开关 | Alarm switch | Operates **only** upon circuit-breaker tripping. |
| IEC 3.10 / GB 2.14 | 带防止闭合的闭锁装置的断路器 | circuit-breaker with lock-out device preventing closing | `lock-out` always hyphenated. |
| IEC 3.12 / GB 2.16 | 断开时间 | opening time | `tripping time` noted in Note 2. |
| IEC 3.13 / GB 2.18; UL 489 Cl. 46.6 | 断路器的 I²t 特性 | I²t characteristic of a circuit-breaker | Curve vs prospective RMS current (`Fig. K.4–K.5`). |
| IEC 3.14 / GB 2.19 | 复位时间 | resetting time | Time after tripping until reclosing capability resumes. |
| IEC 3.15 / GB 2.20 | 额定瞬时短路电流整定值 | instantaneous short-circuit current setting | Symbol **$I_i$** (`{{Ii_setting: ×In}}` or `A`; `GB 2.20` retains `额定`). |
| IEC 3.16 / GB 2.21 | 过载电流整定值 | overload current setting | Symbol **$I_r$** (`{{Ir_setting: ×In}}` or `A`; equals $I_n$ if non-adjustable). |
| IEC 3.17 / GB 表 K.1 | 短时动作电流 | short-time pick-up current setting | Symbol **$I_{sd}$** (`{{Isd_setting: ×Ir}}`; `GB 图 K.1`: `ST——短延时`). |
| IEC 60947-3 / GB/T 14048.3 | 隔离开关 | switch-disconnector | Distinct from `Annex L` `CBI`. |
| IEC 1, Table 4 (1.2), 8.1.3, 8.2.6 / GB 1.1, 表 13 (1.2), 7.1.3, 7.2.7 | 适合隔离 | suitable for isolation | Ed. 6.0 makes isolation suitability mandatory (`Cl. 1`); symbol `IEC 60617-S00287 + S00220`. |
| IEC 8.1.3, 9.3.4.3, 9.3.4.6.3 / GB 7.1.3 | 脱扣位置 | tripped position | Ed. 6.0 dielectric & leakage current test position (`≤ 0.5 mA` at `1.1 Ue`). |
| IEC Table 4 (3.12, 3.14) / GB 表 13 (3.12) | 电流降容 | current derating | Temperature/altitude/enclosure derating curves (`Table 4 (3.12, 3.14)`). |
| IEC 8.2.1.2.1 / GB 7.2.1.2.1 | 自由脱扣 | trip-free | Operating mechanism trips regardless of manual closing force (`Cl. 8.2.1.2.1`). |
| IEC 8.2.3.8 / — | 保护分隔电路 | circuits with protective separation | Ed. 6.0 addition; references `IEC 60947-1:2020 Annex N`. |
| IEC 8.1.4 / GB 7.1.4 | 电气间隙与爬电距离 | clearances and creepage distances | Minimum insulation clearances per `Table 4` / `IEC 60947-1:2020`. |
| IEC 8.1.7, Table 4 (2.20) / GB 7.1.7, 表 13 (2.17) | 中性极 | neutral pole | Includes unprotected neutral & identified neutral (`1.2×` overload test). |
| IEC Table 4 (2.6), H.5 / GB 表 13 (2.6), H.5 | 不适用于 IT 系统 | not suitable for use in IT systems | Marking required when IT suitability fails (`H.5`). |
| IEC 8.2.1.2.4 a), 9.3.6.1 Note / GB 7.2.1.2.4 a), 8.3.5.1 注 | 瞬时超越脱扣器 | instantaneous override | Non-adjustable self-protection trip overriding intentional short-time delay. |
| IEC Table 4 (2.19) / GB 表 13 (2.16) | 电源端和负载端 | line and load terminals | Marking if not bidirectional (`9.3.3.1`, `Table 15`: `forward connections` / `connections reversed`). |
| IEC Table 4 (3.11) / GB 表 13 (3.11) | 拧紧力矩 | tightening torque | Manufacturer-specified terminal screw/bolt torque (`Table 4 (3.11)`). |
| IEC 8.1.2 / GB 7.1.2, 2.5 | 隔离位置 | disconnected position | Isolating distance verified in `disconnected position` (`GB 2.5` `抽出位置`). |
| IEC 7 (60947-1 Cl. 7) / GB 6; UL 489 Cl. 6.6.2.3 | 污染等级 | pollution degree | Default `pollution degree 3` (`污染等级 3`) unless stated otherwise. |
| IEC 5.7.3, 8.2.1.2.4 / GB 4.7.3, 7.2.1.2.4 | 基准温度 | reference temperature | `+30 °C ± 2 °C` for ambient-sensitive thermal overload releases. |
| IEC 4.3 / GB 3.6 | 需要维修 | maintainable |  |
| IEC 4.3 / GB 3.6 | 不需要维修 | non-maintainable |  |
| IEC 5.3, 8.2.2.3 / GB 4.3, 7.2.2.3; UL 489 Cl. 2.64, L1 | 主电路 | main circuit |  |
| IEC 5.5, 8.2.2.4 / GB 4.5, 7.2.2.4; UL 1066 Cl. 15, 23.5 / UL 489 Cl. 101.5.10 | 控制电路 | control circuit |  |
| IEC 5.7.4 / GB 4.7.4; UL 489 Cl. L6.4, 32.3.5 | 时间-电流特性曲线 | time-current characteristic |  |
| IEC 6.2, Table 4 (1.3), Table K.1 / GB 5.2, 表 13 (1.3), 表 K.1; UL 489 Cl. 2.85, 17.4 / UL 1066 Cl. B6.1.1 | 断路器闭合位置 | circuit-breaker, closed position |  |
| IEC 6.2, Table 4 (1.3), Table K.1 / GB 5.2, 表 13 (1.3), 表 K.1; UL 489 Cl. 2.26, 47.1.18 / UL 1066 Cl. B8.1 | 断路器断开位置 | circuit-breaker, open position |  |
| IEC 5.3.2.1, Table K.1 / GB 4.3.2.1, 表 K.1 | 适合于相接地系统 | suitability for phase-earthed systems |  |
| IEC 6.2, Table 4 (2.21), Table K.1 / GB 5.2, 表 13 (2.18), 表 K.1; UL 489 Cl. 100, 101.6.1 | 保护接地端子 | protective earth terminal |  |
| IEC 6.2, Table 4 (2.18) / GB 5.2, 表 13 (2.15) | 接线端子标志 | terminals identification |  |
| IEC 6.3 / GB 5.3 | 停运和拆除 | decommissioning and dismantling |  |
| IEC 3.3 Note 2, Fig. K.2–K.3 / GB 2.3 注2, 表 K.1, 图 K.2–K.3; UL 489 Cl. 2.84, 38.2.3, 109.12 | 截断电流 | cut-off current |  |
| IEC 3.3, 3.13, 5.3.6.1 / GB 2.3, 2.18, 4.3.6.1; UL 489 Cl. 2.65 | 预期电流 | prospective current |  |
| IEC 5.7.3, 8.2.2.2 / GB 6, 7.2.2.2; UL 489 Cl. 2.7 / UL 1066 Cl. B3.1 | 周围空气温度 | ambient air temperature |  |
| IEC 1, 8.1.2, 8.1.6 / GB 2.16, 7.1.2, 8.3.3.10; UL 489 Cl. 2.47 | 主触头 | main contacts |  |
| IEC 3.12 / GB 2.16; UL 489 Cl. 81.8 | 弧触头 | arcing contacts |  |
| IEC 3.5, 8.1.2 / GB 2.5, 7.1.2 | 隔离距离 | isolating distance |  |
| IEC 9.3.4.10, Table 4 (1.3) / GB 8.3.3.10, 表 13 (1.3); UL 489 Cl. 115 | 主触头位置指示 | indication of main contact position |  |
| IEC 8.2.2.1, Table 6 / GB 7.2.2.1, 表 7; UL 489 Cl. 26.4.1.5, Table 26.6 / UL 1066 Cl. 17.7, B3.1 | 温升极限 | temperature-rise limits |  |
| IEC 8.2.3, 9.3.4.3 / GB 7.2.3, 8.3.3.3 | 介电性能 | dielectric properties |  |
| IEC 8.2.4.1, 9.3.4.5 / GB 7.2.4.1, 8.3.3.5; UL 489 Cl. 26.3 | 过载性能 | overload performance |  |
| IEC 8.2.4.2, 9.3.4.4 / GB 7.2.4.2, 8.3.3.4; UL 489 Cl. 2.29, 26.5 / UL 1066 Cl. B2 | 操作性能能力 | operational performance capability |  |
| IEC 8.2.4.2, Table 7 / GB 7.2.4.2, 表 8; UL 1066 Cl. B2.1, Table B2.1 | 操作循环 | operating cycle |  |
| IEC 9.3.4.3, 9.3.4.6.5 / GB 7.2.7, 8.3.3.6 | 泄漏电流 | leakage current |  |
| IEC 9.1.2, 9.3 / GB 8.1.2, 8.3 | 型式试验 | type tests |  |
| IEC 9.1.3, 9.4 / GB 8.1.3, 8.4 | 常规试验 | routine tests |  |
| IEC 9.1.4, 9.5 / GB 8.1, 8.5 | 特殊试验 | special tests |  |
| IEC Annex M/R; 8.2.4.2 / GB 附录 M/R; 7.2.4.2 | 机械寿命 | mechanical endurance |  |
| IEC Annex M/R; 8.2.4.2 / GB 附录 M/R; 7.2.4.2 | 电气寿命 | electrical endurance |  |
| IEC 8.2.1.2.4, Table 5 / GB 7.2.1.2.4, 表 6 | 约定不脱扣电流 | conventional non-tripping current |  |
| IEC 8.2.1.2.4, Table 5 / GB 7.2.1.2.4, 表 6 | 约定脱扣电流 | conventional tripping current |  |
| IEC Table K.1 / GB 表 K.1 | 过载脱扣时间 | corresponding tripping time |  |
| IEC Table K.1 / GB 表 K.1 | 短延时脱扣时间 | corresponding intentional time-delay |  |
| IEC Table K.1 / GB 表 K.1 | 瞬时最大脱扣时间 | maximum corresponding tripping time |  |
| IEC Table K.1 / GB 表 K.1 | 接地故障脱扣时间 | corresponding tripping time |  |
| IEC Table 4 (3.8), J.1 / GB 表 13 (3.8), J.1; UL 489 Cl. M1 | 环境 A | Environment A |  |
| IEC Table 4 (3.8), J.1 / GB 表 13 (3.8), J.1; UL 489 Cl. M1 | 环境 B | Environment B |  |
| IEC 4.4 / GB 3.7 | 固定式断路器 | fixed circuit-breaker |  |
| IEC 5.7, 8.1.6, 9.3.6.2, Annex F / GB 7.1.6, 8.3.5.2, 附录 F | 电子脱扣器 | Electronic trip unit | `ETU` abbreviation retained in `缩写/符号`. |
| IEC 3.11 / GB 2.15 | 短路分断能力 | short-circuit breaking capacity | Generic short-circuit breaking capability (excl. conditional/ultimate suffixes). |
| Industry / GB 2.7, 3.3 | 空气断路器 | Air circuit-breaker | `GB 2.7` defines `空气断路器`; `GB 3.3` classifies type as `万能式`. |
<!-- AUTO:END standard/§1 -->

### 1.5 Generative Composition Templates & Statutory Exceptions

> Translate in-domain combinatorial variants productively using parallel `{v1|v2|...}` slots below (matching `idx` across ZH and EN), while locking statutory exceptions verbatim.

<!-- AUTO:BEGIN standard/templates -->
| IEC 2024 / GB/T 2020 | ✅ Statutory Chinese Template | ✅ Unique Canonical IEC English Template | Expansion Notes |
| :--- | :--- | :--- | :--- |
| IEC 9.3.4–9.3.8, Table 10 / GB 8.3.3–8.3.7, 表 9 | 试验程序{Ⅰ\|Ⅱ\|Ⅲ\|Ⅳ\|Ⅴ} | Test sequence {I\|II\|III\|IV\|V} | Parallel slot `Ⅰ..Ⅴ` → `I..V` (`综合试验程序` / VI stays separate) |
| IEC B.3.4, B.4.4, M.4.2.2, Table K.1 / GB B.3.4, B.4.4, M.4.2.2, 表 K.1 | {AC\|A\|B} 型 CBR 和 MRCD | CBRs and MRCDs of type {AC\|A\|B} | Covers IEC 60947-2 CBR/MRCD types `AC`, `A`, `B` only (no Type F/B+) |
| IEC 4.1, 5.4 / GB 3.1, 4.4 | 选择性类别 {A\|B} | Selectivity category {A\|B} | Lowercased mid-sentence as `selectivity category A/B` |
| IEC L.3, L.5 / GB L.3, L.5 | CBI {W\|X\|Y} 级 | CBI class {W\|X\|Y} | Exception: `适合隔离—CBI` locks to classes X and Y only (`W` excluded) |
| IEC 5.2, 9.3.2.4, 9.3.3.6.4.3 / GB 4.2, 8.3.2.6.4.3; UL 489 Cl. 22, 42.1 | {单\|二\|三\|四}极断路器 | {single\|two\|three\|four}-pole circuit-breaker | Exception: `单极短路分断能力（相接地系统）` uses `individual pole` |
| IEC Cl. 4 (removed; Ed. 5.1 Cl. 3.2) / GB 3.2 | {空气\|真空\|气体}中分断 | {air-break\|vacuum\|gas} | Arc-extinction medium descriptor (`GB 3.2`) |
| IEC 5.3.5 / GB 4.3.5 | {八小时\|不间断}工作制 | {eight-hour\|uninterrupted} duty | Subtypes of `Rated duty` (`额定工作制`) |
<!-- AUTO:END standard/templates -->

- **Statutory Exception Lock**: `适合隔离—CBI` **always** translates as `isolation suitability – CBI classes X and Y` (never expand to Class W per `IEC L.5`); `单极短路分断能力（相接地系统）` uses `individual pole short-circuit breaking capacity (phase-earthed systems)`; `IEC 60947-2` `CBR`/`MRCD` type slot covers **`{AC|A|B}` only** (never invent `Type F` or `Type B+`).

---

## 2. Classification, Ratings & Releases (`IEC Cl. 4–5` ⟷ `GB Cl. 3–4`)

### 2.1 Classification (`IEC Cl. 4.1–4.5` ⟷ `GB Cl. 3.1, 3.4, 3.6–3.8`)
- **Selectivity category (`IEC Cl. 4.1, 5.4` / `GB Cl. 3.1, 4.4`, `选择性类别`: `A 类` / `B 类`)**: **`selectivity category`** — **`Category A`** (lowercased mid-sentence as `selectivity category A`; no minimum $I_{cw}$ requirement per `IEC 5.4 / GB 4.4`; intentional short-time delay permitted if declared $I_{cw}$ passes Seq IV per `IEC 5.4, 9.3.7 / GB 4.4, 8.3.6`) or **`Category B`** (delay $\ge 0.05\text{ s}$, preferred `0.05 – 0.1 – 0.25 – 0.5 – 1 s`; min $I_{cw} = 12\,I_n$ or `5 kA` [whichever is the greater / 取较大者] for $I_n \le 2\,500\text{ A}$, `30 kA` for $I_n > 2\,500\text{ A}$ per `IEC 5.3.6.4, Table 2 / GB 4.3.6.4, 表 3`). Distinct from **`utilization category`** (`使用类别`: `AC-3`, `AC-15`, `AC-22`, `DC-13`).
- **Operating control (`IEC 4.2` / `GB 3.4`) & closing (`IEC 8.2.1.1` / `GB 7.2.1.1`)**: **`dependent manual operation`** (`有关人力操作`), **`independent manual operation`** (`无关人力操作`), **`dependent power operation`** (`有关动力操作`), **`independent power operation`** (`无关动力操作`), **`stored energy operation`** (`储能操作`); closing forms use `closing` / `闭合`.
- **Maintenance (`IEC 4.3` / `GB 3.6`)**: **`maintainable`** (`需要维修`) vs **`non-maintainable`** (`不需要维修`).
- **Installation (`IEC 4.4` / `GB 3.7`)**: **`fixed`** (`固定式`), **`plug-in`** (`插入式`), **`withdrawable`** (`抽屉式`).
- **Enclosure (`IEC 4.5` / `GB 3.8` 外壳防护等级)**: **`degree of protection`** (`{{IP_code}}`, `IEC 60947-1:2020 Cl. 8.1.12, Annex C` [indirectly `IEC 60529`] / `GB/T 14048.1—2012 Cl. 7.1.12`).

### 2.2 Main-Circuit, Control & Release Characteristics (`IEC 5.3–5.7` ⟷ `GB 4.3–4.7`)

<!-- AUTO:BEGIN standard/§2.2 -->
| Symbol | ✅ Statutory Chinese (`GB/T 14048.2—2020`) | ✅ Unique Canonical IEC English (`IEC 60947-2:2024`) | IEC 2024 / GB/T 2020 | Value Slot |
| :--- | :--- | :--- | :--- | :--- |
| Ue | 额定工作电压 | Rated operational voltage | `IEC 5.3.2.1` / `GB 4.3.2.1` | `{{Ue: V AC}}` / `{{Ue: V DC}}` |
| Ui | 额定绝缘电压 | Rated insulation voltage | `IEC 5.3.2.2` / `GB 4.3.2.2` | `{{Ui: V}}` |
| Uimp | 额定冲击耐受电压 | Rated impulse withstand voltage | `IEC 5.3.2.3` / `GB 4.3.2.3` | `{{Uimp: kV}}` |
| Ith | 约定自由空气发热电流 | Conventional free air thermal current | `IEC 5.3.3.1` / `GB 4.3.3.1` | `{{Ith: A}}` |
| Ithe | 约定封闭发热电流 | Conventional enclosed thermal current | `IEC 5.3.3.2` / `GB 4.3.3.2` | `{{Ithe: A}}` |
| In | 额定电流 | Rated current | `IEC 5.3.3.3` / `GB 4.3.3.3` ($= I_u = I_{th}$) | `{{In: A}}` |
| Icm | 额定短路接通能力 | Rated short-circuit making capacity | `IEC 5.3.6.1, 5.3.6.3` / `GB 4.3.6.1, 4.3.6.3` | `{{Icm: kA peak}}` ($\ge n \times I_{cu}$ AC; $\ge I_{cu}$ DC) |
| Icu | 额定极限短路分断能力 | Rated ultimate short-circuit breaking capacity | `IEC 5.3.6.2.2` / `GB 4.3.6.2.2` | `{{Icu: kA}}` |
| Ics | 额定运行短路分断能力 | Rated service short-circuit breaking capacity | `IEC 5.3.6.2.4` / `GB 4.3.6.2.3` ($\ge 25\%\,I_{cu}$) | `{{Ics: kA}}` (`{{Ics_ratio: % of Icu}}`) |
| Icw | 额定短时耐受电流 | Rated short-time withstand current | `IEC 5.3.6.4, Table 2` / `GB 4.3.6.4, 表 3` | `{{Icw: kA}}` for `{{Icw_duration: s}}` |
| Iu | 额定不间断电流 | rated uninterrupted current |  |  |
| cosφ | 功率因数 | power factor |  |  |
| L/R | 时间常数 | time constant |  |  |
| I²t | 允通能量 | let-through energy |  |  |
| fn | 额定频率 | Rated frequency | `IEC 5.3.4` / `GB 4.3.4` (*$f_n$ is Industry; 5.3.4 defines no symbol*) | `{{fn: Hz}}` |
| Duty | 额定工作制 | Rated duty | `IEC 5.3.5` / `GB 4.3.5` | `八小时工作制` / `不间断工作制` |
| Aux | 辅助电路 | Auxiliary circuits | `IEC 5.6` / `GB 4.6` (`IEC L.1` / `GB L.1`) | `{{aux_config}}` |
| Aux | 辅助开关 | Auxiliary switches | `IEC 5.6, 3.9` / `GB 4.6, 2.13` | `{{aux_config}}` |
| — | 分励脱扣器 | Shunt release | `IEC 5.7.1, 8.2.1.2.3` / `GB 4.7.1, 7.2.1.2.3` | `{{Uc: V}}` |
| — | 过电流脱扣器 | Overcurrent release | `IEC 5.7.1, 5.7.3` / `GB 4.7.1, 4.7.3` (thermal ref `+30 °C ± 2 °C`; electronic `-5 °C` to `+40 °C`) | `Ir / Isd / Ii / Ig` |
| — | 欠电压脱扣器 | Undervoltage release | `IEC 5.7.1, 8.2.1.2.2` / `GB 4.7.1, 7.2.1.2.2` | `{{Ue: V}}` |
| — | 闭合脱扣器 | Closing release | `IEC 3.19, 5.7.1` / `GB 2.23, 4.7.1` | `{{Uc: V}}` |
| — | 辅助触头 | Auxiliary contact | `IEC 5.6, Table 4 (4.4)` / `GB 4.6, 表 13 (4.4)` | Common NO/NC auxiliary contacts (`O/I` ON/OFF state) |
| — | 电动机操作机构 | Motor-operator | `IEC 4.2, Table 4 (4.1), Annex N` / `GB 3.4, 表 13 (4.1), 附录 N` | `{{Us: V}}` |
| Us | 额定控制电路电源电压 | Rated control circuit supply voltage | `IEC 5.5.1, Table 3, 5.7.2` (`U_s` via `IEC 60947-1:2020 Cl. 5.5.1`) / `GB 4.5.1, 表 5, 4.7.2` | `{{Us: V}}` (DC `24 – 48 – 110 – 125 – 220 – 250 V`; 1~ AC `24 – 48 – 110 – 127 – 220 – 230 V`) |
| Uc | 额定控制电路电压 | Rated control circuit voltage | `IEC 5.5.1, Table K.1` / `GB 4.5.1, 表 K.1` | `{{Uc: V}}` |
<!-- AUTO:END standard/§2.2 -->

> **`ground-fault` vs `earth fault`**: G-stage protection (`IEC 5.7.1, 8.2.1.2.4 c)`, `Table K.1`) uses **`ground-fault`** (`GB 表 K.1 / 图 K.1`: `接地故障电流整定值` / `GF 接地故障`). Earth fault current (`Annex B.2.1.1`) uses **`earth fault`** (`GB 附录 B.2.1.1`: `接地故障电流`).

---

## 3. Product Information, Conditions & Tests (`IEC Cl. 6–9` ⟷ `GB Cl. 5–8`)

- **Product Info (`IEC Cl. 6, Table 4` / `GB Cl. 5.2, 表 13`)**: Visible `1.1–1.3` (`O`/`I` [`GB` `○`/`│`], `1.2` suitability for isolation); body `2.1–2.21` (`GB`: `2.1–2.18`; incl. `2.2` `type designation or catalogue reference`, `2.6` `not suitable for IT systems`, `2.15` ground-fault, `2.19` `line and load terminals`, `2.20` `neutral pole terminals`, `2.21` `protective earth terminal`); literature/instructions `3.1–3.19` (`GB` `资料`: `3.1–3.12`; incl. `3.6` enclosure/ventilation, `3.7` earthed metal distance, `3.8` `environment A / B`, `3.9` `RMS sensing`, `3.11` `tightening torque`, `3.12/3.14` `current derating`, `3.15` pole series-connection diagram, `3.16` `CI-A / CI-B` ground-fault type); auxiliaries `4.1–4.4` (`motor-operators`, `no-voltage release`, `indirect overcurrent releases`, `auxiliary contacts`); `power loss` (`IEC 6.1` / `GB 5.1 功耗`); decommissioning & dismantling (`IEC 6.3` / `GB 5.3`).
- **Service Conditions (`IEC Cl. 7` / `GB Cl. 6`)**: Part 2 states **`pollution degree 3`** (`污染等级 3`) verbatim and inherits `-5 °C` to `+40 °C` (`24 h` avg $\le +35\,\text{°C}$) and altitude $\le 2\,000\text{ m}$ from `IEC 60947-1:2020 Cl. 7` / `GB/T 14048.1—2012 Cl. 6`; glow-wire (`IEC 8.1.1` / `GB 7.1.1`): `960 °C` / `850 °C`.
- **Withdrawable Positions (`IEC 8.1.2` / `GB 7.1.2`)**: Statutory **`disconnected position`** (`隔离位置`; `GB 2.5` `抽出位置`; `Fig. J.1 Note` calls cradle `draw-out cradle`); **`connected position`** and **`test position`** are *Industry* terms.
- **Calibration & Temperature-Rise (`IEC 8.2.1.2.4, Table 5–6` / `GB 7.2.1.2.4, 表 6–7`)**: Short-circuit releases (instantaneous $I_i$ & definite time-delay $I_{sd}$) `±20 %` (`8.2.1.2.4 a)`); **overload** instantaneous/definite time-delay `±10 %` (`8.2.1.2.4 b) 1)`); inverse-time **`conventional non-tripping current`** (`1.05`), **`conventional tripping current`** (`1.30`), **`conventional time`** (`2 h` / `1 h` for $I_n \le 63\text{ A}$); ground-fault `CI-A`/`CI-B` (`8.2.1.2.4 c)`, `IEC 60947-1:2020 Annex T`). Temperature-rise (`Table 6`): `Terminals for external connections` `80 K` (`70 K` in individual enclosures per `9.3.3.1 b)`), `Manual operating means` `25 K` (metallic) / `35 K` (non-metallic), `Parts intended to be touched but not hand-held` `40/50 K`, `Parts not to be touched` `50/60 K`.
- **Operational Performance (`IEC 8.2.4.2, Table 7` / `GB 7.2.4.2, 表 8`)**: Main-body Cl. 8.2.4.2 heading & `Cl. 9.3.4.4.3–4` ARE **`operational performance capability`** (`without/with current`); bullets shorten to `operational performance without/with current`. For overseas product datasheets, **`mechanical endurance`** / **`electrical endurance`** (`Annex M/R`) are standard catalogue labels, while test reports use `operational performance capability without/with current` & **`operating cycles`**. Minimums (`Table 7 / 表 8`): `8 500+1 500` ($\le 100\text{ A}$), `7 000+1 000` ($\le 315\text{ A}$), `4 000+1 000` ($\le 630\text{ A}$), `2 500+500` ($\le 2\,500\text{ A}$), `1 500+500` ($> 2\,500\text{ A}$) — *exempt: Annex P PV DC `Table P.3` with-current `300/200/200/100/100`*.
- **Tests & Ed. 6.0 Safety (`IEC Cl. 8–9` / `GB Cl. 7–8`)**: **`type tests`**, **`routine tests`**, **`special tests`**; **Seq I–VI (`9.3.4–9.3.9` / `8.3.3–8.3.8`)**, **Seq VII (`9.3.10` / `8.3.9`)** **`Critical DC load current`** (`4, 8, 16, 32, 63 A DC`; `GB 表 9` lists `8.3.9` without Roman numeral `Ⅶ`), **Seq VIII (`9.3.11`, *IEC 2024 only*)** $I_{cu1}$. Ed. 6.0 adds mandatory isolation (`Cl. 1`, `8.1.3`, `8.2.6`), AC voltage `> 1 000 V` up to `1 500 V AC` (`Cl. 1`, `8.2.3.2`), `protective separation` (`8.2.3.8`), tripped-position dielectric/leakage (`9.3.4.3`, `9.3.4.6.3`: `≤ 0.5 / 2 / 6 mA`), and general DC dielectric tests (`9.3.4.6.2`, `9.4.6`).

---

## 4. Coordination, Selectivity & Back-up Protection (`IEC Cl. 8.2.8, Annex A` ⟷ `GB Cl. 7.2.9, 附录 A`)

<!-- AUTO:BEGIN standard/§4 -->
| ✅ Statutory Chinese (`GB/T 14048.2—2020`) | ✅ Unique Canonical IEC English (`IEC 60947-2:2024`) | Symbol | IEC 2024 / GB/T 2020 | Technical Meaning |
| :--- | :--- | :--- | :--- | :--- |
| 选择性极限电流 | Selectivity limit current | Is | `IEC 8.2.7, 9.3.8.2, Table K.1` (`A.5` → `60947-1 X.5`) / `GB 2.17.4` | Max prospective current ensuring selectivity (`{{Is: kA}}`). |
| 后备保护 | Back-up protection | — | `IEC Annex A (A.6), 60947-1 Annex X` / `GB 附录 A (A.6), 图 A.1, 图 A.3` | Upstream SCPD assists downstream CB above its standalone $I_{cu}$ (`A.6` NOTE: `Combined short-circuit protection`). |
| 交接电流 | Take-over current | IB | `IEC 9.3.8.6, Table K.1` / `GB 2.17.5, 8.3.7` | Current where upstream SCPD takes over interruption (`1.1 I_B`). |
| 额定限制短路电流 | Rated conditional short-circuit current | Icc | `Annex L / M, Table K.1` | Symbol for CBIs & MRCDs is **$I_{cc}$** (reserve $I_q$ for general switchgear). |
| 过电流保护配合 | over-current protective co-ordination | — |  |  |
| 短路保护电器 | short-circuit protective device | SCPD |  |  |
| 过电流选择性 | Selectivity | — | `IEC Annex A (A.5)` / `GB 2.17.1, 附录 A (A.5)` |  |
| 全选择性 | total selectivity | — | `IEC Annex A (A.5)` / `GB 2.17.2, 附录 A (A.5)` |  |
| 局部选择性 | partial selectivity | — | `IEC Annex A (A.5)` / `GB 2.17.3, 附录 A (A.5)` |  |
<!-- AUTO:END standard/§4 -->

---

## 5. Overseas English House Style & Two-Tier Parameter / IEC Table Limit Checklist

- **House Style**: Default **`IEC British English`** (`moulded`, `aluminium`, `catalogue`; US spelling only via `regions/`) + **international decimal point** (`0.05 s`, `0.3 %/K`) + **` °C`** (space + U+00B0 + `C`, e.g. `-5 °C to +40 °C`; `0` occurrences of CJK `℃` in IEC 2024). Use bare `kA` for ratings (`kA RMS` valid per `Table 1` / `Fig. K.2–K.6`; never `r.m.s.`). Use present indicative for product specs; reserve `shall` for mandatory safety/installation limits.
- **Tier 1 — Suspected Hard Errors (`PARAM_HARD_ERROR`, flag to Pending Verification List, NEVER auto-modify)**:
  - Breaking/withstand current (`Icu`, `Ics`, `Icw`, `Icm`, `Icu1`, `Is`, `Isu`, `Icc`) expressed in bare `A` (`1 <= val < 1000`, e.g. `Icu = 10 A`) instead of `kA`.
  - `Uimp` in `V` (`<= 25 V`) or `kV` (`>= 1000 kV`), or `Ui` / `Ue` in `kV` (`>= 100 kV`).
  - Physical contradictions: `Ics > Icu`, `Ui < Ue`, `Selectivity category A` + `Isd`/`tsd` without declared `Icw` (`IEC 5.4`), or `Type F` / `Type B+` claimed under `IEC 60947-2` without `IEC 62423` / `VDE 0664-400`.
- **Tier 2 — Full IEC 60947-2:2024 Table Limit Checklist (`STANDARD_DEVIATION_HINT`, flag with exemptions)**:
  - **Table 1 (`5.3.6.3`)**: $I_{cm} \ge n \times I_{cu}$ (AC power factor table) / $\ge I_{cu}$ (DC); $I_{cs} \ge 25\%\,I_{cu}$ (`5.3.6.2.4`).
  - **Table 2 (`5.3.6.4`)**: Category B minimum $I_{cw} \ge \max(12\,I_n, 5\text{ kA})$ for $I_n \le 2\,500\text{ A}$, $\ge 30\text{ kA}$ for $I_n > 2\,500\text{ A}$ *(exempt: Category A with Seq IV `9.3.7`)*.
  - **Table 5 (`8.2.1.2.4`)**: Overload `1.05` non-trip / `1.30` trip (`2 h` or `1 h` for $I_n \le 63\text{ A}$); overload `±10 %`; short-circuit `±20 %`.
  - **Table 6 (`8.2.2`)**: Terminals `80 K` (`70 K` enclosed); metallic/non-metallic handle `25 K / 35 K`.
  - **Table 7 (`8.2.4.2`)**: Operating cycles (`8 500+1 500` to `1 500+500`) *(exempt: Annex P PV DC `Table P.3` with-current `300/200/200/100/100`; Annex M/R specials)*.
  - **Scope (`Cl. 1, 8.2.3.2`)**: AC `≤ 1 000 V` (extended `> 1 000 V` up to `1 500 V AC`); DC `≤ 1 500 V DC`.


## 标准条款参考（术语库已清理，仅作条款检索）

> 以下条目已从术语主表移出以净化术语名词库；保留于此仅供标准条款对照检索。

### 可编程逻辑控制器 / 数字输入与输出（原 IEC 3.18）

| IEC 2024 / GB/T 2020 | ✅ Statutory Chinese (`GB/T 14048.2—2020`) | ✅ Unique Canonical IEC English (`IEC 60947-2:2024`) | Symbol / Standard Note |
| :--- | :--- | :--- | :--- |
| IEC 3.18, 8.1.8 / GB 2.22, 7.1.8 | 可编程逻辑控制器 / 数字输入与输出 | programmable logic controller (PLC) / digital inputs and outputs | Refs `IEC 60947-1:2020 Annex S` / `GB/T 14048.1—2012 附录 S`. |

### 短路保护电器间的配合（原 Annex A）

| ✅ Statutory Chinese (`GB/T 14048.2—2020`) | ✅ Unique Canonical IEC English (`IEC 60947-2:2024`) | Symbol | IEC 2024 / GB/T 2020 | Technical Meaning |
| :--- | :--- | :--- | :--- | :--- |
| 断路器与串联在同一电路中的另一台短路保护装置在短路条件下的配合 | Coordination between a circuit-breaker and another short-circuit protective device associated in the same circuit | — | `IEC 8.2.8, Annex A` / `GB 7.2.9, 附录 A` | `GB 2.17` = `过电流保护配合`, `GB 2.17.1` = `过电流选择性`. |
