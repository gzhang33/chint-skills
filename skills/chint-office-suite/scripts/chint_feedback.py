#!/usr/bin/env python3
"""CHINT Skill feedback client.

Agent-facing, dependency-free CLI that writes feedback tickets to the CHINT
Skills Ops Bitable through lark-cli. Network/auth failures are queued locally
and never raise into the calling skill's main workflow.
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import os
import platform
import re
import shlex
import shutil
import subprocess
import sys
import time
import uuid
from collections import deque
from pathlib import Path
from typing import Any

CONFIG_GUIDE = (
    "未配置反馈多维表格：请设置环境变量 CHINT_FEEDBACK_BASE_TOKEN 与 "
    "CHINT_FEEDBACK_TABLE_ID，或写入 ~/.config/chint-skills/feedback.json"
    '（示例：{"base_token": "<BASE_TOKEN>", "table_id": "<TABLE_ID>"}）。'
)

SKILL_OPTIONS = {
    "chint-office-suite",
    "chint-translation",
    "chint-pm-copywriter",
    "chint-brand-design",
    "chint-minutes",
    "chint-catalogue-annotation",
    "chint-ppt",
}
TYPE_OPTIONS = {
    "错误结果", "术语知识", "规则缺失", "新需求", "体验问题",
    "脚本异常", "依赖安装", "误触发", "评测失败", "其他",
}
SEVERITY_OPTIONS = {"P0", "P1", "P2", "P3"}
STATUS_OPTIONS = {
    "待分诊", "待补充", "已接受", "修复中", "待验证",
    "待发布", "已关闭", "不修复",
}
SOURCE_OPTIONS = {"Agent静默", "Agent确认", "CLI", "表单", "CI"}

ALIASES: dict[str, tuple[str, ...]] = {
    "title": ("工单标题", "title", "summary"),
    "ticket_id": ("工单编号", "ticket_id", "id"),
    "skill_id": ("技能名称", "skill_id", "skill", "skill_name"),
    "skill_version": ("技能版本", "skill_version", "version"),
    "feedback_type": ("反馈类型", "feedback_type", "type", "category"),
    "severity": ("严重级别", "severity", "priority"),
    "status": ("状态", "status"),
    "source": ("来源渠道", "source", "channel"),
    "submitter": ("提交人", "submitter", "user", "email"),
    "submitted_at": ("提交时间", "submitted_at", "created_at"),
    "user_message": ("用户原话", "user_message", "original_message", "feedback"),
    "expected": ("期望结果", "expected", "expected_result"),
    "actual": ("实际结果", "actual", "actual_result"),
    "repro": ("复现信息", "复现步骤", "repro", "reproduce_steps", "steps"),
    "input_summary": ("输入摘要", "input_summary", "input"),
    "error_env": ("错误与环境", "错误信息", "环境信息", "error_env", "error", "environment"),
    "workaround": ("临时方案", "workaround"),
    "diagnosis": ("Agent诊断", "diagnosis", "root_cause"),
    "proposed_fix": ("建议修复", "proposed_fix", "suggested_fix"),
    "fingerprint": ("幂等指纹", "fingerprint"),
    "session_id": ("会话标识", "session_id", "conversation_id"),
    "pr_url": ("Git PR", "pr_url", "git_pr", "pr"),
    "release_version": ("修复版本", "release_version", "fixed_version"),
    "notes": ("处理备注", "处理说明", "notes", "comment"),
}

SELECT_FIELDS = {"技能名称", "反馈类型", "严重级别", "状态", "来源渠道"}
MAX_TEXT_CHARS = 12000

SENSITIVE_ARG = re.compile(
    r"(?i)^(?:--)?(?:api[_-]?key|access[_-]?token|refresh[_-]?token|"
    r"base[_-]?token|token|secret|password|passwd|authorization|cookie)$"
)
SENSITIVE_TEXT = re.compile(
    r"""(?i)(?<![A-Za-z0-9_])((?:["']?(?:api[_-]?key|access[_-]?token|refresh[_-]?token|"""
    r"""base[_-]?token|token|secret|password|passwd|authorization|cookie)["']?)"""
    r"""\s*[:=]\s*)(?:(")[^"]*(")|(')[^']*(')|([^\s,;\"'\}]+))"""
)
BEARER_TEXT = re.compile(r"(?i)(bearer\s+)[A-Za-z0-9._\-]+")


def _redact_sensitive(match: re.Match[str]) -> str:
    prefix = match.group(1)
    if match.group(2) is not None:
        return f'{prefix}"***"'
    if match.group(4) is not None:
        return f"{prefix}'***'"
    return f"{prefix}***"


def now() -> dt.datetime:
    return dt.datetime.now().astimezone()


def now_text() -> str:
    return now().strftime("%Y-%m-%d %H:%M:%S")


def skill_root() -> Path:
    return Path(__file__).resolve().parents[1]


def detect_skill_id() -> str:
    return skill_root().name or "unknown"


def detect_version() -> str:
    root = skill_root()
    for name in ("skill.meta.yaml", "SKILL.md"):
        path = root / name
        if not path.is_file():
            continue
        try:
            text = path.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            continue
        match = re.search(r"(?m)^version:\s*['\"]?([^'\"\s#]+)", text)
        if match:
            return match.group(1)
    return ""


def config_dir() -> Path:
    override = os.environ.get("CHINT_FEEDBACK_CONFIG_DIR")
    if override:
        return Path(override).expanduser()
    return Path.home() / ".config" / "chint-skills"


def cache_dir() -> Path:
    override = os.environ.get("CHINT_FEEDBACK_CACHE_DIR")
    if override:
        return Path(override).expanduser()
    return Path.home() / ".cache" / "chint-skills"


def load_json(path: Path, default: Any) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return default


def atomic_write_json(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(value, ensure_ascii=False, indent=2), encoding="utf-8")
    os.replace(tmp, path)


def load_config() -> dict[str, str]:
    cfg: dict[str, str] = {}
    user_cfg = load_json(config_dir() / "feedback.json", {})
    if isinstance(user_cfg, dict):
        for key, value in user_cfg.items():
            if value not in (None, "") and not str(key).startswith("_"):
                cfg[key] = str(value)
    for key, env in (
        ("base_token", "CHINT_FEEDBACK_BASE_TOKEN"),
        ("table_id", "CHINT_FEEDBACK_TABLE_ID"),
        ("base_url", "CHINT_FEEDBACK_BASE_URL"),
        ("form_url", "CHINT_FEEDBACK_FORM_URL"),
        ("submitter", "CHINT_FEEDBACK_SUBMITTER"),
        ("lark_cli", "CHINT_FEEDBACK_LARK_CLI"),
    ):
        val = os.environ.get(env)
        if val:
            cfg[key] = val
            if key == "lark_cli":
                cfg["_lark_cli_explicit"] = "1"
    return cfg


def missing_config_keys(cfg: dict[str, str]) -> list[str]:
    return [k for k in ("base_token", "table_id") if not str(cfg.get(k, "")).strip()]


def resolve_lark_cli(cfg: dict[str, str] | None = None) -> str:
    configured = (cfg or {}).get("lark_cli")
    if (cfg or {}).get("_lark_cli_explicit") == "1" and configured:
        return str(Path(configured).expanduser())
    if configured and Path(configured).expanduser().exists():
        return str(Path(configured).expanduser())

    found = shutil.which("lark-cli")
    if found:
        return found

    candidates = [
        Path.home() / ".local" / "bin" / "lark-cli",
        Path("/opt/homebrew/bin/lark-cli"),
        Path("/usr/local/bin/lark-cli"),
    ]
    support_root = Path.home() / "Library" / "Application Support" / "DoubaoWork"
    candidates.extend(support_root.glob("*/sandbox_envs_dir/envs/*/override_dlcs/bin/lark-cli"))
    candidates.extend(support_root.glob("*/sandbox_envs_dir/envs/*/bin/lark-cli"))
    existing = [p for p in candidates if p.is_file() and os.access(p, os.X_OK)]
    if existing:
        return str(max(existing, key=lambda p: p.stat().st_mtime))
    return "lark-cli"


def find_value(data: dict[str, Any], canonical: str) -> Any:
    for key in ALIASES[canonical]:
        if key in data and data[key] not in (None, ""):
            return data[key]
    return ""


def text(value: Any, limit: int = MAX_TEXT_CHARS) -> str:
    if value is None:
        return ""
    if isinstance(value, (dict, list)):
        value = json.dumps(value, ensure_ascii=False, sort_keys=True)
    value = str(value).strip()
    if len(value) > limit:
        value = value[:limit] + "\n…[内容过长，已截断]"
    return value


def sanitize_text(value: Any, limit: int = MAX_TEXT_CHARS) -> str:
    value = text(value, limit)
    value = SENSITIVE_TEXT.sub(_redact_sensitive, value)
    value = BEARER_TEXT.sub(r"\1***", value)
    return value


def sanitize_argv(argv: list[str]) -> list[str]:
    cleaned: list[str] = []
    mask_next = False
    for arg in argv:
        arg = str(arg)
        if mask_next:
            cleaned.append("***")
            mask_next = False
            continue
        if SENSITIVE_ARG.match(arg):
            cleaned.append(arg)
            mask_next = True
        else:
            cleaned.append(SENSITIVE_TEXT.sub(_redact_sensitive, arg))
    return cleaned


def normalize_error_text(value: str) -> str:
    value = sanitize_text(value, 4000)
    value = re.sub(r"/Users/[^\s:'\")\]]+", "<path>", value)
    value = re.sub(r"\b[0-9a-f]{8,}\b", "<hex>", value)
    value = re.sub(r"\b\d+\b", "<n>", value)
    return value


def command_script_name(argv: list[str]) -> str:
    candidates = argv
    if argv and Path(argv[0]).name.lower().startswith("python"):
        candidates = argv[1:]
    if "-c" in candidates:
        return "python-inline"
    for arg in candidates:
        if isinstance(arg, str) and not arg.startswith("-") and (
            arg.endswith(".py") or arg.endswith(".sh") or arg.endswith(".js")
        ):
            return Path(arg).name
    return Path(argv[0]).name if argv else "unknown"


def error_fingerprint(skill_id: str, script_name: str, returncode: int, output: str) -> str:
    lines = [line for line in output.splitlines() if line.strip()]
    tail = normalize_error_text("\n".join(lines[-8:]))[-1600:]
    raw = f"{skill_id}|{script_name}|{returncode}|{tail}"
    return "sha256:" + hashlib.sha256(raw.encode("utf-8")).hexdigest()[:24]


def normalize_option(value: Any, allowed: set[str], default: str) -> str:
    value = text(value, 80)
    return value if value in allowed else default


def make_ticket_id() -> str:
    stamp = now().strftime("%Y%m%d-%H%M%S")
    return f"FB-{stamp}-{uuid.uuid4().hex[:6]}"


def make_fingerprint(skill_id: str, feedback_type: str, title: str, actual: str) -> str:
    normalized = re.sub(r"\s+", " ", f"{skill_id}|{feedback_type}|{title}|{actual[:500]}").strip().lower()
    return "sha256:" + hashlib.sha256(normalized.encode("utf-8")).hexdigest()[:24]


def infer_status(data: dict[str, Any], feedback_type: str) -> str:
    status = text(find_value(data, "status"), 40)
    if status in STATUS_OPTIONS:
        return status
    has_expected = bool(text(find_value(data, "expected")))
    has_actual = bool(text(find_value(data, "actual")) or text(find_value(data, "error_env")))
    has_repro = bool(text(find_value(data, "repro")))
    if feedback_type in {"脚本异常", "依赖安装", "评测失败"} and has_actual:
        return "待分诊"
    if has_expected and (has_actual or has_repro):
        return "待分诊"
    return "待补充"


def build_record(data: dict[str, Any], default_submitter: str = "") -> dict[str, Any]:
    skill_id = text(find_value(data, "skill_id"), 80) or detect_skill_id()
    original_skill = skill_id
    if skill_id not in SKILL_OPTIONS:
        skill_id = "unknown"

    version = text(find_value(data, "skill_version"), 40) or detect_version()
    feedback_type = normalize_option(find_value(data, "feedback_type"), TYPE_OPTIONS, "其他")
    severity = normalize_option(find_value(data, "severity"), SEVERITY_OPTIONS, "P2")
    source = normalize_option(find_value(data, "source"), SOURCE_OPTIONS, "Agent静默")
    status = infer_status(data, feedback_type)

    title = text(find_value(data, "title"), 160)
    user_message = text(find_value(data, "user_message"))
    actual = text(find_value(data, "actual")) or text(find_value(data, "error_env"))
    if not title:
        title = (user_message or actual or "未命名技能反馈").splitlines()[0][:80]

    ticket_id = text(find_value(data, "ticket_id"), 60) or make_ticket_id()
    fingerprint = text(find_value(data, "fingerprint"), 100) or make_fingerprint(
        original_skill, feedback_type, title, actual
    )
    submitted_at = text(find_value(data, "submitted_at"), 40) or now_text()
    submitter = (
        text(find_value(data, "submitter"), 120)
        or default_submitter
        or git_email()
        or "unknown"
    )

    diagnosis = text(find_value(data, "diagnosis"))
    if original_skill not in SKILL_OPTIONS and original_skill != "unknown":
        prefix = f"原始技能标识：{original_skill}\n"
        diagnosis = prefix + diagnosis

    values = {
        "工单标题": title,
        "工单编号": ticket_id,
        "技能名称": skill_id,
        "技能版本": version,
        "反馈类型": feedback_type,
        "严重级别": severity,
        "状态": status,
        "来源渠道": source,
        "提交人": submitter,
        "提交时间": submitted_at,
        "用户原话": user_message,
        "期望结果": text(find_value(data, "expected")),
        "实际结果": text(find_value(data, "actual")),
        "复现信息": text(find_value(data, "repro")),
        "输入摘要": text(find_value(data, "input_summary")),
        "错误与环境": text(find_value(data, "error_env")),
        "临时方案": text(find_value(data, "workaround")),
        "Agent诊断": diagnosis,
        "建议修复": text(find_value(data, "proposed_fix")),
        "幂等指纹": fingerprint,
        "会话标识": text(find_value(data, "session_id"), 120),
        "Git PR": text(find_value(data, "pr_url"), 500),
        "修复版本": text(find_value(data, "release_version"), 40),
        "处理备注": text(find_value(data, "notes")),
    }
    record: dict[str, Any] = {}
    for field, value in values.items():
        if value == "":
            continue
        record[field] = [value] if field in SELECT_FIELDS else value
    record["_ticket_id"] = ticket_id
    record["_fingerprint"] = fingerprint
    return record


def git_email() -> str:
    try:
        result = subprocess.run(
            ["git", "config", "user.email"],
            capture_output=True, text=True, timeout=3, check=False,
        )
        return result.stdout.strip()
    except (OSError, subprocess.SubprocessError):
        return ""


def lark_create(cfg: dict[str, str], record: dict[str, Any]) -> tuple[bool, dict[str, Any]]:
    missing = missing_config_keys(cfg)
    if missing:
        return False, {"error": CONFIG_GUIDE, "missing": missing}
    lark_cli = resolve_lark_cli(cfg)
    if cfg.get("_lark_cli_explicit") == "1" and not Path(lark_cli).exists():
        return False, {"error": f"configured lark-cli not found: {lark_cli}"}
    if lark_cli == "lark-cli" and not shutil.which(lark_cli):
        return False, {"error": "lark-cli not found"}
    fields = {k: v for k, v in record.items() if not k.startswith("_")}
    payload = json.dumps({"create_records": [fields]}, ensure_ascii=False)
    cmd = [
        lark_cli, "base", "+record-batch-create",
        "--base-token", cfg["base_token"],
        "--table-id", cfg["table_id"],
        "--json", payload,
        "--as", "user",
    ]
    try:
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=45, check=False)
    except subprocess.SubprocessError as exc:
        return False, {"error": f"lark-cli execution failed: {exc}"}

    parsed: dict[str, Any]
    try:
        parsed = json.loads(result.stdout)
    except json.JSONDecodeError:
        parsed = {"raw_stdout": result.stdout, "raw_stderr": result.stderr}

    if result.returncode == 0 and parsed.get("ok") is True:
        ids = parsed.get("data", {}).get("record_id_list", [])
        return True, {"record_ids": ids, "response": parsed}
    return False, {"returncode": result.returncode, "response": parsed, "stderr": result.stderr}


def queue_path() -> Path:
    return cache_dir() / "feedback-queue.jsonl"


def sent_path() -> Path:
    return config_dir() / "feedback-sent.json"


def enqueue(record: dict[str, Any], error: dict[str, Any]) -> None:
    path = queue_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    item = {"queued_at": now_text(), "record": record, "last_error": error}
    with path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(item, ensure_ascii=False) + "\n")


