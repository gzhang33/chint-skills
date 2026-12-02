# CHINT Internal ACB Terminology Comparison (`internal_catalog_comparison.md`)

> **On-Demand Internal Legacy Comparison Only (Strict Output Redline)**: Load **only** when the user explicitly asks to compare against or decode internal CHINT ACB catalogue wording. **Default `ZH→EN` and `EN→ZH` translations strictly output canonical `IEC 60947-2:2024` / `GB/T 14048.2—2020` terms**—never copy legacy, blacklisted, or typo wording from this reference (`Closed electromagnet`, `Drawer`, `Interphased`, `Utilization Category B`, `separation position`, `under voltage delay release-zero`, `Closing Preparation Contact`, `Earch`, `Statu`, `UVTD`, `万能式断路器`, `闭合电磁铁`, `漏电互感器`, `分离位置`, `使用类别 B`, `功率损耗`) into new deliverables.
>
> **Scope**: Abstracted internal ACB wording comparison (model codes, catalogue editions, page numbers, and local file paths stripped; auto-synced from the built-in term bank).

## 1. High-Frequency Standard vs Internal Legacy Divergences

- **Forbidden / Blacklisted Legacy Wording Found in Internal Catalogues (Do NOT Reuse)**:
  - `万能式断路器` → statutory Chinese is **`空气断路器（分类：万能式）`** (`GB/T 14048.2—2020 Cl. 2.7 & 3.3`).
  - `闭合电磁铁` / `Closed electromagnet (CEM)` → canonical is **`闭合脱扣器`** / **`Closing release (CEM)`** (`IEC Cl. 3.19`).
  - `使用类别 B` / `Utilization Category B` → conflates selectivity with `Annex L AC-22`; canonical is **`选择性类别 B`** / **`Selectivity category B`** (`IEC Cl. 4.1`).
  - `分离位置` / `separation position` & `Drawer position lock (DPL)` / `Drawer disengaged position padlock (DSPL)` / `Drawer seat` → canonical is **`隔离位置`** / **`disconnected position`** & **`withdrawable`** / **`withdrawable cradle`** (`IEC Cl. 3.5, 8.1.2`).
  - `闭合容量` / `Closed Capacity` → canonical is **`额定短路接通能力`** / **`Rated short-circuit making capacity`** (`Icm`).
  - `漏电互感器` / `漏电脱扣值` → statutory Chinese uses **`剩余电流`** (`Annex B/M`).
  - Ordering-table typos found in legacy EN catalogues: `Earch current transformer` (should be `Earth`), `Interphased Partition` (should be `interphase barrier`), `Statu door interlock` (should be `Status`), `Time-delay Undervoltage Release (UVTD)` (should be `UVTR`), `under voltage delay release-zero` (`UVTZ`), `Closing Preparation Contact` (should be `Ready-to-close contact (SPC)`), `Body key lock` (should be `Key lock (KL)`), `Flashover Distance` (should be `Arcing distance`), `Pollution Grade` (should be `Pollution degree`), `Average insulation voltage` (rated insulation voltage).
- **CHINT-Specific Domain Naming (Valid Internal Naming vs IEC Generic)**:
  - `智能控制器` (`M/A/P/H 型`) / `Controller` (`control unit`) corresponds to IEC **`电子脱扣器`** / **`Electronic trip unit (ETU)`**.
  - `故障脱扣指示触点` (`Trip Alarm Contact / Fault trip indicator contact`) corresponds to **`报警开关`** / **`Alarm switch (AL)`**.
  - `全分断时间` (`Breaking Time`) and `可返回时间` (`Resettable Time`) correspond to IEC `断开时间` (`opening time`) and `复位时间` (`resetting time`).

## 2. Verified Internal ACB Terminology Matrix (Auto-Synced from Term Bank)

