# ACB Department Terminology Standard (`acb.md`)

> **Category Isolation**: Generic low-voltage air circuit-breaker (ACB) category (`IEC 60947-2:2024` / `GB/T 14048.2—2020`). Load alongside `SKILL.md` and `iec_60947_2_standard.md`.

## 1. Category Scope & Session Datasheet References

- **Applicable Category**: Low-voltage air circuit-breakers (ACB); keep any registered product series or model codes from session source documents verbatim.
- **Primary Standard**: `IEC 60947-2:2024` (`GB/T 14048.2—2020`).
- **Session Datasheets**: Resolve exact SKU ordering codes, voltage/duty codes, and `{{...}}` slots solely from session datasheets or catalogues.

---

## 2. ACB Product Taxonomy, Electronic Trip Units & Protection (双标唯一译法)

<!-- AUTO:BEGIN acb/§2 -->
| Chinese Term (`GB/T 14048.2—2020` / *Industry*) | ✅ Unique Canonical IEC English (`IEC 60947-2:2024`) | Symbol / Slot | Clause & Usage Note |
| :--- | :--- | :--- | :--- |
| 配电子式过电流脱扣器的空气断路器 | Air circuit-breaker with electronic trip unit | — | `IEC 8.1.6, 9.3.6.2, Annex F` / `GB 7.1.6, 8.3.5.2, 附录 F` (composite; `GB 1.1` `电子式过电流保护断路器`). |
| 基本配电型脱扣器 | Basic distribution trip unit | M | Basic distribution ETU (`IEC 5.7.3 / GB 4.7.3`; PLC I/O `IEC 8.1.8`). |
| 电流表型脱扣器 | Ammeter trip unit | A | Ammeter ETU (`IEC 5.7.3 / GB 4.7.3`). |
| 功率型脱扣器 | Power monitoring trip unit | P | Power monitoring ETU (`IEC 5.7.3 / GB 4.7.3`). |
| 谐波型脱扣器 | Harmonic analysis trip unit | H | Harmonic analysis ETU (`IEC 5.7.3 / GB 4.7.3`). |
| 过载长延时保护 | Long-time overload protection | Ir (×In), tr (s) | *Industry* composite (`IEC 3.16, 5.7.1 (2c), Table 5, Fig. K.1` / `GB 2.21, 4.7.1 2)c), 表 6, 图 K.1` — `GB 2.21` 称「过载电流整定值」，`表 6` 称「反时限过电流断开脱扣器」，`图 K.1` 标「LT 长延时」). |
| 短路短延时保护 | Short-time delay short-circuit protection | Isd (×Ir), tsd (s) | *Industry* composite (`IEC 3.8, 3.17, 3.13, Table K.1` / `GB 2.12, 2.18, 表 K.1, 图 K.1` — `GB 2.12` 称「短延时短路脱扣器」，`表 K.1` 称「短时动作电流」，`图 K.1` 标「ST 短延时」); state upper cap separately. |
| 短路瞬时保护 | Instantaneous short-circuit protection | Ii (×In), ti (ms) | *Industry* composite (`IEC 3.7, 3.12, 3.15` / `GB 2.11, 2.16, 2.20, 图 K.1` — `GB 2.11` 称「短路脱扣器」，`2.20` 称「额定瞬时短路电流整定值」，`图 K.1` 标「INST 瞬时」; plus `OFF` if supported). |
| 剩余电流保护 | Residual current protection | IΔn (A), Δt (s) | `IEC Annex B, M / GB 附录 B, M`; scaled directly in amperes, independent of $I_n$. |
| 区域选择性联锁 | Zone selective interlocking | ZSI | *Industry* (`A.5`). |
| 热记忆 | Thermal memory | — | *Industry* (`IEC 5.7.1 (2c)`). |
| Ig 指示器 | Ig indicator | — | *Industry* (`IEC 5.7.1 (2d)` *IEC 2024 only*). |
| 接地故障保护 | Ground-fault protection | Ig (×In), tg (s) | *Industry* term (`IEC 5.7.1 (2d), 8.2.1.2.4 c)` *IEC 2024 only*, `Table K.1, Fig. K.1` / `GB 表 K.1, 图 K.1` `GF 接地故障`); `CI-A/B` (`IEC 60947-1:2020 Annex T`). |
| 中性极保护 | Neutral pole protection | InN | *Industry* extension (`IEC 8.1.7 / GB 7.1.7`; `GB 表 9b 脚注 f` `中性线保护`, `H.2` `带保护中性极`, `GB 7.1.7` `具有中性极断路器的附加要求`, `表 K.1` `N = 中性极端子`). |
| 预报警 | Pre-alarm | — | *Industry* ETU function. |
| 负载卸载 | Load shedding | — | *Industry* ETU function. |
| {抽屉式\|固定式}空气断路器 | {Withdrawable\|Fixed} air circuit-breaker | — | `IEC 3.5, 4.4, 8.1.2` / `GB 2.5, 3.7, 7.1.2` (`固定式`: `GB 3.7`). |
<!-- AUTO:END acb/§2 -->