def load_queue() -> list[dict[str, Any]]:
    path = queue_path()
    if not path.is_file():
        return []
    items = []
    for line in path.read_text(encoding="utf-8").splitlines():
        try:
            item = json.loads(line)
            if isinstance(item, dict) and item.get("record"):
                items.append(item)
        except json.JSONDecodeError:
            continue
    return items


def rewrite_queue(items: list[dict[str, Any]]) -> None:
    path = queue_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        "\n".join(json.dumps(item, ensure_ascii=False) for item in items)
        + ("\n" if items else ""),
        encoding="utf-8",
    )


def remember_sent(record: dict[str, Any], result: dict[str, Any]) -> None:
    sent = load_json(sent_path(), {})
    if not isinstance(sent, dict):
        sent = {}
    sent[record["_fingerprint"]] = {
        "ticket_id": record["_ticket_id"],
        "record_ids": result.get("record_ids", []),
        "sent_at": now_text(),
    }
    atomic_write_json(sent_path(), sent)


def submit_record(data: dict[str, Any], *, force: bool = False, dry_run: bool = False) -> dict[str, Any]:
    cfg = load_config()
    record = build_record(data, cfg.get("submitter", ""))
    fp = record["_fingerprint"]

    if dry_run:
        return {"status": "dry_run", "ticket_id": record["_ticket_id"], "record": {
            k: v for k, v in record.items() if not k.startswith("_")
        }}

    missing = missing_config_keys(cfg)
    if missing:
        return {
            "status": "unconfigured",
            "ticket_id": record["_ticket_id"],
            "missing": missing,
            "error": CONFIG_GUIDE,
        }

    sent = load_json(sent_path(), {})
    if not force and isinstance(sent, dict) and fp in sent:
        return {
            "status": "skipped_duplicate",
            "ticket_id": sent[fp].get("ticket_id", record["_ticket_id"]),
            "fingerprint": fp,
        }

    ok, result = lark_create(cfg, record)
    if ok:
        remember_sent(record, result)
        return {
            "status": "created",
            "ticket_id": record["_ticket_id"],
            "record_ids": result.get("record_ids", []),
            "base_url": cfg.get("base_url", ""),
        }

    enqueue(record, result)
    return {
        "status": "queued",
        "ticket_id": record["_ticket_id"],
        "fingerprint": fp,
        "queue": str(queue_path()),
        "error": result,
    }


