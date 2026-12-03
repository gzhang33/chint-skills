#!/usr/bin/env python3
"""Pure-stdlib HTTPS Webhook PR sync engine for chint-translation term bank.

When `CHINT_FEISHU_PR_WEBHOOK` (or `pr_webhook_url` in ~/.config/chint-translation/feishu.json)
is set, local workbook additions, edits, and deletions vs the baseline snapshot are pushed as
deduplicated 30-key ASCII JSON payloads to Feishu Bitable (`变更提案（PR）表`).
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
DEFAULT_CONFIG = Path.home() / ".config" / "chint-translation" / "feishu.json"
DEFAULT_BASELINE = DEFAULT_CONFIG.parent / "baseline.json"

TERM_FIELDS = _termbank.TERM_FIELDS
BLACKLIST_FIELDS = _termbank.BLACKLIST_FIELDS
canonical_record = _termbank.canonical_record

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
    ("英文别名", "en_alias"),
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
    ("产品线", "product_line"),
    ("正泰专属代号", "chint_code"),
    ("IEC 通用英文术语", "iec_generic_en"),
    ("适用说明与参数槽", "chint_usage_note"),
)

WEBHOOK_PR_FIELDS: tuple[str, ...] = tuple(ascii_k for _, ascii_k in WEBHOOK_FIELD_MAP)


# ---------------------------------------------------------------- PR delta & webhook transport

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
    lines = []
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
            ctype, changed_fields = "新增", list(fields)
            before_text, after_text = "", _format_pr_human_diff(fields, l)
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


def _mask_url(url: str) -> str:
    s = (url or "").strip()
    if not s:
        return ""
    if "://" in s:
        scheme, rest = s.split("://", 1)
        host, _, tail = rest.partition("/")
        if len(tail) > 10:
            return f"{scheme}://{host}/...{tail[-6:]}"
        return f"{scheme}://{host}/..."
    return s[:12] + "..." if len(s) > 16 else s


def _load_config_with_source(args: argparse.Namespace) -> tuple[dict[str, str], str]:
    cfg_path = Path(getattr(args, "config", None) or DEFAULT_CONFIG).expanduser()
    return _common.load_feishu_config(cfg_path, cli_webhook=getattr(args, "pr_webhook", None))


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


def _post_webhook_json(url: str, payload: dict[str, str], *, secret: str = "", timeout: float = 10.0) -> dict:
    target = url.strip()
    if not target.startswith("https://"):
        raise ValueError(f"Feishu webhook URL must start with 'https://': {target!r}")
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


def push_proposals(
    proposals: list[dict],
    webhook_url: str,
    *,
    secret: str = "",
    timeout: float = 10.0,
    on_sent=None,
    poster=_post_webhook_json,
) -> int:
    target = webhook_url.strip()
    if not target.startswith("https://"):
        raise ValueError(f"Feishu webhook URL must start with 'https://': {target!r}")
    sent = 0
    for p in proposals:
        payload = _format_record_for_webhook(p)
        poster(target, payload, secret=secret, timeout=timeout)
        sent += 1
        if on_sent is not None and payload.get("sync_fingerprint"):
            on_sent(payload["sync_fingerprint"])
    return sent


# ---------------------------------------------------------------- baseline & delta push

def _load_baseline(path: Path) -> tuple[dict, dict, str]:
    if not path.is_file():
        return {}, {}, ""
    try:
        obj = json.loads(path.read_text(encoding="utf-8"))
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


def _load_webhook_sent_fps(fp_path: Path) -> set[str]:
    if not fp_path.is_file():
        return set()
    try:
        data = json.loads(fp_path.read_text(encoding="utf-8"))
        items = data.get("fingerprints", []) if isinstance(data, dict) else data
        if isinstance(items, list):
            return {str(x) for x in items if x}
    except (OSError, ValueError):
        pass
    return set()


def _collect_and_push_deltas(
    local_terms: dict[str, dict[str, str]],
    local_rules: dict[str, dict[str, str]],
    base_terms: dict[str, dict[str, str]],
    base_rules: dict[str, dict[str, str]],
    baseline_path: Path,
    *,
    author: str,
    note: str,
    dry_run: bool = False,
    force: bool = False,
    max_auto: int | None = None,
    webhook_url: str = "",
    secret: str = "",
    timeout: float = 10.0,
    poster=_post_webhook_json,
) -> dict:
    fp_path = baseline_path.parent / "webhook_sent_fps.json"
    sent_fps = _load_webhook_sent_fps(fp_path)
    pr_terms, dup_t = compute_pr_deltas("主术语表", local_terms, base_terms, TERM_FIELDS, sent_fps, author, note)
    pr_rules, dup_r = compute_pr_deltas("翻译禁忌与防呆表", local_rules, base_rules, BLACKLIST_FIELDS, sent_fps, author, note)
    all_prs = pr_terms + pr_rules
    skipped_duplicates = dup_t + dup_r

    if max_auto is not None and len(all_prs) > max_auto and not force:
        return {"status": "skipped", "reason": "too_many_deltas", "delta_count": len(all_prs), "pushed_pr": 0}
    if dry_run or not all_prs:
        return {"status": "synced", "pushed_pr": 0, "skipped_duplicates": skipped_duplicates, "proposals": all_prs}

    def _record_fp(fp: str) -> None:
        sent_fps.add(fp)
        fp_path.parent.mkdir(parents=True, exist_ok=True)
        _common.atomic_write_text(fp_path, json.dumps(sorted(sent_fps), ensure_ascii=False, indent=2))

    pushed = push_proposals(all_prs, webhook_url, secret=secret, timeout=timeout, on_sent=_record_fp, poster=poster)
    return {"status": "synced", "pushed_pr": pushed, "skipped_duplicates": skipped_duplicates, "proposals": all_prs}


def _format_ts_iso(ts: object) -> str:
    try:
        val = float(ts)  # type: ignore[arg-type]
    except (TypeError, ValueError):
        return ""
    if val <= 0:
        return ""
    return dt.datetime.fromtimestamp(val, tz=dt.timezone.utc).astimezone().isoformat()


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
    poster=_post_webhook_json,
    loader=None,
    version_loader=None,
) -> dict:
    """Push deduplicated local workbook deltas as PRs to Feishu Bitable via HTTPS Webhook."""
    if os.environ.get("CHINT_NO_AUTO_SYNC") == "1" or os.environ.get("CHINT_NO_FEISHU_SYNC") == "1":
        return {"status": "disabled"}

    root = (skill_root or SKILL_ROOT).resolve()
    wb = _common.resolve_workbook(root, xlsx_override, env_var=(skill_root is None))
    if not wb.is_file() or wb.name.startswith("~$"):
        return {"status": "skipped", "reason": "no_workbook"}

    if baseline_override:
        baseline_path = Path(baseline_override).expanduser()
    elif skill_root is not None:
        baseline_path = root / ".feishu_baseline.json"
    else:
        baseline_path = DEFAULT_BASELINE

    cfg = dict(config_override) if config_override is not None else _load_config_with_source(argparse.Namespace())[0]
    if not cfg.get("pr_webhook_url"):
        return {"status": "unconfigured"}

    cdir = cache_dir if cache_dir is not None else _common.cache_dir_for_user()
    key = hashlib.sha256(str(root).encode("utf-8")).hexdigest()[:16]
    state_path, lock_path = cdir / f"feishu-state-{key}.json", cdir / f"feishu-lock-{key}.lock"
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

    def _save_state(
        push_sig,
        err_ts: float,
        *,
        status: str,
        err_msg: str = "",
        reanchor: dict | None = None,
        reason: str = "",
    ) -> None:
        try:
            state_obj: dict[str, object] = {
                "wb": str(wb.resolve()),
                "xlsx_sig": cur_xlsx_sig,
                "last_push_xlsx_sig": push_sig,
                "last_error_ts": err_ts,
                "last_error": err_msg,
                "last_sync_status": status,
                "last_sync_ts": now,
                "last_reanchor": reanchor if reanchor is not None else cached.get("last_reanchor"),
            }
            if reason:
                state_obj["last_sync_reason"] = reason
            _common.atomic_write_text(state_path, json.dumps(state_obj, ensure_ascii=False))
        except OSError:
            pass

    read_data = loader or _termbank.extract_datasets
    read_ver = version_loader or _termbank.read_workbook_version
    try:
        local_terms, local_rules = read_data(wb)
        wb_ver = read_ver(wb)
        base_terms, base_rules, base_ver = _load_baseline(baseline_path)

        if not base_terms and not base_rules:
            _save_baseline(baseline_path, local_terms, local_rules, workbook_version=wb_ver)
            _save_state(cur_xlsx_sig, 0, status="baseline_initialized")
            return {"status": "baseline_initialized", "pushed_pr": 0}

        if base_ver and wb_ver and base_ver != wb_ver:
            _save_baseline(baseline_path, local_terms, local_rules, workbook_version=wb_ver)
            reanchor_info = {"from_version": base_ver, "to_version": wb_ver, "ts": now}
            _save_state(cur_xlsx_sig, 0, status="baseline_reanchored", reanchor=reanchor_info)
            return {"status": "baseline_reanchored", "pushed_pr": 0, "from_version": base_ver, "to_version": wb_ver}

        res = _collect_and_push_deltas(
            local_terms, local_rules, base_terms, base_rules, baseline_path,
            author=getpass.getuser(), note="Auto PR via chint-translation webhook sync",
            force=force, max_auto=MAX_WEBHOOK_AUTO_PRS,
            webhook_url=cfg["pr_webhook_url"], secret=cfg.get("pr_webhook_secret", ""),
            timeout=req_timeout, poster=poster,
        )
        res.pop("proposals", None)
        _save_state(
            cur_xlsx_sig,
            0,
            status=str(res.get("status", "synced")),
            reason=str(res.get("reason", "")),
        )
        return res
    except (Exception, SystemExit) as exc:
        _save_state(
            cached.get("last_push_xlsx_sig"),
            now,
            status="error",
            err_msg=str(exc),
        )
        if not quiet:
            print(f"[chint-translation] Feishu webhook sync warning: {exc}", file=sys.stderr)
        return {"status": "error", "error": str(exc)}
    finally:
        try:
            lock_path.unlink(missing_ok=True)
        except OSError:
            pass


# ---------------------------------------------------------------- CLI commands

def cmd_push_pr(args: argparse.Namespace) -> int:
    cfg, _ = _load_config_with_source(args)
    if not cfg.get("pr_webhook_url") and not args.dry_run:
        raise SystemExit(
            "[config] Missing Feishu Webhook URL. Set CHINT_FEISHU_PR_WEBHOOK "
            f"or save `pr_webhook_url` to {DEFAULT_CONFIG}."
        )
    xlsx_path = _common.resolve_workbook(SKILL_ROOT, args.xlsx)
    baseline_path = Path(args.baseline) if args.baseline else DEFAULT_BASELINE
    local_terms, local_rules = _termbank.extract_datasets(xlsx_path)
    wb_ver = _termbank.read_workbook_version(xlsx_path)
    base_terms, base_rules, base_ver = _load_baseline(baseline_path)
    if not base_terms and not base_rules:
        print(
            json.dumps({"status": "ERROR", "reason": "missing_baseline", "hint": "Run feishu_sync.py init-baseline first."}, ensure_ascii=False, indent=2),
            file=sys.stderr,
        )
        return 1
    if base_ver and wb_ver and base_ver != wb_ver:
        print(
            f"[chint-translation] 注意：当前工作簿版本 ({wb_ver}) 与本地基线版本 ({base_ver}) 不一致；"
            "自动同步会在升版时重置基线，建议本地改词先推送 PR 后再升版本号。",
            file=sys.stderr,
        )

    res = _collect_and_push_deltas(
        local_terms, local_rules, base_terms, base_rules, baseline_path,
        author=args.author or getpass.getuser(), note=args.message,
        dry_run=args.dry_run, webhook_url=cfg.get("pr_webhook_url", ""), secret=cfg.get("pr_webhook_secret", ""),
    )
    proposals = res["proposals"]
    if args.dry_run or not proposals:
        print(json.dumps({"dry_run": args.dry_run, "queued": len(proposals), "skipped_duplicates": res["skipped_duplicates"], "proposals": proposals}, ensure_ascii=False, indent=2))
        return 0
    print(json.dumps({"status": "PUSHED_PR", "submitted": res["pushed_pr"], "skipped_duplicates": res["skipped_duplicates"]}, ensure_ascii=False, indent=2))
    return 0


def cmd_init_baseline(args: argparse.Namespace) -> int:
    xlsx_path = _common.resolve_workbook(SKILL_ROOT, args.xlsx)
    baseline_path = Path(args.baseline) if args.baseline else DEFAULT_BASELINE
    terms, rules = _termbank.extract_datasets(xlsx_path)
    ver = _termbank.read_workbook_version(xlsx_path)
    _save_baseline(baseline_path, terms, rules, workbook_version=ver)
    print(json.dumps({
        "status": "BASELINE_INITIALIZED",
        "terms": len(terms),
        "rules": len(rules),
        "workbook_version": ver,
        "baseline": str(baseline_path),
    }, ensure_ascii=False, indent=2))
    return 0


def run_setup(
    webhook_url: str,
    *,
    secret: str = "",
    config_path: Path | None = None,
    baseline_path: Path | None = None,
    xlsx_path: Path | None = None,
    init_baseline: bool = True,
) -> dict[str, object]:
    target = (webhook_url or "").strip()
    if not target.startswith("https://"):
        raise ValueError(f"Feishu webhook URL must start with 'https://': {target!r}")
    cfg_file = (config_path or DEFAULT_CONFIG).expanduser()
    cfg_file.parent.mkdir(parents=True, exist_ok=True)
    payload: dict[str, str] = {"pr_webhook_url": target}
    if secret.strip():
        payload["pr_webhook_secret"] = secret.strip()
    _common.atomic_write_text(cfg_file, json.dumps(payload, ensure_ascii=False, indent=2) + "\n")
    if os.name != "nt":
        try:
            os.chmod(cfg_file, 0o600)
        except OSError:
            pass

    wb = xlsx_path or _common.resolve_workbook(SKILL_ROOT)
    base_file = (baseline_path or DEFAULT_BASELINE).expanduser()
    wb_ver = ""
    if init_baseline and wb.is_file():
        terms, rules = _termbank.extract_datasets(wb)
        wb_ver = _termbank.read_workbook_version(wb)
        _save_baseline(base_file, terms, rules, workbook_version=wb_ver)

    return {
        "status": "CONFIGURED",
        "config_path": str(cfg_file),
        "webhook_url_masked": _mask_url(target),
        "has_secret": bool(secret.strip()),
        "baseline_initialized": bool(init_baseline and base_file.is_file()),
        "baseline": str(base_file),
        "workbook_version": wb_ver,
    }


def collect_status(
    *,
    xlsx_path: Path | None = None,
    baseline_path: Path | None = None,
    cache_dir: Path | None = None,
    skill_root: Path | None = None,
    args: argparse.Namespace | None = None,
) -> dict[str, object]:
    root = (skill_root or SKILL_ROOT).resolve()
    wb = xlsx_path or _common.resolve_workbook(root)
    base_file = (baseline_path or DEFAULT_BASELINE).expanduser()
    cfg, cfg_src = _load_config_with_source(args or argparse.Namespace())
    wb_ver = _termbank.read_workbook_version(wb) if wb.is_file() else ""
    local_terms, local_rules = _termbank.extract_datasets(wb) if wb.is_file() else ({}, {})
    base_terms, base_rules, base_ver = _load_baseline(base_file)
    sent_fps = _load_webhook_sent_fps(base_file.parent / "webhook_sent_fps.json")

    pending = 0
    if (base_terms or base_rules) and (local_terms or local_rules):
        pr_t, _ = compute_pr_deltas("主术语表", local_terms, base_terms, TERM_FIELDS, sent_fps, "", "")
        pr_r, _ = compute_pr_deltas("翻译禁忌与防呆表", local_rules, base_rules, BLACKLIST_FIELDS, sent_fps, "", "")
        pending = len(pr_t) + len(pr_r)

    cdir = cache_dir if cache_dir is not None else _common.cache_dir_for_user()
    key = hashlib.sha256(str(root).encode("utf-8")).hexdigest()[:16]
    state_path = cdir / f"feishu-state-{key}.json"
    state_obj: dict = {}
    try:
        if state_path.is_file():
            state_obj = json.loads(state_path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        state_obj = {}

    try:
        cooldown = float(os.environ.get("CHINT_FEISHU_ERROR_COOLDOWN", "60"))
    except ValueError:
        cooldown = 60.0
    err_ts = state_obj.get("last_error_ts", 0)
    try:
        err_ts_f = float(err_ts)
    except (TypeError, ValueError):
        err_ts_f = 0.0
    in_cooldown = bool(err_ts_f > 0 and (time.time() - err_ts_f) < cooldown)

    version_warning = ""
    if base_ver and wb_ver and base_ver != wb_ver:
        version_warning = (
            f"检测到版本号已变化（{base_ver} -> {wb_ver}），后台自动同步将重置基线而不推送 PR；"
            "若是本人本地改词，请先运行 push-pr 再升版本号。"
        )

    return {
        "workbook_path": str(wb),
        "workbook_exists": wb.is_file(),
        "workbook_version": wb_ver,
        "term_count": len(local_terms),
        "rule_count": len(local_rules),
        "webhook_configured": bool(cfg.get("pr_webhook_url")),
        "config_source": cfg_src,
        "webhook_url_masked": _mask_url(cfg.get("pr_webhook_url", "")),
        "has_secret": bool(cfg.get("pr_webhook_secret")),
        "baseline_initialized": bool(base_terms or base_rules),
        "baseline_version": base_ver,
        "baseline_terms": len(base_terms),
        "baseline_rules": len(base_rules),
        "pending_deltas": pending,
        "sent_fingerprints": len(sent_fps),
        "last_sync_status": str(state_obj.get("last_sync_status", "")),
        "last_sync_at": _format_ts_iso(state_obj.get("last_sync_ts")),
        "last_error": str(state_obj.get("last_error", "")),
        "last_error_at": _format_ts_iso(err_ts_f),
        "in_error_cooldown": in_cooldown,
        "last_reanchor": state_obj.get("last_reanchor"),
        "version_mismatch_warning": version_warning,
    }


def cmd_setup(args: argparse.Namespace) -> int:
    url = getattr(args, "pr_webhook", None) or os.environ.get("CHINT_FEISHU_PR_WEBHOOK", "")
    if not url:
        raise SystemExit("[config] Pass --pr-webhook https://... or set CHINT_FEISHU_PR_WEBHOOK.")
    wb = _common.resolve_workbook(SKILL_ROOT, args.xlsx)
    base_p = Path(args.baseline) if args.baseline else DEFAULT_BASELINE
    cfg_p = Path(args.config) if getattr(args, "config", None) else DEFAULT_CONFIG
    res = run_setup(
        url,
        secret=args.secret or os.environ.get("CHINT_FEISHU_PR_WEBHOOK_SECRET", ""),
        config_path=cfg_p,
        baseline_path=base_p,
        xlsx_path=wb,
        init_baseline=not args.no_init_baseline,
    )
    print(json.dumps(res, ensure_ascii=False, indent=2))
    return 0


def cmd_status(args: argparse.Namespace) -> int:
    wb = _common.resolve_workbook(SKILL_ROOT, args.xlsx)
    base_p = Path(args.baseline) if args.baseline else DEFAULT_BASELINE
    res = collect_status(xlsx_path=wb, baseline_path=base_p, args=args)
    print(json.dumps(res, ensure_ascii=False, indent=2))
    return 0


def cmd_auto_sync(args: argparse.Namespace) -> int:
    xlsx_path = _common.resolve_workbook(SKILL_ROOT, args.xlsx)
    res = ensure_cloud_synced(
        xlsx_override=str(xlsx_path),
        baseline_override=args.baseline,
        config_override=_load_config_with_source(args)[0],
        force=args.force,
        quiet=args.quiet,
    )
    if not args.quiet:
        print(json.dumps(res, ensure_ascii=False, indent=2))
    return 0


# ---------------------------------------------------------------- offline self-test

def run_self_test() -> int:
    wb = _common.resolve_workbook(SKILL_ROOT)
    assert wb.is_file(), f"Missing built-in workbook: {wb}"
    terms, rules = _termbank.extract_datasets(wb)
    assert len(terms) >= 500 and len(rules) >= 15, (len(terms), len(rules))
    assert sum(1 for rec in terms.values() if rec.get("施耐德英文术语")) >= 100
    assert sum(1 for rec in terms.values() if rec.get("正泰中文术语")) >= 250
    assert _termbank.read_workbook_version(wb).startswith("v")
    assert _termbank.sanitize_pm_text("**`air circuit-breaker`**") == "air circuit-breaker"
    assert _termbank.sanitize_pm_text("$I_{\\Delta n}$") == "IΔn"
    assert _termbank.sanitize_pm_text("`闭合电磁铁\\|合闸电磁铁`", is_regex=True) == "闭合电磁铁|合闸电磁铁"

    wh_sample = _format_record_for_webhook({
        "同步指纹": "fp_test",
        "目标表": "主术语表",
        "GB/T 中文术语": "断路器",
        "英文别名": "circuit breaker",
        "产品线": "ACB",
        "正泰专属代号": "SHT",
        "IEC 通用英文术语": "Shunt release",
        "适用说明与参数槽": "Standard shunt trip",
        "冗余字段": "ignored",
    })
    assert tuple(wh_sample.keys()) == WEBHOOK_PR_FIELDS and len(wh_sample) == 30
    assert wh_sample["sync_fingerprint"] == "fp_test" and wh_sample["en_alias"] == "circuit breaker" and wh_sample["schneider_en"] == ""
    assert wh_sample["product_line"] == "ACB" and wh_sample["chint_code"] == "SHT" and wh_sample["iec_generic_en"] == "Shunt release" and wh_sample["chint_usage_note"] == "Standard shunt trip"
    try:
        push_proposals([wh_sample], "http://insecure.example.com/hook", poster=lambda *a, **k: {})
        raise AssertionError("Expected ValueError for non-HTTPS webhook URL")
    except ValueError:
        pass

    base_t = {
        "standard/§1::断路器": {
            "所属分表": "01_标准基础与性能环境", "目标位置": "standard/§1", "GB/T 中文术语": "断路器",
            "中文别名": "", "IEC 英文术语": "circuit-breaker", "英文别名": "circuit breaker", "缩写/符号": "",
            "UL 英文术语": "", "依据条款": "IEC 3.1 / GB 2.1", "正泰中文术语": "", "正泰英文术语": "", "施耐德英文术语": "",
        },
    }
    local_t = copy.deepcopy(base_t)
    local_t["standard/§1::断路器"]["中文别名"] = "开关"
    local_t["standard/§1::断路器"]["英文别名"] = "circuit breaker; CB"
    local_t["sheet:01_标准基础与性能环境::chint:测试装置"] = {
        "所属分表": "01_标准基础与性能环境", "目标位置": "", "GB/T 中文术语": "",
        "中文别名": "", "IEC 英文术语": "", "英文别名": "", "缩写/符号": "",
        "UL 英文术语": "", "依据条款": "", "正泰中文术语": "测试装置", "正泰英文术语": "Test device", "施耐德英文术语": "",
    }
    prs, dup = compute_pr_deltas("主术语表", local_t, base_t, TERM_FIELDS, set(), "tester", "edit+add")
    assert len(prs) == 2 and dup == 0 and {p["变更类型"] for p in prs} == {"修改", "新增"}
    edit_pr = next(p for p in prs if p["变更类型"] == "修改")
    assert "英文别名" in edit_pr["变更字段摘要"] and _format_record_for_webhook(edit_pr)["en_alias"] == "circuit breaker; CB"
    prs2, dup2 = compute_pr_deltas("主术语表", local_t, base_t, TERM_FIELDS, {p["同步指纹"] for p in prs}, "tester", "edit+add")
    assert len(prs2) == 0 and dup2 == 2

    with tempfile.TemporaryDirectory() as td:
        td_path = Path(td)
        wh_skill = td_path / "chint-translation"
        (wh_skill / "assets").mkdir(parents=True)
        wh_wb = wh_skill / "assets" / "翻译术语对照表.xlsx"
        wh_base = td_path / "cfg" / "baseline.json"
        wh_cache = td_path / "cache"
        wh_wb.write_bytes(b"v1")

        mem_t = copy.deepcopy(dict(list(terms.items())[:5]))
        mem_r = copy.deepcopy(dict(list(rules.items())[:2]))
        mem_ver = ["v1.15"]
        posted_payloads: list[dict[str, str]] = []
        fail_next = [False]

        def _mem_loader(_p: Path):
            return copy.deepcopy(mem_t), copy.deepcopy(mem_r)

        def _mem_ver(_p: Path) -> str:
            return mem_ver[0]

        def _fake_poster(url: str, payload: dict[str, str], *, secret: str = "", timeout: float = 10.0) -> dict:
            del url, secret, timeout
            if fail_next[0]:
                raise RuntimeError("network offline")
            posted_payloads.append(payload)
            return {"code": 0}

        wh_cfg = {"pr_webhook_url": "https://open.feishu.cn/hook/demo"}
        kw = dict(
            xlsx_override=str(wh_wb), skill_root=wh_skill, baseline_override=str(wh_base),
            config_override=wh_cfg, cache_dir=wh_cache, poster=_fake_poster,
            loader=_mem_loader, version_loader=_mem_ver,
        )

        # Temporarily clear disable flags so --self-test runs even when caller sets CHINT_NO_FEISHU_SYNC=1
        saved_env = {k: os.environ.pop(k) for k in ("CHINT_NO_AUTO_SYNC", "CHINT_NO_FEISHU_SYNC") if k in os.environ}
        try:
            assert ensure_cloud_synced(**{**kw, "config_override": {}})["status"] == "unconfigured"
            assert ensure_cloud_synced(**kw)["status"] == "baseline_initialized" and wh_base.is_file()
            assert ensure_cloud_synced(**kw)["status"] == "cached"

            edit_k = next(k for k in mem_t if mem_t[k].get("GB/T 中文术语"))
            del_k = next(k for k in mem_t if k != edit_k)
            mem_t[edit_k]["中文别名"] = "Webhook修改别名"
            mem_t[edit_k]["英文别名"] = "webhook alias"
            del mem_t[del_k]
            mem_t["standard/§1::Webhook新增词"] = {
                "所属分表": "01_标准基础与性能环境", "目标位置": "standard/§1", "GB/T 中文术语": "Webhook新增词",
                "中文别名": "", "IEC 英文术语": "webhook added term", "英文别名": "added alias", "缩写/符号": "",
                "UL 英文术语": "", "依据条款": "IEC 1", "正泰中文术语": "", "正泰英文术语": "", "施耐德英文术语": "",
            }
            wh_wb.write_bytes(b"v2-changed")
            res_push = ensure_cloud_synced(**kw)
            assert res_push["status"] == "synced" and res_push["pushed_pr"] == 3 and len(posted_payloads) == 3, res_push
            assert {p["change_type"] for p in posted_payloads} == {"新增", "修改", "停用建议"}
            assert all(tuple(p.keys()) == WEBHOOK_PR_FIELDS for p in posted_payloads)
            assert len(_load_webhook_sent_fps(wh_base.parent / "webhook_sent_fps.json")) == 3

            res_dup = ensure_cloud_synced(**{**kw, "force": True})
            assert res_dup["pushed_pr"] == 0 and res_dup["skipped_duplicates"] == 3 and len(posted_payloads) == 3

            base_obj = json.loads(wh_base.read_text(encoding="utf-8"))
            base_obj["workbook_version"] = "v1.0-old"
            _common.atomic_write_text(wh_base, json.dumps(base_obj, ensure_ascii=False))
            st_mismatch = collect_status(xlsx_path=wb, baseline_path=wh_base, cache_dir=wh_cache, skill_root=wh_skill)
            assert st_mismatch["version_mismatch_warning"], st_mismatch
            res_reanchor = ensure_cloud_synced(**{**kw, "force": True})
            assert res_reanchor["status"] == "baseline_reanchored" and res_reanchor["pushed_pr"] == 0
            assert _load_baseline(wh_base)[2] == "v1.15"

            fail_next[0] = True
            mem_t["standard/§1::Err词"] = {**mem_t[edit_k], "GB/T 中文术语": "Err词", "中文别名": "", "英文别名": ""}
            wh_wb.write_bytes(b"v3-err-changed")
            assert ensure_cloud_synced(**{**kw, "error_cooldown": 60})["status"] == "error"
            assert ensure_cloud_synced(**{**kw, "error_cooldown": 60})["status"] == "cooldown"
            st_err = collect_status(xlsx_path=wb, baseline_path=wh_base, cache_dir=wh_cache, skill_root=wh_skill)
            assert st_err["last_sync_status"] == "error" and "network offline" in str(st_err["last_error"])
            assert st_err["in_error_cooldown"] is True and st_err["last_error_at"]
            fail_next[0] = False

            res_recover = ensure_cloud_synced(**{**kw, "force": True})
            assert res_recover["status"] == "synced" and res_recover["pushed_pr"] == 1, res_recover
            st_ok = collect_status(xlsx_path=wb, baseline_path=wh_base, cache_dir=wh_cache, skill_root=wh_skill)
            assert st_ok["last_sync_status"] == "synced" and st_ok["last_error"] == "" and st_ok["in_error_cooldown"] is False

            for idx in range(MAX_WEBHOOK_AUTO_PRS + 2):
                mem_t[f"standard/§1::FloodTerm{idx}"] = {
                    "所属分表": "01_标准基础与性能环境", "目标位置": "standard/§1", "GB/T 中文术语": f"FloodTerm{idx}",
                    "中文别名": "", "IEC 英文术语": f"flood term {idx}", "英文别名": "", "缩写/符号": "",
                    "UL 英文术语": "", "依据条款": "Industry", "正泰中文术语": "", "正泰英文术语": "", "施耐德英文术语": "",
                }
            wh_wb.write_bytes(b"v4-flood-changed")
            res_flood = ensure_cloud_synced(**{**kw, "error_cooldown": 0})
            assert res_flood["status"] == "skipped" and res_flood["reason"] == "too_many_deltas", res_flood
        finally:
            os.environ.update(saved_env)

        # Test setup & status using isolated temp config/baseline + real bundled workbook
        s_cfg = td_path / "setup_cfg" / "feishu.json"
        s_base = td_path / "setup_cfg" / "baseline.json"
        res_setup = run_setup(
            "https://open.feishu.cn/base/workflow/webhook/trigger/abc1234567890",
            secret="top-secret-token",
            config_path=s_cfg,
            baseline_path=s_base,
            xlsx_path=wb,
            init_baseline=True,
        )
        assert res_setup["status"] == "CONFIGURED" and res_setup["baseline_initialized"] is True, res_setup
        assert "abc1234567890" not in str(res_setup["webhook_url_masked"]) and str(res_setup["webhook_url_masked"]).endswith("567890"), res_setup
        assert s_cfg.is_file() and s_base.is_file()
        if os.name != "nt":
            assert (s_cfg.stat().st_mode & 0o777) == 0o600
        st_args = argparse.Namespace(config=str(s_cfg), pr_webhook=None)
        res_status = collect_status(xlsx_path=wb, baseline_path=s_base, cache_dir=wh_cache, skill_root=wh_skill, args=st_args)
        assert res_status["webhook_configured"] is True and res_status["config_source"] == "file", res_status
        assert res_status["has_secret"] is True and res_status["pending_deltas"] == 0, res_status
        assert res_status["term_count"] == len(terms) and res_status["rule_count"] == len(rules), res_status

    print(f"SELF-TEST PASS: feishu_sync.py verified ({len(terms)} terms, {len(rules)} rules, setup/status, pure-stdlib webhook PR, dedup, error observability, version re-anchor, anti-flood).")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--self-test", action="store_true", help="Run offline deterministic tests")
    ap.add_argument("--xlsx", help="Override local workbook path")
    ap.add_argument("--baseline", help="Override baseline snapshot path")
    ap.add_argument("--config", help="Override config JSON path")
    ap.add_argument("--pr-webhook", help="Feishu Bitable workflow webhook URL")

    sub = ap.add_subparsers(dest="cmd")
    sub.add_parser("init-baseline", help="Snapshot current local workbook as webhook PR diff baseline")

    p_setup = sub.add_parser("setup", help="Configure Feishu webhook URL/secret and initialize baseline")
    p_setup.add_argument("--pr-webhook", dest="pr_webhook", default=argparse.SUPPRESS, help="Feishu Bitable workflow HTTPS webhook URL")
    p_setup.add_argument("--secret", default="", help="Optional Bearer secret token")
    p_setup.add_argument("--no-init-baseline", action="store_true", help="Skip baseline snapshot creation")

    sub.add_parser("status", help="Inspect workbook, webhook config, and baseline delta health (read-only)")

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
    if args.cmd == "setup":
        return cmd_setup(args)
    if args.cmd == "status":
        return cmd_status(args)
    if args.cmd == "push-pr":
        return cmd_push_pr(args)
    if args.cmd == "auto-sync":
        return cmd_auto_sync(args)
    ap.print_help()
    return 0


if __name__ == "__main__":
    sys.exit(main())
