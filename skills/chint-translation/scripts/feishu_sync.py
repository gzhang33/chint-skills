#!/usr/bin/env python3
"""Pure-stdlib HTTPS Webhook PR sync engine for chint-translation term bank.

Architecture:
- Local Excel workbook (`assets/翻译术语对照表.xlsx`) is the single local source of truth.
- When `CHINT_FEISHU_PR_WEBHOOK` (or `pr_webhook_url` in ~/.config/chint-translation/feishu.json)
  is configured, local additions, edits, and deletions vs the user's baseline snapshot are pushed
  as deduplicated 25-field ASCII JSON payloads to Feishu Bitable's Webhook workflow
  (`变更提案（PR）表`), using only Python stdlib (`urllib.request`).
- Zero `lark-cli` dependency and zero secrets/URLs stored in the repository.

Safety guards against PR flooding:
1. First run without baseline initializes baseline silently without pushing PRs.
2. Skill/workbook version bumps (`00_变更状态` `文件版本`) re-anchor baseline silently.
3. Persisted SHA-256 `sync_fingerprint` set (`webhook_sent_fps.json`) prevents duplicate submissions.
4. Auto-sync caps batches at `MAX_WEBHOOK_AUTO_PRS` (30) deltas unless `--force` is passed.

Configuration (zero secrets stored in repo):
  Env vars:
    CHINT_FEISHU_PR_WEBHOOK
    CHINT_FEISHU_PR_WEBHOOK_SECRET
  Or local config file: ~/.config/chint-translation/feishu.json
"""
from __future__ import annotations

import argparse
import copy
import datetime as dt
import getpass
import hashlib
import json
import os
import sys
import tempfile
import time
import urllib.error
import urllib.request
from pathlib import Path

_SCRIPT_DIR = str(Path(__file__).resolve().parent)
if _SCRIPT_DIR not in sys.path:
    sys.path.insert(0, _SCRIPT_DIR)
import _common  # noqa: E402
import _termbank  # noqa: E402

SKILL_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_XLSX = SKILL_ROOT / "assets" / "翻译术语对照表.xlsx"
DEFAULT_CONFIG = Path.home() / ".config" / "chint-translation" / "feishu.json"
DEFAULT_BASELINE = DEFAULT_CONFIG.parent / "baseline.json"
LEGACY_BASELINE = SKILL_ROOT / ".feishu_baseline.json"

TERM_FIELDS = _termbank.TERM_FIELDS
BLACKLIST_FIELDS = _termbank.BLACKLIST_FIELDS
sanitize_pm_text = _termbank.sanitize_pm_text
make_term_key = _termbank.make_term_key
make_rule_key = _termbank.make_rule_key
canonical_record = _termbank.canonical_record
extract_datasets_from_xlsx = _termbank.extract_datasets
write_datasets_to_xlsx = _termbank.write_datasets
read_workbook_version = _termbank.read_workbook_version

MAX_WEBHOOK_AUTO_PRS = 30

WEBHOOK_FIELD_MAP: tuple[tuple[str, str], ...] = (
    ("同步指纹", "sync_fingerprint"),
    ("目标表", "target_table"),
    ("记录主键", "record_key"),
    ("变更类型", "change_type"),
    ("变更字段摘要", "changed_fields"),
    ("变更前内容", "before_content"),
    ("变更后内容", "after_content"),
    ("提交人", "submitter"),
    ("提交时间", "submitted_at"),
    ("变更说明", "change_note"),
    ("所属分表", "sheet_name"),
    ("目标位置", "target_location"),
    ("GB/T 中文术语", "gbt_zh"),
    ("中文别名", "zh_alias"),
    ("IEC 英文术语", "iec_en"),
    ("缩写/符号", "symbol"),
    ("UL 英文术语", "ul_en"),
    ("依据条款", "clause_ref"),
    ("正泰中文术语", "chint_zh"),
    ("正泰英文术语", "chint_en"),
    ("施耐德英文术语", "schneider_en"),
    ("缺陷分类或规则类型", "rule_category"),
    ("禁用模式", "forbidden_pattern"),
    ("标准推荐译法", "recommended_translation"),
    ("中文说明", "zh_note"),
)

WEBHOOK_PR_FIELDS: tuple[str, ...] = tuple(ascii_k for _, ascii_k in WEBHOOK_FIELD_MAP)


# ---------------------------------------------------------------- helpers & PR diff

def fingerprint_pr(target_table: str, record_key: str, change_type: str, proposed: dict) -> str:
    blob = json.dumps(
        {
            "target_table": target_table,
            "record_key": record_key,
            "change_type": change_type,
            "proposed": proposed,
        },
        ensure_ascii=False,
        sort_keys=True,
    )
    return hashlib.sha256(blob.encode("utf-8")).hexdigest()[:16]