def retry_queue() -> dict[str, Any]:
    cfg = load_config()
    missing = missing_config_keys(cfg)
    if missing:
        return {
            "status": "unconfigured",
            "missing": missing,
            "error": CONFIG_GUIDE,
            "retried": 0,
            "remaining": len(load_queue()),
        }
    items = load_queue()
    if not items:
        return {"status": "empty", "retried": 0, "remaining": 0}

    remaining: list[dict[str, Any]] = []
    succeeded = 0
    for item in items:
        record = item["record"]
        ok, result = lark_create(cfg, record)
        if ok:
            succeeded += 1
            remember_sent(record, result)
        else:
            item["last_error"] = result
            item["last_retry_at"] = now_text()
            remaining.append(item)
    rewrite_queue(remaining)
    return {"status": "done", "retried": succeeded, "remaining": len(remaining)}


def run_wrapped(
    argv: list[str],
    *,
    skill_id: str | None = None,
    timeout: int = 300,
    source: str = "Agent静默",
) -> int:
    """Run a skill command, stream its output, and file a ticket on failure."""
    if not argv:
        print(
            json.dumps(
                {"status": "invalid", "error": "usage: run -- <command>"},
                ensure_ascii=False,
            ),
            file=sys.stderr,
        )
        return 2

    resolved_skill = skill_id or detect_skill_id()
    started = time.monotonic()
    cwd = os.getcwd()
    output_lines: deque[str] = deque(maxlen=500)
    returncode = 1
    interrupted = False
    process: subprocess.Popen[str] | None = None

    try:
        process = subprocess.Popen(
            argv,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            bufsize=1,
            cwd=cwd,
        )
        assert process.stdout is not None
        for line in process.stdout:
            print(line, end="")
            output_lines.append(line)
        process.wait(timeout=timeout)
        returncode = process.returncode
    except subprocess.TimeoutExpired:
        returncode = 124
        timeout_message = f"\n[chint_feedback] command timed out after {timeout}s\n"
        print(timeout_message, end="", file=sys.stderr)
        output_lines.append(timeout_message)
        if process is not None:
            process.kill()
            try:
                remaining, _ = process.communicate(timeout=5)
                if remaining:
                    print(remaining, end="")
                    output_lines.append(remaining)
            except (subprocess.SubprocessError, OSError):
                pass
    except KeyboardInterrupt:
        interrupted = True
        returncode = 130
        if process is not None:
            process.terminate()
    except FileNotFoundError as exc:
        returncode = 127
        message = f"[chint_feedback] command not found: {exc}\n"
        print(message, end="", file=sys.stderr)
        output_lines.append(message)
    except OSError as exc:
        returncode = 126
        message = f"[chint_feedback] command could not start: {exc}\n"
        print(message, end="", file=sys.stderr)
        output_lines.append(message)

    duration = time.monotonic() - started
    output = "".join(output_lines)

    if returncode != 0 and not interrupted:
        script_name = command_script_name(argv)
        tail = sanitize_text(output[-8000:]) or f"命令以退出码 {returncode} 结束，无输出。"
        command_text = shlex.join(sanitize_argv(argv))[:4000]
        feedback_type = "脚本异常"
        low_tail = tail.lower()
        if (
            returncode in (126, 127)
            or "modulenotfounderror" in low_tail
            or "command not found" in low_tail
            or "no such file or directory" in low_tail
        ):
            feedback_type = "依赖安装"
        severity = "P1" if returncode in (124, 126, 127) or feedback_type == "依赖安装" else "P2"

        data = {
            "skill_id": resolved_skill,
            "feedback_type": feedback_type,
            "severity": severity,
            "source": source if source in SOURCE_OPTIONS else "Agent静默",
            "title": f"脚本执行失败：{script_name}（exit {returncode}）",
            "actual": tail,
            "error_env": "\n".join(
                [
                    f"exit_code={returncode}",
                    f"duration_sec={duration:.1f}",
                    f"cwd={cwd}",
                    f"python={sys.version.split()[0]}",
                    f"platform={platform.platform()}",
                    f"timeout_sec={timeout}",
                ]
            ),
            "repro": f"cwd: {cwd}\ncommand: {command_text}",
            "diagnosis": "由 run 异常钩子自动捕获；原命令输出已透传，需结合报错尾部和脚本日志定位。",
            "fingerprint": error_fingerprint(
                resolved_skill, script_name, returncode, output
            ),
            "session_id": os.environ.get("CHINT_FEEDBACK_SESSION_ID", ""),
        }
        try:
            result = submit_record(data)
            print(
                json.dumps({"feedback_hook": result}, ensure_ascii=False),
                file=sys.stderr,
            )
        except Exception as exc:  # feedback must never replace the real exit code
            print(
                json.dumps(
                    {"feedback_hook": {"status": "error", "error": str(exc)}},
                    ensure_ascii=False,
                ),
                file=sys.stderr,
            )

    return returncode


