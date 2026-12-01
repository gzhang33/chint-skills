# North America Region Override (`us.md`)

> **Physical Isolation Rule (`regions/`)**: Load **only** when targeting North America (United States / Canada / Mexico UL & CSA deliverables or `--region references/regions/us.md`). Keep default `IEC 60947-2:2024` (EN) and `GB/T 14048.2—2020` (ZH) workflows strictly isolated from these overrides.

## 1. Governing Regional Standards & Units

- **Target Jurisdiction**: North America (United States / Canada / Mexico harmonized tri-national / bi-national scope).
- **Mandatory Standards**:
  - **MCCB & Molded-Case Switch**: `ANSI/UL 489` (14th Ed., March 7, 2025; harmonized `CSA C22.2 No. 5:25` / `NMX-J-266-ANCE-2025`) — *Molded-Case Circuit Breakers, Molded-Case Switches, and Circuit-Breaker Enclosures* (`≤ 1000 V AC`, `≤ 1500 V DC`, `≤ 6000 A`, Cl. 1.3; excludes LVPCBs per Cl. 1.6).
  - **ACB (Low-Voltage Power Circuit Breaker)**: `ANSI/UL 1066` (5th Ed., August 8, 2022; harmonized `CSA C22.2 No. 268:22`) — *Power Circuit Breakers up to 1000 V AC and 1500 V DC Used in Enclosures* (`≤ 1000 V` nominal / `1058 V` max AC, `≤ 1500 V` max DC, Cl. 1.5; supplements `IEEE C37.13`, `IEEE C37.14`, `ANSI C37.50`, `ANSI C37.51`, `IEEE C37.17`, Cl. 1.7; excludes MCCBs per Cl. 1.8).
- **Orthography & Unit Policy**: Use **US American English** (`molded-case`, `aluminum`, `catalog`, `color`, `grounding`). Per `UL 489 Cl. 4.1` and `UL 1066 Cl. 4.1`, SI (metric) units are normative EXCEPT `AWG / kcmil` conductor sizes (`UL 489 Table 6.1`); imperial equivalents in parentheses (`40 °C (104 °F)`, `3.2 mm (1/8 in)`, `2.3 N·m (20 lb-in)`) are explanatory.

## 2. Regional Term & Classification Overrides (区域强制替换词)

