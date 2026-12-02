# Schneider Electric ACB Terminology Comparison (`schneider.md`)

> **Competitor Isolation & Output Redline**: Load **only** when decoding Schneider Electric ACB technical documents or comparing CHINT / IEC terminology against Schneider Electric. **Never** copy Schneider-only accessory codes (`MX`, `XF`, `MN`, `OF`, `SDE`, `PF`, `MCH`, `VSPO`, `VSPD`, `VPEC`, `VCPO`, `EIP`, `VO`, `CDP`, `CP`, `AD`, `M2C`, `TCE`, `CB`, `OP`, `CE/CD/CT`), Schneider ordering meanings of shared codes (`VBP`, `CDM`), or non-IEC phrasing into CHINT deliverables—always map back to `IEC 60947-2:2024` + CHINT codes (`SHT`/`CEM`/`UVT`/`AX`/`AL`/`SPC`/`MOD`/`KL`/`DD`).
>
> **Scope**: Abstracted competitor ACB terminology comparison (catalogue editions, current ratings, page citations, and local file paths stripped; auto-synced from the built-in term bank).

## 1. High-Frequency IEC/CHINT vs Schneider Divergences

- **`withdrawable` vs `draw-out`**: IEC / CHINT standardizes **`withdrawable`** (`抽屉式`); Schneider ACB catalogues predominantly use **`draw-out` / `drawout`**.
- **`withdrawable cradle` vs `chassis`**: CHINT uses **`withdrawable cradle`** (`抽屉座`); Schneider calls the fixed cradle assembly **`chassis`**, reserving `cradle` mainly for communication cradle-management contexts.
- **Accessory Ordering Codes (`SHT/CEM/UVT/MOD/AX/AL/SPC` vs `MX/XF/MN/MCH/OF/SDE/PF`)**: Map Schneider `MX` → `Shunt release (SHT)`, `XF` → `Closing release (CEM)`, `MN` → `Undervoltage release (UVT)`, `MCH` → `Motor-operator (MOD)`, `OF` → `Auxiliary contact (AX)`, `SDE` → `Alarm switch (AL)`, and `PF` → `Ready-to-close contact (SPC)`.
- **`selectivity category` vs `utilisation category`**: Newer Schneider ACB specs align with `Selectivity category B`, whereas some Schneider specification tables still print `Utilisation category` (`B`) (prohibited in CHINT output per IEC 60947-2 Cl. 4.1).
- **`mechanical/electrical endurance` vs `service life`**: CHINT datasheets use `mechanical endurance / electrical endurance` (`operating cycles`); Schneider uses **`Service life`** (`C/O cycles × 1000`).
- **`power loss` vs `power dissipation`**: IEC / CHINT standardizes **`Power loss`**; Schneider primarily uses **`Power dissipation`** alongside occasional `power loss`.

## 2. Verified Competitor Terminology Matrix (Auto-Synced from Term Bank)