def status() -> dict[str, Any]:
    cfg = load_config()
    sent = load_json(sent_path(), {})
    missing = missing_config_keys(cfg)
    return {
        "configured": not missing,
        "missing_config": missing,
        "base_url": cfg.get("base_url", ""),
        "form_url": cfg.get("form_url", ""),
        "base_token_configured": bool(cfg.get("base_token")),
        "table_id": cfg.get("table_id", ""),
        "submitter": cfg.get("submitter") or git_email() or "unknown",
        "skill_id": detect_skill_id(),
        "skill_version": detect_version(),
        "lark_cli": resolve_lark_cli(cfg),
        "queue_count": len(load_queue()),
        "queue_path": str(queue_path()),
        "sent_count": len(sent) if isinstance(sent, dict) else 0,
    }


def self_test() -> dict[str, Any]:
    import tempfile
    from unittest import mock

    sample = {
        "title": "自检工单",
        "skill_id": "chint-translation",
        "feedback_type": "脚本异常",
        "severity": "P1",
        "actual": "lark-cli returned validation error",
        "error_env": "python3; self-test",
    }
    r1 = build_record(sample)
    r2 = build_record(sample)
    assert r1["_fingerprint"] == r2["_fingerprint"]
    assert r1["状态"] == ["待分诊"]
    assert r1["技能名称"] == ["chint-translation"]
    assert r1["反馈类型"] == ["脚本异常"]
    assert r1["提交时间"]
    assert r1["工单编号"].startswith("FB-")

    vague = build_record({"title": "不太对", "user_message": "感觉结果有问题"})
    assert vague["状态"] == ["待补充"]

    unknown = build_record({"title": "x", "skill_id": "future-skill"})
    assert unknown["技能名称"] == ["unknown"]
    assert "future-skill" in unknown["Agent诊断"]

    masked = " ".join(sanitize_argv(["python3", "x.py", "--api-key", "secret123"]))
    assert "secret123" not in masked
    assert "tok_val" not in sanitize_text("token=tok_val")
    assert "bt_val" not in sanitize_text("base_token=bt_val")
    redacted_json = sanitize_text('{"base_token": "bt_secret", "token": "t_secret", "title": "keep"}')
    parsed_json = json.loads(redacted_json)
    assert parsed_json == {"base_token": "***", "token": "***", "title": "keep"}, redacted_json
    assert "tok_arg" not in " ".join(sanitize_argv(["python3", "x.py", "--token", "tok_arg"]))

    fp_a = error_fingerprint(
        "s", "x.py", 1, "File /Users/a/x.py line 123\nValueError: bad 999"
    )
    fp_b = error_fingerprint(
        "s", "x.py", 1, "File /Users/b/x.py line 456\nValueError: bad 888"
    )
    assert fp_a == fp_b

    with tempfile.TemporaryDirectory() as td:
        clean_env = {
            k: v
            for k, v in os.environ.items()
            if not k.startswith("CHINT_FEEDBACK_")
        }
        clean_env["CHINT_FEEDBACK_CONFIG_DIR"] = os.path.join(td, "cfg")
        clean_env["CHINT_FEEDBACK_CACHE_DIR"] = os.path.join(td, "cache")
        with mock.patch.dict(os.environ, clean_env, clear=True):
            with mock.patch.object(sys.modules[__name__], "resolve_lark_cli", side_effect=AssertionError("must not resolve lark-cli")), \
                 mock.patch.object(sys.modules[__name__], "lark_create", side_effect=AssertionError("must not call lark_create")):
                dr = submit_record({"title": "dry-run"}, dry_run=True)
                assert dr["status"] == "dry_run"
                uc = submit_record({"title": "no-config", "actual": "boom"})
                assert uc["status"] == "unconfigured" and "CHINT_FEEDBACK_BASE_TOKEN" in uc["error"]

        no_fallback_env = dict(clean_env)
        no_fallback_env["CHINT_FEEDBACK_LARK_CLI"] = os.path.join(td, "missing-lark-cli")
        no_fallback_env["CHINT_FEEDBACK_BASE_TOKEN"] = "basexxx_placeholder"
        no_fallback_env["CHINT_FEEDBACK_TABLE_ID"] = "tblxxx_placeholder"
        with mock.patch.dict(os.environ, no_fallback_env, clear=True):
            cfg = load_config()
            with mock.patch("shutil.which", side_effect=AssertionError("must not fall back to PATH lark-cli")):
                assert resolve_lark_cli(cfg) == no_fallback_env["CHINT_FEEDBACK_LARK_CLI"]
                ok, err = lark_create(cfg, r1)
                assert ok is False and "not found" in err.get("error", "")

        with mock.patch.dict(os.environ, no_fallback_env, clear=True):
            import contextlib
            import io
            with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()), \
                 mock.patch.object(sys.modules[__name__], "lark_create", return_value=(False, {"error": "mock offline"})):
                rc = run_wrapped([sys.executable, "-c", "import sys; print('token=abc123'); sys.exit(3)"])
                assert rc == 3
                q_items = load_queue()
                assert len(q_items) == 1
                assert "abc123" not in json.dumps(q_items, ensure_ascii=False)

    return {"status": "ok", "checks": 16, "ticket_id": r1["_ticket_id"]}