- **Value Ordering in Protection Sentences**: Always keep `pick-up` → `time-delay` → `$I^2t$ curve state` → `resetting time` → `tolerance`.

---

## 3. ACB Accessories, Connections & Native Sentence Frames

### 3.1 Generic ACB Accessory & Component Matrix

<!-- AUTO:BEGIN acb/§3.1 -->
| Chinese Term (✅ EN→ZH) | ✅ Unique Canonical IEC English (ZH→EN) | Symbol / Slot | Function, Clause & Value Slots |
| :--- | :--- | :--- | :--- |
| 按钮锁定装置 | Pushbutton lock-out cover | VBP | Padlockable cover blocking ON/OFF pushbuttons (`IEC 3.10 / GB 2.14`). |
| 欠电压延时脱扣器 | Undervoltage time-delay release | UVTR | Time-delay undervoltage release; delay `{{uvtr_delays: s}}`, ride-through `{{uvtr_ride_through}}`. |
| 失压延时脱扣器 | Loss-of-voltage time-delay release | UVTZ | External DIN-rail delay module; range `{{uvtz_range: s}}`, step `{{uvtz_step: s}}`, multi-colour LED status. |
| 合闸准备就绪触点 | Ready-to-close contact | SPC | *Industry* (`Annex N.2.1.1`: `ready to close (main springs charged)`); open, springs charged (`IEC 8.2.1.1.6 / GB 7.2.1.1.6`), and no lock-out (`IEC 3.10 / GB 2.14`). |
| 位置信号指示装置 | Position signal indicating device | PSID | Signals `connected`, `test` (*Industry*), and `disconnected` (`IEC 8.1.2 / GB 7.1.2`) cradle positions. |
| 抽屉座位置触点 | Cradle position contact | AUP | Cradle microswitches for `connected`, `test` (*Industry*), `disconnected` (`IEC 8.1.2 / GB 7.1.2`); `{{aup_config}}`. |
| 本体钥匙锁 | Key lock | KL | Prevents closing (`IEC 3.10 / GB 2.14`); cut-out `{{cutout_dia: mm}}` via `panel hole saw`. |
| 状态门联锁 | Status door interlock | SDIL | Prevents opening enclosure door while closed. |
| 位置门联锁 | Position door interlock | PDIL | Prevents opening enclosure door in `connected` or `test` position (*Industry*). |
| 钢缆机械联锁 | Cable mechanical interlock | MI | Two-way or three-way mechanical interlock (state frame-size scope). |
| 透明防护罩 | Transparent protective cover | TSC | Front protective shield (`{{tsc_ip}}`, `IEC 4.5 / GB 3.8`). |
| 操作计数器 | Operation counter | CDM | Mechanical cycle counter recording cumulative cycles. |
| 继电器模块 | Relay unit | RU | Output relay contacts (`{{ru_rating}}`). |
| 电源模块 | Power supply unit | PSU | DC auxiliary supply (`{{psu_out: V DC}}`, `{{psu_power: W}}`). |
| 中性线互感器 | Neutral current transformer | CTN | External sensor for `(3P+N)T` (`IEC 8.1.7 / GB 7.1.7`). |
| 地电流互感器 | Earth current transformer | ECT | External sensor for earth-fault protection (`IEC 8.1.7 / GB 7.1.7`). |
| 剩余电流互感器 | Residual current transformer | RCT | External sensor for zero-sequence residual current (`Annex B/M / GB 附录 B/M`). |
| 抽屉座 | Withdrawable cradle | — | `Withdrawable cradle` (*Industry*; `IEC Fig. J.1 Note` prints **`draw-out cradle`**; `Cl. 3.5`; `GB 2.5, 图 J.1 注`). |
| 安全活门 | Safety shutters | — | `Safety shutters` (*Industry*, `IEC 8.1.6 / GB 7.1.6`). |
| 摇动手柄 | Racking handle | — | `Racking handle` (`IEC 8.1.6 / GB 7.1.6`). |
| 存放槽 | Racking handle storage slot | — | `Racking handle storage slot` (*Industry*). |
| 门框 | Door escutcheon | — | `Door escutcheon` (`{{door_ip}}`, `IEC 4.5 / GB 3.8`). |
| 熄灭电弧装置 | Arc extinction device | — | `Arc extinction device` (`Cl. 8.1.6 / GB 7.1.6`; `9.3.3.6.1 b)` **`arc chamber area`**). |
| {抽屉式\|固定式}相间隔板 | {Withdrawable\|Fixed} interphase barrier | DD / FD | Phase-to-phase insulating barriers between main terminals. |
| 隔离位置锁定装置 | Disconnected-position locking device | DSPL | Locks withdrawable CB in `connected`, `test` (*Industry*), or `disconnected` (`IEC 8.1.2 / GB 7.1.2`) position. |
| 扩展母排 | Extended busbar | EB | Terminal extension bars: **`Front connection`**, **`Rear horizontal connection`**, **`Rear vertical connection`**, **`{{deg: °}} rotatable terminal pads`**. |
<!-- AUTO:END acb/§3.1 -->