<!-- AUTO:BEGIN competitor/schneider -->
| GB/T 中文术语 | IEC 英文术语 | 施耐德英文术语 | 对照与合规红线说明 |
| :--- | :--- | :--- | :--- |
| 空气断路器（分类：万能式） | air circuit-breaker | Air circuit breaker (ACB) | 无连字符 |
| 抽屉式断路器 | withdrawable circuit-breaker | Draw-out circuit breaker / Withdrawable | 多用 Draw-out / Drawout |
| 隔离开关 | switch-disconnector | Switch-disconnector | — |
| 壳架等级 | frame size | Frame size | — |
| 断路器 | circuit-breaker | Circuit breaker / Circuit-breaker | — |
| 极限短路分断能力 / 相-中性线交流电压下的单极极限短路分断能力 (国标 2020 暂未收录，按 IEC 2024 译) / 运行短路分断能力 | ultimate short-circuit breaking capacity / individual pole ultimate short-circuit breaking capacity at phase-to-neutral AC voltage / service short-circuit breaking capacity | Ultimate breaking capacity (Icu) / — / Rated service breaking capacity (Ics) | 不含 Icu1 |
| 断开时间 | opening time | Breaking time | 脱扣指令至灭弧 |
| 复位时间 | resetting time | Max resettable time | — |
| 额定瞬时短路电流整定值 | instantaneous short-circuit current setting | Instantaneous pick-up (Ii) | 参数表作 Instantaneous Pick-up (A) Ii = In x …，或 Instantaneous pick-up |
| 过载电流整定值 | overload current setting | Current setting (Ir) | — |
| 短时动作电流 | short-time pick-up current setting | Short-time pick-up (Isd) | — |
| 可编程逻辑控制器 / 数字输入与输出 | programmable logic controller (PLC) / digital inputs and outputs | Programmable Logic Controller / Digital inputs / Digital outputs | — |
| 适合隔离 | suitable for isolation | Suitability for isolation | — |
| 中性极 | neutral pole | 4th pole / Neutral conductor | — |
| 机械寿命 / 电气寿命 | mechanical endurance / electrical endurance | Service life (Mechanical / Electrical) | 单位 C/O cycles × 1000 |
| 电流降容 | current derating | Temperature derating | 部分系列亦标 No derating below 40 °C |
| 瞬时超越脱扣器 | instantaneous override | Integrated instantaneous protection (DIN) | 自保护瞬时定值，部分高壳架规格未列 |
| 过载脱扣时间 / 短延时脱扣时间 / 瞬时最大脱扣时间 / 接地故障脱扣时间 | corresponding tripping time / corresponding intentional time-delay / maximum corresponding tripping time / corresponding tripping time | Time setting tr (s) / Time setting tsd (s) / Max break time / Time setting tg (s) | 部分章节亦作 tripping delay |
| 闭合脱扣器 | closing release | Closing release (XF) / Closing coil | 正泰用 CEM，禁用 XF |
| 报警开关 | alarm switch | Fault-trip indication contact (SDE) | 正泰用 AL，禁用 SDE |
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
| 辅助电路 / 辅助开关 | Auxiliary circuits / Auxiliary switches | Auxiliary circuits / Auxiliary contacts | — |
| 分励脱扣器 / 过电流脱扣器 / 欠电压脱扣器 / 闭合脱扣器 | Shunt release (8.2.1.2.3; GB 7.2.1.2.3) / Overcurrent release (instantaneous, definite time-delay, inverse time-delay, ground-fault IEC 2024) / Undervoltage release (8.2.1.2.2; GB 7.2.1.2.2) / Closing release (3.19; GB 2.23) | Opening release (MX) or Shunt release (MX) / Trip unit / MN voltage release or Undervoltage release (MN) / Closing release (XF) | 正泰统一用 SHT/UVT/CEM |
| 额定控制电路电源电压 (Us) / 额定控制电路电压 (Uc) | Rated control circuit supply voltage / Rated control circuit voltage | Control voltage / Power supply voltage | — |
| 过电流选择性 / 全选择性 / 局部选择性 | Selectivity / total selectivity / partial selectivity | Selectivity (Discrimination) / Total selectivity (Complete selectivity) / — | 分别使用 Total selectivity / Complete selectivity / discrimination |
| 选择性极限电流 | Selectivity limit current | Selectivity limit (kA) | — |
| 功耗 | Power loss | Power dissipation / Power loss | — |
| 固定式断路器 | Fixed Circuit Breaker | Fixed breaker / Fixed circuit breaker | — |
| 极数 | Number of Poles | Number of poles | — |
| 选择性类别 B | Selectivity Category B | Selectivity category B / Utilisation category B | — |
| 飞弧距离 / 零飞弧 | Arcing Distance / Zero Arcing | Safety clearances / — | — |
| 运行环境温度 | Ambient Operating Temperature Range | Ambient temperature / Operating temperature | — |
| 海拔高度及降容系数 | Altitude & Altitude Derating Factors | Altitude (derating above 2000 m) | — |
| 湿热性能 / 热带化 | Damp Heat Capability / Tropicalization | Relative humidity / Humidity | 95% 湿度适应性，无 Tropicalization 字样 |
| 电磁兼容性 | Electromagnetic Compatibility (EMC) | Electromagnetic compatibility (EMC) / Electromagnetic disturbances | — |
| 需要维修 | maintainable | With maintenance / Easily maintainable | — |
| 不需要维修 | non-maintainable | Without maintenance / Maintenance-free | — |
| 主电路 | main circuit | Main circuit | — |
| 四极断路器 | four-pole circuit-breaker | Four-pole circuit breaker / 4 pole breaker | — |
| 功率因数 | power factor | Power factor (PF) | — |
| 短延时 | short-time delay | Short-time delay / Short-time tripping delay | — |
| 控制电路 | control circuit | Control wiring | — |
| 时间-电流特性曲线 | time-current characteristic | Tripping curves | — |
| 断路器闭合位置 | circuit-breaker, closed position | ON or OFF position / ON/OFF | 常见表述为 ON or OFF position / ON/OFF |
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
| 浪涌（EMC） | surges | Surges | — |
| 抽屉式断路器 / 固定式断路器 | Withdrawable air circuit-breaker / Fixed air circuit-breaker | Draw-out breaker / Fixed breaker | — |
| 配电子式过电流脱扣器的空气断路器 | Air circuit-breaker with electronic trip unit | Circuit breaker equipped with trip system | 部分系列称 equipped with Trip system |
| 电子脱扣器 | Electronic trip unit (ETU) | Trip system / Trip unit / Control unit | — |
| 基本配电型脱扣器 / 电流表型脱扣器 / 功率型脱扣器 / 谐波型脱扣器 | Basic distribution trip unit (M type) / Ammeter trip unit (A type) / Power monitoring trip unit (P type) / Harmonic analysis trip unit (H type) | Trip system (basic protection) / Trip system with current measurement (ammeter) / Trip system with energy measurement (energy metering) / — | 部分系列称 Trip system / Trip system A，无谐波型 |
| 过载长延时保护 | Long-time overload protection (L) | Long-time protection / Overload protection | — |
| 短路短延时保护 | Short-time delay short-circuit protection (S) | Short-time protection | — |
| 短路瞬时保护 | Instantaneous short-circuit protection (I) | Instantaneous protection | — |
| 区域选择性联锁 / 热记忆 / Ig 指示器 | Zone selective interlocking (ZSI) / Thermal memory / Ig indicator | Zone selective interlocking (ZSI) / Thermal memory / — | — |
| 接地故障保护 | Ground-fault protection (G) | Earth-fault protection / Ground-fault protection | — |
| 中性极保护 | Neutral pole protection (N) | Neutral protection | — |
| 预报警 / 负载卸载 | Pre-alarm / Load shedding | Overload alarm / Load shedding | — |
| 分励脱扣器 | Shunt release (SHT) | Opening release (MX) / Shunt release (MX) | 正泰用 SHT，禁用 MX |
| 欠电压脱扣器 | Undervoltage release (UVT) | MN voltage release / Undervoltage release (MN) | 正泰用 UVT，禁用 MN |
| 辅助触头 | Auxiliary contact (AX) | ON/OFF indication contacts (OF) | 正泰用 AX，禁用 OF |
| 按钮锁定装置 | Pushbutton lock-out cover (VBP) | Pushbutton locking (VBP) / Pushbutton locking device | — |
| 欠电压延时脱扣器 | Undervoltage time-delay release (UVTR) | MN delay unit (adjustable / non-adjustable) | 部分章节概览作 Adjustable or non-adjustable delay |
| 电动机操作机构 | Motor-operator (MOD) | Gear motor (MCH) / Electric motor (MCH) | 正泰用 MOD，禁用 MCH |
| 合闸准备就绪触点 | Ready-to-close contact (SPC) | Ready-to-close contact (PF) | 正泰用 SPC，禁用 PF |
| 位置信号指示装置 | Position signal indicating device (PSID) | Position indicator | 抽屉座前面板机械位置指示 |
| 抽屉座位置触点 | Cradle position contact (AUP) | Connected, disconnected and test position carriage switches (CE, CD & CT) / Chassis contacts | — |
| 隔离位置锁定装置（三位置锁） | Disconnected-position locking device (DSPL) | Disconnected position locking by padlocks or keylocks (VSPD) / Chassis locking | 挂锁亦标 VCPO |
| 本体钥匙锁 | Key lock (KL) | OFF-position locking by keylocks (VSPO) | 正泰用 KL |
| 位置门联锁 | Position door interlock (PDIL) | Door interlock (VPEC) | 连接/试验位置禁开门 |
| 钢缆机械联锁 | Cable mechanical interlock (MI) | Mechanical interlocking using cables / Cable interlocking | — |
| 抽屉式相间隔板 / 固定式相间隔板 | Withdrawable interphase barrier (DD) / Fixed interphase barrier (FD) | Interphase barriers (EIP) | 抽屉/固定通用 |
| 透明防护罩 | Transparent protective cover (TSC) | Transparent cover for escutcheon (CP) | IP54/IK10 |
| 操作计数器 | Operation counter (CDM) | Mechanical operation counter (CDM) / Operation counter (CDM) | — |
| 继电器模块 / 电源模块 | Relay unit (RU) / Power supply unit (PSU) | M2C programmable contacts / External 24 V DC power-supply module (AD) | — |
| 中性线互感器 / 地电流互感器 / 剩余电流互感器 | Neutral current transformer (CTN) / Earth current transformer (ECT) / Residual current transformer (RCT) | External neutral CT (TCE) / External sensor for earth-fault protection (TCE) / — | — |
| 抽屉座 / 安全活门 / 摇动手柄 / 存放槽 / 门框 / 熄灭电弧装置 | Withdrawable cradle / Safety shutters / Racking handle / Racking handle storage slot / Door escutcheon / Arc extinction device | Chassis / Safety shutters (VO) / Racking handle / Racking-handle storage / Escutcheon (CDP) / Arc chute | — |
| 手动操作机构 | Manual Operating Mechanism | Manually operated | — |
| 连接位置 | Connected Position | Connected position | — |
| 试验位置 | Test Position | Test position | — |
| 外形尺寸 (宽×高×深) | Overall Dimensions (W × H × D) | Dimensions (H x W x D) | 施耐德顺序为 H×W×D |
| 防护等级 (IP30/IP40/IP54) | Degree of Protection (IP30/IP40/IP54) | Degree of protection (IP30/IP40/IP54) | — |
| 储能操作 | stored energy operation | Spring mechanism | — |
| 有效值互感器 | RMS sensing | True rms | — |
| 隔离触头 | isolating contacts | Disconnecting contact cluster | — |
<!-- AUTO:END competitor/schneider -->