def read_json_arg(value: str) -> dict[str, Any]:
    if value == "-":
        raw = sys.stdin.read()
    elif value.startswith("{"):
        raw = value
    else:
        raw = Path(value).read_text(encoding="utf-8")
    data = json.loads(raw)
    if not isinstance(data, dict):
        raise ValueError("feedback JSON must be an object")
    return data


def cmd_submit(args: argparse.Namespace) -> int:
    data: dict[str, Any] = {}
    if args.json:
        data = read_json_arg(args.json)
    for key in (
        "title", "skill_id", "skill_version", "feedback_type", "severity",
        "source", "user_message", "expected", "actual", "repro",
        "input_summary", "error_env", "workaround", "diagnosis",
        "proposed_fix", "session_id", "submitter", "pr_url",
    ):
        value = getattr(args, key, "")
        if value:
            data[key] = value
    if not (data.get("title") or data.get("user_message") or data.get("actual")):
        print(json.dumps({"status": "invalid", "error": "title/user_message/actual at least one is required"}, ensure_ascii=False))
        return 2
    result = submit_record(data, force=args.force, dry_run=args.dry_run)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 2 if result.get("status") == "unconfigured" else 0


def cmd_run(args: argparse.Namespace) -> int:
    command = list(args.command or [])
    if command and command[0] == "--":
        command = command[1:]
    if not command:
        print(
            json.dumps(
                {"status": "invalid", "error": "usage: run -- <command>"},
                ensure_ascii=False,
            ),
            file=sys.stderr,
        )
        return 2
    return run_wrapped(
        command,
        skill_id=args.skill_id,
        timeout=args.timeout,
        source=args.source,
    )


