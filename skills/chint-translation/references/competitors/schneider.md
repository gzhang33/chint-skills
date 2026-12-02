# Schneider Electric ACB Terminology Reference (EasyPact MVS / EVS)

> **Competitor Isolation & Output Redline**: Load **only** when decoding Schneider Electric ACB catalogues (`EasyPact MVS` / `EVS`) or comparing CHINT / IEC terminology against Schneider Electric. **Never** copy Schneider-only accessory codes (`MX`, `XF`, `MN`, `OF`, `SDE`, `PF`, `MCH`, `VSPO`, `VSPD`, `VPEC`, `VCPO`, `EIP`, `VO`, `CDP`, `CP`, `AD`, `M2C`, `TCE`, `CB`, `OP`, `CE/CD/CT`), Schneider ordering meanings of shared codes (`VBP`, `CDM`), or non-IEC phrasing into CHINT deliverables—always map back to `IEC 60947-2:2024` + CHINT codes (`SHT`/`CEM`/`UVT`/`AX`/`AL`/`SPC`/`MOD`/`KL`/`DD`).
>
> **Source Basis**: `/Users/gianni/Documents/chint/Areas/竞品分析/data/pdfs/施耐德/施耐德_MVS.pdf` (*EasyPact MVS Catalog 2025*, 136 pp., 630–4000 A) & `/Users/gianni/Documents/chint/Areas/竞品分析/data/pdfs/施耐德/施耐德_EVS.pdf` (*EasyPact EVS Catalog 2020*, 92 pp., 800–4000 A). Terms absent from both catalogues are intentionally omitted.

## 1. High-Frequency IEC/CHINT vs Schneider Divergences

- **`withdrawable` vs `draw-out`**: IEC / CHINT standardizes **`withdrawable`** (`抽屉式`); Schneider catalogues predominantly use **`draw-out` / `drawout`** (`MVS p.12, 44`; `EVS p.12, 25`).
- **`withdrawable cradle` vs `chassis`**: CHINT uses **`withdrawable cradle`** (`抽屉座`); Schneider calls the fixed cradle assembly **`chassis`** (`MVS p.43, 47`; `EVS p.24, 28`), reserving `cradle` mainly for communication cradle-management contexts (`MVS p.31`).
- **Accessory Ordering Codes (`SHT/CEM/UVT/MOD/AX/AL/SPC` vs `MX/XF/MN/MCH/OF/SDE/PF`)**: Map Schneider `MX` → `Shunt release (SHT)`, `XF` → `Closing release (CEM)`, `MN` → `Undervoltage release (UVT)`, `MCH` → `Motor-operator (MOD)`, `OF` → `Auxiliary contact (AX)`, `SDE` → `Alarm switch (AL)`, and `PF` → `Ready-to-close contact (SPC)`.
- **`selectivity category` vs `utilisation category`**: `EVS p.14` and `MVS p.20` state `Selectivity category B`, whereas `MVS p.14, 16, 18` specification tables still print `Utilisation category` (`B`) (prohibited in CHINT output per IEC 60947-2 Cl. 4.1).
- **`mechanical/electrical endurance` vs `service life`**: CHINT datasheets use `mechanical endurance / electrical endurance` (`operating cycles`); Schneider uses **`Service life`** (`C/O cycles × 1000`, `MVS p.14`; `EVS p.14`).
- **`power loss` vs `power dissipation`**: IEC / CHINT standardizes **`Power loss`**; Schneider primarily uses **`Power dissipation`** alongside occasional `power loss` (`MVS p.59, 71`; `EVS p.48`).

## 2. Verified Terminology Matrix (Auto-Synced from Term Bank)