| Statutory Chinese (GB/T 14048.2—2020) | ✅ Regional Canonical English Output (UL 489 / UL 1066) | Standard Clause / Marking Rule |
| :--- | :--- | :--- |
| 塑料外壳式断路器 | **Molded-case circuit breaker** | `UL 489 Cl. 2.56` (no hyphen in *circuit breaker*) |
| 空气断路器 | **Low-voltage power circuit breaker** | `UL 1066 Cl. 1.1, 5.3` (AC/DC power circuit breaker) |
| 抽屉式断路器 | **Drawout-mounted circuit breaker** | `UL 489 Cl. 2.26`; `UL 1066 Cl. 5.4` (drawout-mounted device) |
| 固定式断路器 | **Stationary-mounted device** | `UL 1066 Cl. 5.6` |
| 插入式断路器 | **Plug-in circuit breaker** | `UL 489 Cl. 6.4.2.7, 6.4.2.9` (no hyphen in *circuit breaker*) |
| 隔离开关 | **Molded-case switch** | `UL 489 Cl. 2.57` (unfused Cl. 2.89; fused Cl. 2.35) |
| 带熔断器的断路器 | **Fused circuit breaker** | `UL 489 Cl. 2.34`; `UL 1066 Cl. 1.2, 5.5` (fuse drawout) |
| 限流断路器 | **Current-limiting circuit breaker** | `UL 489 Cl. 2.22, Sec. 7` |
| 限流塑料外壳式断路器 | **Current-limiting circuit breaker** | `UL 489 Cl. 2.22, Sec. 7` |
| 瞬时脱扣断路器 | **Instantaneous-trip circuit breaker** | `UL 489 Cl. 2.45` (motor circuit protector / circuit interrupter) |
| 壳架等级 | **Frame size** | `UL 489 Cl. 2.33` (expressed in amperes) |
| 结构段 | **Construction break** | `UL 489 Cl. 26.1.6` |
| 额定工作电压 | **Rated voltage** | `UL 489 Cl. 2.69, 46.2`; `UL 1066 Cl. 22.1` (nominal & max V) |
| 额定电流 | **Rated current** | `UL 489 Cl. 2.67`; `UL 1066 Cl. 17.6` (continuous current rating) |
| 额定不间断电流 | **Continuous current rating** | `UL 1066 Cl. 17.6`; `UL 489 Cl. 28.7` ($I_u$) |
| 过载电流整定值 | **Current setting** | `UL 489 Cl. 2.24` (long-time pickup `Cl. 2.54`) |
| 额定极限短路分断能力 | **Interrupting rating** | `UL 489 Cl. 2.48, 47.3.1` (RMS symmetrical amperes; no Icu/Ics split) |
| 额定短时耐受电流 | **Short-time current rating** | `UL 1066 Cl. 17.8, 22.3` (RMS symmetrical) |
| 额定限制短路电流 | **Short-circuit current rating** | `UL 489 Cl. 2.75` (`SCCR`) |
| 额定控制电路电压 | **Rated control voltage** | `UL 489 Cl. 2.66` |
| 额定频率 | **Rated frequency** | `UL 489 Cl. 2.68` |
| 预期电流 | **Prospective current** | `UL 489 Cl. 2.65` (available current) |
| 截断电流 | **Peak let-through current** | `UL 489 Cl. 2.84, 38.2.3, 109.12` (IEC uses *cut-off current*) |
| 允通能量 | **Amperes squared seconds** | `UL 489 Cl. 2.50` ($I^2t$) |
| 断路器的 I²t 特性 | **Let-through versus prospective current curve** | `UL 489 Cl. 46.6` |
| 后备保护 | **Series-connected** | `UL 489 Cl. 2.74, Sec. 18` (series rated cascade combination) |
| 交接电流 | **Crossover current** | `UL 489 Cl. 2.21, 31.11` (IEC uses *take-over current*) |
| 电子脱扣器 | **Electronic trip unit** | `UL 489 Sec. 25, Cl. 2.87`; `UL 1066 Cl. 1.1 d` (solid-state type trip device) |
| 可更换式脱扣器 | **Interchangeable trip unit** | `UL 489 Cl. 2.46, 6.1.7, Sec. 19` |
| 热式脱扣器 | **Thermal elements** | `UL 489 Cl. 6.2.1`; `UL 1066 Cl. 7.2` |
| 过载长延时保护 | **Long-time delay** | `UL 489 Cl. 2.53, 2.54` (referenced in s at 600% of Ir) |
| 短路短延时保护 | **Short-time delay** | `UL 489 Cl. 2.76, 2.77` |
| 短时动作电流 | **Short-time pickup** | `UL 489 Cl. 2.77` |
| 短路瞬时保护 | **Instantaneous trip** | `UL 489 Cl. 2.44` |
| 额定瞬时短路电流整定值 | **Instantaneous pickup setting** | `UL 489 Cl. 2.43` |
| 瞬时超越脱扣器 | **Instantaneous override** | `UL 489 Cl. 2.42` |
| 接地故障保护 | **Ground-fault protection of equipment** | `UL 489 Cl. 2.15` (`GFPE` — never confuse with `GFCI Cl. 2.12`) |
| 接地故障电流 | **Ground-fault current** | `UL 489 Cl. 2.37` (IEC uses *earth fault current*) |
| 接地故障电流整定值 | **Ground-fault pickup setting** | `UL 489 Cl. 2.37` (ground-fault delay `Cl. 2.36`) |
| 接地故障过电流脱扣器 | **Ground-fault element** | `UL 489 Cl. 32.5.1`; `UL 1066 Cl. 23.6` |
| 外接保护继电器 | **Protective relay** | `UL 1066 Cl. 23.9` |
| 自由脱扣 | **Trip-free** | `UL 489 Cl. 2.85` (trip-free circuit breaker) |
| 热记忆 | **Thermal memory** | `UL 489 Cl. 2.82` (thermal memory retention `Cl. 2.83`) |
| 分励脱扣器 | **Shunt-trip release** | `UL 489 Cl. 2.78, Sec. 72` (add CHINT code `SHT` only on CHINT SKUs) |
| 欠电压脱扣器 | **Undervoltage trip release** | `UL 489 Cl. 2.88, Sec. 73` |
| 辅助触头 | **Auxiliary switch** | `UL 489 Cl. 2.8, Sec. 76` |
| 报警开关 | **Alarm switch** | `UL 489 Cl. 2.5, Sec. 76` |
| 电动机操作机构 | **Electrical operator** | `UL 489 Cl. 2.27, Sec. 75` |
| 钢缆机械联锁 | **Mechanical interlock** | `UL 489 Cl. 2.55`; `UL 1066 Cl. 14.1` |
| 抽屉座 | **Adapter** | `UL 1066 Cl. 5.2` (interface between drawout-mounted device and receiving equipment) |
| 抽屉式底座 | **Draw-out cradle** | `UL 489 Cl. M3.3` |
| 隔离触头 | **Disconnecting devices** | `UL 489 Cl. 17.3`; `UL 1066 Cl. 5.4` (IEC uses *isolating contacts*) |
| 主触头位置指示 | **Position indication** | `UL 489 Cl. 115` |
| 相间隔板 | **Insulating barrier** | `UL 489 Cl. 6.3.4` |
| 挂锁装置 | **Lock-off device** | `UL 489 Cl. 2.51` (lock-on device `Cl. 2.52`) |
| 旋转操作手柄 | **External operating mechanism** | `UL 489 Cl. 2.30` |
| 电气间隙与爬电距离 | **Spacings** | `UL 489 Cl. 6.6`; `UL 1066 Cl. 9.2` |
| 保护接地端子 | **Equipment grounding terminal** | `UL 489 Cl. 100, 101.6.1` (IEC uses *protective earth terminal*) |
| 中性极 | **Neutral** | `UL 489 Cl. 2.59` (solid neutral) |
| 铝导线 | **Aluminum conductor** | `UL 489 Table 6.1` (`AWG`/`kcmil`, US spelling) |
| 电弧能量降低维护模式 | **Energy-reducing maintenance setting** | `UL 489 Cl. 2.28, 32.6` |
| 温升极限 | **Maximum acceptable temperature rise** | `UL 489 Cl. 26.4.1.5, Table 26.6`; `UL 1066 Cl. 17.7, B3.1` |
| 过载性能 | **Overload test** | `UL 489 Cl. 26.3` |
| 操作性能能力 | **Endurance test** | `UL 489 Cl. 2.29, 26.5`; `UL 1066 Cl. B2` (IEC uses *operational performance capability*) |
| 脱扣极限和特性试验 | **Calibration test** | `UL 489 Cl. 2.10, 26.2`; `UL 1066 Cl. 21` |
| 倾斜试验 | **Inclined operations** | `UL 1066 Cl. B5` |