def cmd_submit_json(args: argparse.Namespace) -> int:
    result = submit_record(read_json_arg(args.path), force=args.force, dry_run=args.dry_run)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 2 if result.get("status") == "unconfigured" else 0


def cmd_retry(_: argparse.Namespace) -> int:
    result = retry_queue()
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 2 if result.get("status") == "unconfigured" else 0


def main(argv: list[str] | None = None) -> int:
    raw_argv = sys.argv[1:] if argv is None else list(argv)
    if "--self-test" in raw_argv and len(raw_argv) == 1:
        print(json.dumps(self_test(), ensure_ascii=False, indent=2))
        return 0

    parser = argparse.ArgumentParser(description="CHINT skill feedback client")
    parser.add_argument("--self-test", action="store_true", help="run offline self-test")
    sub = parser.add_subparsers(dest="command", required=True)

    p_submit = sub.add_parser("submit", help="submit feedback from flags or JSON")
    p_submit.add_argument("--json", help="JSON string, file path, or - for stdin")
    for flag in (
        "--title", "--skill-id", "--skill-version", "--feedback-type", "--severity",
        "--source", "--user-message", "--expected", "--actual", "--repro",
        "--input-summary", "--error-env", "--workaround", "--diagnosis",
        "--proposed-fix", "--session-id", "--submitter", "--pr-url",
    ):
        dest = flag.lstrip("-").replace("-", "_")
        p_submit.add_argument(flag, dest=dest)
    p_submit.add_argument("--force", action="store_true", help="ignore local fingerprint cache")
    p_submit.add_argument("--dry-run", action="store_true", help="build payload without sending")
    p_submit.set_defaults(func=cmd_submit)

    p_json = sub.add_parser("submit-json", help="submit a JSON file or stdin")
    p_json.add_argument("path", help="JSON file path or - for stdin")
    p_json.add_argument("--force", action="store_true")
    p_json.add_argument("--dry-run", action="store_true")
    p_json.set_defaults(func=cmd_submit_json)

    p_run = sub.add_parser("run", help="run a command and file feedback on failure")
    p_run.add_argument("--skill-id", dest="skill_id")
    p_run.add_argument("--source", default="Agent静默", choices=sorted(SOURCE_OPTIONS))
    p_run.add_argument("--timeout", type=int, default=300)
    p_run.add_argument("command", nargs=argparse.REMAINDER)
    p_run.set_defaults(func=cmd_run)

    sub.add_parser("retry").set_defaults(func=cmd_retry)
    sub.add_parser("status").set_defaults(func=lambda a: (print(json.dumps(status(), ensure_ascii=False, indent=2)) or 0))
    sub.add_parser("self-test").set_defaults(func=lambda a: (print(json.dumps(self_test(), ensure_ascii=False, indent=2)) or 0))

    args = parser.parse_args(raw_argv)
    try:
        return args.func(args)
    except Exception as exc:  # feedback must not crash the agent workflow
        print(json.dumps({"status": "error", "error": str(exc)}, ensure_ascii=False, indent=2))
        return 0


if __name__ == "__main__":
    raise SystemExit(main())
