#!/usr/bin/env python3
"""Feishu Bitable sync engine for chint-translation term bank.

Architecture:
- Cloud Feishu Bitable has 3 tables:
  1. 主术语表 (terms): authoritative published core terminology (Sheets 01–02)
  2. 翻译禁忌与防呆表 (blacklist): authoritative published blacklist/redlines (Sheet 03)
  3. 变更提案（PR）表 (proposals): append-only review queue for local updates (never mutates master tables directly)
- Local-first + 3-way incremental merge:
  - Users can update local `assets/翻译术语对照表.xlsx` anytime and run `sync_terms.py --write`.
  - `pull` fetches cloud `已发布` records and performs a 3-way merge (base, local, cloud):
      * Cloud-only additions/edits -> merged cleanly into local Excel (no duplicate rows).
      * Local-only additions/edits -> preserved intact (never overwritten by cloud).
      * True conflicts (both local and cloud modified same key differently) -> abort by default with clear diff report, or resolve via `--conflict-strategy cloud|local`.
  - `push-pr` computes local-vs-cloud deltas and pushes deduplicated proposals (keyed by SHA-256 `pr_fingerprint`) ONLY to `变更提案（PR）表`.

Configuration (zero secrets stored in repo):
  Env vars:
    CHINT_FEISHU_BASE_TOKEN
    CHINT_FEISHU_TERMS_TABLE
    CHINT_FEISHU_BLACKLIST_TABLE
    CHINT_FEISHU_PR_TABLE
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
import re
import shutil
import subprocess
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

TABLE_NAMES: dict[str, str] = {
    "terms": "主术语表",
    "blacklist": "翻译禁忌与防呆表",
    "proposals": "变更提案（PR）表",
}

SELECT_FIELDS: dict[str, set[str]] = {
    "terms": {"所属分表", "生效状态", "目标位置"},
    "blacklist": {"生效状态", "目标位置"},
    "proposals": {"目标表", "变更类型", "审核状态", "所属分表", "目标位置"},
}

READONLY_FIELDS: dict[str, set[str]] = {
    "terms": {"术语名称", "term_key"},
    "blacklist": {"规则名称", "rule_key"},
    "proposals": {"提案摘要", "pr_fingerprint", "采纳并生效", "驳回提案", "提报人账号", "审核时间"},
}

# ---------------------------------------------------------------- helpers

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


# ---------------------------------------------------------------- 3-way merge & PR delta

def three_way_merge(
    base: dict[str, dict[str, str]],
    local: dict[str, dict[str, str]],
    cloud: dict[str, dict[str, str]],
    fields: tuple[str, ...],
    conflict_strategy: str = "abort",
) -> tuple[dict[str, dict[str, str]], dict]:
    """Perform a non-destructive 3-way incremental merge with deletion semantics.

    - Keys added/updated in cloud only -> adopted cleanly (no duplicates).
    - Keys added/updated in local only -> preserved cleanly (local-first).
    - Keys deleted locally while cloud unchanged -> deletion preserved (not resurrected).
    - Keys removed in cloud while local unchanged -> removed locally.
    - Delete-vs-edit or dual-edit divergences -> recorded in `conflicts` (unless resolved via strategy).
    """
    merged: dict[str, dict[str, str]] = {}
    stats = {
        "cloud_added": 0,
        "cloud_updated": 0,
        "local_preserved": 0,
        "local_deleted": 0,
        "cloud_removed": 0,
        "unchanged": 0,
        "conflicts": [],
    }

    all_keys = list(dict.fromkeys(list(local.keys()) + list(cloud.keys())))
    for k in all_keys:
        b = canonical_record(base[k], fields) if k in base else None
        l = canonical_record(local[k], fields) if k in local else None
        c = canonical_record(cloud[k], fields) if k in cloud else None

        if l is not None and c is None:
            if b is None:
                merged[k] = copy.deepcopy(local[k])
                stats["local_preserved"] += 1
            elif l == b:
                stats["cloud_removed"] += 1
            else:
                diff_fields = [f for f in fields if l.get(f, "") != b.get(f, "")]
                stats["conflicts"].append({"key": k, "fields": diff_fields, "local": l, "cloud": None})
                if conflict_strategy == "cloud":
                    stats["cloud_removed"] += 1
                else:
                    merged[k] = copy.deepcopy(local[k])
                    stats["local_preserved"] += 1
        elif c is not None and l is None:
            if b is None:
                merged[k] = copy.deepcopy(cloud[k])
                stats["cloud_added"] += 1
            elif c == b:
                stats["local_deleted"] += 1
            else:
                diff_fields = [f for f in fields if c.get(f, "") != b.get(f, "")]
                stats["conflicts"].append({"key": k, "fields": diff_fields, "local": None, "cloud": c})
                if conflict_strategy == "cloud":
                    merged[k] = copy.deepcopy(cloud[k])
                    stats["cloud_updated"] += 1
                else:
                    stats["local_deleted"] += 1
        elif l is not None and c is not None:
            if l == c:
                merged[k] = copy.deepcopy(cloud[k])
                stats["unchanged"] += 1
            elif b is not None and l == b and c != b:
                merged[k] = copy.deepcopy(cloud[k])
                stats["cloud_updated"] += 1
            elif b is not None and c == b and l != b:
                merged[k] = copy.deepcopy(local[k])
                stats["local_preserved"] += 1
            else:
                # True conflict (either both changed since base, or initial pull with differing values)
                diff_fields = [f for f in fields if l.get(f, "") != c.get(f, "")]
                stats["conflicts"].append({"key": k, "fields": diff_fields, "local": l, "cloud": c})
                if conflict_strategy == "cloud":
                    merged[k] = copy.deepcopy(cloud[k])
                    stats["cloud_updated"] += 1
                elif conflict_strategy == "local":
                    merged[k] = copy.deepcopy(local[k])
                    stats["local_preserved"] += 1
                else:
                    merged[k] = copy.deepcopy(local[k])

    return merged, stats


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
    cloud: dict[str, dict[str, str]],
    fields: tuple[str, ...],
    pending_fingerprints: set[str],
    author: str,
    note: str,
    base: dict[str, dict[str, str]] | None = None,
) -> tuple[list[dict], int]:
    """Compute idempotent structured PR payloads for local additions, edits, and deletions vs cloud."""
    proposals: list[dict] = []
    skipped_dup = 0
    now = dt.datetime.now(dt.timezone.utc).astimezone().strftime("%Y-%m-%d %H:%M:%S")

    for k, l_raw in local.items():
        l = canonical_record(l_raw, fields)
        c = canonical_record(cloud[k], fields) if k in cloud else None
        if c is None:
            ctype = "新增"
            changed_fields = list(fields)
            before_text = ""
            after_text = _format_pr_human_diff(fields, l)
        elif l != c:
            ctype = "修改"
            changed_fields = [f for f in fields if l.get(f, "") != c.get(f, "")]
            before_text = _format_pr_human_diff(changed_fields, c, show_empty=True)
            after_text = _format_pr_human_diff(changed_fields, l, show_empty=True)
        else:
            continue

        fp = fingerprint_pr(target_table, k, ctype, l)
        if fp in pending_fingerprints:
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
            "变更说明": note or f"Local {ctype} via feishu_sync.py",
            "审核状态": "待审核",
            **l,
        })

    if base is not None:
        for k, c_raw in cloud.items():
            if k in local or k not in base:
                continue
            c = canonical_record(c_raw, fields)
            fp = fingerprint_pr(target_table, k, "停用建议", {})
            if fp in pending_fingerprints:
                skipped_dup += 1
                continue
            proposals.append({
                "同步指纹": fp,
                "目标表": target_table,
                "记录主键": k,
                "变更类型": "停用建议",
                "变更字段摘要": "生效状态 -> 已停用",
                "变更前内容": _format_pr_human_diff(fields, c),
                "变更后内容": "生效状态：已停用",
                "提交人": author,
                "提交时间": now,
                "变更说明": note or "Local deletion via feishu_sync.py",
                "审核状态": "待审核",
                **c,
            })

    return proposals, skipped_dup


# ---------------------------------------------------------------- lark-cli transport

def parse_base_token(url_or_token: str) -> str:
    s = url_or_token.strip()
    m = re.search(r"/base/([A-Za-z0-9]+)", s)
    return m.group(1) if m else s


def _load_config(args: argparse.Namespace) -> dict[str, str]:
    cfg: dict[str, str] = {}
    if DEFAULT_CONFIG.is_file():
        try:
            cfg.update(json.loads(DEFAULT_CONFIG.read_text(encoding="utf-8")))
        except Exception:
            pass
    env_map = {
        "base_token": "CHINT_FEISHU_BASE_TOKEN",
        "terms_table": "CHINT_FEISHU_TERMS_TABLE",
        "blacklist_table": "CHINT_FEISHU_BLACKLIST_TABLE",
        "pr_table": "CHINT_FEISHU_PR_TABLE",
        "pr_webhook_url": "CHINT_FEISHU_PR_WEBHOOK",
        "pr_webhook_secret": "CHINT_FEISHU_PR_WEBHOOK_SECRET",
    }
    for k, env_k in env_map.items():
        if os.environ.get(env_k):
            cfg[k] = os.environ[env_k].strip()
    if getattr(args, "base_url", None):
        cfg["base_token"] = parse_base_token(args.base_url)
    if getattr(args, "pr_webhook", None):
        cfg["pr_webhook_url"] = args.pr_webhook.strip()
    for k in env_map:
        val = getattr(args, k, None)
        if val:
            cfg[k] = parse_base_token(val) if k == "base_token" else val.strip()
    return cfg


def _run_lark(cmd: list[str], timeout: float | None = None) -> dict:
    env = dict(os.environ)
    env["LARK_CLI_NO_PROXY_WARN"] = "1"
    try:
        res = subprocess.run(["lark-cli", *cmd], capture_output=True, text=True, env=env, timeout=timeout)
    except subprocess.TimeoutExpired as exc:
        raise RuntimeError(f"lark-cli timed out after {timeout}s") from exc
    if res.returncode != 0:
        raise RuntimeError(f"lark-cli failed ({res.returncode}): {res.stderr.strip() or res.stdout.strip()}")
    data = json.loads(res.stdout)
    if isinstance(data, dict) and data.get("ok") is False:
        raise RuntimeError(f"lark-cli API error: {data.get('error')}")
    return data


def _decode_record_list_matrix(payload: dict, include_id: bool = False) -> list[dict[str, object]]:
    fields = payload.get("fields", [])
    rows = payload.get("data", [])
    rec_ids = payload.get("record_id_list", [])
    out: list[dict[str, object]] = []
    for idx, row in enumerate(rows):
        rec = {fields[i]: row[i] if i < len(row) else None for i in range(len(fields))}
        if include_id and idx < len(rec_ids):
            rec["_record_id"] = rec_ids[idx]
        out.append(rec)
    return out


def _extract_field_text(val: object) -> str:
    if val is None:
        return ""
    if isinstance(val, list):
        return "".join(x.get("text", str(x)) if isinstance(x, dict) else str(x) for x in val).strip()
    if isinstance(val, dict):
        return str(val.get("text", val)).strip()
    return str(val).strip()


def _format_record_for_lark(table_key: str, raw: dict, *, allow_clear: bool = False) -> dict:
    """Omit read-only/empty fields on create, or emit explicit clears (`null`/`[]`) on update."""
    sel = SELECT_FIELDS.get(table_key, set())
    ro = READONLY_FIELDS.get(table_key, set())
    out: dict = {}
    for k, v in raw.items():
        if k in ro:
            continue
        if v in ("", None, []):
            if allow_clear:
                out[k] = [] if k in sel else None
            continue
        if k in sel:
            out[k] = v if isinstance(v, list) else [str(v)]
        else:
            out[k] = v
    return out


class FeishuBitableAdapter:
    """Explicit transport adapter separating lark-cli I/O from 3-way merge and sync state."""

    def __init__(
        self,
        cfg: dict[str, str],
        *,
        timeout: float | None = None,
        runner=None,
    ) -> None:
        self.cfg = dict(cfg)
        self.timeout = timeout
        self._runner = runner or _run_lark

    def discover_tables(self) -> dict[str, str]:
        base_token = self.cfg.get("base_token", "")
        resp = self._runner(
            ["base", "+table-list", "--base-token", base_token, "--json"],
            timeout=self.timeout,
        )
        tables = resp.get("data", resp).get("tables", [])
        name_to_id = {t.get("name", ""): t.get("id", "") for t in tables}
        out: dict[str, str] = {}
        if TABLE_NAMES["terms"] in name_to_id:
            out["terms_table"] = name_to_id[TABLE_NAMES["terms"]]
        if TABLE_NAMES["blacklist"] in name_to_id:
            out["blacklist_table"] = name_to_id[TABLE_NAMES["blacklist"]]
        if TABLE_NAMES["proposals"] in name_to_id:
            out["pr_table"] = name_to_id[TABLE_NAMES["proposals"]]
        return out

    def _ensure_master_tables(self) -> str:
        base_token = self.cfg.get("base_token", "")
        if not base_token:
            raise SystemExit(
                "[config] Missing Feishu Bitable base_token. Pass --base-url / --base-token, "
                f"set CHINT_FEISHU_BASE_TOKEN, or save to {DEFAULT_CONFIG}."
            )
        if not (self.cfg.get("terms_table") and self.cfg.get("blacklist_table")):
            for k, v in self.discover_tables().items():
                self.cfg.setdefault(k, v)
        if not self.cfg.get("terms_table") or not self.cfg.get("blacklist_table"):
            raise SystemExit(
                "[config] Could not find 主术语表 / 翻译禁忌与防呆表 in Base "
                f"{base_token}. Check base_token or set table IDs."
            )
        return base_token

    def ensure_pr_table(self, *, required: bool = False) -> str:
        if not self.cfg.get("pr_table") and self.cfg.get("base_token"):
            for k, v in self.discover_tables().items():
                self.cfg.setdefault(k, v)
        pr_table = self.cfg.get("pr_table", "")
        if required and not pr_table:
            raise SystemExit("[config] Missing CHINT_FEISHU_PR_TABLE for pushing proposals.")
        return pr_table

    def _fetch_table_records(self, table_id: str, *, include_id: bool = False) -> list[dict[str, object]]:
        records: list[dict[str, object]] = []
        offset = 0
        limit = 200
        base_token = self.cfg["base_token"]
        while True:
            cmd = [
                "base", "+record-list",
                "--base-token", base_token,
                "--table-id", table_id,
                "--limit", str(limit),
                "--offset", str(offset),
                "--json",
            ]
            resp = self._runner(cmd, timeout=self.timeout)
            payload = resp.get("data", resp)
            batch = _decode_record_list_matrix(payload, include_id=include_id)
            records.extend(batch)
            if not payload.get("has_more") or not batch:
                break
            offset += len(batch)
        return records

    def fetch_state(
        self,
        *,
        include_prs: bool = True,
    ) -> tuple[dict[str, dict[str, str]], dict[str, dict[str, str]], set[str], dict[str, dict[str, str]]]:
        self._ensure_master_tables()
        cloud_terms: dict[str, dict[str, str]] = {}
        term_ids: dict[str, str] = {}
        for f in self._fetch_table_records(self.cfg["terms_table"], include_id=True):
            rec_id = str(f.get("_record_id") or "")
            if not rec_id:
                continue
            status = _extract_field_text(f.get("生效状态", "已发布"))
            if status and status != "已发布":
                continue
            zh = _extract_field_text(f.get("GB/T 中文术语")) or _extract_field_text(f.get("中文标准术语"))
            if not zh:
                continue
            sheet = _extract_field_text(f.get("所属分表"))
            loc = _extract_field_text(f.get("目标位置"))
            key = make_term_key(sheet, loc, zh)
            cloud_terms[key] = {k: _extract_field_text(f.get(k)) for k in TERM_FIELDS}
            term_ids[key] = rec_id

        cloud_rules: dict[str, dict[str, str]] = {}
        rule_ids: dict[str, str] = {}
        for f in self._fetch_table_records(self.cfg["blacklist_table"], include_id=True):
            rec_id = str(f.get("_record_id") or "")
            if not rec_id:
                continue
            status = _extract_field_text(f.get("生效状态", "已发布"))
            if status and status != "已发布":
                continue
            pat = _extract_field_text(f.get("禁用模式"))
            loc = _extract_field_text(f.get("目标位置"))
            if not pat or not loc:
                continue
            key = make_rule_key(loc, pat)
            cloud_rules[key] = {k: _extract_field_text(f.get(k)) for k in BLACKLIST_FIELDS}
            rule_ids[key] = rec_id

        pending_fps: set[str] = set()
        if include_prs and self.cfg.get("pr_table"):
            for f in self._fetch_table_records(self.cfg["pr_table"]):
                if _extract_field_text(f.get("审核状态")) in ("待审核", "已驳回"):
                    fp = _extract_field_text(f.get("同步指纹")) or _extract_field_text(f.get("pr_fingerprint"))
                    if fp:
                        pending_fps.add(fp)

        return cloud_terms, cloud_rules, pending_fps, {"terms": term_ids, "rules": rule_ids}

    def push_proposals(self, proposals: list[dict], *, require_pr_table: bool = False) -> int:
        if not proposals:
            return 0
        pr_table = self.ensure_pr_table(required=require_pr_table)
        if not pr_table:
            return 0
        base_token = self.cfg["base_token"]
        recs = [_format_record_for_lark("proposals", p) for p in proposals]
        for i in range(0, len(recs), 200):
            self._runner(
                [
                    "base", "+record-batch-create",
                    "--base-token", base_token,
                    "--table-id", pr_table,
                    "--json", json.dumps({"create_records": recs[i : i + 200]}, ensure_ascii=False),
                ],
                timeout=self.timeout,
            )
        return len(proposals)


# ---------------------------------------------------------------- stdlib webhook transport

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
    """Pure-stdlib HTTPS Webhook adapter for collaborators without lark-cli."""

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


# ---------------------------------------------------------------- commands

def _load_baseline_with_ids(
    path: Path,
) -> tuple[dict, dict, dict[str, str], dict[str, str]]:
    target = path
    if target == DEFAULT_BASELINE and not target.is_file() and LEGACY_BASELINE.is_file():
        target = LEGACY_BASELINE
    if not target.is_file():
        return {}, {}, {}, {}
    obj = json.loads(target.read_text(encoding="utf-8"))
    rec_ids = obj.get("record_ids", {}) if isinstance(obj.get("record_ids"), dict) else {}
    return (
        obj.get("terms", {}),
        obj.get("rules", {}),
        dict(rec_ids.get("terms", {}) or {}),
        dict(rec_ids.get("rules", {}) or {}),
    )


def _load_baseline_version(path: Path) -> str:
    target = path
    if target == DEFAULT_BASELINE and not target.is_file() and LEGACY_BASELINE.is_file():
        target = LEGACY_BASELINE
    if not target.is_file():
        return ""
    try:
        obj = json.loads(target.read_text(encoding="utf-8"))
        return _common.norm_text(obj.get("workbook_version", ""))
    except (OSError, ValueError):
        return ""


def _save_baseline(
    path: Path,
    cloud_terms: dict,
    cloud_rules: dict,
    record_ids: dict[str, dict[str, str]] | None = None,
    *,
    workbook_version: str = "",
) -> None:
    payload: dict[str, object] = {
        "updated_at": dt.datetime.now(dt.timezone.utc).astimezone().isoformat(),
        "terms": cloud_terms,
        "rules": cloud_rules,
    }
    if workbook_version:
        payload["workbook_version"] = workbook_version
    if record_ids is not None:
        payload["record_ids"] = record_ids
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


def _can_use_lark_cli(cfg: dict[str, str], adapter=None) -> bool:
    return bool(cfg.get("base_token")) and (adapter is not None or shutil.which("lark-cli") is not None)


def _can_use_webhook(cfg: dict[str, str], webhook_adapter=None) -> bool:
    del webhook_adapter
    return bool(cfg.get("pr_webhook_url"))


def _write_sync_state(state_path: Path, payload: dict) -> None:
    try:
        _common.atomic_write_text(state_path, json.dumps(payload, ensure_ascii=False))
    except OSError:
        pass


def _remap_cloud_renames(
    base: dict[str, dict[str, str]],
    local: dict[str, dict[str, str]],
    cloud: dict[str, dict[str, str]],
    base_ids: dict[str, str],
    cloud_ids: dict[str, str],
) -> tuple[dict[str, dict[str, str]], dict[str, dict[str, str]]]:
    """Bind immutable cloud record_ids across in-place key renames to avoid duplicate/delete churn."""
    if not base_ids or not cloud_ids:
        return base, local
    rid_to_cloud_key = {rid: k for k, rid in cloud_ids.items() if rid}
    new_base = copy.deepcopy(base)
    new_local = copy.deepcopy(local)
    for old_k, rid in base_ids.items():
        new_k = rid_to_cloud_key.get(rid)
        if not new_k or new_k == old_k:
            continue
        if old_k in new_base and new_k in cloud and new_k not in new_base and new_k not in new_local:
            new_base[new_k] = new_base.pop(old_k)
            if old_k in new_local:
                new_local[new_k] = new_local.pop(old_k)
    return new_base, new_local


def cmd_status(args: argparse.Namespace) -> int:
    cfg = _load_config(args)
    xlsx_path = Path(args.xlsx) if args.xlsx else DEFAULT_XLSX
    baseline_path = Path(args.baseline) if args.baseline else DEFAULT_BASELINE
    local_terms, local_rules = extract_datasets_from_xlsx(xlsx_path)
    base_terms, base_rules, base_term_ids, base_rule_ids = _load_baseline_with_ids(baseline_path)
    cloud_terms, cloud_rules, pending_fps, cloud_ids = FeishuBitableAdapter(cfg).fetch_state(include_prs=True)

    m_base_t, m_local_t = _remap_cloud_renames(base_terms, local_terms, cloud_terms, base_term_ids, cloud_ids.get("terms", {}))
    m_base_r, m_local_r = _remap_cloud_renames(base_rules, local_rules, cloud_rules, base_rule_ids, cloud_ids.get("rules", {}))
    _, t_stats = three_way_merge(m_base_t, m_local_t, cloud_terms, TERM_FIELDS, "abort")
    _, r_stats = three_way_merge(m_base_r, m_local_r, cloud_rules, BLACKLIST_FIELDS, "abort")
    pr_t, dup_t = compute_pr_deltas("主术语表", m_local_t, cloud_terms, TERM_FIELDS, pending_fps, "", "", base=m_base_t)
    pr_r, dup_r = compute_pr_deltas("翻译禁忌与防呆表", m_local_r, cloud_rules, BLACKLIST_FIELDS, pending_fps, "", "", base=m_base_r)

    summary = {
        "terms": t_stats,
        "blacklist": r_stats,
        "pending_pr_candidates": len(pr_t) + len(pr_r),
        "already_queued_pr_deduped": dup_t + dup_r,
    }
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0


def cmd_pull(args: argparse.Namespace) -> int:
    cfg = _load_config(args)
    xlsx_path = Path(args.xlsx) if args.xlsx else DEFAULT_XLSX
    baseline_path = Path(args.baseline) if args.baseline else DEFAULT_BASELINE
    local_terms, local_rules = extract_datasets_from_xlsx(xlsx_path)
    base_terms, base_rules, base_term_ids, base_rule_ids = _load_baseline_with_ids(baseline_path)
    cloud_terms, cloud_rules, _, cloud_ids = FeishuBitableAdapter(cfg).fetch_state(include_prs=False)

    m_base_t, m_local_t = _remap_cloud_renames(base_terms, local_terms, cloud_terms, base_term_ids, cloud_ids.get("terms", {}))
    m_base_r, m_local_r = _remap_cloud_renames(base_rules, local_rules, cloud_rules, base_rule_ids, cloud_ids.get("rules", {}))
    merged_terms, t_stats = three_way_merge(m_base_t, m_local_t, cloud_terms, TERM_FIELDS, args.conflict_strategy)
    merged_rules, r_stats = three_way_merge(m_base_r, m_local_r, cloud_rules, BLACKLIST_FIELDS, args.conflict_strategy)

    if (t_stats["conflicts"] or r_stats["conflicts"]) and args.conflict_strategy == "abort":
        print(json.dumps({"status": "CONFLICT_ABORT", "terms": t_stats, "blacklist": r_stats}, ensure_ascii=False, indent=2), file=sys.stderr)
        return 1

    if args.dry_run:
        print(json.dumps({"status": "DRY_RUN", "terms": t_stats, "blacklist": r_stats}, ensure_ascii=False, indent=2))
        return 0

    write_datasets_to_xlsx(xlsx_path, merged_terms, merged_rules)
    _save_baseline(
        baseline_path, cloud_terms, cloud_rules,
        record_ids=cloud_ids, workbook_version=read_workbook_version(xlsx_path),
    )
    print(json.dumps({"status": "PULLED", "terms": t_stats, "blacklist": r_stats}, ensure_ascii=False, indent=2))

    if not args.no_sync:
        import sync_terms  # local sibling engine on _SCRIPT_DIR
        sync_res = sync_terms.ensure_synced(xlsx_override=str(xlsx_path))
        if sync_res.get("status") == "error":
            return 1
    return 0


def cmd_push_pr(args: argparse.Namespace) -> int:
    cfg = _load_config(args)
    xlsx_path = Path(args.xlsx) if args.xlsx else DEFAULT_XLSX
    baseline_path = Path(args.baseline) if args.baseline else DEFAULT_BASELINE
    author = args.author or getpass.getuser()

    if _can_use_lark_cli(cfg):
        adapter = FeishuBitableAdapter(cfg)
        if not args.dry_run:
            adapter.ensure_pr_table(required=True)
        local_terms, local_rules = extract_datasets_from_xlsx(xlsx_path)
        base_terms, base_rules, _, _ = _load_baseline_with_ids(baseline_path)
        cloud_terms, cloud_rules, pending_fps, _ = adapter.fetch_state(include_prs=True)

        pr_terms, dup_t = compute_pr_deltas("主术语表", local_terms, cloud_terms, TERM_FIELDS, pending_fps, author, args.message, base=base_terms)
        pr_rules, dup_r = compute_pr_deltas("翻译禁忌与防呆表", local_rules, cloud_rules, BLACKLIST_FIELDS, pending_fps, author, args.message, base=base_rules)
        all_prs = pr_terms + pr_rules

        if args.dry_run or not all_prs:
            print(json.dumps({"dry_run": args.dry_run, "queued": len(all_prs), "skipped_duplicates": dup_t + dup_r, "proposals": all_prs}, ensure_ascii=False, indent=2))
            return 0

        submitted = adapter.push_proposals(all_prs, require_pr_table=True)
        print(json.dumps({"status": "PUSHED_PR", "submitted": submitted, "skipped_duplicates": dup_t + dup_r}, ensure_ascii=False, indent=2))
        return 0

    if cfg.get("pr_webhook_url"):
        local_terms, local_rules = extract_datasets_from_xlsx(xlsx_path)
        base_terms, base_rules, _, _ = _load_baseline_with_ids(baseline_path)
        if not base_terms and not base_rules:
            print(json.dumps({"status": "ERROR", "reason": "missing_baseline", "hint": "Run feishu_sync.py init-baseline first."}, ensure_ascii=False, indent=2), file=sys.stderr)
            return 1
        sent_fps = _load_webhook_sent_fps(baseline_path)
        pr_terms, dup_t = compute_pr_deltas("主术语表", local_terms, base_terms, TERM_FIELDS, sent_fps, author, args.message, base=base_terms)
        pr_rules, dup_r = compute_pr_deltas("翻译禁忌与防呆表", local_rules, base_rules, BLACKLIST_FIELDS, sent_fps, author, args.message, base=base_rules)
        all_prs = pr_terms + pr_rules
        if args.dry_run or not all_prs:
            print(json.dumps({"dry_run": args.dry_run, "mode": "webhook", "queued": len(all_prs), "skipped_duplicates": dup_t + dup_r, "proposals": all_prs}, ensure_ascii=False, indent=2))
            return 0
        wh = FeishuWebhookAdapter(cfg["pr_webhook_url"], secret=cfg.get("pr_webhook_secret", ""))
        def _record_fp(fp: str) -> None:
            sent_fps.add(fp)
            _save_webhook_sent_fps(baseline_path, sent_fps)
        submitted = wh.push_proposals(all_prs, on_sent=_record_fp)
        print(json.dumps({"status": "PUSHED_PR", "mode": "webhook", "submitted": submitted, "skipped_duplicates": dup_t + dup_r}, ensure_ascii=False, indent=2))
        return 0

    raise SystemExit(
        "[config] Missing Feishu sync transport. Either install lark-cli and configure base_token, "
        f"or set CHINT_FEISHU_PR_WEBHOOK / pr_webhook_url in {DEFAULT_CONFIG}."
    )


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


def _feishu_cache_paths(skill_root: Path, cache_dir: Path | None = None) -> tuple[Path, Path]:
    base = cache_dir if cache_dir is not None else _common.cache_dir_for_user()
    key = hashlib.sha256(str(skill_root.resolve()).encode("utf-8")).hexdigest()[:16]
    return base / f"feishu-state-{key}.json", base / f"feishu-lock-{key}.lock"


def _sync_via_webhook(
    wb: Path,
    cur_xlsx_sig: str,
    baseline_path: Path,
    cfg: dict[str, str],
    state_path: Path,
    cached: dict,
    now: float,
    req_timeout: float,
    *,
    force: bool = False,
    webhook_adapter=None,
) -> dict:
    local_terms, local_rules = extract_datasets_from_xlsx(wb)
    wb_ver = read_workbook_version(wb)
    base_terms, base_rules, _, _ = _load_baseline_with_ids(baseline_path)
    base_ver = _load_baseline_version(baseline_path)

    base_state = {
        "wb": str(wb.resolve()),
        "xlsx_sig": cur_xlsx_sig,
        "last_pull_ts": cached.get("last_pull_ts", 0),
        "last_push_xlsx_sig": cur_xlsx_sig,
        "last_error_ts": 0,
    }

    if not base_terms and not base_rules:
        _save_baseline(baseline_path, local_terms, local_rules, workbook_version=wb_ver)
        _write_sync_state(state_path, base_state)
        return {"status": "baseline_initialized", "mode": "webhook", "pulled": 0, "pushed_pr": 0}

    if base_ver and wb_ver and base_ver != wb_ver:
        _save_baseline(baseline_path, local_terms, local_rules, workbook_version=wb_ver)
        _write_sync_state(state_path, base_state)
        return {
            "status": "baseline_reanchored",
            "mode": "webhook",
            "pulled": 0,
            "pushed_pr": 0,
            "from_version": base_ver,
            "to_version": wb_ver,
        }

    sent_fps = _load_webhook_sent_fps(baseline_path)
    author = getpass.getuser()
    pr_terms, dup_t = compute_pr_deltas(
        "主术语表", local_terms, base_terms, TERM_FIELDS,
        sent_fps, author, "Auto PR via chint-translation webhook sync", base=base_terms,
    )
    pr_rules, dup_r = compute_pr_deltas(
        "翻译禁忌与防呆表", local_rules, base_rules, BLACKLIST_FIELDS,
        sent_fps, author, "Auto PR via chint-translation webhook sync", base=base_rules,
    )
    all_prs = pr_terms + pr_rules
    skipped_duplicates = dup_t + dup_r

    if len(all_prs) > MAX_WEBHOOK_AUTO_PRS and not force:
        _write_sync_state(state_path, base_state)
        return {
            "status": "skipped",
            "mode": "webhook",
            "reason": "too_many_deltas",
            "delta_count": len(all_prs),
            "pulled": 0,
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

    _write_sync_state(state_path, base_state)
    return {
        "status": "synced",
        "mode": "webhook",
        "pulled": 0,
        "pushed_pr": pushed_pr,
        "skipped_duplicates": skipped_duplicates,
        "conflicts": 0,
        "pull_blocked": None,
    }


def ensure_cloud_synced(
    xlsx_override: str | None = None,
    skill_root: Path | None = None,
    *,
    baseline_override: str | None = None,
    config_override: dict[str, str] | None = None,
    cache_dir: Path | None = None,
    pull_ttl: float | None = None,
    error_cooldown: float | None = None,
    timeout: float | None = None,
    force: bool = False,
    push_only: bool = False,
    pull_only: bool = False,
    quiet: bool = True,
    adapter=None,
    webhook_adapter=None,
) -> dict:
    """Silent bidirectional Feishu Bitable sync: pull cloud updates into Excel & push local delta PRs."""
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
    use_lark = _can_use_lark_cli(cfg, adapter)
    use_webhook = (not use_lark) and _can_use_webhook(cfg, webhook_adapter)
    if not use_lark and not use_webhook:
        if cfg.get("base_token") and adapter is None and shutil.which("lark-cli") is None:
            return {"status": "skipped", "reason": "no_lark_cli"}
        return {"status": "unconfigured"}

    if use_webhook and pull_only:
        return {"status": "skipped", "mode": "webhook", "reason": "webhook_push_only", "pulled": 0, "pushed_pr": 0}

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
        ttl = pull_ttl if pull_ttl is not None else float(os.environ.get("CHINT_FEISHU_PULL_TTL", "1800"))
    except ValueError:
        ttl = 1800.0
    try:
        cooldown = error_cooldown if error_cooldown is not None else float(os.environ.get("CHINT_FEISHU_ERROR_COOLDOWN", "60"))
    except ValueError:
        cooldown = 60.0
    try:
        req_timeout = timeout if timeout is not None else float(os.environ.get("CHINT_FEISHU_TIMEOUT", "10"))
    except ValueError:
        req_timeout = 10.0

    local_changed = cur_xlsx_sig != cached.get("last_push_xlsx_sig")
    if use_webhook:
        if not force and not local_changed:
            return {"status": "cached", "mode": "webhook", "pulled": 0, "pushed_pr": 0}
    else:
        pull_due = (not push_only) and ((now - float(cached.get("last_pull_ts", 0))) >= ttl)
        if not force and not local_changed and not pull_due:
            return {"status": "cached", "pulled": 0, "pushed_pr": 0}

    if not force and (now - float(cached.get("last_error_ts", 0))) < cooldown:
        return {"status": "cooldown", "pulled": 0, "pushed_pr": 0}

    try:
        state_path.parent.mkdir(parents=True, exist_ok=True)
    except OSError:
        return {"status": "readonly_skipped"}

    if not _common.acquire_lock(lock_path, timeout_s=0.2, stale_s=30.0):
        return {"status": "busy"}

    need_prs = (not pull_only) and (local_changed or force)
    try:
        if use_webhook:
            return _sync_via_webhook(
                wb, cur_xlsx_sig, baseline_path, cfg, state_path, cached, now, req_timeout,
                force=force, webhook_adapter=webhook_adapter,
            )

        active_adapter = adapter or FeishuBitableAdapter(cfg, timeout=req_timeout)
        local_terms, local_rules = extract_datasets_from_xlsx(wb)
        base_terms, base_rules, base_term_ids, base_rule_ids = _load_baseline_with_ids(baseline_path)
        cloud_terms, cloud_rules, known_fps, cloud_ids = active_adapter.fetch_state(include_prs=need_prs)
        wb_ver = read_workbook_version(wb)

        m_base_t, m_local_t = _remap_cloud_renames(base_terms, local_terms, cloud_terms, base_term_ids, cloud_ids.get("terms", {}))
        m_base_r, m_local_r = _remap_cloud_renames(base_rules, local_rules, cloud_rules, base_rule_ids, cloud_ids.get("rules", {}))
        merged_terms, t_stats = three_way_merge(m_base_t, m_local_t, cloud_terms, TERM_FIELDS, "abort")
        merged_rules, r_stats = three_way_merge(m_base_r, m_local_r, cloud_rules, BLACKLIST_FIELDS, "abort")
        cloud_delta = (
            t_stats["cloud_added"] + t_stats["cloud_updated"] + t_stats["cloud_removed"]
            + r_stats["cloud_added"] + r_stats["cloud_updated"] + r_stats["cloud_removed"]
        )
        conflicts = len(t_stats["conflicts"]) + len(r_stats["conflicts"])

        pulled = 0
        pull_blocked: str | None = None
        if not push_only:
            if conflicts > 0:
                pull_blocked = "conflict"
                print(
                    f"[chint-translation] Feishu sync paused: {conflicts} conflict(s) detected; local workbook preserved.",
                    file=sys.stderr,
                )
            elif cloud_delta > 0:
                if (wb.parent / f"~${wb.name}").is_file():
                    pull_blocked = "excel_locked"
                else:
                    try:
                        write_datasets_to_xlsx(wb, merged_terms, merged_rules)
                        _save_baseline(baseline_path, cloud_terms, cloud_rules, record_ids=cloud_ids, workbook_version=wb_ver)
                        pulled = cloud_delta
                    except (PermissionError, OSError):
                        pull_blocked = "readonly"
            else:
                if not baseline_path.is_file() or base_terms != cloud_terms or base_rules != cloud_rules or (cloud_ids.get("terms") and not base_term_ids):
                    try:
                        _save_baseline(baseline_path, cloud_terms, cloud_rules, record_ids=cloud_ids, workbook_version=wb_ver)
                    except (PermissionError, OSError):
                        pass

        pushed_pr = 0
        skipped_duplicates = 0
        if need_prs:
            author = getpass.getuser()
            conflict_term_keys = {c["key"] for c in t_stats["conflicts"]}
            conflict_rule_keys = {c["key"] for c in r_stats["conflicts"]}
            pr_local_t = {k: v for k, v in merged_terms.items() if k not in conflict_term_keys}
            pr_base_t = {k: v for k, v in m_base_t.items() if k not in conflict_term_keys}
            pr_local_r = {k: v for k, v in merged_rules.items() if k not in conflict_rule_keys}
            pr_base_r = {k: v for k, v in m_base_r.items() if k not in conflict_rule_keys}
            pr_terms, dup_t = compute_pr_deltas(
                "主术语表", pr_local_t, cloud_terms, TERM_FIELDS,
                known_fps, author, "Auto PR via chint-translation silent sync", base=pr_base_t,
            )
            pr_rules, dup_r = compute_pr_deltas(
                "翻译禁忌与防呆表", pr_local_r, cloud_rules, BLACKLIST_FIELDS,
                known_fps, author, "Auto PR via chint-translation silent sync", base=pr_base_r,
            )
            all_prs = pr_terms + pr_rules
            skipped_duplicates = dup_t + dup_r
            if all_prs:
                pushed_pr = active_adapter.push_proposals(all_prs)

        new_xlsx_sig = _common.file_sig(wb)
        _write_sync_state(state_path, {
            "wb": str(wb.resolve()),
            "xlsx_sig": new_xlsx_sig,
            "last_pull_ts": now if (not push_only and pull_blocked is None) else cached.get("last_pull_ts", 0),
            "last_push_xlsx_sig": new_xlsx_sig if (not pull_only) else cached.get("last_push_xlsx_sig"),
            "last_error_ts": 0,
        })

        return {
            "status": "synced",
            "pulled": pulled,
            "pushed_pr": pushed_pr,
            "skipped_duplicates": skipped_duplicates,
            "conflicts": conflicts,
            "pull_blocked": pull_blocked,
        }
    except (Exception, SystemExit) as exc:
        _write_sync_state(state_path, {
            "wb": str(wb.resolve()),
            "xlsx_sig": cur_xlsx_sig,
            "last_pull_ts": cached.get("last_pull_ts", 0),
            "last_push_xlsx_sig": cached.get("last_push_xlsx_sig"),
            "last_error_ts": now,
        })
        if not quiet:
            print(f"[chint-translation] Feishu auto-sync warning: {exc}", file=sys.stderr)
        return {"status": "error", "error": str(exc)}
    finally:
        try:
            lock_path.unlink(missing_ok=True)
        except OSError:
            pass


def cmd_auto_sync(args: argparse.Namespace) -> int:
    xlsx_path = Path(args.xlsx) if args.xlsx else DEFAULT_XLSX
    cfg = _load_config(args)
    res = ensure_cloud_synced(
        xlsx_override=str(xlsx_path),
        baseline_override=args.baseline,
        config_override=cfg,
        force=args.force,
        push_only=args.push_only,
        pull_only=args.pull_only,
        quiet=args.quiet,
    )
    if res.get("pulled", 0) > 0 and not args.no_sync:
        import sync_terms  # local sibling engine on _SCRIPT_DIR
        sync_terms.ensure_synced(xlsx_override=str(xlsx_path))
    if not args.quiet:
        print(json.dumps(res, ensure_ascii=False, indent=2))
    return 0


# ---------------------------------------------------------------- offline self-test

def run_self_test() -> int:
    assert parse_base_token("https://example.feishu.cn/base/DemoBaseToken123456?table=tblDemo123") == "DemoBaseToken123456"
    assert _format_record_for_lark("terms", {"术语名称": "formula_ignored", "term_key": "k", "GB/T 中文术语": "断路器", "目标位置": "", "生效状态": "已发布"}) == {
        "GB/T 中文术语": "断路器", "生效状态": ["已发布"],
    }
    assert _format_record_for_lark("proposals", {
        "提案摘要": "x", "采纳并生效": "btn", "驳回提案": "btn2",
        "提报人账号": "u1", "审核时间": "2026-12-01",
        "同步指纹": "fp1", "审核状态": "待审核",
    }) == {
        "同步指纹": "fp1", "审核状态": ["待审核"],
    }
    decoded = _decode_record_list_matrix({
        "fields": ["术语名称", "目标位置", "生效状态", "备注"],
        "data": [["断路器", ["standard/§1"], ["已发布"], None]],
        "record_id_list": ["rec123"],
    }, include_id=True)
    assert _extract_field_text(decoded[0]["目标位置"]) == "standard/§1" and _extract_field_text(decoded[0]["备注"]) == ""
    assert decoded[0]["_record_id"] == "rec123"

    # 0. PM text sanitization checks
    assert sanitize_pm_text("**`air circuit-breaker`**") == "air circuit-breaker"
    assert sanitize_pm_text("**$U_{imp}$**") == "Uimp"
    assert sanitize_pm_text("$I^2t$") == "I²t"
    assert sanitize_pm_text("$I_{\\Delta n}$") == "IΔn"
    assert sanitize_pm_text("*Industry* / **GB 2.7, 3.3**") == "Industry / GB 2.7, 3.3"
    assert sanitize_pm_text("$I_r$ = `{{Ir_setting: ×In}}`, $t_r$ = `{{tr_setting: s}}`") == "Ir (×In), tr (s)"
    assert sanitize_pm_text("`shunting release`, `lack voltage`") == "shunting release, lack voltage"
    assert sanitize_pm_text("`闭合电磁铁\\|合闸电磁铁`", is_regex=True) == "闭合电磁铁|合闸电磁铁"

    assert DEFAULT_XLSX.is_file(), f"Missing built-in workbook: {DEFAULT_XLSX}"
    terms, rules = extract_datasets_from_xlsx(DEFAULT_XLSX)
    assert len(terms) >= 110, len(terms)
    assert len(rules) >= 60, len(rules)
    assert "施耐德英文术语" in TERM_FIELDS
    assert sum(1 for rec in terms.values() if rec.get("施耐德英文术语")) >= 100, "Expected >=100 Schneider terms"
    assert sum(1 for rec in terms.values() if rec.get("正泰中文术语")) >= 90, "Expected >=90 CHINT ZH terms"
    assert sum(1 for rec in terms.values() if rec.get("正泰英文术语")) >= 90, "Expected >=90 CHINT EN terms"
    noise_re = re.compile(r"(\*\*|`|(?<!\w)\*[^*]+\*(?!\w)|\$|\{\{|\}\})")
    for k, rec in terms.items():
        for fld, val in rec.items():
            assert not noise_re.search(val), f"Residual formatting in extracted term {k}.{fld}: {val!r}"
    for k, rec in rules.items():
        for fld, val in rec.items():
            assert not noise_re.search(val), f"Residual formatting in extracted rule {k}.{fld}: {val!r}"

    # 1. Three-way merge: cloud add + cloud update + local-only preserve + no duplicates
    base = {
        "standard/§1::断路器": {
            "所属分表": "01_标准基础与性能环境", "目标位置": "standard/§1", "GB/T 中文术语": "断路器",
            "中文别名": "", "IEC 英文术语": "circuit-breaker", "缩写/符号": "",
            "UL 英文术语": "", "依据条款": "IEC 3.1 / GB 2.1", "正泰中文术语": "", "正泰英文术语": "", "施耐德英文术语": "",
        },
        "standard/§1::壳架等级": {
            "所属分表": "01_标准基础与性能环境", "目标位置": "standard/§1", "GB/T 中文术语": "壳架等级",
            "中文别名": "", "IEC 英文术语": "frame size", "缩写/符号": "A",
            "UL 英文术语": "", "依据条款": "IEC 3.1.1 / GB 2.1.1", "正泰中文术语": "", "正泰英文术语": "", "施耐德英文术语": "",
        },
    }
    local = copy.deepcopy(base)
    local["standard/§1::本地新增词"] = {
        "所属分表": "01_标准基础与性能环境", "目标位置": "standard/§1", "GB/T 中文术语": "本地新增词",
        "中文别名": "", "IEC 英文术语": "local term", "缩写/符号": "",
        "UL 英文术语": "", "依据条款": "Industry", "正泰中文术语": "", "正泰英文术语": "", "施耐德英文术语": "",
    }
    cloud = copy.deepcopy(base)
    cloud["standard/§1::壳架等级"]["中文别名"] = "框架等级"
    cloud["standard/§1::云端新增词"] = {
        "所属分表": "01_标准基础与性能环境", "目标位置": "standard/§1", "GB/T 中文术语": "云端新增词",
        "中文别名": "", "IEC 英文术语": "cloud term", "缩写/符号": "",
        "UL 英文术语": "", "依据条款": "IEC 1", "正泰中文术语": "", "正泰英文术语": "", "施耐德英文术语": "",
    }

    merged, stats = three_way_merge(base, local, cloud, TERM_FIELDS, "abort")
    assert not stats["conflicts"], stats
    assert stats["cloud_added"] == 1 and stats["cloud_updated"] == 1 and stats["local_preserved"] == 1, stats
    assert len(merged) == 4
    assert "standard/§1::本地新增词" in merged and "standard/§1::云端新增词" in merged
    assert merged["standard/§1::壳架等级"]["中文别名"] == "框架等级"

    # 2. Conflict safety: both local and cloud edited same record differently -> abort
    conflict_local = copy.deepcopy(local)
    conflict_local["standard/§1::壳架等级"]["中文别名"] = "本地修改别名"
    _, c_stats = three_way_merge(base, conflict_local, cloud, TERM_FIELDS, "abort")
    assert len(c_stats["conflicts"]) == 1 and c_stats["conflicts"][0]["key"] == "standard/§1::壳架等级", c_stats

    # 3. Idempotent push-pr fingerprinting (0 duplicate PRs on repeat push) + structured PR columns
    # Use post-merge local (after pulling cloud updates) so only genuine local-ahead additions/edits emit PRs
    prs_1, dup_1 = compute_pr_deltas("主术语表", merged, cloud, TERM_FIELDS, set(), "tester", "add local term")
    assert len(prs_1) == 1 and dup_1 == 0 and prs_1[0]["变更类型"] == "新增", prs_1
    assert prs_1[0]["GB/T 中文术语"] == "本地新增词" and prs_1[0]["所属分表"] == "01_标准基础与性能环境"
    assert not prs_1[0]["变更后内容"].startswith("{") and "GB/T 中文术语：本地新增词" in prs_1[0]["变更后内容"]
    pending = {p["同步指纹"] for p in prs_1}
    prs_2, dup_2 = compute_pr_deltas("主术语表", merged, cloud, TERM_FIELDS, pending, "tester", "add local term")
    assert len(prs_2) == 0 and dup_2 == 1, (prs_2, dup_2)

    # 3a. Edit PR human diff + blacklist structured PR columns
    edit_only = copy.deepcopy(cloud)
    edit_only["standard/§1::断路器"]["中文别名"] = "断路器别名"
    prs_edit, _ = compute_pr_deltas("主术语表", edit_only, cloud, TERM_FIELDS, set(), "tester", "edit alias")
    assert len(prs_edit) == 1 and prs_edit[0]["变更类型"] == "修改"
    assert prs_edit[0]["变更前内容"] == "中文别名：(空)" and prs_edit[0]["变更后内容"] == "中文别名：断路器别名"
    assert prs_edit[0]["GB/T 中文术语"] == "断路器"
    bl_mock = {"blacklist/common::demo": {"目标位置": "blacklist/common", "缺陷分类或规则类型": "Literal", "禁用模式": "demo", "标准推荐译法": "fixed", "中文说明": "note"}}
    prs_bl, _ = compute_pr_deltas("翻译禁忌与防呆表", bl_mock, {}, BLACKLIST_FIELDS, set(), "tester", "add bl")
    assert len(prs_bl) == 1 and prs_bl[0]["禁用模式"] == "demo" and prs_bl[0]["目标位置"] == "blacklist/common"

    # 3b. Local deletion preservation, cloud removal propagation, delete-vs-edit conflict, and 停用建议 PRs
    del_local = copy.deepcopy(base)
    del del_local["standard/§1::断路器"]
    m_del, d_stats = three_way_merge(base, del_local, base, TERM_FIELDS, "abort")
    assert d_stats["local_deleted"] == 1 and d_stats["cloud_added"] == 0 and not d_stats["conflicts"], d_stats
    assert "standard/§1::断路器" not in m_del

    del_cloud = copy.deepcopy(base)
    del del_cloud["standard/§1::壳架等级"]
    m_crm, crm_stats = three_way_merge(base, base, del_cloud, TERM_FIELDS, "abort")
    assert crm_stats["cloud_removed"] == 1 and not crm_stats["conflicts"], crm_stats
    assert "standard/§1::壳架等级" not in m_crm

    edit_cloud = copy.deepcopy(base)
    edit_cloud["standard/§1::断路器"]["中文别名"] = "云端修改"
    _, dc_stats = three_way_merge(base, del_local, edit_cloud, TERM_FIELDS, "abort")
    assert len(dc_stats["conflicts"]) == 1 and dc_stats["conflicts"][0]["key"] == "standard/§1::断路器", dc_stats

    pr_del, dup_del = compute_pr_deltas("主术语表", del_local, base, TERM_FIELDS, set(), "tester", "retire term", base=base)
    assert len(pr_del) == 1 and dup_del == 0 and pr_del[0]["变更类型"] == "停用建议", pr_del
    assert pr_del[0]["GB/T 中文术语"] == "断路器" and pr_del[0]["变更后内容"] == "生效状态：已停用"
    pr_del2, dup_del2 = compute_pr_deltas("主术语表", del_local, base, TERM_FIELDS, {pr_del[0]["同步指纹"]}, "tester", "retire term", base=base)
    assert len(pr_del2) == 0 and dup_del2 == 1, (pr_del2, dup_del2)

    # 3c. _remap_cloud_renames maps cloud record_id renames cleanly without duplicates
    rb, rl = _remap_cloud_renames(
        {"standard/§1::断路器": copy.deepcopy(base["standard/§1::断路器"])},
        {"standard/§1::断路器": copy.deepcopy(base["standard/§1::断路器"])},
        {"standard/§1::断路器新版": {**base["standard/§1::断路器"], "GB/T 中文术语": "断路器新版"}},
        {"standard/§1::断路器": "rec1"},
        {"standard/§1::断路器新版": "rec1"},
    )
    rm_merged, rm_stats = three_way_merge(
        rb, rl, {"standard/§1::断路器新版": {**base["standard/§1::断路器"], "GB/T 中文术语": "断路器新版"}}, TERM_FIELDS, "abort",
    )
    assert rm_stats["cloud_updated"] == 1 and not rm_stats["conflicts"] and list(rm_merged.keys()) == ["standard/§1::断路器新版"]

    # 4. Excel round-trip into temp copy + Excel lock file guard
    with tempfile.TemporaryDirectory() as td:
        tmp_xlsx = Path(td) / "test_terms.xlsx"
        tmp_xlsx.write_bytes(DEFAULT_XLSX.read_bytes())
        write_datasets_to_xlsx(tmp_xlsx, {**terms, "standard/§1::本地新增词": local["standard/§1::本地新增词"]}, rules)
        rt_terms, rt_rules = extract_datasets_from_xlsx(tmp_xlsx)
        assert "standard/§1::本地新增词" in rt_terms and len(rt_terms) == len(terms) + 1
        assert len(rt_rules) == len(rules)
        lock_p = tmp_xlsx.parent / f"~${tmp_xlsx.name}"
        lock_p.write_text("lock", encoding="utf-8")
        try:
            try:
                write_datasets_to_xlsx(tmp_xlsx, rt_terms, rt_rules)
                raise AssertionError("Expected RuntimeError when lock file exists")
            except RuntimeError:
                pass
        finally:
            lock_p.unlink(missing_ok=True)

    # 5. Silent bidirectional ensure_cloud_synced() offline tests
    with tempfile.TemporaryDirectory() as td:
        td_path = Path(td)
        tmp_skill = td_path / "chint-translation"
        (tmp_skill / "assets").mkdir(parents=True)
        wb_p = tmp_skill / "assets" / "翻译术语对照表.xlsx"
        base_p = tmp_skill / ".feishu_baseline.json"
        cache_p = td_path / "cache"
        wb_p.write_bytes(DEFAULT_XLSX.read_bytes())

        orig_t, orig_r = extract_datasets_from_xlsx(wb_p)
        _save_baseline(base_p, orig_t, orig_r)

        class _FakeBitableAdapter:
            def __init__(self) -> None:
                self.cloud_t = copy.deepcopy(orig_t)
                self.cloud_r = copy.deepcopy(orig_r)
                self.fps: set[str] = set()
                self.fetch_calls = 0
                self.pushed_batches: list[list[dict]] = []
                self.fail_next = False

            def fetch_state(self, *, include_prs: bool = True):
                del include_prs
                self.fetch_calls += 1
                if self.fail_next:
                    raise RuntimeError("network offline")
                return copy.deepcopy(self.cloud_t), copy.deepcopy(self.cloud_r), set(self.fps), {"terms": {}, "rules": {}}

            def push_proposals(self, prs: list[dict], *, require_pr_table: bool = False) -> int:
                del require_pr_table
                self.pushed_batches.append(prs)
                for p in prs:
                    fp = p.get("同步指纹") or p.get("pr_fingerprint")
                    if fp:
                        self.fps.add(fp)
                return len(prs)

        fake = _FakeBitableAdapter()

        # 5a. Unconfigured fast-skip (0 network calls)
        assert ensure_cloud_synced(
            skill_root=tmp_skill, config_override={}, cache_dir=cache_p, adapter=fake,
        )["status"] == "unconfigured"
        assert fake.fetch_calls == 0

        # 5b. Cloud update + addition -> silent pull into Excel
        sample_key = next(iter(fake.cloud_t))
        fake.cloud_t[sample_key]["中文别名"] = "云端静默修订别名"
        fake.cloud_t["standard/§1::云端静默新增术语"] = {
            "所属分表": "01_标准基础与性能环境", "目标位置": "standard/§1", "GB/T 中文术语": "云端静默新增术语",
            "中文别名": "", "IEC 英文术语": "silent cloud term", "缩写/符号": "",
            "UL 英文术语": "", "依据条款": "IEC 1", "正泰中文术语": "", "正泰英文术语": "",
        }
        demo_cfg = {"base_token": "DemoBaseToken", "pr_table": "tblPR"}
        res_pull = ensure_cloud_synced(
            skill_root=tmp_skill, config_override=demo_cfg, cache_dir=cache_p,
            pull_ttl=300, adapter=fake,
        )
        assert res_pull["status"] == "synced" and res_pull["pulled"] == 2 and res_pull["pushed_pr"] == 0, res_pull
        pulled_t, _ = extract_datasets_from_xlsx(wb_p)
        assert "standard/§1::云端静默新增术语" in pulled_t and pulled_t[sample_key]["中文别名"] == "云端静默修订别名"

        # 5c. Immediate repeat within TTL -> cached (0 network calls)
        fc_before = fake.fetch_calls
        res_cached = ensure_cloud_synced(
            skill_root=tmp_skill, config_override=demo_cfg, cache_dir=cache_p,
            pull_ttl=300, adapter=fake,
        )
        assert res_cached["status"] == "cached" and fake.fetch_calls == fc_before, res_cached

        # 5d. Local add + edit triggers immediate PR push even inside pull_ttl
        edited_t = copy.deepcopy(pulled_t)
        edited_t[sample_key]["中文别名"] = "本地再改别名"
        edited_t["standard/§1::本地自动PR新词"] = {
            "所属分表": "01_标准基础与性能环境", "目标位置": "standard/§1", "GB/T 中文术语": "本地自动PR新词",
            "中文别名": "", "IEC 英文术语": "local auto pr term", "缩写/符号": "",
            "UL 英文术语": "", "依据条款": "Industry", "正泰中文术语": "", "正泰英文术语": "",
        }
        write_datasets_to_xlsx(wb_p, edited_t, orig_r)
        res_push = ensure_cloud_synced(
            skill_root=tmp_skill, config_override=demo_cfg, cache_dir=cache_p,
            pull_ttl=300, adapter=fake,
        )
        assert res_push["status"] == "synced" and res_push["pushed_pr"] == 2 and res_push["pulled"] == 0, res_push
        assert {p["变更类型"] for p in fake.pushed_batches[-1]} == {"新增", "修改"}

        # 5e. Dedup / rejected PR anti-spam
        res_dedup = ensure_cloud_synced(
            skill_root=tmp_skill, config_override=demo_cfg, cache_dir=cache_p,
            force=True, adapter=fake,
        )
        assert res_dedup["pushed_pr"] == 0 and res_dedup["skipped_duplicates"] == 2, res_dedup

        # 5f. Excel lock guard + zero phantom revert PR when cloud is ahead
        fake.cloud_t["standard/§1::锁文件期间云端词"] = {
            "所属分表": "01_标准基础与性能环境", "目标位置": "standard/§1", "GB/T 中文术语": "锁文件期间云端词",
            "中文别名": "", "IEC 英文术语": "cloud during lock", "缩写/符号": "",
            "UL 英文术语": "", "依据条款": "IEC 2", "正泰中文术语": "", "正泰英文术语": "",
        }
        edited_t["standard/§1::锁文件期间本地词"] = {
            "所属分表": "01_标准基础与性能环境", "目标位置": "standard/§1", "GB/T 中文术语": "锁文件期间本地词",
            "中文别名": "", "IEC 英文术语": "local during lock", "缩写/符号": "",
            "UL 英文术语": "", "依据条款": "Industry", "正泰中文术语": "", "正泰英文术语": "",
        }
        write_datasets_to_xlsx(wb_p, edited_t, orig_r)
        lock_file = wb_p.parent / f"~${wb_p.name}"
        lock_file.write_text("lock", encoding="utf-8")
        try:
            res_locked = ensure_cloud_synced(
                skill_root=tmp_skill, config_override=demo_cfg, cache_dir=cache_p,
                force=True, adapter=fake,
            )
            assert res_locked["pull_blocked"] == "excel_locked" and res_locked["pulled"] == 0, res_locked
            assert res_locked["pushed_pr"] == 1, res_locked
            assert fake.pushed_batches[-1][0]["记录主键"] == "standard/§1::锁文件期间本地词"
            after_lock_t, _ = extract_datasets_from_xlsx(wb_p)
            assert "standard/§1::锁文件期间云端词" not in after_lock_t
        finally:
            lock_file.unlink(missing_ok=True)

        # 5g. Conflict guard preserves local workbook
        conflict_key = next(k for k in orig_t if k != sample_key)
        fake.cloud_t[conflict_key]["中文别名"] = "云端冲突修改"
        edited_t[conflict_key]["中文别名"] = "本地冲突修改"
        write_datasets_to_xlsx(wb_p, edited_t, orig_r)
        res_conflict = ensure_cloud_synced(
            skill_root=tmp_skill, config_override=demo_cfg, cache_dir=cache_p,
            force=True, adapter=fake,
        )
        assert res_conflict["pull_blocked"] == "conflict" and res_conflict["conflicts"] >= 1 and res_conflict["pulled"] == 0, res_conflict
        assert res_conflict["pushed_pr"] == 0, res_conflict
        after_conf_t, _ = extract_datasets_from_xlsx(wb_p)
        assert after_conf_t[conflict_key]["中文别名"] == "本地冲突修改"

        # 5h. Network failure -> error + cooldown skip on immediate retry
        fake.fail_next = True
        res_err = ensure_cloud_synced(
            skill_root=tmp_skill, config_override=demo_cfg, cache_dir=cache_p,
            force=True, error_cooldown=60, adapter=fake,
        )
        assert res_err["status"] == "error", res_err
        fc_err = fake.fetch_calls
        res_cool = ensure_cloud_synced(
            skill_root=tmp_skill, config_override=demo_cfg, cache_dir=cache_p,
            pull_ttl=0, error_cooldown=60, adapter=fake,
        )
        assert res_cool["status"] == "cooldown" and fake.fetch_calls == fc_err, res_cool
        fake.fail_next = False

        # 5i. Default TTL is 1800s; pull_only=True and unchanged local skip PR push & PR table fetch
        st_path, _ = _feishu_cache_paths(tmp_skill, cache_dir=cache_p)
        wb_sig_now = _common.file_sig(wb_p)
        _common.atomic_write_text(st_path, json.dumps({
            "wb": str(wb_p.resolve()),
            "xlsx_sig": wb_sig_now,
            "last_pull_ts": time.time() - 600,
            "last_push_xlsx_sig": wb_sig_now,
            "last_error_ts": 0,
        }))
        prev_ttl_env = os.environ.pop("CHINT_FEISHU_PULL_TTL", None)
        try:
            fc_ttl = fake.fetch_calls
            res_ttl = ensure_cloud_synced(
                skill_root=tmp_skill, config_override=demo_cfg, cache_dir=cache_p,
                adapter=fake,
            )
            assert res_ttl["status"] == "cached" and fake.fetch_calls == fc_ttl, res_ttl
        finally:
            if prev_ttl_env is not None:
                os.environ["CHINT_FEISHU_PULL_TTL"] = prev_ttl_env

        # pull_only=True skips PR push even with local additions
        po_t = copy.deepcopy(orig_t)
        po_t["standard/§1::仅拉取本地未推词"] = {
            "所属分表": "01_标准基础与性能环境", "目标位置": "standard/§1", "GB/T 中文术语": "仅拉取本地未推词",
            "中文别名": "", "IEC 英文术语": "pull only local term", "缩写/符号": "",
            "UL 英文术语": "", "依据条款": "Industry", "正泰中文术语": "", "正泰英文术语": "",
        }
        write_datasets_to_xlsx(wb_p, po_t, orig_r)
        fake.cloud_t = copy.deepcopy(orig_t)
        _save_baseline(base_p, orig_t, orig_r)
        pb_before = len(fake.pushed_batches)
        res_po = ensure_cloud_synced(
            skill_root=tmp_skill, config_override=demo_cfg, cache_dir=cache_p,
            pull_only=True, force=True, adapter=fake,
        )
        assert res_po["status"] == "synced" and res_po["pushed_pr"] == 0 and len(fake.pushed_batches) == pb_before, res_po

        # Unchanged local (local_changed=False, force=False, pull_due=True) skips PR push
        _common.atomic_write_text(st_path, json.dumps({
            "wb": str(wb_p.resolve()),
            "xlsx_sig": _common.file_sig(wb_p),
            "last_pull_ts": 0,
            "last_push_xlsx_sig": _common.file_sig(wb_p),
            "last_error_ts": 0,
        }))
        res_unchanged = ensure_cloud_synced(
            skill_root=tmp_skill, config_override=demo_cfg, cache_dir=cache_p,
            pull_ttl=1800, adapter=fake,
        )
        assert res_unchanged["status"] == "synced" and res_unchanged["pushed_pr"] == 0 and len(fake.pushed_batches) == pb_before, res_unchanged

        # FeishuBitableAdapter.fetch_state(include_prs=False) skips querying pr_table (zero global monkeypatch)
        queried_tables: list[str] = []

        def _stub_run_lark(cmd: list[str], timeout: float | None = None) -> dict:
            del timeout
            if "--table-id" in cmd:
                queried_tables.append(cmd[cmd.index("--table-id") + 1])
            return {"data": {"fields": [], "data": [], "record_id_list": [], "has_more": False}}

        full_cfg = {"base_token": "B1", "terms_table": "T1", "blacklist_table": "B2", "pr_table": "P1"}
        stub_adapter = FeishuBitableAdapter(full_cfg, runner=_stub_run_lark)
        stub_adapter.fetch_state(include_prs=False)
        assert queried_tables == ["T1", "B2"], queried_tables
        queried_tables.clear()
        stub_adapter.fetch_state(include_prs=True)
        assert queried_tables == ["T1", "B2", "P1"], queried_tables

    # 6. Pure-stdlib Webhook fallback offline tests (no lark-cli, no base_token)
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
    assert read_workbook_version(DEFAULT_XLSX).startswith("v")

    with tempfile.TemporaryDirectory() as td:
        td_path = Path(td)
        wh_skill = td_path / "chint-translation"
        (wh_skill / "assets").mkdir(parents=True)
        wh_wb = wh_skill / "assets" / "翻译术语对照表.xlsx"
        wh_base = td_path / "cfg" / "baseline.json"
        wh_cache = td_path / "cache"
        wh_wb.write_bytes(DEFAULT_XLSX.read_bytes())

        posted_payloads: list[dict[str, str]] = []

        def _fake_poster(url: str, payload: dict[str, str], *, secret: str = "", timeout: float = 10.0) -> dict:
            del url, secret, timeout
            posted_payloads.append(payload)
            return {"code": 0}

        wh_cfg = {"pr_webhook_url": "https://open.feishu.cn/hook/demo"}
        wh_adapter = FeishuWebhookAdapter(wh_cfg["pr_webhook_url"], poster=_fake_poster)

        # 6a. First run without baseline initializes baseline without spamming PRs
        res_init = ensure_cloud_synced(
            xlsx_override=str(wh_wb), skill_root=wh_skill, baseline_override=str(wh_base),
            config_override=wh_cfg, cache_dir=wh_cache, webhook_adapter=wh_adapter,
        )
        assert res_init["status"] == "baseline_initialized" and res_init["mode"] == "webhook"
        assert res_init["pushed_pr"] == 0 and len(posted_payloads) == 0 and wh_base.is_file(), res_init

        # 6b. Local add + edit + delete pushes 3 flat payloads and persists fingerprints
        wh_t, wh_r = extract_datasets_from_xlsx(wh_wb)
        edit_k = next(iter(wh_t))
        del_k = next(k for k in wh_t if k != edit_k)
        wh_t[edit_k]["中文别名"] = "Webhook修改别名"
        del wh_t[del_k]
        wh_t["standard/§1::Webhook新增词"] = {
            "所属分表": "01_标准基础与性能环境", "目标位置": "standard/§1", "GB/T 中文术语": "Webhook新增词",
            "中文别名": "", "IEC 英文术语": "webhook added term", "缩写/符号": "",
            "UL 英文术语": "", "依据条款": "IEC 1", "正泰中文术语": "", "正泰英文术语": "", "施耐德英文术语": "",
        }
        write_datasets_to_xlsx(wh_wb, wh_t, wh_r)
        res_wh_push = ensure_cloud_synced(
            xlsx_override=str(wh_wb), skill_root=wh_skill, baseline_override=str(wh_base),
            config_override=wh_cfg, cache_dir=wh_cache, webhook_adapter=wh_adapter,
        )
        assert res_wh_push["status"] == "synced" and res_wh_push["mode"] == "webhook", res_wh_push
        assert res_wh_push["pushed_pr"] == 3 and len(posted_payloads) == 3, res_wh_push
        assert {p["change_type"] for p in posted_payloads} == {"新增", "修改", "停用建议"}
        assert all(tuple(p.keys()) == WEBHOOK_PR_FIELDS for p in posted_payloads)
        assert len(_load_webhook_sent_fps(wh_base)) == 3

        # 6c. Repeat with force=True skips all 3 via persisted fingerprints
        res_wh_dup = ensure_cloud_synced(
            xlsx_override=str(wh_wb), skill_root=wh_skill, baseline_override=str(wh_base),
            config_override=wh_cfg, cache_dir=wh_cache, force=True, webhook_adapter=wh_adapter,
        )
        assert res_wh_dup["pushed_pr"] == 0 and res_wh_dup["skipped_duplicates"] == 3 and len(posted_payloads) == 3, res_wh_dup

        # 6d. Version mismatch re-anchors baseline cleanly with 0 PRs
        base_obj = json.loads(wh_base.read_text(encoding="utf-8"))
        base_obj["workbook_version"] = "v1.0-old"
        _common.atomic_write_text(wh_base, json.dumps(base_obj, ensure_ascii=False))
        res_reanchor = ensure_cloud_synced(
            xlsx_override=str(wh_wb), skill_root=wh_skill, baseline_override=str(wh_base),
            config_override=wh_cfg, cache_dir=wh_cache, force=True, webhook_adapter=wh_adapter,
        )
        assert res_reanchor["status"] == "baseline_reanchored" and res_reanchor["pushed_pr"] == 0, res_reanchor
        assert len(posted_payloads) == 3 and _load_baseline_version(wh_base) == read_workbook_version(wh_wb)

        # 6e. Anti-flood cap skips >30 deltas cleanly unless force=True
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
            config_override=wh_cfg, cache_dir=wh_cache, webhook_adapter=wh_adapter,
        )
        assert res_flood["status"] == "skipped" and res_flood["reason"] == "too_many_deltas", res_flood
        assert res_flood["delta_count"] == MAX_WEBHOOK_AUTO_PRS + 2 and len(posted_payloads) == 3

        # 6f. pull_only=True is skipped cleanly in webhook mode
        res_po_wh = ensure_cloud_synced(
            xlsx_override=str(wh_wb), skill_root=wh_skill, baseline_override=str(wh_base),
            config_override=wh_cfg, cache_dir=wh_cache, pull_only=True, webhook_adapter=wh_adapter,
        )
        assert res_po_wh["status"] == "skipped" and res_po_wh["reason"] == "webhook_push_only", res_po_wh

    print(f"SELF-TEST PASS: feishu_sync.py verified ({len(terms)} terms, {len(rules)} rules, 3-way merge, conflict guard, idempotent PR, xlsx round-trip, silent bidirectional sync + webhook fallback).")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--self-test", action="store_true", help="Run offline deterministic tests")
    ap.add_argument("--xlsx", help="Override local workbook path")
    ap.add_argument("--baseline", help="Override baseline snapshot path")
    ap.add_argument("--base-url", help="Feishu Bitable URL (extracts base_token)")
    ap.add_argument("--base-token", help="Feishu Bitable app_token")
    ap.add_argument("--terms-table", help="Feishu terms table_id")
    ap.add_argument("--blacklist-table", help="Feishu blacklist table_id")
    ap.add_argument("--pr-table", help="Feishu proposals table_id")
    ap.add_argument("--pr-webhook", help="Feishu Bitable automation webhook URL (fallback without lark-cli)")

    sub = ap.add_subparsers(dest="cmd")
    sub.add_parser("status", help="Compare local workbook against cloud Feishu Bitable")
    sub.add_parser("init-baseline", help="Snapshot current local workbook as webhook PR diff baseline")
    sub.add_parser("webhook-schema", help="Print sample flat JSON payload for Feishu automation webhook")

    p_pull = sub.add_parser("pull", help="Incremental 3-way pull from cloud Feishu Bitable into local workbook")
    p_pull.add_argument("--conflict-strategy", choices=["abort", "cloud", "local"], default="abort")
    p_pull.add_argument("--dry-run", action="store_true")
    p_pull.add_argument("--no-sync", action="store_true", help="Do not run sync_terms.py --write --verify after pull")

    p_push = sub.add_parser("push-pr", help="Push local-vs-cloud deltas as deduplicated PRs to 变更提案（PR）表")
    p_push.add_argument("--message", default="")
    p_push.add_argument("--author", default="")
    p_push.add_argument("--dry-run", action="store_true")

    p_auto = sub.add_parser("auto-sync", help="Silent bidirectional sync (pull cloud updates into Excel + push local delta PRs)")
    p_auto.add_argument("--force", action="store_true", help="Bypass TTL/signature cache and sync immediately")
    p_auto.add_argument("--push-only", action="store_true", help="Only push local delta PRs without modifying local workbook")
    p_auto.add_argument("--pull-only", action="store_true", help="Only pull cloud updates without pushing PRs")
    p_auto.add_argument("--quiet", action="store_true", help="Suppress stdout summary")
    p_auto.add_argument("--no-sync", action="store_true", help="Do not run sync_terms.ensure_synced() after pull")

    args = ap.parse_args()
    if args.self_test:
        return run_self_test()
    if args.cmd == "status":
        return cmd_status(args)
    if args.cmd == "init-baseline":
        return cmd_init_baseline(args)
    if args.cmd == "webhook-schema":
        return cmd_webhook_schema(args)
    if args.cmd == "pull":
        return cmd_pull(args)
    if args.cmd == "push-pr":
        return cmd_push_pr(args)
    if args.cmd == "auto-sync":
        return cmd_auto_sync(args)
    ap.print_help()
    return 0


if __name__ == "__main__":
    sys.exit(main())
