# Schneider Electric ACB Terminology Comparison (`schneider.md`)

> **Competitor Isolation & Output Redline**: Load **only** when decoding Schneider Electric ACB technical documents or comparing generic IEC / CHINT terminology against Schneider Electric. **Never** copy Schneider-only accessory codes (`MX`, `XF`, `MN`, `OF`, `SDE`, `PF`, `MCH`, `VSPO`, `VSPD`, `VPEC`, `VCPO`, `EIP`, `VO`, `CDP`, `CP`, `AD`, `M2C`, `TCE`, `CB`, `OP`, `CE/CD/CT`), Schneider ordering meanings of shared codes (`VBP`, `CDM`), or non-IEC phrasing into generic deliverables—always map back to canonical `IEC 60947-2:2024` terms (and attach CHINT codes `SHT`/`CEM`/`UVT`/`AX`/`AL`/`SPC`/`MOD`/`KL`/`DD` only when explicitly requested).
>
> **Scope**: Abstracted competitor ACB terminology comparison (catalogue editions, current ratings, page citations, and local file paths stripped; auto-synced from the built-in term bank).

## 1. High-Frequency IEC/CHINT vs Schneider Divergences

- **`withdrawable` vs `draw-out`**: IEC / CHINT standardizes **`withdrawable`** (`抽屉式`); Schneider ACB catalogues predominantly use **`draw-out` / `drawout`**.
- **`withdrawable cradle` vs `chassis`**: IEC / CHINT uses **`withdrawable cradle`** (`抽屉座`); Schneider calls the fixed cradle assembly **`chassis`**, reserving `cradle` mainly for communication cradle-management contexts.
- **Accessory Mapping (`MX`/`XF`/`MN`/`MCH`/`OF`/`SDE`/`PF` → Canonical IEC [+ Optional CHINT Code])**: Map Schneider `MX` → `Shunt release` (`SHT`), `XF` → `Closing release` (`CEM`), `MN` → `Undervoltage release` (`UVT`), `MCH` → `Motor-operator` (`MOD`), `OF` → `Auxiliary contact` (`AX`), `SDE` → `Alarm switch` (`AL`), and `PF` → `Ready-to-close contact` (`SPC`). Attach parenthetical CHINT codes only when CHINT product-line localization is requested.
- **`selectivity category` vs `utilisation category`**: Newer Schneider ACB specs align with `Selectivity category B`, whereas some Schneider specification tables still print `Utilisation category` (`B`) (prohibited in CHINT output per IEC 60947-2 Cl. 4.1).
- **`mechanical/electrical endurance` vs `service life`**: CHINT datasheets use `mechanical endurance / electrical endurance` (`operating cycles`); Schneider uses **`Service life`** (`C/O cycles × 1000`).
- **`power loss` vs `power dissipation`**: IEC / CHINT standardizes **`Power loss`**; Schneider primarily uses **`Power dissipation`** alongside occasional `power loss`.

## 2. Verified Competitor Terminology Matrix (Auto-Synced from Term Bank)