def _format_pr_human_diff(fields: tuple[str, ...] | list[str], rec: dict[str, str], *, show_empty: bool = False) -> str:
    lines: list[str] = []
    for f in fields:
        val = rec.get(f, "")
        if val:
            lines.append(f"{f}：{val}")
        elif show_empty:
            lines.append(f"{f}：(空)")
    return "\n".join(lines)


def compute_pr_deltas(
    target_table: str,
    local: dict[str, dict[str, str]],
    base: dict[str, dict[str, str]],
    fields: tuple[str, ...],
    sent_fingerprints: set[str],
    author: str,
    note: str,
) -> tuple[list[dict], int]:
    """Compute idempotent structured PR payloads for local additions, edits, and deletions vs baseline."""
    proposals: list[dict] = []
    skipped_dup = 0
    now = dt.datetime.now(dt.timezone.utc).astimezone().strftime("%Y-%m-%d %H:%M:%S")

    for k, l_raw in local.items():
        l = canonical_record(l_raw, fields)
        b = canonical_record(base[k], fields) if k in base else None
        if b is None:
            ctype = "新增"
            changed_fields = list(fields)
            before_text = ""
            after_text = _format_pr_human_diff(fields, l)
        elif l != b:
            ctype = "修改"
            changed_fields = [f for f in fields if l.get(f, "") != b.get(f, "")]
            before_text = _format_pr_human_diff(changed_fields, b, show_empty=True)
            after_text = _format_pr_human_diff(changed_fields, l, show_empty=True)
        else:
            continue

        fp = fingerprint_pr(target_table, k, ctype, l)
        if fp in sent_fingerprints:
            skipped_dup += 1
            continue

        proposals.append({
            "同步指纹": fp,
            "目标表": target_table,
            "记录主键": k,
            "变更类型": ctype,
            "变更字段摘要": ", ".join(changed_fields),
            "变更前内容": before_text,
            "变更后内容": after_text,
            "提交人": author,
            "提交时间": now,
            "变更说明": note or f"Local {ctype} via chint-translation webhook",
            **l,
        })

    for k, b_raw in base.items():
        if k in local:
            continue
        b = canonical_record(b_raw, fields)
        fp = fingerprint_pr(target_table, k, "停用建议", {})
        if fp in sent_fingerprints:
            skipped_dup += 1
            continue
        proposals.append({
            "同步指纹": fp,
            "目标表": target_table,
            "记录主键": k,
            "变更类型": "停用建议",
            "变更字段摘要": "生效状态 -> 已停用",
            "变更前内容": _format_pr_human_diff(fields, b),
            "变更后内容": "生效状态：已停用",
            "提交人": author,
            "提交时间": now,
            "变更说明": note or "Local deletion via chint-translation webhook",
            **b,
        })

    return proposals, skipped_dup


# ---------------------------------------------------------------- config & webhook transport

def _load_config(args: argparse.Namespace) -> dict[str, str]:
    cfg: dict[str, str] = {}
    if DEFAULT_CONFIG.is_file():
        try:
            raw = json.loads(DEFAULT_CONFIG.read_text(encoding="utf-8"))
            if isinstance(raw, dict):
                for k in ("pr_webhook_url", "pr_webhook_secret"):
                    if raw.get(k):
                        cfg[k] = str(raw[k]).strip()
        except (OSError, ValueError):
            pass
    env_map = {
        "pr_webhook_url": "CHINT_FEISHU_PR_WEBHOOK",
        "pr_webhook_secret": "CHINT_FEISHU_PR_WEBHOOK_SECRET",
    }
    for k, env_k in env_map.items():
        if os.environ.get(env_k):
            cfg[k] = os.environ[env_k].strip()
    if getattr(args, "pr_webhook", None):
        cfg["pr_webhook_url"] = args.pr_webhook.strip()
    return cfg


def _format_record_for_webhook(raw: dict) -> dict[str, str]:
    """Build a flat ASCII-keyed PR JSON object matching Feishu WorkflowTrigger.output_json."""
    out: dict[str, str] = {}
    for zh_field, ascii_key in WEBHOOK_FIELD_MAP:
        val = raw.get(zh_field)
        if val is None and ascii_key in raw:
            val = raw.get(ascii_key)
        if val is None:
            out[ascii_key] = ""
        elif isinstance(val, list):
            out[ascii_key] = ", ".join(str(x) for x in val if x is not None)
        else:
            out[ascii_key] = str(val)
    return out


def _validate_webhook_url(url: str) -> str:
    cleaned = url.strip()
    if not cleaned.startswith("https://"):
        raise ValueError(f"Feishu webhook URL must start with 'https://': {cleaned!r}")
    return cleaned


