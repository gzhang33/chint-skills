# `chint-translation` v1.5.0 独立安装与跨设备协作指南

> 通用低压断路器（ACB / MCCB）纯双标翻译与术语真源技能（按需附带正泰专属订货代号映射），**零第三方 Python 依赖**（仅需 Python 3.9+ 标准库），内置便携术语总表，可直接跨 macOS / Windows 分享与离线运行。

---

## 1. 跨设备分享与部署（Zero-Dependency Portable Package）

将整个 `chint-translation/` 文件夹复制或通过 `skills-manager-cli` 分发至任意设备的技能目录即可使用，无需 `pip install` 任何第三方包：

- **项目级部署**：复制到目标仓库的 `.agents/skills/chint-translation/`
- **全局部署**：复制到 `~/.gemini/config/skills/chint-translation/`（macOS/Linux）或 `%USERPROFILE%\.gemini\config\skills\chint-translation\`（Windows）
- **权限与自检**（macOS/Linux 用 `python3`，Windows 用 `python` 或 `py -3`）：

```bash
python3 scripts/sync_terms.py --check --verify
python3 scripts/feishu_sync.py --self-test
```

---

## 2. 三分支标准作业流程（SOP）

完整工作流定义见 [SKILL.md](SKILL.md)：

1. **Branch A — 快速查词、构词扩散与双向别名识别**：
   运行 `glossary_lookup.py`（支持 `zh2en` / `en2zh`、`--dept acb|mccb|all`、`--region references/regions/us.md`），同时检索标准规范词、10 组 `{v1|v2|...}` 构词扩散模板（如 `试验程序{Ⅰ|Ⅱ|Ⅲ|Ⅳ|Ⅴ}`、`{AC|A|B} 型 CBR 和 MRCD`、`CBI {W|X|Y} 级`、`选择性类别 {A|B}`、`{单|二|三|四}极断路器`，锁定 `适合隔离—CBI` 等法规例外）、全量 Excel IEC 词条、及 [term_aliases.md](references/term_aliases.md) 中的中英文别名；命中 `03` 表定义的 `[禁用]` 词时自动输出红线预警并给出唯一目标标准规范词。
2. **Branch B — 竞品代号与内部旧词解码对照**：
   按需加载 [schneider.md](references/competitors/schneider.md) 或 [internal_catalog_comparison.md](references/internal_catalog_comparison.md)；仅在明确要求输出正泰订货代号时附加 `acb.md §4` / `mccb.md §4` 中的正泰专属代号（已直接沉淀在 `04_框架断路器_ACB` / `05_塑壳断路器_MCCB` 等部门分表），默认通用译文严禁混入任何厂商或竞品代号。
3. **Branch C — 全套本地化与两级核查三步法**：
   - **Step 1**：锁定方向、产品线（ACB/MCCB）与法域（IEC/GB 默认或北美 UL 覆写）。
   - **Step 2**：跑通 `glossary_lookup.py` 锁定术语与 `万次` 整数换算，完成译文后执行 `lint_text.py` 实质纠错（`03` 表 21 条硬错 + Ed.5 旧条款 + 技术矛盾 + 一级单位/物理硬伤）直至术语与语法缺陷清零。
   - **Step 3**：对照 [iec_60947_2_standard.md](references/iec_60947_2_standard.md) 完成两级参数审计，固定输出「干净译文 + 关键术语对照表 + 分级待确认清单（不篡改原文数字）」。

---

## 3. Excel 术语库维护与无感同步

- 内置权威词库位于 `assets/翻译术语对照表.xlsx`（当前 `v1.23`，共 13 张分表：`00` 变更日志、`01`–`02` 纯标准与通用基础主表、`03` 禁用硬伤 21 条、`04`–`12` 共 9 张部门专属分表——已整合包括 `SHT/UVT/CEM/MOD/AX/AL` 在内的部门定制代号，合计 609 条主术语；可通过环境变量 `CHINT_TERM_XLSX` 指向外置副本）。
- 运行 `glossary_lookup.py` 或 `lint_text.py` 时，若检测到本地工作簿变更，会自动触发 `sync_terms.py` 将 `01`–`12` 分表增量同步至 `references/*.md`（含 `iec_60947_2_standard.md §1.5` 构词模板、`term_aliases.md` 别名索引、`acb.md §4` / `mccb.md §4` 正泰代号表与 11 份扩展部门文档共 30 个受控区块；改中文主词时自动按英文词回退保留手工备注列）。查词索引自动缓存至系统临时目录，零污染技能目录。
- **Excel 维护红线**：`01`–`12` 数据分表**禁合并单元格、禁无缓存公式、第 1 行固定表头**（`00_变更状态` 封面页除外）。手动运行 `sync_terms.py --check / --write` 检测到违规会严格拦截退出；日常查词与质检仅告警不阻断。
- 手工校验与重建索引命令：

```bash
python3 scripts/sync_terms.py --write --verify
```

---

## 4. 待补充扩展标准原文配置清单（Phase 2 待核验提醒）

仓库当前仅存 4 份断路器标准原文（`IEC 60947-2:2024`、`GB/T 14048.2—2020`、`UL 489`、`UL 1066`）。主表与飞书中已按 11 类低压扩展分类完成预分类的扩展词条暂缺少双标原文核验（11 份对应文件已预建在 `references/departments/*.md` 并可通过 `glossary_lookup.py --dept <name>` 按需检索，互不污染默认 ACB/MCCB 范围）；请陆续将下列标准的 **IEC 英文原版 + GB/T 现行中文版 PDF** 放入仓库 `resources/白皮书/` 目录，找齐后按批补录条款：

| 优先级 | 对应部门分类 (`目标位置`) | 需补充国际标准 (IEC) | 需补充中国国标 (GB/T) |
| :--- | :--- | :--- | :--- |
| **P0 必补** | `dept/lv_general`（低压通用基础） | `IEC 60947-1:2020` | `GB/T 14048.1—2023` |
| **P0 必补** | `dept/breaker_pending`（断路器待核验暂存分类） | `IEC 60947-2:2024`（逐条归类至 ACB/MCCB） | `GB/T 14048.2—2020` |
| **P1 核心** | `dept/isolator`（隔离开关 / 负荷开关） | `IEC 60947-3:2020` | `GB/T 14048.3—2017` |
| **P1 核心** | `dept/contactor`（接触器 / 起动器 / 热继） | `IEC 60947-4-1:2023` | `GB/T 14048.4—2020` |
| **P1 核心** | `dept/control`（控制电路电器 / 继电器） | `IEC 60947-5-1:2024`（或 `2016`） | `GB/T 14048.5—2017` |
| **P1 核心** | `dept/ats`（双电源自动转换开关 ATS） | `IEC 60947-6-1:2021` | `GB/T 14048.11—2024` |
| **P1 核心** | `dept/terminal`（MCB / RCCB / RCBO / AFDD） | `IEC 60898-1`、`61008-1`、`61009-1`、`62606` | `GB/T 10963.1—2020`、`16916.1`、`16917.1`、`31143` |
| **P1 核心** | `dept/spd`（电涌保护器 SPD） | `IEC 61643-11` | `GB/T 18802.11—2020` |
| **P2 按需** | `dept/fuse`（低压熔断器） | `IEC 60269-1` | `GB/T 13539.1—2015` |
| **P2 按需** | `dept/switchgear`（成套开关设备 / 配电箱） | `IEC 61439-1:2020` | `GB/T 7251.1—2023` |
| **P2 按需** | `dept/power_quality`（电能质量与无功补偿） | 电容器 / 串联电抗器现行 IEC 标准 | 对应现行 GB/T 标准 |

---

## 5. 飞书多维表格 Webhook 协同配置（`变更提案 PR 表`）

当成员在本地维护并修改 `assets/翻译术语对照表.xlsx` 时，可通过零依赖 HTTPS Webhook 自动将 `主术语表` 与 `翻译禁忌与防呆表` 的新增、修改、停用建议推送至团队飞书多维表格工作流（去重 ASCII JSON 载荷，含 `en_alias` 英文别名及所属部门分表信息）。

### 一键初始化（新设备仅需一次）

```bash
python3 scripts/feishu_sync.py setup --pr-webhook "https://your-feishu-webhook-url"
```

- 配置文件默认保存在用户本机 `~/.config/chint-translation/feishu.json`（POSIX 权限 `0600`，严禁写入仓库目录），也可通过环境变量 `CHINT_FEISHU_PR_WEBHOOK`（及可选 `CHINT_FEISHU_PR_WEBHOOK_SECRET`）传入。
- `setup` 会同步生成当前词库版本的本地基线快照（`~/.config/chint-translation/baseline.json`），避免首轮误推送全库历史词条；词库版本号升版时亦会自动重置基线防误报。
- **协同纪律（防升版吞变更）**：本地改词后请先执行 `push-pr` 推送变更提案，待飞书侧审批合入后再统一升 `00_变更状态` 版本号。

### 日常运维与安全检查命令

```bash
# 查看词库版本、Webhook 脱敏状态、最近同步结果/报错、冷却期与版本预警（只读）
python3 scripts/feishu_sync.py status

# 预览本地相对基线的增量 PR 载荷（不发送网络请求）
python3 scripts/feishu_sync.py push-pr --dry-run

# 手动刷新本地基线
python3 scripts/feishu_sync.py init-baseline
```

> 安全护栏：未配置 Webhook、离线/超时（默认 60 秒错误冷却）、单次静默变更超 30 条均安全跳过，最近同步状态与错误摘要会留痕至状态缓存供 `status` 排查，绝不阻塞本地翻译与查词主流程；传 `CHINT_NO_FEISHU_SYNC=1` 可临时关闭静默云同步。
