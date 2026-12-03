# Bilingual Term Aliases & Variant Lookup Index (`term_aliases.md`)

> **Lookup & Decoding Reference Only**: Standard reference tables ([iec_60947_2_standard.md](iec_60947_2_standard.md), [iec_annexes.md](iec_annexes.md), [acb.md](departments/acb.md), [mccb.md](departments/mccb.md), [us.md](regions/us.md)) display **only** each standard's canonical terms. This index collects Chinese aliases (`中文别名`) and English aliases (`英文别名`, including industry synonyms, cross-standard variants, and legacy/competitor terms) solely for lookup, reverse translation, and decoding.
>
> **Strict Redline**: Any item suffixed with `[禁用]` is a forbidden mistranslation, legacy error, or competitor code — **never output `[禁用]` items or non-canonical aliases in clean `ZH→EN` / `EN→ZH` target text**. Automated runtime defect linting remains governed solely by [audit_blacklist.md](audit_blacklist.md).

<!-- AUTO:BEGIN aliases/bilingual -->
| Scope | GB/T 中文术语 | 中文别名 | IEC 英文术语 | 英文别名 |
| :--- | :--- | :--- | :--- | :--- |
| common | 抽屉式断路器 | 抽出式断路器、可抽出式断路器 | withdrawable circuit-breaker | withdrawable; withdrawable version; draw-out; drawout; draw-out version; draw-out circuit breaker; drawout-mounted circuit breaker; draw-out circuit breakers; withdrawable circuit breaker; moving part; draw-out with chassis; draw-out without chassis; drawer type |
| common | 隔离开关 | 负荷隔离开关、空气隔离开关 | switch-disconnector | molded-case switch; switch disconnector |
| common | 壳架等级 | 壳架电流、框架等级、壳架等级额定电流、Inm | frame size | frame current; rated frame current; frame rating; Inm |
| common | 断路器 | — | circuit-breaker | circuit breaker |
| common | 带熔断器的断路器 | — | integrally fused circuit-breaker | fused circuit breaker; integrally fused circuit breaker |
| common | 限流断路器 | — | current-limiting circuit-breaker | current-limiting circuit breaker |
| common | 插入式断路器 | — | plug-in circuit-breaker | plug-in; plug-in circuit breaker |
| common | 塑料外壳式断路器 | 塑壳断路器 | Moulded-case circuit-breaker | molded-case circuit breaker; moulded case circuit-breaker; molded case circuit breaker; MCCB; molded-case circuit-breaker; moulded-case circuit breaker; plastic shell breaker [禁用]; plastic case breaker [禁用]; molded-case circuit-breaker (MCCB); Moulded-case circuit breaker (MCCB); Moulded-case circuit-breaker (MCCB) |
| common | 带防止闭合的闭锁装置的断路器 | — | circuit-breaker with lock-out device preventing closing | circuit breaker with lock-out device preventing closing |
| common | 断开时间 | 分闸时间、通断时间 | opening time | tripping time |
| common | 断路器的 I²t 特性 | — | I²t characteristic of a circuit-breaker | Let-Through Versus Prospective Current Curve; I²t characteristic of a circuit breaker; I2t |
| common | 复位时间 | 可返回时间、返回时间 | resetting time | resettable time; reset time; max resettable time |
| common | 额定瞬时短路电流整定值 | — | instantaneous short-circuit current setting | Instantaneous Pickup Setting; Instantaneous pick-up (Ii); Current setting values for instantaneous operation |
| common | 过载电流整定值 | 电流整定值、电流整定值范围 | overload current setting | Current Setting; Long-Time Pickup; Current setting (Ir); Ir current setting range |
| common | 短时动作电流 | — | short-time pick-up current setting | Short-Time Pickup; Short-time pick-up (Isd); Isd current setting range |
| common | 适合隔离 | 隔离功能 | suitable for isolation | Suitability for isolation; Applicable to Isolation |
| common | 脱扣位置 | 分闸脱扣状态 | tripped position | trip position |
| common | 中性极 | 不带保护的中性极、有标记的中性极、N相、中相、四相 | neutral pole | neutral; solid neutral; N-pole; 4th pole; neutral conductor; N-conductor; N conductor |
| common | 不适用于 IT 系统 | IT 系统禁用标志 | not suitable for use in IT systems | — |
| common | 电流降容 | 降容使用 | current derating | derating; temperature derating |
| common | 自由脱扣 | 自由脱扣机构 | trip-free | trip-free circuit breaker |
| common | 瞬时超越脱扣器 | 瞬时越级脱扣、瞬时自保护脱扣、高瞬动保护、极限瞬动保护、Override | instantaneous override | Integrated instantaneous protection; Integrated instantaneous protection (DIN) |
| common | 保护分隔电路 | 安全隔离保护分隔 | circuits with protective separation | — |
| common | 接通电流脱扣器 | MCR保护、合闸速断、高速瞬时保护、合闸涌流脱扣器 [禁用] | making-current release | MCR; Making Current Tripping Protection Function |
| common | 闭合脱扣器 | 闭合线圈、闭合电磁铁、合闸电磁铁、合闸线圈 | Closing release | Closing release (XF); Closed electromagnet; closing coil; closing solenoid; close electromagnet; closing electromagnet; closing magnet; XF; closing release |
| common | 报警开关 | 故障跳闸触点、故障触点、故障脱扣指示触点、报警触头 | Alarm switch | fault-trip indication contact; trip alarm contact; trip alarm switch; tripped signaling switch; fault trip indicator contact; alarm contact; Trip Alarm Contact (Fault trip indicator contact); SDE; Fault-trip indication contact (SDE); Alarm Switch |
| common | 电源端和负载端 | 电源端与负载端、进线端与出线端 | line and load terminals | source side / load side; supply side / load side; Source side; load side; supply side |
| common | 拧紧力矩 | 紧固力矩、接线拧紧力矩 | tightening torque | fastening torque; torque |
| common | 电气间隙与爬电距离 | 绝缘间隙与爬电距 | clearances and creepage distances | spacings; electrical clearance |
| common | 隔离位置 | 抽出位置、分离位置 | disconnected position | separation position |
| common | 污染等级 | 环境污染等级 | pollution degree | degree of pollution; pollution grade |
| common | 基准温度 | 热脱扣基准环境温度 | reference temperature | calibration temperature |
| common | 额定工作电压 | 工作电压 | Rated operational voltage | rated voltage; Rated operational voltage (Ue) |
| common | 额定绝缘电压 | 绝缘电压 | Rated insulation voltage | Rated insulation voltage (Ui) |
| common | 额定冲击耐受电压 | 冲击电压、雷电冲击电压 | Rated impulse withstand voltage | Impulse withstand voltage (Uimp) |
| common | 额定电流 | 工作电流、脱扣器基准电流 | Rated current | Rated Current (In) |
| common | 额定极限短路分断能力 | 极限分断能力 | Rated ultimate short-circuit breaking capacity | interrupting rating; ultimate breaking capacity; Ultimate breaking capacity (Icu); Rated Ultimate Short Circuit Breaking Capacity; ultimate short-circuit breaking capacity |
| common | 额定运行短路分断能力 | 运行分断能力、运行短路能力 | Rated service short-circuit breaking capacity | rated service breaking capacity; Rated service breaking capacity (Ics); Rated Service short Circuit Breaking Capacity |
| common | 额定短时耐受电流 | 短时耐受电流、热稳定电流 | Rated short-time withstand current | short-time current rating; Rated short-time withstand current (Icw) |
| common | 额定短路接通能力 | 短路接通峰值电流 | Rated short-circuit making capacity | rated making capacity; Rated making capacity (Icm); closed capacity [禁用] |
| common | 约定自由空气发热电流 | 约定发热电流 | Conventional free air thermal current | Rated heating current [禁用] |
| common | 选择性极限电流 | — | Selectivity limit current | Selectivity limit (kA) |
| common | 后备保护 | — | Back-up protection | series-connected; series rated; Series-Connected (Series Rated) |
| common | 交接电流 | — | Take-over current | crossover current |
| common | 额定限制短路电流 | — | Rated conditional short-circuit current | short-circuit current rating; SCCR; Short-Circuit Current Rating (SCCR) |
| common | 功耗 | 发热功耗、功率损耗 | Power loss | power dissipation; power consumption |
| common | 固定式断路器 | 固定安装断路器 | fixed circuit-breaker | fixed circuit-breaker; fixed breaker; fixed type; fixed-mounted; fixed version; stationary-mounted device; fixed-mounted version; fixed-mounted circuit breaker |
| common | 极数 | 极数代号、相数 | Number of Poles | Multipole |
| common | 运行环境温度 | 使用温度范围 | Ambient Operating Temperature Range | ambient operating temperature; operating temperature |
| common | 海拔高度及降容系数 | 高原降容 | Altitude & Altitude Derating Factors | Altitude (derating above 2000 m); Altitude Derating Table |
| common | 电磁兼容性 | EMC性能 | Electromagnetic compatibility | Electromagnetic disturbances; electromagnetic compatibility; Electromagnetic Compatibility (EMC) |
| common | 需要维修 | 有维护 | maintainable | With maintenance; Easily maintainable |
| common | 不需要维修 | 免维护 | non-maintainable | Without maintenance; Maintenance-free |
| common | 额定不间断电流 | — | rated uninterrupted current | Continuous Current Rating |
| common | 功率因数 | — | power factor | Power factor (PF) |
| common | 短延时 | — | short-time delay | Short-time tripping delay |
| common | 控制电路 | 控制回路 | control circuit | Control wiring |
| common | 气动控制电路 | 气动或电动-气动控制电路 | air-supply control circuits | — |
| common | 时间-电流特性曲线 | — | time-current characteristic | trip curve; tripping curves; tripping characteristic; tripping characteristic curve |
| common | 内装熔断器 | — | integral fuse | Integral Fuses |
| common | 断路器闭合位置 | 合闸位置 | circuit-breaker, closed position | Closed Position; ON position |
| common | 断路器断开位置 | 分闸位置 | circuit-breaker, open position | Open Position; OFF position; Open position (OFF) |
| common | 保护接地端子 | — | protective earth terminal | equipment grounding terminal; PE |
| common | 截断电流 | — | cut-off current | peak let-through current |
| common | 允通能量 | — | let-through energy | amperes squared seconds |
| common | 预期电流 | — | prospective current | available current; Prospective Current (Available Current) |
| common | 周围空气温度 | 环境温度、环境空气温度 | ambient air temperature | Ambient Temperature |
| common | 主触头 | — | main contacts | Main contact |
| common | 隔离距离 | — | isolating distance | Minimum isolation distance |
| common | 主触头位置指示 | — | indication of main contact position | Position Indication; ON/OFF indication |
| common | 温升极限 | 允许温升、温升限值 | temperature-rise limits | Maximum Acceptable Temperature Rise; Temperature Rise Limit; temperature rise |
| common | 介电性能 | — | dielectric properties | Dielectric withstand |
| common | 工频耐受电压 | 工频耐压 | power-frequency withstand voltage | Power frequency withstand voltage |
| common | 过载性能 | — | overload performance | Overload Test |
| common | 操作性能能力 | — | operational performance capability | endurance test |
| common | 操作循环 | 操作次数、操作频率、操作频次 | operating cycle | Operating Cycles; C/O cycles |
| common | 脱扣极限和特性试验 | — | tripping limits and characteristics | Calibration Test |
| common | 综合试验程序 | 试验程序Ⅵ | Combined test sequence | — |
| common | 临界直流负载电流试验 | 试验程序Ⅶ、临界直流电流试验 | Critical DC load current test | — |
| common | 不带电操作性能 | 不带电操作性能能力、不通电流的操作性能 | operational performance capability without current | — |
| common | 带电操作性能 | 带电操作性能能力、通电流的操作性能 | operational performance capability with current | — |
| common | 工频恢复电压 | — | power-frequency recovery voltage | Recovery Voltage |
| common | 振动试验 | — | vibration test | Resistance to sinusoidal vibrations |
| common | 冲击试验 | — | shock test | Shock resistance |
| common | 短路保护电器 | 短路保护装置 | short-circuit protective device | SCPD |
| common | 接地故障电流 | — | earth fault current | ground-fault current |
| common | 剩余动作电流 | — | residual operating current | Operating current |
| common | 剩余短路接通和分断能力 | 剩余短路通断能力 | residual short-circuit making and breaking capacity | — |
| common | 额定剩余动作电流 | — | rated residual operating current | leakage trip value |
| common | 额定剩余短路接通和分断能力 | 额定剩余短路通断能力 | rated residual short-circuit making and breaking capacity | residual making and breaking capacity |
| common | 抗扰度 | — | immunity | Immunity to conducted or radiated disturbances |
| common | 射频电磁场辐射 | 射频辐射电磁场 | radiated RF electromagnetic fields | Radiated Radio-Frequency Electromagnetic Fields |
| common | 电快速瞬变/脉冲群 | — | electrical fast transients/bursts | Electrical Fast Transient & Burst |
| common | 射频场感应的传导骚扰 | — | conducted disturbances induced by RF fields | Conducted Disturbances Induced by Radio-Frequency Fields |
| common | 原体断路器 | — | equivalent circuit-breaker | equivalent circuit breaker |
| common | 过电流保护装置 | — | overcurrent protective device | OCPD |
| common | 直流断路器 | 直流万能式断路器 | DC circuit-breaker | DC circuit breaker |
| common | 过电压类别 | 安装类别 | overvoltage category | over voltage; over-tension |
| common | 释放电压 | — | drop-out voltage | release voltage |
| common | 分断电流 | — | breaking current | breaking current (of a switching device or a fuse) |
| acb | 配电子式过电流脱扣器的空气断路器 | 智能型万能式断路器 | Air circuit-breaker with electronic trip unit | circuit breaker equipped with trip system; Air circuit breaker with electronic trip unit; intelligent air circuit-breaker; intelligent air circuit breaker |
| acb | 过载长延时保护 | 反时限过载保护、L段保护、过载保护 | Long-time overload protection | long-time pickup & delay; long-time protection; overload protection; Overload long-time delay protection; Long-time overload protection (L) |
| acb | 短路短延时保护 | 短延时短路保护、S段保护、短路延时保护 | Short-time delay short-circuit protection | short-time pickup & delay; short-time protection; Short-circuit short-time delay protection; I2t protection; I2t-ON; I2t-OFF; short-time delayed short-circuit protection; short-time-delayed short-circuit protection; Short-time delay short-circuit protection (S) |
| acb | 短路瞬时保护 | 瞬时短路保护、I段保护、速断保护 | Instantaneous short-circuit protection | instantaneous trip; instantaneous protection; Short-circuit instantaneous protection; Instantaneous short-circuit protection (I) |
| acb | 剩余电流保护 | 漏电保护 | Residual current protection | residual earth fault protection; residual type earth-fault protection; Residual current type protection |
| acb | 接地故障保护 | G段保护、单相接地保护 | Ground-fault protection | ground-fault protection of equipment; GFPE; earth fault protection; earth-fault protection; Ground-Fault Protection of Equipment (GFPE); Ground-fault protection; Igb; Ground-fault protection (G) |
| acb | 中性极保护 | N极保护、N相保护、中相故障 | Neutral pole protection | N-pole protection; neutral overcurrent protection; neutral protection; neutral conductor protection; N-conductor protection; Neutral pole protection (N) |
| mccb | 限流塑料外壳式断路器 | 限流塑壳断路器 | Current-limiting moulded-case circuit-breaker | current-limiting molded-case circuit breaker; current-limiting circuit breaker; Current-limiting molded-case circuit-breaker; Current-limiting moulded-case circuit breaker |
| mccb | 热磁脱扣器 | 热磁式过电流脱扣器 | Thermal-magnetic overcurrent release | thermal-magnetic release; thermal-magnetic releases; Thermal-magnetic overcurrent release (TM) |
| mccb | 人为短延时 | — | Intentional time-delay | Short-Time Delay |
| mccb | 接地故障电流整定值 | — | Ground-fault current setting | ground-fault pickup setting; earth fault current |
| acb | 按钮锁定装置 | 按钮挂锁罩、按钮锁 | Pushbutton lock-out cover | pushbutton padlock; pushbutton locking; pushbutton locking device; Pushbutton locking (VBP); Pushbutton padlock (VBP) |
| acb | 欠电压延时脱扣器 | 欠压延时脱扣器 | Undervoltage time-delay release | undervoltage time-delay release; undervoltage delay unit; delay unit (fixed time delay); adjustable delay unit; UVTR; UVTD; MN delay unit (adjustable / non-adjustable) |
| acb | 失压延时脱扣器 | 零电压延时脱扣器 | Loss-of-voltage time-delay release | loss-of-voltage time-delay release; UVTZ; under voltage delay release-zero [禁用]; zero-voltage time-delay release (UVTZ) |
| acb | 合闸准备就绪触点 | 准备合闸触点、预备合闸开关、合闸准备就绪信号输出装置 | Ready-to-close contact | ready-to-close contact; ready-to-close signaling switch; closing ready contact; SPC; Closing Ready Contact (SPC); closing preparation contact; (PF); PF contact; Ready-to-close contact (PF) |
| acb | 位置信号指示装置 | 位置指示器 | Position signal indicating device | Position indicator; Position Signal Indicator Device (PSID) |
| acb | 抽屉座位置触点 | 抽屉座位置信号触点、位置开关、抽屉触点、抽屉座三位置信号输出 | Cradle position contact | drawout position indication contacts; position signaling switch; carriage switches; carriage switch; chassis contacts; AUP; connected, disconnected, test position indication contact; Connected, disconnected and test position carriage switches; CE; CD; CT |
| acb | 本体钥匙锁 | 钥匙锁、程序锁、Ronis锁、断开位置钥匙锁、断开位置锁、安全锁 | Key lock | key lock; KL; OFF-position locking by keylock; body key lock; KLC; VSPO; OFF-position locking by keylocks (VSPO) |
| acb | 位置门联锁 | 门联锁、门连锁 | Position door interlock | door interlock; door interlock catch; PDIL; VPEC; Door interlock (VPEC) |
| acb | 钢缆机械联锁 | 机械联锁、双投联锁、连杆、钢缆联锁、机械连锁 | Cable mechanical interlock | mechanical interlock; mechanical interlocking; steel cable mechanical interlock; cable interlocking; Bowden cable; MI; Mechanical interlocking using cables; Steel cable mechanical interlock (MI) |
| acb | 透明防护罩 | IP54透明罩、透明罩 | Transparent protective cover | transparent cover for escutcheon; transparent cover; padlockable transparent cover; TSC; Transparent Protective Cover; protective cover; sealable and lockable cover; CP; Transparent cover for escutcheon (CP) |
| acb | 操作计数器 | 计数器 | Operation counter | mechanical operation counter; mechanical counter; CDM; Mechanical operation counter (CDM); Counter (CDM); operating cycles counter; mechanical operating cycles counter |
| common | 手动操作机构 | 手动储能机构、手动直接操作机构 | Manual Operating Mechanism | Manually operated; Manual Operation |
| common | 连接位置 | 主二次回路接通位置 | Connected Position | connection position |
| common | 试验位置 | 二次接通主回路隔离位置 | Test Position | Test |
| common | 储能操作 | — | stored energy operation | Spring mechanism |
| common | 瞬时过电流脱扣器 | — | instantaneous overcurrent release | Instantaneous Release |
| common | 可更换式脱扣器 | — | interchangeable release | interchangeable trip unit |
| common | 热式脱扣器 | — | thermal type release | thermal elements; thermal release |
| common | 间接过电流脱扣器 | 电流互感器供电的间接脱扣器 | indirect overcurrent release | — |
| common | 电流互感器变比 | CT 变比 | ratio of the current transformer | Transformation Ratio |
| common | 失压脱扣器 | — | no-voltage release | zero-voltage release |
| common | 有效值互感器 | — | RMS sensing | True rms |
| common | 隔离触头 | — | isolating contacts | disconnecting devices; disconnecting contact cluster; blade contacts; laminated contacts |
| common | 剩余电流脱扣器 | 漏电脱扣器 | residual current release | leakage tripping unit |
| common | 联锁机构 | — | interlocks | Interlocking mechanism; withdrawal mechanism interlocks |
| common | 触头 | 触点 | contact | Contacts; Contact |
| common | 接线端子 | 接线柱 | terminal | connection terminal; terminal lug |
| common | 母排 | 母线 | busbar | bus bar; copper busbar |
| common | 熔断体 | 保险丝、熔断器 | fuse | Fuse; Fuses |
| common | 短路脱扣器 | — | short-circuit release | short-circuit trip unit; magnetic release |
| common | 短延时短路脱扣器 | — | short-time delay short-circuit release | short-time delay release; short-time trip unit |
| common | 约定封闭发热电流 | — | Conventional enclosed thermal current | Ithe; enclosed thermal current |
| common | 过电流保护配合 | — | over-current protective co-ordination | overcurrent coordination; protective coordination |
| common | 主电路 | 主回路 | main circuit | main power circuit; primary circuit |
| common | 弧触头 | 引弧触头 | arcing contacts | arc contact; arcing contact |
| common | 分断时间 | 全分断时间 | breaking time | total breaking time; break time |
| common | 合闸时间 | 闭合时间 | closing time | make time |
| acb | 状态门联锁 | 状态门连锁 | Status door interlock | SDIL; status door interlock; Statu door interlock [禁用] |
| common | 过载脱扣器 | — | overload release | overload trip unit |
| common | 定时限过电流脱扣器 | — | definite time-delay overcurrent release | definite-time overcurrent release |
| common | 反时限过电流脱扣器 | — | inverse time-delay overcurrent release | inverse-time overcurrent release |
| common | 脱扣器 | — | trip unit | release; trip device |
| common | 操作机构 | — | operating mechanism | mechanism; operating device |
| common | 电流互感器 | — | current transformer | CT |
| common | 刚性挡板 | 挡板 | rigid shield | — |
| common | 导线 | — | conductor | conductor; wire |
| common | 交直流电源适配器 | 适配器 | AC – DC power adapter | — |
| common | 操作手柄 | 手柄 | handle | operating handle |
| common | 印制电路板 | 印刷线路板 | printed circuit board | PCB |
| common | 指示器 | 指示灯 | indicator | tripped indicator; spring charge indicator; mechanical tripped indicator; position indicator; mechanical fault indicator; spring charge indication |
| common | 额定电流模块 | 长延时整定插头、额定电流插头、额定电流模组 | rating plug | long-time rating plug; rated current module; option plug; rated current plug; LR |
| common | 门框盲板 | 面板盲板、开孔盖板、堵板 | escutcheon blanking plate | blanking plate; blanking plate for escutcheon; door blanking plate; OP |
| common | 辅助接线端子罩 | 二次端子罩 | auxiliary terminal shield | secondary terminal shield; auxiliary terminal cover; Auxiliary terminal shield (CB) |
| common | 储能指示触点 | 弹簧储能指示触点、储能状态信号开关 | spring-charged indication contact | spring-charged signaling switch; springs charged limit switch contact; charged spring contact; spring charge signaling switch; Springs charged limit switch contact (CH) |
| common | 防跳跃功能 | 防跳功能、防跳跃继电器 | anti-pumping | anti-pumping function; anti-pumping relay; anti-pump |
| common | 手持式测试仪 | 脱扣器测试仪、便携式测试仪、手持测试仪、试验箱 | hand-held test kit | portable test kit; trip unit test kit; test kit; secondary injection test kit |
| common | 接线端子标志 | — | terminals identification | terminal marking; terminal identification |
| common | 型式试验 | — | type tests | type test |
| common | 常规试验 | — | routine tests | routine test; factory test |
| common | 接线图 | — | wiring diagram | circuit diagram; schematic diagram |
| common | 铭牌 | — | nameplate | rating plate |
| common | 结构段 | 结构差异 | construction break | — |
| common | 机械寿命 | 机械耐久性、无载机械操作循环 | mechanical endurance | mechanical life; service life; Mechanical Endurance; Service life (Mechanical / Electrical); operating cycles; ten thousand times [禁用] |
| common | 电气寿命 | 电气耐久性、有载电气操作循环、电寿命 | electrical endurance | electrical life; service life; Electrical Endurance; Service life (Mechanical / Electrical); operating cycles; ten thousand times [禁用] |
| common | 约定不脱扣电流 | 热脱扣校验电流 | conventional non-tripping current | — |
| common | 约定脱扣电流 | 热脱扣校验电流 | conventional tripping current | — |
| common | 过载脱扣时间 | 脱扣延时整定时间 | corresponding tripping time | Long-Time Delay; Time setting tr (s); Tr |
| common | 短延时脱扣时间 | 脱扣延时整定时间 | corresponding intentional time-delay | Short-Time Delay; Time setting tsd (s); Tsd |
| common | 瞬时最大脱扣时间 | 脱扣延时整定时间 | maximum corresponding tripping time | Instantaneous Trip; Max break time |
| common | 接地故障脱扣时间 | 脱扣延时整定时间 | corresponding tripping time | Ground-Fault Delay; Time setting tg (s); Tg |
| common | 环境 A | EMC 适用环境等级 | Environment A | — |
| common | 环境 B | EMC 适用环境等级 | Environment B | — |
| common | 额定频率 | — | Rated frequency | Rated Frequency |
| common | 额定工作制 | 八小时工作制、不间断工作制 | Rated duty | Rated duty; eight-hour duty; uninterrupted duty |
| common | 辅助电路 | — | Auxiliary circuits | Auxiliary Circuit |
| common | 辅助开关 | 辅助触头 | Auxiliary switches | Auxiliary Switch; Auxiliary contacts |
| common | 分励脱扣器 | 分励线圈、分闸线圈 | Shunt release | Opening release (MX); Shunt release (MX); shunt trip; shunting release [禁用]; excitation release [禁用]; shunt-trip release; shunt release; opening release; shunt opening voltage release; shunt opening release; MX; (YO) |
| common | 过电流脱扣器 | — | Overcurrent release | Trip unit; Overcurrent release (instantaneous, definite time-delay, inverse time-delay, ground-fault) |
| common | 欠电压脱扣器 | 欠压脱扣器、欠压线圈、低电压脱扣器 | Undervoltage release | MN voltage release; Undervoltage release (MN); lack voltage [禁用]; undervoltage trip release; undervoltage release; under-voltage release; under voltage release; MN |
| common | 过电流选择性 | — | Selectivity | discrimination; Selectivity (Discrimination) |
| common | 全选择性 | — | total selectivity | total discrimination; Total selectivity (Complete selectivity) |
| common | 飞弧距离 | 燃弧安全距离 | Arcing distance | arcing clearance; arc quenching space; flashover distance; Arcing Distance |
| common | 零飞弧 | — | Zero arcing | Zero Arcing |
| common | 湿热性能 | 抗湿热防护 | Damp heat capability | Damp Heat Test; Damp Heat Capability; Relative humidity |
| common | 热带化 | — | Tropicalization | Humidity |
| acb | 基本配电型脱扣器 | 基本型控制器 | Basic distribution trip unit | Trip system (basic protection); M-Type Controller (Basic Type) |
| acb | 电流表型脱扣器 | 电流测量与电流表型、A型控制器 | Ammeter trip unit | Trip system with current measurement (ammeter); A-Type Controller (Current Type) |
| acb | 功率型脱扣器 | 功率型控制器 | Power monitoring trip unit | Trip system with energy measurement (energy metering); P-Type Controller (Power Type) |
| acb | 谐波型脱扣器 | 电能质量与谐波分析型、H型控制器 | Harmonic analysis trip unit | H-Type Controller (Harmonic Type) |
| acb | 区域选择性联锁 | ZSI联锁、逻辑交联、区域联锁、区域选择性连锁 | Zone selective interlocking | zone-selective interlocking; Zone selective interlocking (ZSI) |
| acb | 热记忆 | 热记忆功能、热积累保护 | Thermal memory | thermal image; Thermal Memory |
| acb | Ig 指示器 | 接地故障指示灯 | Ig indicator | — |
| acb | 预报警 | 过载预报警 | Pre-alarm | overload warning; Overload alarm |
| acb | 负载卸载 | 卸负载、负载监控、电流卸载 | Load shedding | Load shedding contact |
| acb | 继电器模块 | 继电器模组 | Relay unit | relay module; Relay module (RU); programmable contacts; M2C; M2C programmable contacts |
| acb | 电源模块 | — | Power supply unit | power supply module; Power Supply Module (PSU); external 24 V DC power-supply module; external power-supply module; AD; External 24 V DC power-supply module (AD) |
| acb | 中性线互感器 | 外接N极互感器、外接N相互感器 | Neutral current transformer | Neutral current transformer (CTN); external neutral CT; TCE; External neutral CT (TCE) |
| acb | 地电流互感器 | — | Earth current transformer | Earth Current Transformer (ECT); external sensor for earth-fault protection; earch current transformer [禁用]; External sensor for earth-fault protection (TCE) |
| acb | 剩余电流互感器 | 零序互感器、漏电互感器、外接漏电互感器 | Residual current transformer | Residual current transformer (RCT) |
| acb | 抽屉座 | 底架、导轨基座、抽屉盒 | Withdrawable cradle | draw-out cradle; cradle; drawout base; chassis; guide frame; drawer box [禁用]; drawer seat [禁用]; drawer cradle [禁用]; drawer base [禁用] |
| acb | 安全活门 | 安全绝缘活门、自动防护挡板 | Safety shutters | safety shutter; VO; Safety shutters (VO) |
| acb | 摇动手柄 | 摇柄、进出机构手柄、摇杆 | Racking handle | crank handle; racking-handle |
| acb | 存放槽 | 摇手柄存放孔 | Racking handle storage slot | Racking-handle storage; racking-handle entry; storage hole |
| acb | 门框 | 柜门面罩、柜门密封框 | Door escutcheon | escutcheon; door sealing frame; panel sealing frame; Door frame; face mask [禁用]; CDP; Escutcheon (CDP) |
| acb | 熄灭电弧装置 | 灭弧栅、灭弧室、导板、桥型触头 | Arc extinction device | arc chute; arc chute cover |
| mccb | 旋转端子 | 旋转90°接线端子、90度可调端子 | Rotatable terminal pads | — |
| mccb | 扩展扩散端子 | 扩散接线排 | Extended terminal spreaders | spreaders; terminal spreaders; spreader links |
| mccb | 柜门延伸旋转操作手柄 | 延伸旋转手柄 | Extended door-mounted rotary handle | external operating mechanism; rotate handle [禁用] |
| mccb | 相间隔板 | 隔相板 | Interphase barrier | insulating barrier |
| mccb | 接线端子罩 | 端子罩、防尘罩 | Terminal shield | terminal cover; wire cover [禁用] |
| mccb | 扩展端子罩 | 防护端子罩、接线端子防护罩 | Extended terminal shield | protective terminal cover; wire cover [禁用] |
| mccb | 挂锁装置 | 分闸挂锁装置 | Padlocking device | padlocking; padlockable; lock-off device |
| mccb | 旋转双断点触头系统 | 双断点触头 | Rotary double-break contact system | double-break; rotary double-break; double breaking point |
| common | 辅助触头 | 辅助开关、位置状态触点 | Auxiliary contact | auxiliary switch; auxiliary contacts; (OF); ON/OFF indication contacts (OF); auxiliary contact |
| common | 电动机操作机构 | 电动操作机构、电操、电机储能机构、储能电机、电操电机 | Motor-operator | motor-operator; motor operator; motor-operated device; motor-driven mechanism; motorized operating mechanism; electrical operator; spring charging motor; gear motor; electric motor; motor mechanism; MCH; motor hand [禁用]; Gear motor (MCH); Electric motor (MCH) |
| common | 电子脱扣器 | 智能型控制器、微机保护单元、控制器、智能脱扣器 | Electronic trip unit | electronic trip unit; ETU; solid-state type trip device; controller; control unit; trip system; trip unit; electronic trip system; Electronic trip unit (ETU) |
| common | 额定控制电路电源电压 | 额定控制电源电压、控制电源电压 | Rated control circuit supply voltage | Control voltage; Power supply voltage; Rated Control Supply Voltage; Rated Control Voltage |
| common | 额定控制电路电压 | 控制回路电压、控制电压 | Rated control circuit voltage | Control voltage; Control Circuit Voltage; Rated Control Voltage |
| common | 单极短路试验程序 | 单极的短路试验程序 | Individual pole short-circuit test sequence | Individual pole short-circuit test sequence (phase-earthed systems); symbol Isu |
| common | 无过电流保护要求的断路器 | 无过电流保护要求断路器 | Circuit-breakers not fulfilling the requirements for overcurrent protection | CBI; non-automatic air circuit breaker; non-automatic circuit breaker; non-automatic breaker; Circuit-breakers not fulfilling the requirements for overcurrent protection (CBIs); CBIs; CBI-W; CBI-X; CBI-Y |
| common | 瞬时脱扣断路器 | — | Instantaneous trip circuit-breakers | instantaneous-trip circuit breaker; ICB; Instantaneous trip circuit breakers (ICBs); motor circuit protector; Instantaneous trip circuit-breakers (ICBs); ICBs |
| common | 光伏用直流断路器 | PV 断路器 | DC circuit-breakers for use in photovoltaic applications | DC circuit-breakers for use in photovoltaic (PV) applications; PV circuit-breaker; forward and reverse directions |
| common | 短路分断能力 | 短路分断（或接通）能力 | short-circuit breaking capacity | breaking capacity; short-circuit breaking capacity; short-circuit breaking (or making) capacity |
| common | 单极短路分断能力 | 单极短路分断能力（相接地系统） | individual pole short-circuit breaking capacity | 1-pole short-circuit breaking capacity; individual pole short-circuit breaking capacity (phase-earthed systems) |
| common | 单极短路试验电流 | 单极短路试验电流（IT 系统） | individual pole short-circuit test current | individual pole short-circuit test current (IT systems) |
| common | 剩余电流装置 | — | residual current device | RCD; Residual Current Device; residual current device (RCD) |
| common | 空气断路器 | 框架断路器、万能式断路器 | Air circuit-breaker | air circuit breaker; ACB; low-voltage power circuit breaker; Air circuit breaker (ACB); LVPCB; universal circuit-breaker [禁用]; universal circuit breaker [禁用]; Air circuit-breaker (ACB) |
| acb | 隔离位置锁定装置 | 抽屉座位置锁、三位置锁、三位置锁定及解锁装置 | Disconnected-position locking device | disconnected-position locking device; DSPL; Chassis locking; drawer position lock (DPL); drawer disengaged position padlock (DSPL); VSPD; Disconnected position locking by padlocks or keylocks (VSPD) |
| acb | 扩展母排 | 加长接线排、扩展母排、加长端子 | Extended busbar | Extended Busbars |
| mccb | 板前接线 | 前接线、正面压接端子 | Front connection | front connection; front terminal; front-connected; front-accessible main connections; Front connection (fixed) |
| mccb | 本体旋转操作手柄 | 直接旋转手柄、旋转操作手柄 | Direct rotary handle | external operating mechanism; rotate handle [禁用] |
| common | 外形尺寸 | 工程机械尺寸 | Overall Dimensions | Dimensions (H x W x D); Size (Width x Depth x Height); Overall Dimensions (W × H × D) |
| common | 防护等级 | 外壳防护等级 | Degree of Protection | Degree of Protection; Degree of Protection (IP30/IP40/IP54); IP Rating |
| common | 过电压脱扣器 | 过压脱扣器 | Overvoltage release | — |
| common | 选择性类别 {A\|B} | 使用类别 {A\|B}、{A\|B}类 | Selectivity category {A\|B} | utilisation category {A\|B}; utilization category {A\|B} |
| common | {单\|二\|三\|四}极断路器 | {1\|2\|3\|4}P断路器 | {single\|two\|three\|four}-pole circuit-breaker | {1\|2\|3\|4}-pole circuit breaker; {1\|2\|3\|4} pole breaker; {1\|2\|3\|4}P; {single\|two\|three\|four}-pole circuit breakers |
| acb | {抽屉式\|固定式}空气断路器 | {抽出式\|固定安装}空气断路器 | {Withdrawable\|Fixed} air circuit-breaker | {withdrawable\|fixed}; {draw-out\|fixed-mounted} version; {draw-out\|fixed} type; {draw-out\|fixed} breaker; {drawout\|stationary}-mounted device; {withdrawable\|fixed} circuit breaker |
| acb | {抽屉式\|固定式}相间隔板 | 相间隔板、隔相板、极间绝缘板 | {Withdrawable\|Fixed} interphase barrier | interphase barriers; phase partitions; phase barriers; EIP; Interphase barriers (EIP); interphased; inter phased; phase space plate [禁用]; Draw-out Type Interphased Partition; Fixed type interphased partition |
| mccb | {插入式\|抽屉式}底座 | 插入式安装板、抽屉座、抽架 | {Plug-in\|Withdrawable} base | insert installation; withdrawable cradle; draw-out base |
| mccb | 板后{水平\|垂直}接线 | 水平后接线、水平母排接线、水平接线、板后接线、垂直后接线、垂直母排接线、垂直接线 | Rear {horizontal\|vertical} connection | rear connection; horizontal connection; back wiring; Rear horizontal connection (HR); vertical connection; Rear vertical connection (VR) |
<!-- AUTO:END aliases/bilingual -->
