# MCCB Department Terminology Standard (`mccb.md`)

> **Category Isolation**: Generic moulded-case circuit-breaker (MCCB) category and standard derivatives (`CBR`, `MRCD`, `CBI`, `ICB`, `PV DC`, `CBAR`). Load alongside `SKILL.md` and `iec_60947_2_standard.md`.

## 1. Category Scope & Session Datasheet References

- **Applicable Category**: Low-voltage moulded-case circuit-breakers (MCCB) and IEC 60947-2 annex derivatives; keep any registered product series or model codes from session source documents verbatim.
- **Primary Standard**: `IEC 60947-2:2024` (Clauses 1–9 & Annexes A–R, I/Q vacant; `GB/T 14048.2—2020`).
- **Session Datasheets**: Resolve model suffixes, pole counts, and `{{...}}` slots exclusively from session datasheets or catalogues.

---

## 2. MCCB Department Taxonomy & Protection Terms (双标唯一译法)

> Shared core ratings, `ICB`/`CBR`/`CBI`/`PV`, and $I_r$/$I_{sd}$/$I_i$ definitions live in `iec_60947_2_standard.md` and `iec_annexes.md`.

<!-- AUTO:BEGIN mccb/§2 -->
| Chinese Term (`GB/T 14048.2—2020` / *Industry*) | ✅ Unique Canonical IEC English (`IEC 60947-2:2024`) | Symbol / Slot | Clause & Usage Note |
| :--- | :--- | :--- | :--- |
| 限流塑料外壳式断路器 | Current-limiting moulded-case circuit-breaker | I²t | `IEC 3.3, 3.13` / `GB 2.3 + 2.6, 2.18` (composite; `let-through current` / `cut-off current`). |
| 热磁脱扣器 | Thermal-magnetic overcurrent release | TM-D / TM-A | *Industry* composite (`IEC 5.7.1 (2c), 5.7.3, 9.3.4.2.3 b)` `thermal-magnetic releases` / `GB 4.7.1, 4.7.3, 7.1.6 b)`; `+30 °C ± 2 °C`; ambient-independent [`substantially independent of ambient temperature`] band $\ge \pm 10\text{ K}$ within `0.3 %/K` per `IEC 8.2.1.2.4 b) 2), 9.3.4.2.3 b)` / `GB 7.2.1.2.4 b) 2), 8.3.3.2.3 b)`; *Industry*: `ambient-compensated`). |
| 人为短延时 | Intentional time-delay | tsd (s) | `IEC 3.8, 3.17, 5.4, Table K.1` / `GB 4.4, 2.12, 表 K.1, 图 K.1` (`GB 4.4` 称「人为短延时」，`2.12` 称「短延时短路脱扣器」，`表 K.1` 称 `Isd`「短时动作电流」/ `tsd`「相应脱扣时间」，`图 K.1` 标 `ST`「短延时」; typically `Selectivity category B` + `IEC Table 2 / GB 表 3` $I_{cw}$; `Category A` permitted with declared $I_{cw}$ verified by Seq IV per `IEC 5.4 / GB 4.4, 8.3.6`). |
| 接地故障电流整定值 | Ground-fault current setting | Ig (×In), tg (s) | `IEC 8.2.1.2.4 c)` (*IEC 2024 only*), `Table K.1, Fig. K.1` / `GB 表 K.1, 图 K.1`. |
<!-- AUTO:END mccb/§2 -->

---

## 3. MCCB Mounting, Connections & Accessories

<!-- AUTO:BEGIN mccb/§3 -->
| Chinese Term (✅ EN→ZH) | ✅ Unique Canonical IEC English (ZH→EN) | Symbol / Slot | Function, Clause & Value Slots |
| :--- | :--- | :--- | :--- |
| 旋转端子 | Rotatable terminal pads | — | On-site orientation `{{terminal_rotation_deg: °}}`. |
| 扩展扩散端子 | Extended terminal spreaders | — | Widened pole pitch for large cables. |
| 柜门延伸旋转操作手柄 | Extended door-mounted rotary handle | — | Manual rotary actuator coupled through enclosure door (`{{handle_ip}}`, `IEC 4.5 / GB 3.8`). |
| 相间隔板 | Interphase barrier | — | Phase-to-phase insulation (`UL 489 Cl. 6.3.4`). |
| 接线端子罩 | Terminal shield | — | Terminal IP protection `{{terminal_shield_ip}}` (`IEC 4.5 / GB 3.8`, `UL 489 Cl. 6.3.5`). |
| 扩展端子罩 | Extended terminal shield | — | Extended terminal IP protection `{{terminal_shield_ip}}` (`IEC 4.5 / GB 3.8`). |
| 挂锁装置 | Padlocking device | — | `Padlocking device` (*Industry*; `IEC 3.10 / GB 2.14` `闭锁装置`), locks actuator in `O` position. |
| 旋转双断点触头系统 | Rotary double-break contact system | — | Current-limiting electrodynamic contact architecture (`IEC 3.3 / GB 2.3`). |
| {插入式\|抽屉式}底座 | {Plug-in\|Withdrawable} base | — | `IEC 3.4–3.5, 4.4, 8.1.2` / `GB 2.4–2.5, 3.7, 7.1.2`. |
| 板后{水平\|垂直}接线 | Rear {horizontal\|vertical} connection | HR / VR | Rear flat busbar or stud connections (`HR` horizontal, `VR` vertical). |
| 板前接线 | Front connection | F | Front busbar/cable-lug termination (`IEC 4.4 / GB 3.7`); Al terminals marked `AL` / `AL/CU` or `CU/AL` (`IEC D.5.2`) or `AL` / `CU/AL` (`GB D.5.2`). |
| 本体旋转操作手柄 | Direct rotary handle | — | Manual rotary actuator on breaker cover (`{{handle_ip}}`, `IEC 4.5 / GB 3.8`). |
<!-- AUTO:END mccb/§3 -->

---

## 4. CHINT Exclusive Ordering Codes (Optional — Load Only When CHINT Codes Requested)

> Source: `05_塑壳断路器_MCCB` (`Symbol / Slot` column in `§3` above: `F`, `HR / VR`, plus migrated department-custom rows for `SHT`/`UVT`/`MOD`/`AX`/`AL`, which are CHINT manufacturer ordering codes rather than IEC/GB symbols). Do **not** inject CHINT ordering codes into generic/non-CHINT translations unless the user explicitly requests CHINT ordering codes.

<!-- AUTO:BEGIN mccb/§4 -->
| CHINT Ordering Code | Chinese Term | CHINT English Designation | Clause & Usage Note |
| :--- | :--- | :--- | :--- |
| SHT | 分励脱扣器 | Shunt release (SHT) | 正泰部门定制代号（对应 01 标准：分励脱扣器 / IEC 5.7.1, 8.2.1.2.3） |
| UVT | 欠电压脱扣器 | Undervoltage release (UVT) | 正泰部门定制代号（对应 01 标准：欠电压脱扣器 / IEC 5.7.1, 8.2.1.2.2） |
| MOD | 电动机操作机构 | Motor-operator (MOD) | 正泰部门定制代号（对应 01 标准：电动机操作机构 / IEC 4.2, Annex N） |
| AX | 辅助触头 | Auxiliary contact (AX) | 正泰部门定制代号（对应 01 标准：辅助触头 / IEC 5.6, Table 4 (4.4)） |
| AL | 报警开关 | Alarm switch (AL) | 正泰部门定制代号（对应 01 标准：报警开关 / IEC 3.9） |
<!-- AUTO:END mccb/§4 -->