## 3. Regional Compliance Warnings (区域合规红线)

- **No IEC Equivalence**: Both `UL 489` and `UL 1066` Prefaces explicitly state they use the IEC format **without** being based on or equivalent to any IEC standard. Claim UL Listed / cULus / CSA compliance strictly when backed by an active UL 489 or UL 1066 test report; otherwise log to the Pending Verification List (`待确认清单`).
- **Interrupting Rating vs IEC $I_{cu}/I_{cs}$**: Never map IEC $I_{cu}$/$I_{cs}$ ratings numerically onto UL `Interrupting Rating` without UL testing. Per `UL 489 Cl. 47.3.1`, mark RMS symmetrical amperes only; asymmetrical interrupting ratings are prohibited. Per `UL 1066 Cl. 22.3`, single-phase short-circuit / short-time rating is `87%` of the 3-phase rating.
- **80% vs 100% Continuous Rating (`UL 489 Cl. 47.4.4`)**: Standard UL 489 circuit breakers are applied at 80% continuous load unless qualified for 100%. Breakers with `frame size ≥ 250 A` or multipole `> 250 V` claiming continuous 100% operation must carry the mandatory enclosure / cubicle minimum-space marking (`"Suitable for continuous operation at 100 percent of rating only if used in ..."`). Never write `100% rated` without verified Cl. 47.4.4 qualification.
- **GFPE vs GFCI & Service Equipment**: Strictly separate `Ground-Fault Protection of Equipment (GFPE, UL 489 Cl. 2.15)` from Class A personnel protection `Ground-Fault Circuit-Interrupter (GFCI, UL 489 Cl. 2.12)`. Per `UL 1066 Cl. 23.6`, LVPCBs with ground-fault settings `> 1200 A` shall be marked `"Not For Use As Service Equipment"`.
- **Ambient Calibration & Voltage Tiers**: `UL 489 Cl. 47.4.1` covers optional `40 °C (104 °F)` ambient calibration marking. `UL 1066 Cl. 22.1` specifies AC nominal ratings `240/480/600/690/800/900/1000 V AC` (maximum `254/508/635/730/847/953/1058 V`; fused `≤ 600 V`), and `Cl. 22.2` specifies DC maximum `300/600/800/1000/1500 V DC`.
- **Special UL Markings Reference**: `HACR` (`UL 489 Cl. 2.38`), `SWD` (`Cl. 2.81`), `HID` (`Sec. 20`), `Class CTL` (`Cl. 2.18, 47.4.2`), `Rating Plug` (`Cl. 2.71, Sec. 62`), `Interchangeable Trip Unit` (`Cl. 2.46, Sec. 60`).