### 3.2 Six Single-Track Native Engineering Sentence Frames
1. **Door Interlock**: `"The enclosure door cannot be opened when the circuit-breaker is [closed / in the connected or test position] and can only be opened when the circuit-breaker is [open / in the disconnected position]."`
2. **Voltage-Dip Ride-Through**: `"When the supply voltage recovers within {{uvtr_ride_through}} of the delay time, the circuit-breaker does not trip."`
3. **Zero-Sequence Sampling**: `"The residual operating current IΔn is expressed directly in amperes, independent of the circuit-breaker rated current In, via zero-sequence sampling with an external residual current transformer (IEC B.4.2.1 also permits IΔn as % of In)."`
4. **Threshold & Position Triads**: Thresholds: `Trip` ⟷ `Pull-in` ⟷ `Holding`. Cradle positions: `Connected position` (*Industry*) ⟷ `Test position` (*Industry*) ⟷ `Disconnected position` (`Cl. 8.1.2`).
5. **Key-Lock Schemes**: `"[N] locks and [M] keys: [X] circuit-breakers are equipped with [N] [identical/separate] locks and [M] [identical/separate] keys; panel cut-out diameter {{cutout_dia: mm}} drilled with a panel hole saw."`
6. **Pulse-Energization Duty**: `"The shunt release and closing release operate on a pulse-energization duty; the pulse duration t1 shall be at least {{pulse_t1: ms}} and the energization interval t2 shall exceed {{pulse_t2: s}}."`

---

## 4. CHINT Exclusive Ordering Codes (Optional — Load Only When CHINT Codes Requested)

> Source: `04_框架断路器_ACB` (`Symbol / Slot` column in `§2` & `§3.1` above, plus migrated department-custom rows for `SHT`/`UVT`/`CEM`/`MOD`/`AX`/`AL`, which are CHINT manufacturer ordering codes rather than IEC/GB symbols). Do **not** inject CHINT ordering codes into generic/non-CHINT translations unless the user explicitly requests CHINT ordering codes.

<!-- AUTO:BEGIN acb/§4 -->
| CHINT Ordering Code | Chinese Term | CHINT English Designation | Clause & Usage Note |
| :--- | :--- | :--- | :--- |
| SHT | 分励脱扣器 | Shunt release (SHT) | 正泰部门定制代号（对应 01 标准：分励脱扣器 / IEC 5.7.1, 8.2.1.2.3） |
| UVT | 欠电压脱扣器 | Undervoltage release (UVT) | 正泰部门定制代号（对应 01 标准：欠电压脱扣器 / IEC 5.7.1, 8.2.1.2.2） |
| CEM | 闭合脱扣器 | Closing release (CEM) | 正泰部门定制代号（对应 01 标准：闭合脱扣器 / IEC 3.19, 5.7.1） |
| MOD | 电动机操作机构 | Motor-operator (MOD) | 正泰部门定制代号（对应 01 标准：电动机操作机构 / IEC 4.2, Annex N） |
| AX | 辅助触头 | Auxiliary contact (AX) | 正泰部门定制代号（对应 01 标准：辅助触头 / IEC 5.6, Table 4 (4.4)） |
| AL | 报警开关 | Alarm switch (AL) | 正泰部门定制代号（对应 01 标准：报警开关 / IEC 3.9） |
<!-- AUTO:END acb/§4 -->