def _post_webhook_json(
    url: str,
    payload: dict[str, str],
    *,
    secret: str = "",
    timeout: float = 10.0,
) -> dict:
    target = _validate_webhook_url(url)
    body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    headers = {"Content-Type": "application/json; charset=utf-8"}
    if secret.strip():
        headers["Authorization"] = f"Bearer {secret.strip()}"
    req = urllib.request.Request(target, data=body, headers=headers, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            status = getattr(resp, "status", 200)
            raw_text = resp.read().decode("utf-8", errors="replace").strip()
    except urllib.error.HTTPError as exc:
        err_body = exc.read().decode("utf-8", errors="replace").strip()
        raise RuntimeError(f"Webhook HTTP {exc.code}: {err_body or exc.reason}") from exc
    except urllib.error.URLError as exc:
        raise RuntimeError(f"Webhook network error: {exc.reason}") from exc

    if not (200 <= status < 300):
        raise RuntimeError(f"Webhook HTTP {status}: {raw_text}")
    if not raw_text:
        return {"ok": True}
    try:
        parsed = json.loads(raw_text)
    except ValueError:
        return {"ok": True, "raw": raw_text}
    if isinstance(parsed, dict) and isinstance(parsed.get("code"), int) and parsed["code"] != 0:
        raise RuntimeError(f"Webhook API error {parsed['code']}: {parsed.get('msg', parsed)}")
    return parsed if isinstance(parsed, dict) else {"ok": True, "data": parsed}


class FeishuWebhookAdapter:
    """Pure-stdlib HTTPS Webhook adapter pushing deduplicated PRs to Feishu Bitable."""

    def __init__(
        self,
        webhook_url: str,
        *,
        secret: str = "",
        timeout: float = 10.0,
        poster=None,
    ) -> None:
        self.webhook_url = _validate_webhook_url(webhook_url)
        self.secret = secret
        self.timeout = timeout
        self._poster = poster or _post_webhook_json

    def push_proposals(self, proposals: list[dict], *, on_sent=None) -> int:
        sent = 0
        for p in proposals:
            payload = _format_record_for_webhook(p)
            self._poster(self.webhook_url, payload, secret=self.secret, timeout=self.timeout)
            sent += 1
            if on_sent is not None:
                fp = payload.get("sync_fingerprint", "")
                if fp:
                    on_sent(fp)
        return sent


# ---------------------------------------------------------------- baseline & state stores

def _load_baseline(path: Path) -> tuple[dict, dict, str]:
    target = path
    if target == DEFAULT_BASELINE and not target.is_file() and LEGACY_BASELINE.is_file():
        target = LEGACY_BASELINE
    if not target.is_file():
        return {}, {}, ""
    try:
        obj = json.loads(target.read_text(encoding="utf-8"))
        return (
            obj.get("terms", {}),
            obj.get("rules", {}),
            _common.norm_text(obj.get("workbook_version", "")),
        )
    except (OSError, ValueError):
        return {}, {}, ""


def _save_baseline(
    path: Path,
    terms: dict,
    rules: dict,
    *,
    workbook_version: str = "",
) -> None:
    payload: dict[str, object] = {
        "updated_at": dt.datetime.now(dt.timezone.utc).astimezone().isoformat(),
        "terms": terms,
        "rules": rules,
    }
    if workbook_version:
        payload["workbook_version"] = workbook_version
    path.parent.mkdir(parents=True, exist_ok=True)
    _common.atomic_write_text(path, json.dumps(payload, ensure_ascii=False, indent=2))


def _webhook_sent_fps_path(baseline_path: Path) -> Path:
    return baseline_path.parent / "webhook_sent_fps.json"


def _load_webhook_sent_fps(baseline_path: Path) -> set[str]:
    p = _webhook_sent_fps_path(baseline_path)
    if not p.is_file():
        return set()
    try:
        data = json.loads(p.read_text(encoding="utf-8"))
        if isinstance(data, list):
            return {str(x) for x in data if x}
        if isinstance(data, dict) and isinstance(data.get("fingerprints"), list):
            return {str(x) for x in data["fingerprints"] if x}
    except (OSError, ValueError):
        pass
    return set()


def _save_webhook_sent_fps(baseline_path: Path, fps: set[str]) -> None:
    p = _webhook_sent_fps_path(baseline_path)
    p.parent.mkdir(parents=True, exist_ok=True)
    _common.atomic_write_text(p, json.dumps(sorted(fps), ensure_ascii=False, indent=2))


def _feishu_cache_paths(skill_root: Path, cache_dir: Path | None = None) -> tuple[Path, Path]:
    base = cache_dir if cache_dir is not None else _common.cache_dir_for_user()
    key = hashlib.sha256(str(skill_root.resolve()).encode("utf-8")).hexdigest()[:16]
    return base / f"feishu-state-{key}.json", base / f"feishu-lock-{key}.lock"


def _write_sync_state(state_path: Path, payload: dict) -> None:
    try:
        _common.atomic_write_text(state_path, json.dumps(payload, ensure_ascii=False))
    except OSError:
        pass


# ---------------------------------------------------------------- sync & CLI commands

def ensure_cloud_synced(
    xlsx_override: str | None = None,
    skill_root: Path | None = None,
    *,
    baseline_override: str | None = None,
    config_override: dict[str, str] | None = None,
    cache_dir: Path | None = None,
    error_cooldown: float | None = None,
    timeout: float | None = None,
    force: bool = False,
    quiet: bool = True,
    webhook_adapter=None,
) -> dict:
    """Push deduplicated local workbook deltas as PRs to Feishu Bitable via HTTPS Webhook."""
    if os.environ.get("CHINT_NO_AUTO_SYNC") == "1" or os.environ.get("CHINT_NO_FEISHU_SYNC") == "1":
        return {"status": "disabled"}

    root = (skill_root or SKILL_ROOT).resolve()
    if xlsx_override:
        wb = Path(xlsx_override).expanduser()
    elif skill_root is None and os.environ.get("CHINT_TERM_XLSX"):
        wb = Path(os.environ["CHINT_TERM_XLSX"]).expanduser()
    else:
        wb = root / "assets" / "翻译术语对照表.xlsx"

    if not wb.is_file() or wb.name.startswith("~$"):
        return {"status": "skipped", "reason": "no_workbook"}

    if baseline_override:
        baseline_path = Path(baseline_override).expanduser()
    elif skill_root is not None:
        baseline_path = root / ".feishu_baseline.json"
    else:
        baseline_path = DEFAULT_BASELINE

    cfg = dict(config_override) if config_override is not None else _load_config(argparse.Namespace())
    if not cfg.get("pr_webhook_url"):
        return {"status": "unconfigured"}

    state_path, lock_path = _feishu_cache_paths(root, cache_dir=cache_dir)
    cur_xlsx_sig = _common.file_sig(wb)
    cached: dict = {}
    try:
        if state_path.is_file():
            cached = json.loads(state_path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        cached = {}

    now = time.time()
    try:
        cooldown = error_cooldown if error_cooldown is not None else float(os.environ.get("CHINT_FEISHU_ERROR_COOLDOWN", "60"))
    except ValueError:
        cooldown = 60.0
    try:
        req_timeout = timeout if timeout is not None else float(os.environ.get("CHINT_FEISHU_TIMEOUT", "10"))
    except ValueError:
        req_timeout = 10.0

    local_changed = cur_xlsx_sig != cached.get("last_push_xlsx_sig")
    if not force and not local_changed:
        return {"status": "cached", "pushed_pr": 0}
    if not force and (now - float(cached.get("last_error_ts", 0))) < cooldown:
        return {"status": "cooldown", "pushed_pr": 0}

    try:
        state_path.parent.mkdir(parents=True, exist_ok=True)
    except OSError:
        return {"status": "readonly_skipped"}

    if not _common.acquire_lock(lock_path, timeout_s=0.2, stale_s=30.0):
        return {"status": "busy"}

    try:
        local_terms, local_rules = extract_datasets_from_xlsx(wb)
        wb_ver = read_workbook_version(wb)
        base_terms, base_rules, base_ver = _load_baseline(baseline_path)

        ok_state = {
            "wb": str(wb.resolve()),
            "xlsx_sig": cur_xlsx_sig,
            "last_push_xlsx_sig": cur_xlsx_sig,
            "last_error_ts": 0,
        }

        if not base_terms and not base_rules:
            _save_baseline(baseline_path, local_terms, local_rules, workbook_version=wb_ver)
            _write_sync_state(state_path, ok_state)
            return {"status": "baseline_initialized", "pushed_pr": 0}

        if base_ver and wb_ver and base_ver != wb_ver:
            _save_baseline(baseline_path, local_terms, local_rules, workbook_version=wb_ver)
            _write_sync_state(state_path, ok_state)
            return {
                "status": "baseline_reanchored",
                "pushed_pr": 0,
                "from_version": base_ver,
                "to_version": wb_ver,
            }

        sent_fps = _load_webhook_sent_fps(baseline_path)
        author = getpass.getuser()
        pr_terms, dup_t = compute_pr_deltas(
            "主术语表", local_terms, base_terms, TERM_FIELDS,
            sent_fps, author, "Auto PR via chint-translation webhook sync",
        )
        pr_rules, dup_r = compute_pr_deltas(
            "翻译禁忌与防呆表", local_rules, base_rules, BLACKLIST_FIELDS,
            sent_fps, author, "Auto PR via chint-translation webhook sync",
        )
        all_prs = pr_terms + pr_rules
        skipped_duplicates = dup_t + dup_r

        if len(all_prs) > MAX_WEBHOOK_AUTO_PRS and not force:
            _write_sync_state(state_path, ok_state)
            return {
                "status": "skipped",
                "reason": "too_many_deltas",
                "delta_count": len(all_prs),
                "pushed_pr": 0,
            }

        pushed_pr = 0
        if all_prs:
            active_wh = webhook_adapter or FeishuWebhookAdapter(
                cfg["pr_webhook_url"], secret=cfg.get("pr_webhook_secret", ""), timeout=req_timeout,
            )
            def _record_fp(fp: str) -> None:
                sent_fps.add(fp)
                _save_webhook_sent_fps(baseline_path, sent_fps)
            pushed_pr = active_wh.push_proposals(all_prs, on_sent=_record_fp)

        _write_sync_state(state_path, ok_state)
        return {
            "status": "synced",
            "pushed_pr": pushed_pr,
            "skipped_duplicates": skipped_duplicates,
        }
    except (Exception, SystemExit) as exc:
        _write_sync_state(state_path, {
            "wb": str(wb.resolve()),
            "xlsx_sig": cur_xlsx_sig,
            "last_push_xlsx_sig": cached.get("last_push_xlsx_sig"),
            "last_error_ts": now,
        })
        if not quiet:
            print(f"[chint-translation] Feishu webhook sync warning: {exc}", file=sys.stderr)
        return {"status": "error", "error": str(exc)}
    finally:
        try:
            lock_path.unlink(missing_ok=True)
        except OSError:
            pass


def cmd_push_pr(args: argparse.Namespace) -> int:
    cfg = _load_config(args)
    if not cfg.get("pr_webhook_url") and not args.dry_run:
        raise SystemExit(
            "[config] Missing Feishu Webhook URL. Set CHINT_FEISHU_PR_WEBHOOK "
            f"or save `pr_webhook_url` to {DEFAULT_CONFIG}."
        )
    xlsx_path = Path(args.xlsx) if args.xlsx else DEFAULT_XLSX
    baseline_path = Path(args.baseline) if args.baseline else DEFAULT_BASELINE
    local_terms, local_rules = extract_datasets_from_xlsx(xlsx_path)
    base_terms, base_rules, _ = _load_baseline(baseline_path)
    if not base_terms and not base_rules:
        print(
            json.dumps({"status": "ERROR", "reason": "missing_baseline", "hint": "Run feishu_sync.py init-baseline first."}, ensure_ascii=False, indent=2),
            file=sys.stderr,
        )
        return 1

    sent_fps = _load_webhook_sent_fps(baseline_path)
    author = args.author or getpass.getuser()
    pr_terms, dup_t = compute_pr_deltas("主术语表", local_terms, base_terms, TERM_FIELDS, sent_fps, author, args.message)
    pr_rules, dup_r = compute_pr_deltas("翻译禁忌与防呆表", local_rules, base_rules, BLACKLIST_FIELDS, sent_fps, author, args.message)
    all_prs = pr_terms + pr_rules

    if args.dry_run or not all_prs:
        print(json.dumps({"dry_run": args.dry_run, "queued": len(all_prs), "skipped_duplicates": dup_t + dup_r, "proposals": all_prs}, ensure_ascii=False, indent=2))
        return 0

    wh = FeishuWebhookAdapter(cfg["pr_webhook_url"], secret=cfg.get("pr_webhook_secret", ""))
    def _record_fp(fp: str) -> None:
        sent_fps.add(fp)
        _save_webhook_sent_fps(baseline_path, sent_fps)
    submitted = wh.push_proposals(all_prs, on_sent=_record_fp)
    print(json.dumps({"status": "PUSHED_PR", "submitted": submitted, "skipped_duplicates": dup_t + dup_r}, ensure_ascii=False, indent=2))
    return 0


def cmd_init_baseline(args: argparse.Namespace) -> int:
    xlsx_path = Path(args.xlsx) if args.xlsx else DEFAULT_XLSX
    baseline_path = Path(args.baseline) if args.baseline else DEFAULT_BASELINE
    terms, rules = extract_datasets_from_xlsx(xlsx_path)
    ver = read_workbook_version(xlsx_path)
    _save_baseline(baseline_path, terms, rules, workbook_version=ver)
    print(json.dumps({
        "status": "BASELINE_INITIALIZED",
        "terms": len(terms),
        "rules": len(rules),
        "workbook_version": ver,
        "baseline": str(baseline_path),
    }, ensure_ascii=False, indent=2))
    return 0


def cmd_webhook_schema(_args: argparse.Namespace) -> int:
    sample = {
        "同步指纹": "a1b2c3d4e5f60001",
        "目标表": "主术语表",
        "记录主键": "standard/§1::断路器",
        "变更类型": "新增",
        "变更字段摘要": "GB/T 中文术语, IEC 英文术语",
        "变更前内容": "",
        "变更后内容": "GB/T 中文术语：断路器",
        "提交人": "collaborator",
        "提交时间": "2026-12-02 12:00:00",
        "变更说明": "Auto PR via chint-translation webhook sync",
        "所属分表": "01_标准基础与性能环境",
        "目标位置": "standard/§1",
        "GB/T 中文术语": "断路器",
        "中文别名": "开关",
        "IEC 英文术语": "circuit-breaker",
        "缩写/符号": "CB",
        "UL 英文术语": "Circuit breaker",
        "依据条款": "IEC 3.1 / GB 2.1",
        "正泰中文术语": "断路器",
        "正泰英文术语": "Circuit breaker",
        "施耐德英文术语": "Circuit breaker",
        "缺陷分类或规则类型": "",
        "禁用模式": "",
        "标准推荐译法": "",
        "中文说明": "",
    }
    print(json.dumps(_format_record_for_webhook(sample), ensure_ascii=False, indent=2))
    return 0


def cmd_auto_sync(args: argparse.Namespace) -> int:
    xlsx_path = Path(args.xlsx) if args.xlsx else DEFAULT_XLSX
    cfg = _load_config(args)
    res = ensure_cloud_synced(
        xlsx_override=str(xlsx_path),
        baseline_override=args.baseline,
        config_override=cfg,
        force=args.force,
        quiet=args.quiet,
    )
    if not args.quiet:
        print(json.dumps(res, ensure_ascii=False, indent=2))
    return 0


# ---------------------------------------------------------------- offline self-test

def run_self_test() -> int:
    # 1. Workbook & version extraction checks
    assert DEFAULT_XLSX.is_file(), f"Missing built-in workbook: {DEFAULT_XLSX}"
    terms, rules = extract_datasets_from_xlsx(DEFAULT_XLSX)
    assert len(terms) >= 1300, len(terms)
    assert len(rules) >= 60, len(rules)
    assert sum(1 for rec in terms.values() if rec.get("施耐德英文术语")) >= 100
    assert sum(1 for rec in terms.values() if rec.get("正泰中文术语")) >= 1000
    assert read_workbook_version(DEFAULT_XLSX).startswith("v")

    assert sanitize_pm_text("**`air circuit-breaker`**") == "air circuit-breaker"
    assert sanitize_pm_text("$I_{\\Delta n}$") == "IΔn"
    assert sanitize_pm_text("`闭合电磁铁\\|合闸电磁铁`", is_regex=True) == "闭合电磁铁|合闸电磁铁"

    # 2. 25-key ASCII Webhook schema & HTTPS guard
    wh_sample = _format_record_for_webhook({
        "同步指纹": "fp_test", "目标表": "主术语表", "GB/T 中文术语": "断路器",
        "冗余字段": "ignored",
    })
    assert tuple(wh_sample.keys()) == WEBHOOK_PR_FIELDS and len(wh_sample) == 25
    assert wh_sample["sync_fingerprint"] == "fp_test" and wh_sample["schneider_en"] == ""
    assert _validate_webhook_url(" https://open.feishu.cn/hook/abc ") == "https://open.feishu.cn/hook/abc"
    try:
        _validate_webhook_url("http://insecure.example.com/hook")
        raise AssertionError("Expected ValueError for non-HTTPS webhook URL")
    except ValueError:
        pass

    # 3. PR delta calculation & CHINT-only / blacklist / dedup checks
    base_t = {
        "standard/§1::断路器": {
            "所属分表": "01_标准基础与性能环境", "目标位置": "standard/§1", "GB/T 中文术语": "断路器",
            "中文别名": "", "IEC 英文术语": "circuit-breaker", "缩写/符号": "",
            "UL 英文术语": "", "依据条款": "IEC 3.1 / GB 2.1", "正泰中文术语": "", "正泰英文术语": "", "施耐德英文术语": "",
        },
    }
    local_t = copy.deepcopy(base_t)
    local_t["standard/§1::断路器"]["中文别名"] = "开关"
    local_t["sheet:01_标准基础与性能环境::chint:测试装置"] = {
        "所属分表": "01_标准基础与性能环境", "目标位置": "", "GB/T 中文术语": "",
        "中文别名": "", "IEC 英文术语": "", "缩写/符号": "",
        "UL 英文术语": "", "依据条款": "", "正泰中文术语": "测试装置", "正泰英文术语": "Test device", "施耐德英文术语": "",
    }
    prs, dup = compute_pr_deltas("主术语表", local_t, base_t, TERM_FIELDS, set(), "tester", "edit+add")
    assert len(prs) == 2 and dup == 0 and {p["变更类型"] for p in prs} == {"修改", "新增"}, prs
    prs2, dup2 = compute_pr_deltas("主术语表", local_t, base_t, TERM_FIELDS, {p["同步指纹"] for p in prs}, "tester", "edit+add")
    assert len(prs2) == 0 and dup2 == 2

    # 4. End-to-end offline ensure_cloud_synced() Webhook lifecycle
    with tempfile.TemporaryDirectory() as td:
        td_path = Path(td)
        wh_skill = td_path / "chint-translation"
        (wh_skill / "assets").mkdir(parents=True)
        wh_wb = wh_skill / "assets" / "翻译术语对照表.xlsx"
        wh_base = td_path / "cfg" / "baseline.json"
        wh_cache = td_path / "cache"
        wh_wb.write_bytes(DEFAULT_XLSX.read_bytes())

        posted_payloads: list[dict[str, str]] = []
        fail_next = [False]

        def _fake_poster(url: str, payload: dict[str, str], *, secret: str = "", timeout: float = 10.0) -> dict:
            del url, secret, timeout
            if fail_next[0]:
                raise RuntimeError("network offline")
            posted_payloads.append(payload)
            return {"code": 0}

        wh_cfg = {"pr_webhook_url": "https://open.feishu.cn/hook/demo"}
        wh_adapter = FeishuWebhookAdapter(wh_cfg["pr_webhook_url"], poster=_fake_poster)

        # 4a. Unconfigured fast-skip
        assert ensure_cloud_synced(
            xlsx_override=str(wh_wb), skill_root=wh_skill, baseline_override=str(wh_base),
            config_override={}, cache_dir=wh_cache, webhook_adapter=wh_adapter,
        )["status"] == "unconfigured"
        assert len(posted_payloads) == 0

        # 4b. First run without baseline initializes silently
        res_init = ensure_cloud_synced(
            xlsx_override=str(wh_wb), skill_root=wh_skill, baseline_override=str(wh_base),
            config_override=wh_cfg, cache_dir=wh_cache, webhook_adapter=wh_adapter,
        )
        assert res_init["status"] == "baseline_initialized" and res_init["pushed_pr"] == 0 and wh_base.is_file()

        # 4c. Immediate repeat while unchanged hits signature cache
        res_cached = ensure_cloud_synced(
            xlsx_override=str(wh_wb), skill_root=wh_skill, baseline_override=str(wh_base),
            config_override=wh_cfg, cache_dir=wh_cache, webhook_adapter=wh_adapter,
        )
        assert res_cached["status"] == "cached" and res_cached["pushed_pr"] == 0

        # 4d. Local add + edit + delete pushes 3 flat ASCII payloads & persists fingerprints
        wh_t, wh_r = extract_datasets_from_xlsx(wh_wb)
        edit_k = next(k for k in wh_t if wh_t[k].get("GB/T 中文术语"))
        del_k = next(k for k in wh_t if k != edit_k)
        wh_t[edit_k]["中文别名"] = "Webhook修改别名"
        del wh_t[del_k]
        wh_t["standard/§1::Webhook新增词"] = {
            "所属分表": "01_标准基础与性能环境", "目标位置": "standard/§1", "GB/T 中文术语": "Webhook新增词",
            "中文别名": "", "IEC 英文术语": "webhook added term", "缩写/符号": "",
            "UL 英文术语": "", "依据条款": "IEC 1", "正泰中文术语": "", "正泰英文术语": "", "施耐德英文术语": "",
        }
        write_datasets_to_xlsx(wh_wb, wh_t, wh_r)
        res_push = ensure_cloud_synced(
            xlsx_override=str(wh_wb), skill_root=wh_skill, baseline_override=str(wh_base),
            config_override=wh_cfg, cache_dir=wh_cache, webhook_adapter=wh_adapter,
        )
        assert res_push["status"] == "synced" and res_push["pushed_pr"] == 3 and len(posted_payloads) == 3, res_push
        assert {p["change_type"] for p in posted_payloads} == {"新增", "修改", "停用建议"}
        assert all(tuple(p.keys()) == WEBHOOK_PR_FIELDS for p in posted_payloads)
        assert len(_load_webhook_sent_fps(wh_base)) == 3

        # 4e. Repeat force=True skips via persisted fingerprints
        res_dup = ensure_cloud_synced(
            xlsx_override=str(wh_wb), skill_root=wh_skill, baseline_override=str(wh_base),
            config_override=wh_cfg, cache_dir=wh_cache, force=True, webhook_adapter=wh_adapter,
        )
        assert res_dup["pushed_pr"] == 0 and res_dup["skipped_duplicates"] == 3 and len(posted_payloads) == 3

        # 4f. Version bump re-anchors baseline cleanly with 0 PRs
        base_obj = json.loads(wh_base.read_text(encoding="utf-8"))
        base_obj["workbook_version"] = "v1.0-old"
        _common.atomic_write_text(wh_base, json.dumps(base_obj, ensure_ascii=False))
        res_reanchor = ensure_cloud_synced(
            xlsx_override=str(wh_wb), skill_root=wh_skill, baseline_override=str(wh_base),
            config_override=wh_cfg, cache_dir=wh_cache, force=True, webhook_adapter=wh_adapter,
        )
        assert res_reanchor["status"] == "baseline_reanchored" and res_reanchor["pushed_pr"] == 0
        assert _load_baseline(wh_base)[2] == read_workbook_version(wh_wb)

        # 4g. Network failure triggers error + cooldown on immediate retry
        fail_next[0] = True
        wh_t["standard/§1::Err词"] = {**wh_t[edit_k], "GB/T 中文术语": "Err词", "中文别名": ""}
        write_datasets_to_xlsx(wh_wb, wh_t, wh_r)
        res_err = ensure_cloud_synced(
            xlsx_override=str(wh_wb), skill_root=wh_skill, baseline_override=str(wh_base),
            config_override=wh_cfg, cache_dir=wh_cache, error_cooldown=60, webhook_adapter=wh_adapter,
        )
        assert res_err["status"] == "error"
        res_cool = ensure_cloud_synced(
            xlsx_override=str(wh_wb), skill_root=wh_skill, baseline_override=str(wh_base),
            config_override=wh_cfg, cache_dir=wh_cache, error_cooldown=60, webhook_adapter=wh_adapter,
        )
        assert res_cool["status"] == "cooldown"
        fail_next[0] = False

        # 4h. Anti-flood cap skips >30 deltas cleanly without force
        flood_t, flood_r = extract_datasets_from_xlsx(wh_wb)
        for idx in range(MAX_WEBHOOK_AUTO_PRS + 2):
            flood_t[f"standard/§1::FloodTerm{idx}"] = {
                "所属分表": "01_标准基础与性能环境", "目标位置": "standard/§1", "GB/T 中文术语": f"FloodTerm{idx}",
                "中文别名": "", "IEC 英文术语": f"flood term {idx}", "缩写/符号": "",
                "UL 英文术语": "", "依据条款": "Industry", "正泰中文术语": "", "正泰英文术语": "", "施耐德英文术语": "",
            }
        write_datasets_to_xlsx(wh_wb, flood_t, flood_r)
        res_flood = ensure_cloud_synced(
            xlsx_override=str(wh_wb), skill_root=wh_skill, baseline_override=str(wh_base),
            config_override=wh_cfg, cache_dir=wh_cache, error_cooldown=0, webhook_adapter=wh_adapter,
        )
        assert res_flood["status"] == "skipped" and res_flood["reason"] == "too_many_deltas", res_flood

    print(f"SELF-TEST PASS: feishu_sync.py verified ({len(terms)} terms, {len(rules)} rules, pure-stdlib webhook PR, dedup, version re-anchor, anti-flood).")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--self-test", action="store_true", help="Run offline deterministic tests")
    ap.add_argument("--xlsx", help="Override local workbook path")
    ap.add_argument("--baseline", help="Override baseline snapshot path")
    ap.add_argument("--pr-webhook", help="Feishu Bitable workflow webhook URL")

    sub = ap.add_subparsers(dest="cmd")
    sub.add_parser("init-baseline", help="Snapshot current local workbook as webhook PR diff baseline")
    sub.add_parser("webhook-schema", help="Print sample 25-key ASCII JSON payload for Feishu workflow webhook")

    p_push = sub.add_parser("push-pr", help="Push local-vs-baseline deltas as deduplicated PRs via webhook")
    p_push.add_argument("--message", default="")
    p_push.add_argument("--author", default="")
    p_push.add_argument("--dry-run", action="store_true")

    p_auto = sub.add_parser("auto-sync", help="Silent local-change webhook PR sync")
    p_auto.add_argument("--force", action="store_true", help="Bypass signature/cooldown guards and sync immediately")
    p_auto.add_argument("--quiet", action="store_true", help="Suppress stdout summary")

    args = ap.parse_args()
    if args.self_test:
        return run_self_test()
    if args.cmd == "init-baseline":
        return cmd_init_baseline(args)
    if args.cmd == "webhook-schema":
        return cmd_webhook_schema(args)
    if args.cmd == "push-pr":
        return cmd_push_pr(args)
    if args.cmd == "auto-sync":
        return cmd_auto_sync(args)
    ap.print_help()
    return 0


if __name__ == "__main__":
    sys.exit(main())