<!-- AUTO:BEGIN competitor/schneider -->
| GB/T 中文术语 | IEC 英文术语 | 施耐德英文术语 (MVS / EVS) | 样本出处与对照说明 |
| :--- | :--- | :--- | :--- |
| 空气断路器（分类：万能式） | air circuit-breaker | Air circuit breaker (ACB) | MVS p.1, 38, 110; EVS p.1 (无连字符) |
| 抽屉式断路器 | withdrawable circuit-breaker | Draw-out circuit breaker / Withdrawable | MVS p.12, 44, 110; EVS p.12, 25 (多用 Draw-out / Drawout) |
| 隔离开关 | switch-disconnector | Switch-disconnector | MVS p.4, 11, 12, 14 |
| 壳架等级 | frame size | Frame size | MVS p.3; EVS p.4, 7 |
| 断路器 | circuit-breaker | Circuit breaker / Circuit-breaker | MVS p.1, 4, 14; EVS p.1, 14 |
| 极限短路分断能力 / 相-中性线交流电压下的单极极限短路分断能力 (国标 2020 暂未收录，按 IEC 2024 译) / 运行短路分断能力 | ultimate short-circuit breaking capacity / individual pole ultimate short-circuit breaking capacity at phase-to-neutral AC voltage / service short-circuit breaking capacity | Ultimate breaking capacity (Icu) / — / Rated service breaking capacity (Ics) | MVS p.14, 16, 18; EVS p.14 (不含 Icu1) |
| 断开时间 | opening time | Breaking time | MVS p.14, 16, 18; EVS p.14 (脱扣指令至灭弧) |
| 复位时间 | resetting time | Max resettable time | MVS p.25, 27, 29; EVS p.19, 21 |
| 额定瞬时短路电流整定值 | instantaneous short-circuit current setting | Instantaneous pick-up (Ii) | MVS p.25, 27, 29; EVS p.19, 21 (表格作 Instantaneous Pick-up (A) Ii = In x …；MVS p.26, 61 作 Instantaneous pick-up / I i) |
| 过载电流整定值 | overload current setting | Current setting (Ir) | MVS p.12, 25, 27; EVS p.12, 19 |
| 短时动作电流 | short-time pick-up current setting | Short-time pick-up (Isd) | MVS p.25, 26, 27; EVS p.19, 21 |
| 可编程逻辑控制器 / 数字输入与输出 | programmable logic controller (PLC) / digital inputs and outputs | Programmable Logic Controller / Digital inputs / Digital outputs | MVS p.32, 36, 38 |
| 适合隔离 | suitable for isolation | Suitability for isolation | MVS p.14, 16, 18; EVS p.14 |
| 中性极 | neutral pole | 4th pole / Neutral conductor | MVS p.14, 16, 30; EVS p.14, 22, 66 |
| 机械寿命 / 电气寿命 | mechanical endurance / electrical endurance | Service life (Mechanical / Electrical) | MVS p.14, 16, 18; EVS p.14 (单位 C/O cycles × 1000) |
| 电流降容 | current derating | Temperature derating | MVS p.14, 16, 59, 71; EVS p.48 (EVS p.4 作 No derating below 40 °C) |
| 瞬时超越脱扣器 | instantaneous override | Integrated instantaneous protection (DIN) | MVS p.14; EVS p.14 (自保护瞬时定值，MVS p.16, 18 Frame 2 未列) |
| 过载脱扣时间 / 短延时脱扣时间 / 瞬时最大脱扣时间 / 接地故障脱扣时间 | corresponding tripping time / corresponding intentional time-delay / maximum corresponding tripping time / corresponding tripping time | Time setting tr (s) / Time setting tsd (s) / Max break time / Time setting tg (s) | MVS p.25, 27, 29; EVS p.19, 21 (MVS p.26, 28; EVS p.20 作 tripping delay) |
| 闭合脱扣器 | closing release | Closing release (XF) / Closing coil | MVS p.5, 13, 50, 51, 92; EVS p.4, 13, 30, 66 (正泰用 CEM，禁用 XF) |
| 报警开关 | alarm switch | Fault-trip indication contact (SDE) | MVS p.13, 44, 48, 92; EVS p.13, 25, 29, 66 (正泰用 AL，禁用 SDE) |
| 电源端和负载端 | line and load terminals | Source side / load side | MVS p.95; EVS p.68 (上下进线用 top / bottom, MVS p.61) |
| 拧紧力矩 | tightening torque | Tightening torque | MVS p.66, 75, 77 |
| 隔离位置 | disconnected position | Disconnected position | MVS p.12, 47, 49; EVS p.12, 28, 29 |
| 污染等级 | pollution degree | Degree of pollution / Pollution degree | MVS p.14, 16, 18; EVS p.5, 14 |
| 额定工作电压 | Rated operational voltage | Rated operational voltage (Ue) | MVS p.14, 16, 18; EVS p.14 |
| 额定绝缘电压 | Rated insulation voltage | Rated insulation voltage (Ui) | MVS p.14, 16, 18; EVS p.14 |
| 额定冲击耐受电压 | Rated impulse withstand voltage | Impulse withstand voltage (Uimp) | MVS p.14, 16, 18; EVS p.14 (省略 Rated) |
| 额定电流 | Rated current | Rated current (In) | MVS p.14, 16, 18; EVS p.14 |
| 额定极限短路分断能力 | Rated ultimate short-circuit breaking capacity | Ultimate breaking capacity (Icu) | MVS p.14, 16, 18; EVS p.14 (省略 Rated short-circuit) |
| 额定运行短路分断能力 | Rated service short-circuit breaking capacity | Rated service breaking capacity (Ics) | MVS p.14, 16, 18; EVS p.14 (省略 short-circuit) |
| 额定短时耐受电流 | Rated short-time withstand current | Rated short-time withstand current (Icw) | MVS p.14, 16, 18; EVS p.14 |
| 额定短路接通能力 | Rated short-circuit making capacity | Rated making capacity (Icm) | MVS p.14, 16, 18; EVS p.14 (省略 short-circuit) |
| 辅助电路 / 辅助开关 | Auxiliary circuits / Auxiliary switches | Auxiliary circuits / Auxiliary contacts | MVS p.49; EVS p.29 |
| 分励脱扣器 / 过电流脱扣器 / 欠电压脱扣器 / 闭合脱扣器 | Shunt release (8.2.1.2.3; GB 7.2.1.2.3) / Overcurrent release (instantaneous, definite time-delay, inverse time-delay, ground-fault IEC 2024) / Undervoltage release (8.2.1.2.2; GB 7.2.1.2.2) / Closing release (3.19; GB 2.23) | Opening release (MX) or Shunt release (MX) / Trip unit / MN voltage release or Undervoltage release (MN) / Closing release (XF) | MVS p.50–52, 92; EVS p.30–32, 66 (正泰统一用 SHT/UVT/CEM) |
| 额定控制电路电源电压 (Us) / 额定控制电路电压 (Uc) | Rated control circuit supply voltage / Rated control circuit voltage | Control voltage / Power supply voltage | MVS p.33, 54, 64 |
| 过电流选择性 / 全选择性 / 局部选择性 | Selectivity / total selectivity / partial selectivity | Selectivity (Discrimination) / Total selectivity (Complete selectivity) / — | MVS p.4, 5, 28, 102, 104; EVS p.4 (MVS p.28, 102, 104 作 Total selectivity；MVS p.4, 5; EVS p.4 作 Complete selectivity；MVS p.24; EVS p.69 用 discrimination) |
| 选择性极限电流 | Selectivity limit current | Selectivity limit (kA) | MVS p.102, 104–106 |
| 功耗 | Power loss | Power dissipation / Power loss | MVS p.59, 71; EVS p.48 |
| 固定式断路器 | Fixed Circuit Breaker | Fixed breaker / Fixed circuit breaker | MVS p.44, 120, 121; EVS p.7, 25, 81 |
| 极数 | Number of Poles | Number of poles | MVS p.14, 16, 18; EVS p.14, 78 |
| 选择性类别 B | Selectivity Category B | Selectivity category B (EVS) / Utilisation category B (MVS) | EVS p.14, MVS p.20 用 Selectivity category；MVS p.14, 16, 18 仍印 Utilisation category |
| 飞弧距离 / 零飞弧 | Arcing Distance / Zero Arcing | Safety clearances / — | MVS p.62, 74, 76 |
| 运行环境温度 | Ambient Operating Temperature Range | Ambient temperature / Operating temperature | MVS p.33, 36, 60; EVS p.5 |
| 海拔高度及降容系数 | Altitude & Altitude Derating Factors | Altitude (derating above 2000 m) | MVS p.60; EVS p.38 |
| 湿热性能 / 热带化 | Damp Heat Capability / Tropicalization | Relative humidity / Humidity | MVS p.36; EVS p.4, 5 (95% 湿度适应性，无 Tropicalization 字样) |
| 电磁兼容性 | Electromagnetic Compatibility (EMC) | Electromagnetic compatibility (EMC) / Electromagnetic disturbances | MVS p.60; EVS p.6 |
| 需要维修 | maintainable | With maintenance / Easily maintainable | MVS p.14, 16, 38; EVS p.14 |
| 不需要维修 | non-maintainable | Without maintenance / Maintenance-free | MVS p.5, 14; EVS p.4, 5, 14 |
| 主电路 | main circuit | Main circuit | MVS p.48; EVS p.29 |
| 四极断路器 | four-pole circuit-breaker | Four-pole circuit breaker / 4 pole breaker | MVS p.4, 24; EVS p.4, 18, 68 |
| 功率因数 | power factor | Power factor (PF) | MVS p.4, 23, 28 |
| 短延时 | short-time delay | Short-time delay / Short-time tripping delay | MVS p.24, 26, 28; EVS p.18, 20 |
| 控制电路 | control circuit | Control wiring | MVS p.59, 64; EVS p.42 |
| 时间-电流特性曲线 | time-current characteristic | Tripping curves | MVS p.99, 100, 109; EVS p.74 |
| 断路器闭合位置 | circuit-breaker, closed position | ON or OFF position / ON/OFF | MVS p.48; EVS p.29 (印 ON or OFF position；MVS p.13, 38, 44, 48, 54 印 ON/OFF 或 ON or OFF) |
| 断路器断开位置 | circuit-breaker, open position | OFF position / Open position (OFF) | MVS p.30, 46, 50; EVS p.25, 31 |
| 周围空气温度 | ambient air temperature | Ambient temperature | MVS p.60; EVS p.5 |
| 主触头 | main contacts | Main contacts | MVS p.50, 52; EVS p.32 (EVS p.5 作单数 arc-type main contact) |
| 隔离距离 | isolating distance | Minimum isolation distance | MVS p.48; EVS p.29 |
| 主触头位置指示 | indication of main contact position | ON/OFF indication | MVS p.13, 48; EVS p.13, 29 |
| 介电性能 | dielectric properties | Dielectric withstand | MVS p.29; EVS p.22 |
| 冲击耐受电压 | impulse withstand voltage | Impulse withstand voltage | MVS p.14, 16, 18; EVS p.14 |
| 操作循环 | operating cycle | Operating cycles / C/O cycles | MVS p.14, 56; EVS p.14, 34 |
| 振动试验 | vibration test | Resistance to sinusoidal vibrations | MVS p.36 (I/O 模块环境参数) |
| 冲击试验 | shock test | Shock resistance | MVS p.36 (I/O 模块环境参数) |
| 抗扰度 | immunity | Immunity to conducted or radiated disturbances | MVS p.22; EVS p.16 |
| 静电放电 | electrostatic discharges | Electrostatic discharges | MVS p.60 |
| 浪涌（EMC） | surges | Surges | MVS p.36 |
| 抽屉式断路器 / 固定式断路器 | Withdrawable air circuit-breaker / Fixed air circuit-breaker | Draw-out breaker / Fixed breaker | MVS p.12, 44; EVS p.12, 25 |
| 配电子式过电流脱扣器的空气断路器 | Air circuit-breaker with electronic trip unit | Circuit breaker equipped with ET trip system | MVS p.22; EVS p.16, 69 (EVS 称 equipped with Trip system) |
| 电子脱扣器 | Electronic trip unit (ETU) | ET trip system / Trip unit / Control unit | MVS p.12, 22, 30; EVS p.12, 16 |
| 基本配电型脱扣器 / 电流表型脱扣器 / 功率型脱扣器 / 谐波型脱扣器 | Basic distribution trip unit (M type) / Ammeter trip unit (A type) / Power monitoring trip unit (P type) / Harmonic analysis trip unit (H type) | ET trip system (basic protection) / ETA trip system (ammeter) / ETV trip system (energy metering) / — | MVS p.12, 22–28; EVS p.12, 16 (EVS 为 Trip system / Trip system A，无谐波型) |
| 过载长延时保护 | Long-time overload protection (L) | Long-time protection / Overload protection | MVS p.24, 25; EVS p.18, 19 |
| 短路短延时保护 | Short-time delay short-circuit protection (S) | Short-time protection | MVS p.24, 27; EVS p.18, 21 |
| 短路瞬时保护 | Instantaneous short-circuit protection (I) | Instantaneous protection | MVS p.24, 25; EVS p.18, 19 |
| 区域选择性联锁 / 热记忆 / Ig 指示器 | Zone selective interlocking (ZSI) / Thermal memory / Ig indicator | Zone selective interlocking (ZSI) / Thermal memory / — | MVS p.24, 26; EVS p.18, 20, 69 |
| 接地故障保护 | Ground-fault protection (G) | Earth-fault protection / Ground-fault protection | MVS p.24, 26; EVS p.18, 68 |
| 中性极保护 | Neutral pole protection (N) | Neutral protection | MVS p.24, 26; EVS p.18, 68 |
| 预报警 / 负载卸载 | Pre-alarm / Load shedding | Overload alarm / Load shedding | MVS p.24, 26, 55; EVS p.18, 20 |
| 分励脱扣器 | Shunt release (SHT) | Opening release (MX) / Shunt release (MX) | MVS p.5, 13, 50, 51, 92; EVS p.4, 13, 30, 66 (正泰用 SHT，禁用 MX) |
| 欠电压脱扣器 | Undervoltage release (UVT) | MN voltage release / Undervoltage release (MN) | MVS p.13, 52, 92; EVS p.4, 13, 32, 66 (正泰用 UVT，禁用 MN) |
| 辅助触头 | Auxiliary contact (AX) | ON/OFF indication contacts (OF) | MVS p.13, 44, 48, 93; EVS p.13, 25, 29, 67 (正泰用 AX，禁用 OF) |
| 按钮锁定装置 | Pushbutton lock-out cover (VBP) | Pushbutton locking (VBP) / Pushbutton locking device | MVS p.12, 44, 46, 131; EVS p.12, 25, 27, 86 |
| 欠电压延时脱扣器 | Undervoltage time-delay release (UVTR) | MN delay unit (adjustable / non-adjustable) | MVS p.52, 124, 129; EVS p.32, 84 (MVS/EVS p.13 作 Adjustable or non-adjustable delay) |
| 电动机操作机构 | Motor-operator (MOD) | Gear motor (MCH) / Electric motor (MCH) | MVS p.13, 50, 51, 92; EVS p.13, 31, 66 (正泰用 MOD，禁用 MCH) |
| 合闸准备就绪触点 | Ready-to-close contact (SPC) | Ready-to-close contact (PF) | MVS p.13, 45, 50, 92; EVS p.13, 66 (正泰用 SPC，禁用 PF) |
| 位置信号指示装置 | Position signal indicating device (PSID) | Position indicator | MVS p.47 (抽屉座前面板机械位置指示) |
| 抽屉座位置触点 | Cradle position contact (AUP) | Connected, disconnected and test position carriage switches (CE, CD & CT) / Chassis contacts | MVS p.13, 45, 49, 93; EVS p.13, 26, 29, 67 |
| 隔离位置锁定装置（三位置锁） | Disconnected-position locking device (DSPL) | Disconnected position locking by padlocks or keylocks (VSPD) / Chassis locking | MVS p.12, 44, 47, 125; EVS p.12, 25, 28, 85 (挂锁亦标 VCPO) |
| 本体钥匙锁 | Key lock (KL) | OFF-position locking by keylocks (VSPO) | MVS p.12, 44, 46, 126; EVS p.12, 25, 27, 86 (正泰用 KL) |
| 位置门联锁 | Position door interlock (PDIL) | Door interlock (VPEC) | MVS p.12, 44, 47, 63; EVS p.12, 25, 41 (连接/试验位置禁开门) |
| 钢缆机械联锁 | Cable mechanical interlock (MI) | Mechanical interlocking using cables / Cable interlocking | MVS p.13, 53, 132; EVS p.13, 33, 87 |
| 抽屉式相间隔板 / 固定式相间隔板 | Withdrawable interphase barrier (DD) / Fixed interphase barrier (FD) | Interphase barriers (EIP) | MVS p.12, 43, 44; EVS p.12, 24, 25 (抽屉/固定通用) |
| 透明防护罩 | Transparent protective cover (TSC) | Transparent cover for escutcheon (CP) | MVS p.13, 45, 56, 126; EVS p.13, 26, 34, 86 (IP54/IK10) |
| 操作计数器 | Operation counter (CDM) | Mechanical operation counter (CDM) / Operation counter (CDM) | MVS p.13, 45, 56, 131; EVS p.13, 26, 34 |
| 继电器模块 / 电源模块 | Relay unit (RU) / Power supply unit (PSU) | M2C programmable contacts / External 24 V DC power-supply module (AD) | MVS p.4, 30, 49, 122; EVS p.12, 22, 70 |
| 中性线互感器 / 地电流互感器 / 剩余电流互感器 | Neutral current transformer (CTN) / Earth current transformer (ECT) / Residual current transformer (RCT) | External neutral CT (TCE) / External sensor for earth-fault protection (TCE) / — | MVS p.30, 92, 122; EVS p.22, 66, 68, 82 |
| 抽屉座 / 安全活门 / 摇动手柄 / 存放槽 / 门框 / 熄灭电弧装置 | Withdrawable cradle / Safety shutters / Racking handle / Racking handle storage slot / Door escutcheon / Arc extinction device | Chassis / Safety shutters (VO) / Racking handle / Racking-handle storage / Escutcheon (CDP) / Arc chute | MVS p.43, 45, 47, 56, 76; EVS p.6, 13, 24, 28, 85 |
| 手动操作机构 | Manual Operating Mechanism | Manually operated | MVS p.110; EVS p.78 |
| 连接位置 | Connected Position | Connected position | MVS p.12, 47, 49; EVS p.12, 28, 29 |
| 试验位置 | Test Position | Test position | MVS p.12, 47, 49; EVS p.12, 28, 29 |
| 外形尺寸 (宽×高×深) | Overall Dimensions (W × H × D) | Dimensions (H x W x D) | MVS p.14, 16, 18; EVS p.14 (施耐德顺序为 H×W×D) |
| 防护等级 (IP30/IP40/IP54) | Degree of Protection (IP30/IP40/IP54) | Degree of protection (IP30/IP40/IP54) | MVS p.33, 43, 55, 56; EVS p.24, 34 |
| 储能操作 | stored energy operation | Spring mechanism | MVS p.38, 51; EVS p.31 |
| 有效值互感器 | RMS sensing | True rms | MVS p.24, 26, 28; EVS p.18, 20 |
| 隔离触头 | isolating contacts | Disconnecting contact cluster | MVS p.43; EVS p.24 |
<!-- AUTO:END competitor/schneider -->