<!-- AUTO:BEGIN catalog/chint_internal -->
| GB/T 中文术语 | IEC 英文术语 | 正泰现行中文用语 | 正泰现行英文用语 | 合规对照与改写说明 |
| :--- | :--- | :--- | :--- | :--- |
| 空气断路器（分类：万能式） | air circuit-breaker | 万能式断路器 | Air Circuit Breaker (ACB) | 中文用“万能式断路器”（GB/T 红线拦截，标准应作“空气断路器”）；英文用美式大写且无连字符 Air Circuit Breaker (ACB)（旧样本现状，不作为新译推荐） |
| 抽屉式断路器 | withdrawable circuit-breaker | 抽屉式断路器 | draw-out circuit breakers | 英文用 draw-out circuit breakers / drawout type，标准拼写为 withdrawable circuit-breaker |
| 壳架等级 | frame size | 壳架等级 | Frame Size | 样本亦混用“壳架电流”/ frame current，标准正名为壳架等级 / frame size |
| 断路器 | circuit-breaker | 断路器 | Circuit Breaker | IEC 标准作带连字符小写 circuit-breaker |
| 断开时间 | opening time | 全分断时间 | Breaking Time | 样本参数表作“全分断时间 / Breaking Time”，标准为“断开时间 / opening time” |
| 复位时间 | resetting time | 可返回时间 | Resettable Time | 样本特性表作“可返回时间 / Resettable Time”，亦作“返回时间 / Reset time” |
| 额定瞬时短路电流整定值 | instantaneous short-circuit current setting | 瞬时动作的电流整定值 | Current setting values for instantaneous operation | 样本特性说明用描述性短语 |
| 过载电流整定值 | overload current setting | Ir 电流整定值范围 | Ir current setting range | 样本特性说明作 Ir 电流整定值范围 |
| 短时动作电流 | short-time pick-up current setting | Isd 电流整定值范围 | Isd current setting range | 样本特性说明作 Isd 电流整定值范围 |
| 适合隔离 | suitable for isolation | 适用于隔离 | Applicable to Isolation | 内部样本作“适用于隔离 / Applicable to Isolation”，标准为“适合隔离 / suitable for isolation” |
| 中性极 | neutral pole | N 极 | N-pole | 内部样本作“N 极 / N-pole”（另见“中性线 / neutral”） |
| 机械寿命 / 电气寿命 | mechanical endurance / electrical endurance | 机械寿命 / 电气寿命 | mechanical life / electrical life | 样本参数表简作“寿命 / Service Life”，另作 mechanical life / electrical life，标准 Datasheet 建议用 endurance |
| 电流降容 | current derating | 降容 | derating | 样本多按“降容 / temperature derating / Altitude Derating”呈现 |
| 接通电流脱扣器 | making-current release | 接通电流脱扣保护功能(MCR) | Making Current Tripping Protection Function | 样本参数表作全称功能描述（后附 MCR）；IEC 标准作 making-current release |
| 闭合脱扣器 | closing release | 闭合电磁铁 | Closed electromagnet (CEM) | 中文“闭合电磁铁”及英文“Closed electromagnet (CEM)”均命中禁忌词库（语法错误），应作闭合脱扣器 / Closing release (CEM)（旧样本现状，不作为新译推荐） |
| 报警开关 | alarm switch | 故障脱扣指示触点 | Trip Alarm Contact (Fault trip indicator contact) | 英文内部样本作 Fault trip indication contacts，另作 Trip Alarm Contact (Fault trip indicator contact) |
| 电源端和负载端 | line and load terminals | 上进线 / 下进线 | supply side / load side | 样本按进线方向表述，英文亦作 incoming terminal / load side |
| 拧紧力矩 | tightening torque | 紧固扭矩 | Tightening Torque | 中文作“紧固扭矩”，标准正名为“拧紧力矩” |
| 电气间隙与爬电距离 | clearances and creepage distances | 电气间隙 / — | electrical clearance / — | 样本仅提及相间/螺栓电气间隙，未单独列“爬电距离” |
| 隔离位置 | disconnected position | 分离位置 | disconnected position / separation position | 中文“分离位置”命中 GB/T 红线（应作隔离位置）；英文 PDIL 说明用 separation position（黑名单拦截，应在 connected/disconnected 中用 disconnected position）与的 Isolated（旧样本现状，不作为新译推荐） |
| 污染等级 | pollution degree | 污染等级 | Pollution degree | 英文内部样本作 Pollution degree，但参数表错印为 Pollution Grade（旧样本现状，不作为新译推荐） |
| 额定工作电压 | Rated operational voltage | 额定工作电压 | Rated Operational Voltage | 中英文与标准一致 |
| 额定绝缘电压 | Rated insulation voltage | 额定绝缘电压 | Rated Insulation Voltage | 海拔表简称平均绝缘电压；海拔表错译为 Average insulation voltage Ui (V)（旧样本现状，不作为新译推荐） |
| 额定冲击耐受电压 | Rated impulse withstand voltage | 额定冲击耐受电压 | Rated Impulse Withstand Voltage | 漏字作“额定冲击耐受压”，完整为额定冲击耐受电压 |
| 额定电流 | Rated current | 额定电流 | Rated Current | 与标准用词一致 |
| 额定极限短路分断能力 | Rated ultimate short-circuit breaking capacity | 额定极限短路分断能力 | Rated Ultimate Short Circuit Breaking Capacity | 缺少连字符 short-circuit |
| 额定运行短路分断能力 | Rated service short-circuit breaking capacity | 额定运行短路分断能力 | Rated Service short Circuit Breaking Capacity | 大小写及连字符不规范（short Circuit） |
| 额定短时耐受电流 | Rated short-time withstand current | 额定短时耐受电流 | Rated Short-time withstand Current | 与标准用词一致（仅英文大小写混排） |
| 额定短路接通能力 | Rated short-circuit making capacity | 闭合容量 | Closed Capacity | 中文“闭合容量”、英文“Closed Capacity”严重偏离 IEC 标准（Rated short-circuit making capacity）（旧样本现状，不作为新译推荐） |
| 约定自由空气发热电流 | Conventional free air thermal current | 约定发热电流 | Rated heating current | 样本中文省略“自由空气”，英文错作 Rated heating current（IEC 标准为 Conventional free air thermal current）（旧样本现状，不作为新译推荐） |
| 额定频率 / 额定工作制 | Rated frequency / Rated duty (eight-hour duty / uninterrupted duty) | 额定频率 / — | Rated Frequency / — | 样本含额定频率，未列额定工作制 |
| 辅助电路 / 辅助开关 | Auxiliary circuits / Auxiliary switches | 辅助触头 / — | Auxiliary contacts / Auxiliary switch | 中文仅作“辅助触头”，英文接线图标签见 Auxiliary switch |
| 分励脱扣器 / 过电流脱扣器 / 欠电压脱扣器 / 闭合脱扣器 | Shunt release (8.2.1.2.3; GB 7.2.1.2.3) / Overcurrent release (instantaneous, definite time-delay, inverse time-delay, ground-fault IEC 2024) / Undervoltage release (8.2.1.2.2; GB 7.2.1.2.2) / Closing release (3.19; GB 2.23) | 分励脱扣器 / — / 欠压脱扣器 / 闭合电磁铁 | Shunt release / — / Undervoltage release / Closed electromagnet | 样本闭合脱扣器作闭合电磁铁 / Closed electromagnet（命中禁忌词库），样本缺失总称过电流脱扣器（旧样本现状，不作为新译推荐） |
| 额定控制电路电源电压 (Us) / 额定控制电路电压 (Uc) | Rated control circuit supply voltage / Rated control circuit voltage | 额定控制电源电压 / 控制回路电压 | Rated Control Supply Voltage / Control Circuit Voltage | 样本省略“电路”字样或作控制回路电压 |
| 功耗 | Power loss | 功率损耗 | Power loss | 内部表头作“功率损耗”（GB/T 红线要求称“功耗”，正文段内偶用“总功耗”；表头旧样本现状，不作为新译推荐） |
| 固定式断路器 | Fixed Circuit Breaker | 固定式 | Fixed type | 样本安装方式列简作“固定式 / Fixed type” |
| 极数 | Number of Poles | 极数 | Number of Poles | 与标准用词一致 |
| 选择性类别 B | Selectivity Category B | 使用类别 B | Utilization Category B | 中英文均将“选择性类别 B”误标为“使用类别 B / Utilization Category B”（命中中文红线及英文混淆词库）（旧样本现状，不作为新译推荐） |
| 飞弧距离 / 零飞弧 | Arcing Distance / Zero Arcing | 飞弧距离 / — | Flashover Distance / — | 英文错将飞弧距离译作 Flashover Distance（应为 Arcing distance）；零飞弧未出现（旧样本现状，不作为新译推荐） |
| 低压断路器国际标准 | Low-Voltage Switchgear and Controlgear - Part 2: Circuit-Breakers | IEC/EN 60947-2 | IEC/EN 60947-2 | 样本仅标标准代号 IEC/EN 60947-2 |
| 低压断路器国家标准 | Low-Voltage Switchgear and Controlgear - Part 2: Circuit-Breakers | GB/T 14048.2 | GB/T 14048.2 | 样本仅标标准代号 GB/T 14048.2 |
| 运行环境温度 | Ambient Operating Temperature Range | 环境温度 | Ambient Temperature | 内部样本作环境温度 / Ambient Temperature |
| 海拔高度及降容系数 | Altitude & Altitude Derating Factors | 不同海拔下的降容 / 电流修正系数 | Altitude Derating Table | 样本海拔降容表表述 |
| 湿热性能 / 热带化 | Damp Heat Capability / Tropicalization | 湿热 / — |  | 仅环境适应性表列出“湿热”；英文删去该行 |
| 主电路 | main circuit | 主回路 | main circuit | 中文多作“主回路”，英文作 main circuit |
| 四极断路器 | four-pole circuit-breaker | 四极断路器 | four-pole circuit breakers | 与标准用词一致 |
| 功率因数 | power factor | 功率因数 | Power factor | 与标准用词一致 |
| 短延时 | short-time delay | 短延时 | Short-time delay | 与标准用词一致 |
| 控制电路 | control circuit | 控制回路 | Control circuit | 中文多作“控制回路”，作控制电源电压；英文作 control circuit |
| 周围空气温度 | ambient air temperature | 断路器周围的空气温度 | Ambient air temperature | 中英文与标准一致 |
| 主触头 | main contacts | 主触头 | Main contact | 见“主触头磨损显示 / Main contact wear display” |
| 冲击耐受电压 | impulse withstand voltage | 额定冲击耐受电压 | Rated Impulse Withstand Voltage | 样本统一附带“额定 / Rated” |
| 工频耐受电压 | power-frequency withstand voltage | 工频耐压 | Power frequency withstand voltage | 中文简作“工频耐压”，英文作 Power frequency withstand voltage |
| 盐雾试验 | salt mist test | 盐雾 |  | 仅特殊环境表列出“盐雾”；删去该行 |
| 接地故障电流 | earth fault current | 接地故障电流 | earth fault current | 与 IEC 标准 Annex B.2.1.1 用词一致（亦出现“接地电流”） |
| 剩余电流 | residual current | 剩余电流 | Residual current | 中文亦混用“漏电”（如漏电保护动作特性、漏电互感器） |
| 剩余动作电流 | residual operating current | 动作电流 | Operating current | 样本在漏电保护特性章节简作动作电流 IΔn / Operating current |
| 额定剩余动作电流 | rated residual operating current | 漏电脱扣值 | leakage trip value | 内部样本用“漏电脱扣值 / leakage trip value”（中文漏电用语命中红线，旧样本现状，不作为新译推荐） |
| 抽屉式断路器 / 固定式断路器 | Withdrawable air circuit-breaker / Fixed air circuit-breaker | 抽屉式 / 固定式 | Draw-out type / Fixed type | 安装方式与主列表作抽屉式/固定式；英文混用 drawout、Draw-out type、Drawer type |
| 电子脱扣器 | Electronic trip unit (ETU) | 智能控制器 | Controller / control unit | 内部样本统一称“智能控制器”或“控制单元”，英文多作 Controller（作 Intelligent controller） |
| 基本配电型脱扣器 / 电流表型脱扣器 / 功率型脱扣器 / 谐波型脱扣器 | Basic distribution trip unit (M type) / Ammeter trip unit (A type) / Power monitoring trip unit (P type) / Harmonic analysis trip unit (H type) | M 型智能控制器(基本型) / A 型智能控制器(电流型) / P 型智能控制器(功率型) / H 型智能控制器(谐波型) | M-Type Controller (Basic Type) / A-Type Controller (Current Type) / P-Type Controller (Power Type) / H-Type Controller (Harmonic Type) | 正泰 A 型在样本中文称“电流型”/ 英文 Current Type，样本统一称控制器而非脱扣器 |
| 过载长延时保护 | Long-time overload protection (L) | 过载长延时保护 | Overload long-time delay protection | 中文一致；英文作 Overload long-time delay protection（IEC 常用 Long-time overload protection） |
| 短路短延时保护 | Short-time delay short-circuit protection (S) | 短路短延时保护 | Short-circuit short-time delay protection | 中文一致；英文作 Short-circuit short-time delay protection |
| 短路瞬时保护 | Instantaneous short-circuit protection (I) | 短路瞬时保护 | Short-circuit instantaneous protection | 中文一致；英文作 Short-circuit instantaneous protection |
| 剩余电流保护 | Residual current protection | 剩余电流型保护 | Residual current type protection | 作剩余电流型保护，另混用“漏电保护”（旧样本现状，不作为新译推荐） |
| 区域选择性联锁 / 热记忆 / Ig 指示器 | Zone selective interlocking (ZSI) / Thermal memory / Ig indicator | 区域选择性连锁 / 热记忆 / Ig 指示灯 | Zone selective interlocking / Thermal memory / Ig indicator | 英文订货表误作“区域选择性连锁”（应用“联锁”），Ig 为“指示灯”；英文与标准一致 |
| 接地故障保护 | Ground-fault protection (G) | 接地故障保护 | Earth fault protection | 正泰英文样本通篇用 Earth fault protection（IEC G 段保护正名 Ground-fault protection） |
| 中性极保护 | Neutral pole protection (N) | N 极保护 / 中性线过电流保护 | N-pole protection / Neutral overcurrent protection | 面板拨码作 N 极保护，功能列表作中性线过电流保护 |
| 预报警 / 负载卸载 | Pre-alarm / Load shedding | — / 负荷卸载接点 | — / Load shedding contact | 预报警未出现；双电源功能表含“负荷卸载接点 / Load shedding contact” |
| 分励脱扣器 | Shunt release (SHT) | 分励脱扣器 | Shunt release (SHT) | 中英文与标准一致 |
| 欠电压脱扣器 | Undervoltage release (UVT) | 欠压脱扣器 | Undervoltage release (UVT) | 中文多简作“欠压脱扣器”（偶见全称“欠电压脱扣器”），英文与标准一致 |
| 辅助触头 | Auxiliary contact (AX) | 辅助触头 | Auxiliary contacts (AX) | 与标准用词一致（复数形式） |
| 按钮锁定装置 | Pushbutton lock-out cover (VBP) | 按钮锁（VBP） | Pushbutton padlock (VBP) | 样本中文作按钮锁/分合闸按钮挂锁；英文混用 Pushbutton Padlock、Pushbutton lock、Opening and closing twistlock |
| 欠电压延时脱扣器 | Undervoltage time-delay release (UVTR) | 欠压延时脱扣器（UVTR） | Undervoltage time-delay release (UVTR) | 中文简作“欠压延时脱扣器”；作 Undervoltage Time-delay Release(UVTR)，另作 Undervoltage time delay release (UVTR)，另有错印 Time-delay Undervoltage Release (UVTD)（旧样本现状，不作为新译推荐） |
| 失压延时脱扣器 | Loss-of-voltage time-delay release (UVTZ) | 失压延时脱扣器(UVTZ) | Zero-voltage Time-delay Release (UVTZ) | 英文内部样本作 Time-Delay Zero-Voltage Release，另作 Zero-voltage Time-delay Release(UVTZ)，且错印为 under voltage delay release-zero（黑名单拦截）（旧样本现状，不作为新译推荐） |
| 电动机操作机构 | Motor-operator (MOD) | 电动操作机构（MOD） | Motor-operated device (MOD) | 中文简作“电动操作机构”；英文混用 Motor-operated device、Motor Operator Device、motor-driven mechanism、Electric operating mechanism |
| 合闸准备就绪触点 | Ready-to-close contact (SPC) | 合闸准备就绪指示触点（SPC） | Closing Ready Contact (SPC) | 英文主要用 Closing Ready Contact，订货表另有 Closing Preparation Contact（黑名单拦截），标准为 Ready-to-close contact（旧样本现状，不作为新译推荐） |
| 位置信号指示装置 | Position signal indicating device (PSID) | 位置信号指示装置（PSID） | Position Signal Indicator Device (PSID) | 内部样本作 Position Signal Indicator Device (PSID)，另作 Position Signal Indicator，另作 Position signal indicating device |
| 抽屉座位置触点 | Cradle position contact (AUP) | 抽架位置指示触点 | Drawout position indication contacts | 样本亦混用“三位置信号触点”/ Rack position indication contact，未见 AUP 代号 |
| 隔离位置锁定装置（三位置锁） | Disconnected-position locking device (DSPL) | 抽屉座三位置锁定装置 / 抽屉座分离位置挂锁 | Drawer position lock (DPL) / Drawer disengaged position padlock (DSPL) | 正泰将三位置锁拆为 DPL 与 DSPL（分离位置挂锁），且英文使用 Drawer（黑名单禁止用词）（旧样本现状，不作为新译推荐） |
| 本体钥匙锁 | Key lock (KL) | 本体钥匙锁（KL） | Key lock (KL) | 选型表出现直译 Body key lock（黑名单拦截）（旧样本现状，不作为新译推荐） |
| 状态门联锁 | Status door interlock (SDIL) | 状态门联锁（SDIL） | Status door interlock (SDIL) | 英文订货表错印为 Statu door interlock（旧样本现状，不作为新译推荐） |
| 位置门联锁 | Position door interlock (PDIL) | 位置门联锁（PDIL） | Position door interlock (PDIL) | 中英文主名一致，选型表偶印 Location Door interlock |
| 钢缆机械联锁 | Cable mechanical interlock (MI) | 钢缆机械联锁 | Steel cable mechanical interlock (MI) | 样本英文混用 Steel cable mechanical interlock / Cable Mechanical Interlock/ Wire-cable mechanical interlock |
| 抽屉式相间隔板 / 固定式相间隔板 | Withdrawable interphase barrier (DD) / Fixed interphase barrier (FD) | 抽屉式相间隔板 / 固定式相间隔板 | Draw-out Type Interphased Partition / Fixed type interphased partition | 英文订货表误拼为 Interphased Partition（黑名单拦截，应作 interphase barrier），说明页作 Interphase Barriers for Fixed Type（旧样本现状，不作为新译推荐） |
| 扩展母排（加长接线排） | Extended busbar (EB) | 扩展母线 / 扩展母排 | Extended Busbars | 样本中文混用扩展母排与扩展母线 |
| 透明防护罩 | Transparent protective cover (TSC) | 透明防护罩 | Transparent Protective Cover | 英文另简作 Transparent shield/TSC |
| 操作计数器 | Operation counter (CDM) | 机械计数器 | Counter (CDM) / Mechanical counter | 中文作“机械计数器”或“计数器” |
| 继电器模块 / 电源模块 | Relay unit (RU) / Power supply unit (PSU) | 继电器模块（RU） / 电源模块（PSU） | Relay module (RU) / Power Supply Module (PSU) | 英文内部样本作 Module（作 Relay unit / Power supply unit） |
| 中性线互感器 / 地电流互感器 / 剩余电流互感器 | Neutral current transformer (CTN) / Earth current transformer (ECT) / Residual current transformer (RCT) | 中性线互感器（CTN） / 地电流互感器（ECT） / 漏电互感器（RCT） | Neutral current transformer (CTN) / Earth Current Transformer (ECT) / Residual current transformer (RCT) | 中文“漏电互感器”命中 GB/T 红线（另用“剩余电流互感器”）；英文错拼为 Earch current transformer（黑名单拦截）（旧样本现状，不作为新译推荐） |
| 抽屉座 / 安全活门 / 摇动手柄 / 存放槽 / 门框 / 熄灭电弧装置 | Withdrawable cradle / Safety shutters / Racking handle / Racking handle storage slot / Door escutcheon / Arc extinction device | 抽屉座 / — / 摇手柄 / 存放孔 / 门框 / — | Drawout base / Safety shutters / Racking handle / storage slot / Door frame / Arc chute | 抽屉座中文一致、英文作 Drawout base（选型表误作 Drawer seat，黑名单拦截）；安全活门仅英文见 Safety shutters；摇动手柄中文简作摇手柄；存放槽中文作存放孔；门框英文直译 Door frame；灭弧装置仅英文见 Arc chute（旧样本现状，不作为新译推荐） |
| 手动操作机构 | Manual Operating Mechanism | 手动操作 | Manual Operation | 型号定义表中按操作方式称手动操作 |
| 连接位置 | Connected Position | 连接位置 | Connected | 作“在连接和试验位置时” |
| 试验位置 | Test Position | 试验位置 | Test | 中英文一致 |
| 外形尺寸 (宽×高×深) | Overall Dimensions (W × H × D) | 尺寸( 宽× 深× 高) | Size (Width x Depth x Height) | 样本顺序为 宽×深×高（W × D × H） |
| 防护等级 (IP30/IP40/IP54) | Degree of Protection (IP30/IP40/IP54) | 防护等级 | Degree of Protection | 样本标为门框 IP20、正面 IP20 / 其余 IP00 |
| 电流互感器变比 | ratio of the current transformer | 变比 | Transformation Ratio | 中性线互感器选型表中作“变比 / Transformation Ratio” |
| 有效值互感器 | RMS sensing | 真有效值(RMS) | True RMS | 样本说明控制器测定真实有效值 / True RMS |
| 隔离开关 | switch-disconnector | 隔离开关 | Switch-disconnector | 来自 V1 低压术语表；与 IEC 60947-3 / GB/T 14048.3 一致 |
| 塑料外壳式断路器 | moulded-case circuit-breaker | 塑料外壳式断路器 | Moulded Case Circuit-breaker/MCCB | 来自 V1 低压术语表；IEC 标准英文带连字符小写 `moulded-case circuit-breaker` |
| 可编程逻辑控制器 / 数字输入与输出 | programmable logic controller (PLC) / digital inputs and outputs | 可编程序(逻辑)控制器 / 可编程序控制器 | Programmable (Logic) Controller/PLC / Programmable Controller/PLC | 来自 V1 低压术语表；GB 2.22 作「可编程逻辑控制器」，IEC 3.18 作 `programmable logic controller (PLC)` |
| 额定限制短路电流 | Rated conditional short-circuit current | 额定限制短路电流 | rated conditional short-circuit current | 来自 V1 低压术语表；与 IEC Annex L/M 用词一致 |
| 具有剩余电流保护的断路器（CBR）：额定剩余动作电流 IΔn、额定剩余不动作电流 IΔno、额定剩余短路接通和分断能力 IΔm、极限不驱动时间 Δt、试验装置 T、动作功能（B.2.3）与电源电压无关或有关的 CBR（分类与试验亦作：功能上与电源电压无关或有关的 CBR，B.3.1、表 B.4） | Circuit-breakers incorporating residual current protection (CBRs); rated residual operating current (IΔn), rated residual non-operating current (IΔno), rated residual short-circuit making and breaking capacity (IΔm), limiting non-actuating time at 2 IΔn (Δt), test device (T), CBR functionally independent of or dependent on line voltage | 带剩余保护的塑壳断路器 / 漏电塑壳断路器 | Circuit-breaker Incorporating Residual Current Protection/CBR | 来自 V1 低压术语表；注意「漏电塑壳断路器」含红线禁词「漏电」，GB/T 法定名称为「具有剩余电流保护的断路器（CBR）」 |
| 剩余电流装置模块（无内部电流分断装置）（MRCD）：端子型或穿线型、组合时间、极限不动作时间、准备状态、机械和电气寿命 | Modular residual current devices (without integral current breaking device) (MRCD; terminal / through-conductor, combination time, limiting non-operating time, ready condition, mechanical and electrical endurance) | 剩余电流装置模块 | Modular Residual Current Device/MRCD | 来自 V1 低压术语表；与 IEC Annex M / GB 附录 M 用词一致 |
| 带自动重合闸功能的剩余电流保护断路器（CBAR）：对地泄漏监测型（M）、固定延时型（TD） | Circuit-breakers incorporating residual current protection with automatic reclosing functions (CBARs) (Type M IΔar / Type TD, mechanical endurance R.8.5) | 带自动重合闸功能的剩余电流保护断路器 | Circuit-breakers Incorporating Residual Current Protection with Auto-reclosing Functions/CBAR | 来自 V1 低压术语表；IEC R.1.2 连字符作 `auto-reclosing` 或 `automatic reclosing` |
| 电磁兼容性 | Electromagnetic Compatibility (EMC) | 电磁兼容性EMC | electromagnetic compatibility | 来自 V1 低压术语表；与标准一致 |
| 时间-电流特性曲线 | time-current characteristic | 时间-电流特性 | time-current characteristic | 来自 V1 低压术语表；GB 4.7.4 / IEC 5.7.4 一致 |
| 剩余不动作电流 | residual non-operating current | 剩余不动作电流 | residual non-operating current | 来自 V1 低压术语表；与 IEC Annex B 一致 |
| 额定剩余短路接通和分断能力 | rated residual short-circuit making and breaking capacity | 额定剩余接通和分断能力 | residual making and breaking capacity | 来自 V1 低压术语表；V1 省去「短路 / short-circuit」，完整标准名称见左列 |
| 电流传感器（MRCD） | current-sensing means | 电流传感器 | Current Sensor | 来自 V1 低压术语表；IEC Annex M 术语为 `current-sensing means` |
| MRCD 的动作时间 | operating time of an MRCD | 剩余电流动作时间 | operating time of an MRCD | 来自 V1 低压术语表；与 IEC M.2.2.2.1 一致 |
| MRCD 的额定电源电压 | rated voltage of the voltage source of an MRCD | 额定电源电压 | rated supply voltage | 来自 V1 低压术语表；GB M.4.7.2 表 M.1 作「MRCD 的额定电源电压」 |
| 重合闸时间 | reclosing time | 重合闸时间 | reclosing time | 来自 V1 低压术语表；与 IEC R.2.5 / GB R.2.5 一致 |
| 额定电压 | rated voltage | 额定电压 | rated voltage | 来自 V1 低压术语表；标准对应 IEC 3.11.2, B.4.1 / GB 4.3.2；UL 489 Cl. 2.69 |
| 额定工作电流 | rated operational current | 额定工作电流 | rated operational current | 来自 V1 低压术语表；与 GB 表 13 (4.4) / IEC Table 4 (4.4) 一致 |
| 额定限制剩余短路电流 | rated conditional residual short-circuit current | 额定限制剩余短路电流 | rated conditional residual short-circuit current | 来自 V1 低压术语表；与 GB M.4.3.5 / IEC M.4.3.5 一致 |
| 额定输出电压 | rated output voltage | 额定输出电压 | rated output voltage | 来自 V1 低压术语表；与 GB M.8.11 / IEC M.8.11 一致 |
| 直流断路器 | DC circuit-breaker | 直流断路器 | DC circuit breaker | 来自 V1 低压术语表；IEC 标准带连字符 `DC circuit-breaker`，UL 489/1066 不带连字符 |
| 电磁环境 | electromagnetic environment | 电磁环境 | electromagnetic environment | 来自 V1 低压术语表；与 GB J.1 / IEC J.1 一致 |
| 过电压类别 | overvoltage category | 过电压类别 | over voltage、over-tension、overvoltage category | 来自 V1 低压术语表；V1 英文混入中文顿号及非标同义词，标准仅用 `overvoltage category`（GB P.4 / IEC P.4 / UL 489） |
| 电压降 | voltage drop | 电压降 | voltage drop | 来自 V1 低压术语表；与 GB 附录 G / IEC G.4.2 / UL 489 Cl. 37.1.3 / UL 1066 Cl. 20.2 一致 |
| 响应时间 | response time | 响应时间 | response time | 来自 V1 低压术语表；与 GB M.8.8.3.2 / IEC M.8.8.3.2 一致 |
| 释放电压 | drop-out voltage | 释放电压 | release voltage | 来自 V1 低压术语表；GB 8.3.3.4.2.3 1) 称「释放电压」，IEC 9.3.4.4.2.3 i) 作 `drop-out voltage` |
| 分断电流 | breaking current | 分断电流 | breaking current (of a switching device or a fuse) | 来自 V1 低压术语表；与 GB 2.1 / IEC 5.3.6.2.2 一致 |
| 过载电流 | overload current | 过载电流 | overload current | 来自 V1 低压术语表；与 GB 2.21 / IEC 3.16 一致 |
| 短路电流 | short-circuit current | 短路电流 | short-circuit current | 来自 V1 低压术语表；与 GB 2.15 / IEC 3.11 / UL 489 / UL 1066 一致 |
| 瞬时脱扣电流 |  | 瞬时脱扣电流 | instantaneous tripping current | 来自 V1 低压术语表；GB A.5.2.2 收录「瞬时脱扣电流」，IEC 2024 移至 IEC 60947-1 Annex X |
| 电涌保护器（UL 术语） |  | 电涌保护器 | Surge Protective Device | 来自 V1 低压术语表；UL 489 Cl. 2.13, Sec. 44 对应 `Surge Protective Device`（IEC 60947-2 未单列） |
| 接地故障电流整定值 | Ground-fault current setting | 接地故障电流整定值及时间 | earth fault current | 来自 V1 低压术语表；G 段保护在 IEC 中用 `ground-fault`，`earth fault` 用于附录 B/M 剩余电流语境 |
| 分励脱扣器 / 欠电压脱扣器 | Shunt release (SHT) / Undervoltage release (UVT) | 分励脱扣器 / 欠压脱扣器 | Shunt Release/SHT / Under Voltage Release | 来自 V1 低压术语表；中文「欠压」简写应规整为「欠电压脱扣器」，英文 `Undervoltage` 连写 |
| 辅助触头 / 报警开关 | Auxiliary contact (AX) / Alarm switch (AL) | 辅助触头 / 报警触头 | Auxiliary Contact / Alarm Contact | 来自 V1 低压术语表；MCCB 报警附件标准译名为「报警开关 / Alarm switch (AL)」 |
| 相间隔板 / 接线端子罩 / 扩展端子罩 | Interphase barrier / Terminal shield / Extended terminal shield | 端子罩 / 防护端子罩 | Terminal Cover / Protective terminal cover | 来自 V1 低压术语表；UL 489 Cl. 47.1.13 用 `Terminal Cover`，IEC 通用 `Terminal shield` |
| 热式脱扣器 | thermal type release | 热脱扣器 | Thermal release | 来自 V1 低压术语表；GB/IEC 标准名称为「热式脱扣器 / thermal type release」 |
| 失压脱扣器 | no-voltage release | 失压脱扣器 | Zero-voltage Release | 来自 V1 低压术语表；IEC Table 4 (4.2) 作 `no-voltage release` |
| 脱扣器 | trip unit | 脱扣器 | Trip unit | 来自 V1 低压术语表；与 GB 4.7 / IEC 5.3.6.4 / UL 489 Cl. 2.28 一致 |
| 剩余电流脱扣器 | residual current release | 剩余电流脱扣器 / 漏电脱扣器 | Residual current release / Leakage tripping unit | 来自 V1 低压术语表；GB R.7.2.2 / IEC R.7.2.2 作 `剩余电流脱扣器 / residual current release`；「漏电脱扣器」命中 GB/T 红线 |
| 过电压脱扣器（UL 术语） |  | 过电压脱扣器 / 过压脱扣器 | Overvoltage Release / Overvoltage release | 来自 V1 低压术语表；UL 489 Sec. 84 对应 `Overvoltage-Trip Release Device` |
| 操作机构 | operating mechanism | 操作机构 | Operating mechanism | 来自 V1 低压术语表；与 GB 3.4 / IEC 4.2 / UL 489 Cl. 6.5 / UL 1066 Cl. 11 一致 |
| 联锁机构 | interlocks / withdrawal mechanism interlocks | 联锁机构 | Interlocking mechanism | 来自 V1 低压术语表；GB 8.3.3.4.5 作「联锁机构」，IEC 9.3.4.4.5 作 `interlocks` |
| 脱扣机构（UL 术语） |  | 脱扣机构 | Tripping mechanism | 来自 V1 低压术语表；UL 489 Cl. 27.6.1 作 `tripping mechanism` |
| 触头 | contact / contacts | 触头 / 触点 | Contact / Contacts | 来自 V1 低压术语表；GB 2.1 / IEC 3.1 主触头与开关触头称「触头」，UL 489/1066 作 `Contacts` |
| 接线端子 | terminal | 接线端子 / 接线柱 | Terminal | 来自 V1 低压术语表；与 GB 7.1.8.4 / IEC M.8.10 / UL 489 Cl. 2.59 / UL 1066 Cl. 16.3 一致 |
| 中性端子 | neutral terminal | 中性端子 | Neutral Terminal | 来自 V1 低压术语表；与 GB 图 B.4 / IEC Fig. B.4 / UL 489 Cl. 38.3.11 一致 |
| 母排 | busbar | 母排 / 母线 | Busbar | 来自 V1 低压术语表；与 GB F.4.2 / IEC D.5.3 / UL 489 Table 26.1 一致 |
| 壳体 | enclosure | 壳体 | Enclosure | 来自 V1 低压术语表；与 GB 3.8 / IEC 4.5 / UL 489 Cl. 1.4 / UL 1066 Cl. 1.9 一致 |
| 熔断体 | fuse / fuses | 熔断体 / 保险丝 / 熔断器 | Fuse / Fuses | 来自 V1 低压术语表；GB 7.2.8 法定用「熔断体 / 熔断器」，IEC 3.2 / UL 489 / UL 1066 作 `fuse(s)` |
| 电流互感器 | current transformer | 电流互感器 | Current Transformer | 来自 V1 低压术语表；与 GB 4.7.3 / IEC 5.7.3 / UL 489 C2.3 一致 |
<!-- AUTO:END catalog/chint_internal -->

## 3. 全量正泰低压电器术语说明（已直入 `01` / `02` 主表）

- **收录范围**：已将正泰《低压电器中英术语对照表 V1》（原始 1,169 条，去重合并后 **1,167 条**）全量合并至 `assets/翻译术语对照表.xlsx` 的 **`01_标准基础与性能环境`**（电气参数/整机/试验类）与 **`02_脱扣器附件与安装`**（脱扣器/附件/机械结构/安装类），保持原有 4 个工作表与 10 列结构不变。
- **事实红线与隔离原则**：非 `GB/T 14048.2` 断路器标准词条的「GB/T 中文术语」列保持留空；已核查的四部标准（`GB/T 14048.2—2020`、`IEC 60947-2:2024`、`UL 489 14th`、`UL 1066 5th`）对应词与条款写入对应标准列。国标列留空的词条不同步进入本文档对照表，保持上文 148 行核心断路器标准对照表精炼可用。
