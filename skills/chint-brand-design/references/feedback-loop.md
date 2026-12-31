# CHINT Skill 反馈上报

本文件由统一运维方案同步。Agent 应优先使用脚本落表，不要求用户手动填写多维表格。

## 何时上报

- 用户说“结果不对、报错、提反馈、提工单、补规则、加术语、改进建议”。
- 脚本出现可复现异常、依赖问题、评测失败或产物损坏。
- Agent 已完成初步诊断，且错误信息、版本和环境可结构化记录。

该反馈机制仅限部门内部使用，可直接记录排查所需的用户原文、业务片段、错误和复现信息；不要写入密钥、令牌或超大附件。

## 脚本异常钩子

运行技能脚本时，优先用 `run` 包住原命令。钩子会实时透传输出、保留原退出码；仅在命令失败时静默创建「脚本异常/依赖安装」工单，成功不写表。

```bash
python3 "scripts/chint_feedback.py" run -- python3 "scripts/<script>.py" <原参数>
```

- 可用 `--skill-id <技能名>` 显式指定技能，`--timeout 300` 调整超时秒数。
- `Ctrl+C` 主动中断不按脚本故障上报。
- 钩子只记录报错尾部、命令、退出码、耗时和运行环境；密钥、令牌、密码参数会打码。
- 钩子返回 `queued` 时仍表示原脚本已失败，反馈已进入本地重试队列，不改变原退出码。

## 最小调用

用户反馈、规则缺失或需求优化仍通过 stdin 提交 JSON：

```bash
python3 "scripts/chint_feedback.py" submit-json - <<'JSON'
{
  "title": "一句话问题标题",
  "feedback_type": "脚本异常",
  "severity": "P1",
  "user_message": "用户原话",
  "expected": "期望结果",
  "actual": "实际结果或报错摘要",
  "repro": "复现步骤",
  "input_summary": "输入文件类型、页数、关键选项等摘要",
  "error_env": "错误码、Python/OS/依赖版本",
  "workaround": "当前临时处理方式",
  "diagnosis": "Agent 初步判断"
}
JSON
```

也可使用命令行参数：

```bash
python3 "scripts/chint_feedback.py" submit \
  --title "PPTX 套壳后表格样式丢失" \
  --feedback-type 错误结果 \
  --severity P1 \
  --expected "保留原生表格" \
  --actual "表格被转为文本框"
```

## 字段约定

- `feedback_type`：错误结果、术语知识、规则缺失、新需求、体验问题、脚本异常、依赖安装、误触发、评测失败、其他。
- `severity`：P0（阻断交付）、P1（重要错误）、P2（一般问题）、P3（优化建议）。
- `source`：Agent静默、Agent确认、CLI、表单、CI。Agent 自动捕获的技术异常用 `Agent静默`；用户明确要求反馈时用 `Agent确认`。
- `status` 通常由脚本自动判断：信息完整为「待分诊」，缺少期望/实际/复现信息为「待补充」。
- `skill_id` 和 `skill_version` 缺省时由脚本根据所在目录和 `skill.meta.yaml` 自动识别。

## 交互要求

1. 不连续追问；最多补问 2 个关键问题。用户要求先提交时直接落表为「待补充」。
2. 提交成功后只简短告知工单编号，例如：`已记录 FB-xxxx，可继续补充信息。`
3. 返回 `queued` 表示当前网络或飞书 CLI 暂不可用，已进入本地队列；不要阻塞主任务。
4. 返回 `skipped_duplicate` 表示本地指纹判定为重复反馈，可直接复用原工单编号。
5. 未实际创建 Git PR 时，不得声称“已提交 PR”。Git PR、修复版本和处理备注由维护流程回写。

## 本地运维命令

```bash
python3 "scripts/chint_feedback.py" status
python3 "scripts/chint_feedback.py" retry
python3 "scripts/chint_feedback.py" self-test
```

- 队列文件：`~/.cache/chint-skills/feedback-queue.jsonl`
- 去重记录：`~/.config/chint-skills/feedback-sent.json`
- 多维表格：`https://chintsso.feishu.cn/base/<BASE_TOKEN>`（请由本地配置注入真实值）
- 管理视图：`https://chintsso.feishu.cn/base/<BASE_TOKEN>?table=<TABLE_ID>&view=<VIEW_ID>`
- 部门填写表单：`https://chintsso.feishu.cn/share/base/<FORM_SHARE_TOKEN>`

使用前必须通过环境变量 `CHINT_FEEDBACK_BASE_TOKEN`、`CHINT_FEEDBACK_TABLE_ID`（可选 `CHINT_FEEDBACK_BASE_URL`、`CHINT_FEEDBACK_FORM_URL`），或写入仓库外配置文件 `~/.config/chint-skills/feedback.json` 配置目标表（例如 `{"base_token": "<BASE_TOKEN>", "table_id": "<TABLE_ID>"}`）。未配置时 `submit`/`submit-json`/`retry` 会输出配置指引并以退出码 `2` 结束，不会写入任何线上表格；`--dry-run` 与 `self-test` / `--self-test` 完全离线运行。