<!-- AUTO:BEGIN competitor/schneider -->
| GB/T 中文术语 | IEC 英文术语 | 施耐德英文术语 | 对照与合规红线说明 |
| :--- | :--- | :--- | :--- |
| 抽屉式断路器 | withdrawable circuit-breaker | Draw-out circuit breaker / Withdrawable | 多用 Draw-out / Drawout |
| 隔离开关 | switch-disconnector | Switch-disconnector | — |
| 壳架等级 | frame size | Frame size | — |
| 断路器 | circuit-breaker | Circuit breaker / Circuit-breaker | — |
| 复位时间 | resetting time | Max resettable time | — |
| 额定瞬时短路电流整定值 | instantaneous short-circuit current setting | Instantaneous pick-up (Ii) | 参数表作 Instantaneous Pick-up (A) Ii = In x …，或 Instantaneous pick-up |
| 过载电流整定值 | overload current setting | Current setting (Ir) | — |
| 短时动作电流 | short-time pick-up current setting | Short-time pick-up (Isd) | — |
| 适合隔离 | suitable for isolation | Suitability for isolation | — |
| 中性极 | neutral pole | 4th pole / Neutral conductor | — |
| 电流降容 | current derating | Temperature derating | 部分系列亦标 No derating below 40 °C |
| 瞬时超越脱扣器 | instantaneous override | Integrated instantaneous protection (DIN) | 自保护瞬时定值，部分高壳架规格未列 |
| 闭合脱扣器 | Closing release | Closing release (XF) / Closing release (XF) / Closing coil | 正泰用 CEM，禁用 XF |
| 报警开关 | Alarm switch | Fault-trip indication contact (SDE) | 正泰用 AL，禁用 SDE |
| 电源端和负载端 | line and load terminals | Source side / load side | 上下进线用 top / bottom |
| 拧紧力矩 | tightening torque | Tightening torque | — |
| 隔离位置 | disconnected position | Disconnected position | — |
| 污染等级 | pollution degree | Degree of pollution / Pollution degree | — |
| 额定工作电压 | Rated operational voltage | Rated operational voltage (Ue) | — |
| 额定绝缘电压 | Rated insulation voltage | Rated insulation voltage (Ui) | — |
| 额定冲击耐受电压 | Rated impulse withstand voltage | Impulse withstand voltage (Uimp) | 省略 Rated |
| 额定电流 | Rated current | Rated current (In) | — |
| 额定极限短路分断能力 | Rated ultimate short-circuit breaking capacity | Ultimate breaking capacity (Icu) | 省略 Rated short-circuit |
| 额定运行短路分断能力 | Rated service short-circuit breaking capacity | Rated service breaking capacity (Ics) | 省略 short-circuit |
| 额定短时耐受电流 | Rated short-time withstand current | Rated short-time withstand current (Icw) | — |
| 额定短路接通能力 | Rated short-circuit making capacity | Rated making capacity (Icm) | 省略 short-circuit |
| 选择性极限电流 | Selectivity limit current | Selectivity limit (kA) | — |
| 功耗 | Power loss | Power dissipation / Power loss | — |
| 固定式断路器 | fixed circuit-breaker | Fixed breaker / Fixed circuit breaker | — |
| 极数 | Number of Poles | Number of poles | — |
| 运行环境温度 | Ambient Operating Temperature Range | Ambient temperature / Operating temperature | — |
| 海拔高度及降容系数 | Altitude & Altitude Derating Factors | Altitude (derating above 2000 m) | — |
| 电磁兼容性 | Electromagnetic compatibility | Electromagnetic compatibility (EMC) / Electromagnetic disturbances | — |
| 需要维修 | maintainable | With maintenance / Easily maintainable | — |
| 不需要维修 | non-maintainable | Without maintenance / Maintenance-free | — |
| 主电路 | main circuit | Main circuit | — |
| 功率因数 | power factor | Power factor (PF) | — |
| 短延时 | short-time delay | Short-time delay / Short-time tripping delay | — |
| 控制电路 | control circuit | Control wiring | — |
| 时间-电流特性曲线 | time-current characteristic | Tripping curves | — |
| 断路器闭合位置 | circuit-breaker, closed position | ON position / ON | 常见表述为 ON or OFF position / ON/OFF |
| 断路器断开位置 | circuit-breaker, open position | OFF position / Open position (OFF) | — |
| 周围空气温度 | ambient air temperature | Ambient temperature | — |
| 主触头 | main contacts | Main contacts | 部分产品概述亦作单数 main contact |
| 隔离距离 | isolating distance | Minimum isolation distance | — |
| 主触头位置指示 | indication of main contact position | ON/OFF indication | — |
| 介电性能 | dielectric properties | Dielectric withstand | — |
| 冲击耐受电压 | impulse withstand voltage | Impulse withstand voltage | — |
| 操作循环 | operating cycle | Operating cycles / C/O cycles | — |
| 振动试验 | vibration test | Resistance to sinusoidal vibrations | 外接 I/O 模块环境参数 |
| 冲击试验 | shock test | Shock resistance | 外接 I/O 模块环境参数 |
| 抗扰度 | immunity | Immunity to conducted or radiated disturbances | — |
| 静电放电 | electrostatic discharges | Electrostatic discharges | — |
| 配电子式过电流脱扣器的空气断路器 | Air circuit-breaker with electronic trip unit | Circuit breaker equipped with trip system | 部分系列称 equipped with Trip system |
| 电子脱扣器 | Electronic trip unit | Trip system / Trip unit / Control unit | — |
| 过载长延时保护 | Long-time overload protection | Long-time protection / Overload protection | — |
| 短路短延时保护 | Short-time delay short-circuit protection | Short-time protection | — |
| 短路瞬时保护 | Instantaneous short-circuit protection | Instantaneous protection | — |
| 接地故障保护 | Ground-fault protection | Earth-fault protection / Ground-fault protection | — |
| 中性极保护 | Neutral pole protection | Neutral protection | — |
| 分励脱扣器 | Shunt release | Opening release (MX) or Shunt release (MX) / Opening release (MX) / Shunt release (MX) | 正泰用 SHT，禁用 MX |
| 欠电压脱扣器 | Undervoltage release | MN voltage release or Undervoltage release (MN) / MN voltage release / Undervoltage release (MN) | 正泰用 UVT，禁用 MN |
| 辅助触头 | Auxiliary contact | ON/OFF indication contacts (OF) | 正泰用 AX，禁用 OF |
| 按钮锁定装置 | Pushbutton lock-out cover | Pushbutton locking (VBP) / Pushbutton locking device | — |
| 欠电压延时脱扣器 | Undervoltage time-delay release | MN delay unit (adjustable / non-adjustable) | 部分章节概览作 Adjustable or non-adjustable delay |
| 电动机操作机构 | Motor-operator | Gear motor (MCH) / Electric motor (MCH) | 正泰用 MOD，禁用 MCH |
| 合闸准备就绪触点 | Ready-to-close contact | Ready-to-close contact (PF) | 正泰用 SPC，禁用 PF |
| 位置信号指示装置 | Position signal indicating device | Position indicator | 抽屉座前面板机械位置指示 |
| 抽屉座位置触点 | Cradle position contact | Connected, disconnected and test position carriage switches (CE, CD & CT) / Chassis contacts | — |
| 本体钥匙锁 | Key lock | OFF-position locking by keylocks (VSPO) | 正泰用 KL |
| 位置门联锁 | Position door interlock | Door interlock (VPEC) | 连接/试验位置禁开门 |
| 钢缆机械联锁 | Cable mechanical interlock | Mechanical interlocking using cables / Cable interlocking | — |
| 透明防护罩 | Transparent protective cover | Transparent cover for escutcheon (CP) | IP54/IK10 |
| 操作计数器 | Operation counter | Mechanical operation counter (CDM) / Operation counter (CDM) | — |
| 手动操作机构 | Manual Operating Mechanism | Manually operated | — |
| 连接位置 | Connected Position | Connected position | — |
| 试验位置 | Test Position | Test position | — |
| 储能操作 | stored energy operation | Spring mechanism | — |
| 有效值互感器 | RMS sensing | True rms | — |
| 隔离触头 | isolating contacts | Disconnecting contact cluster | — |
| 分断时间 | breaking time | Breaking time |  |
| 合闸时间 | closing time | Closing time |  |
| 剩余电流保护 | Residual current protection | Residual earth fault protection / Residual type earth-fault protection |  |
| 额定电流模块 | rating plug | Long-time rating plug |  |
| 门框盲板 | escutcheon blanking plate | Escutcheon blanking plate (OP) / Blanking plate for escutcheon (OP) |  |
| 辅助接线端子罩 | auxiliary terminal shield | Auxiliary terminal shield |  |
| 储能指示触点 | spring-charged indication contact | Springs charged limit switch contact (CH) |  |
| 防跳跃功能 | anti-pumping | Anti-pumping function |  |
| 手持式测试仪 | hand-held test kit | Hand-held test kit |  |
| 机械寿命 | mechanical endurance | Service life (Mechanical) |  |
| 电气寿命 | electrical endurance | Service life (Electrical) |  |
| 过载脱扣时间 | corresponding tripping time | Time setting tr (s) |  |
| 短延时脱扣时间 | corresponding intentional time-delay | Time setting tsd (s) |  |
| 瞬时最大脱扣时间 | maximum corresponding tripping time | Max break time |  |
| 接地故障脱扣时间 | corresponding tripping time | Time setting tg (s) |  |
| 辅助电路 | Auxiliary circuits | Auxiliary circuits |  |
| 辅助开关 | Auxiliary switches | Auxiliary contacts |  |
| 过电流脱扣器 | Overcurrent release | Trip unit |  |
| 过电流选择性 | Selectivity | Selectivity (Discrimination) |  |
| 全选择性 | total selectivity | Total selectivity (Complete selectivity) |  |
| 飞弧距离 | Arcing distance | Safety clearances |  |
| 湿热性能 | Damp heat capability | Relative humidity |  |
| 热带化 | Tropicalization | Humidity |  |
| 基本配电型脱扣器 | Basic distribution trip unit | Trip system (basic protection) |  |
| 电流表型脱扣器 | Ammeter trip unit | Trip system with current measurement (ammeter) |  |
| 功率型脱扣器 | Power monitoring trip unit | Trip system with energy measurement (energy metering) |  |
| 区域选择性联锁 | Zone selective interlocking | Zone selective interlocking (ZSI) |  |
| 热记忆 | Thermal memory | Thermal memory |  |
| 预报警 | Pre-alarm | Overload alarm |  |
| 负载卸载 | Load shedding | Load shedding |  |
| 继电器模块 | Relay unit | M2C programmable contacts |  |
| 电源模块 | Power supply unit | External 24 V DC power-supply module (AD) |  |
| 中性线互感器 | Neutral current transformer | External neutral CT (TCE) |  |
| 地电流互感器 | Earth current transformer | External sensor for earth-fault protection (TCE) |  |
| 抽屉座 | Withdrawable cradle | Chassis |  |
| 安全活门 | Safety shutters | Safety shutters (VO) |  |
| 摇动手柄 | Racking handle | Racking handle |  |
| 存放槽 | Racking handle storage slot | Racking-handle storage |  |
| 门框 | Door escutcheon | Escutcheon (CDP) |  |
| 熄灭电弧装置 | Arc extinction device | Arc chute |  |
| 扩展扩散端子 | Extended terminal spreaders | Spreaders |  |
| 相间隔板 | Interphase barrier | Interphase barrier |  |
| 挂锁装置 | Padlocking device | Padlocking; Padlockable |  |
| 选择性类别 {A\|B} | Selectivity category {A\|B} | Selectivity category B / Utilisation category B |  |
| {单\|二\|三\|四}极断路器 | {single\|two\|three\|four}-pole circuit-breaker | Four-pole circuit breaker / 4 pole breaker |  |
| {抽屉式\|固定式}空气断路器 | {Withdrawable\|Fixed} air circuit-breaker | Draw-out breaker / Fixed breaker |  |
| {抽屉式\|固定式}相间隔板 | {Withdrawable\|Fixed} interphase barrier | Interphase barriers (EIP) |  |
| 板后{水平\|垂直}接线 | Rear {horizontal\|vertical} connection | Rear horizontal connection / Rear vertical connection |  |
| 额定控制电路电源电压 | Rated control circuit supply voltage | Power supply voltage |  |
| 额定控制电路电压 | Rated control circuit voltage | Control voltage |  |
| 浪涌 | surges | Surges |  |
| 空气断路器 | Air circuit-breaker | Air circuit breaker (ACB) |  |
| 隔离位置锁定装置 | Disconnected-position locking device | Disconnected position locking by padlocks or keylocks (VSPD) / Chassis locking |  |
| 板前接线 | Front connection | Front connection |  |
| 外形尺寸 | Overall Dimensions | Dimensions (H x W x D) |  |
| 防护等级 | Degree of Protection | Degree of protection (IP30/IP40/IP54) |  |
<!-- AUTO:END competitor/schneider -->
