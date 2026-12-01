#!/usr/bin/env python3
"""Feishu Bitable sync engine for chint-translation term bank.

Architecture:
- Cloud Feishu Bitable has 3 tables:
  1. 主术语表 (terms): authoritative published core terminology (Sheets 01–06, 09)
  2. 翻译禁忌与防呆表 (blacklist): authoritative published blacklist/redlines (Sheet 08)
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
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

SKILL_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_XLSX = SKILL_ROOT / "assets" / "翻译术语对照表.xlsx"
DEFAULT_BASELINE = SKILL_ROOT / ".feishu_baseline.json"
DEFAULT_CONFIG = Path.home() / ".config" / "chint-translation" / "feishu.json"

CORE_SHEETS = ("01", "02", "03", "04", "05", "06", "09")
BLACKLIST_SHEET = "08_翻译禁忌与防呆词库"

SHEET_LOC_DEFAULTS = {
    "01_产品名称与系列": "standard/§1",
    "02_电气性能与参数": "standard/§2.2",
    "03_脱扣器与智能控制器": "acb/§2",
    "04_内部与外部附件机构": "acb/§3.1",
    "05_安装接线与结构尺寸": "standard/§1",
    "06_环境条件与标准认证": "standard/§1",
    "09_IEC附录专用术语": "annex",
}

TERM_FIELDS = (
    "所属分表",
    "目标位置",
    "中文标准术语",
    "中文别名/俗名",
    "IEC/标准英文",
    "英文缩写/符号",
    "UL/北美对应词",
    "标准依据与条款",
    "正泰内部翻译",
)

BLACKLIST_FIELDS = (
    "目标位置",
    "缺陷分类或规则类型",
    "禁用模式",
    "标准推荐译法",
    "中文说明",
)

# Bitable 3-table schema (real lark-cli v1.0.97 +table-create field shape)
SCHEMA: dict[str, dict] = {
    "terms": {
        "table_name": "主术语表",
        "fields": [
            {"name": "term_key", "type": "text"},
            {"name": "所属分表", "type": "select", "multiple": False, "options": [
                {"name": "01_产品名称与系列"}, {"name": "02_电气性能与参数"}, {"name": "03_脱扣器与智能控制器"},
                {"name": "04_内部与外部附件机构"}, {"name": "05_安装接线与结构尺寸"}, {"name": "06_环境条件与标准认证"},
                {"name": "09_IEC附录专用术语"},
            ]},
            {"name": "目标位置", "type": "select", "multiple": False, "options": [
                {"name": "standard/§1"}, {"name": "standard/§2.2"}, {"name": "standard/§4"},
                {"name": "acb/§2"}, {"name": "acb/§3.1"}, {"name": "mccb/§2"}, {"name": "mccb/§3"}, {"name": "annex"},
            ]},
            {"name": "中文标准术语", "type": "text"},
            {"name": "中文别名/俗名", "type": "text"},
            {"name": "IEC/标准英文", "type": "text"},
            {"name": "英文缩写/符号", "type": "text"},
            {"name": "UL/北美对应词", "type": "text"},
            {"name": "标准依据与条款", "type": "text"},
            {"name": "正泰内部翻译", "type": "text"},
            {"name": "生效状态", "type": "select", "multiple": False, "options": [
                {"name": "已发布"}, {"name": "已停用"},
            ]},
            {"name": "备注", "type": "text"},
        ],
    },
    "blacklist": {
        "table_name": "翻译禁忌与防呆表",
        "fields": [
            {"name": "rule_key", "type": "text"},
            {"name": "目标位置", "type": "select", "multiple": False, "options": [
                {"name": "blacklist/common"}, {"name": "blacklist/competitor"}, {"name": "blacklist/zh"},
                {"name": "blacklist/acb"}, {"name": "blacklist/mccb"},
            ]},
            {"name": "缺陷分类或规则类型", "type": "text"},
            {"name": "禁用模式", "type": "text"},
            {"name": "标准推荐译法", "type": "text"},
            {"name": "中文说明", "type": "text"},
            {"name": "生效状态", "type": "select", "multiple": False, "options": [
                {"name": "已发布"}, {"name": "已停用"},
            ]},
        ],
    },
    "proposals": {
        "table_name": "变更提案（PR）表",
        "fields": [
            {"name": "pr_fingerprint", "type": "text"},
            {"name": "目标表", "type": "select", "multiple": False, "options": [
                {"name": "主术语表"}, {"name": "翻译禁忌与防呆表"},
            ]},
            {"name": "记录主键", "type": "text"},
            {"name": "变更类型", "type": "select", "multiple": False, "options": [
                {"name": "新增"}, {"name": "修改"}, {"name": "停用建议"},
            ]},
            {"name": "变更字段摘要", "type": "text"},
            {"name": "变更前内容", "type": "text"},
            {"name": "变更后内容", "type": "text"},
            {"name": "提交人", "type": "text"},
            {"name": "提交时间", "type": "text"},
            {"name": "变更说明", "type": "text"},
            {"name": "审核状态", "type": "select", "multiple": False, "options": [
                {"name": "待审核"}, {"name": "已采纳"}, {"name": "已驳回"},
            ]},
        ],
    },
}

SELECT_FIELDS: dict[str, set[str]] = {
    key: {f["name"] for f in spec["fields"] if f["type"] == "select"}
    for key, spec in SCHEMA.items()
}


# ---------------------------------------------------------------- helpers

def _norm(val: object) -> str:
    if val is None:
        return ""
    return re.sub(r"\r?\n", " ", str(val)).strip()


def make_term_key(sheet: str, loc: str, zh: str) -> str:
    scope = loc or f"sheet:{sheet}"
    return f"{scope}::{zh}"


def make_rule_key(loc: str, pat: str) -> str:
    return f"{loc}::{pat}"


def canonical_record(rec: dict, fields: tuple[str, ...]) -> dict[str, str]:
    return {f: _norm(rec.get(f, "")) for f in fields}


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


# ---------------------------------------------------------------- xlsx I/O

def _read_xlsx_stdlib(path: Path) -> dict[str, list[list[str]]]:
    sys.path.insert(0, str(SKILL_ROOT / "scripts"))
    import sync_terms  # local sibling pure-stdlib reader
    return sync_terms.read_xlsx_stdlib(path)


def extract_datasets_from_xlsx(xlsx_path: Path) -> tuple[dict[str, dict[str, str]], dict[str, dict[str, str]]]:
    """Return (terms_by_key, rules_by_key) from local workbook."""
    sheets = _read_xlsx_stdlib(xlsx_path)
    terms: dict[str, dict[str, str]] = {}
    rules: dict[str, dict[str, str]] = {}

    for sheet_name, matrix in sheets.items():
        prefix = sheet_name[:2]
        if prefix in CORE_SHEETS:
            for row in matrix[1:]:
                def _g(idx: int) -> str:
                    return _norm(row[idx]) if idx < len(row) else ""

                zh = _g(0)
                if not zh:
                    continue
                loc = _g(7)
                rec = {
                    "所属分表": sheet_name,
                    "目标位置": loc,
                    "中文标准术语": zh,
                    "中文别名/俗名": _g(1),
                    "IEC/标准英文": _g(2),
                    "英文缩写/符号": _g(3),
                    "UL/北美对应词": _g(4),
                    "标准依据与条款": _g(5),
                    "正泰内部翻译": _g(6),
                }
                key = make_term_key(sheet_name, loc, zh)
                terms[key] = rec
        elif sheet_name == BLACKLIST_SHEET or prefix == "08":
            for row in matrix[1:]:
                def _g(idx: int) -> str:
                    return _norm(row[idx]) if idx < len(row) else ""

                pat = _g(0)
                loc = _g(5)
                status = _g(4)
                if not pat or not loc:
                    continue
                if status and status != "已发布":
                    continue
                rec = {
                    "目标位置": loc,
                    "缺陷分类或规则类型": _g(1),
                    "禁用模式": pat,
                    "标准推荐译法": _g(2),
                    "中文说明": _g(3),
                }
                key = make_rule_key(loc, pat)
                rules[key] = rec

    return terms, rules


def _write_xlsx_stdlib(sheets_data: list[tuple[str, list[list[str]], set[int]]], out_path: Path) -> None:
    """Write a valid .xlsx file using pure Python stdlib (zipfile + ElementTree).

    Preserves clean multi-sheet workbooks without requiring openpyxl.
    If openpyxl IS installed and out_path already exists, prefer in-place openpyxl update
    to preserve custom fonts/borders/column widths!
    """
    ns_main = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"
    ns_r = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"

    def col_letter(idx: int) -> str:
        s = ""
        while idx > 0:
            idx, rem = divmod(idx - 1, 26)
            s = chr(65 + rem) + s
        return s

    out_path.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(out_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        ct_overrides = [
            '<Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>',
        ]
        wb_sheets = []
        wb_rels = []
        for idx, (name, matrix, hidden_cols) in enumerate(sheets_data, 1):
            ct_overrides.append(
                f'<Override PartName="/xl/worksheets/sheet{idx}.xml" '
                'ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>'
            )
            esc_name = ET.Element("s", {"n": name}).attrib["n"]
            wb_sheets.append(f'<sheet name="{_xml_esc(esc_name)}" sheetId="{idx}" r:id="rId{idx}"/>')
            wb_rels.append(
                f'<Relationship Id="rId{idx}" '
                'Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" '
                f'Target="worksheets/sheet{idx}.xml"/>'
            )

            cols_xml = ""
            if hidden_cols:
                cols_items = "".join(
                    f'<col min="{c}" max="{c}" width="18" hidden="1" customWidth="1"/>'
                    for c in sorted(hidden_cols)
                )
                cols_xml = f"<cols>{cols_items}</cols>"

            rows_xml_parts = []
            for r_i, row_vals in enumerate(matrix, 1):
                cells_xml = []
                for c_i, val in enumerate(row_vals, 1):
                    if val == "":
                        continue
                    ref = f"{col_letter(c_i)}{r_i}"
                    cells_xml.append(
                        f'<c r="{ref}" t="inlineStr"><is><t xml:space="preserve">{_xml_esc(val)}</t></is></c>'
                    )
                rows_xml_parts.append(f'<row r="{r_i}">{"".join(cells_xml)}</row>')

            ws_xml = (
                '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
                f'<worksheet xmlns="{ns_main}">{cols_xml}<sheetData>{"".join(rows_xml_parts)}</sheetData></worksheet>'
            )
            zf.writestr(f"xl/worksheets/sheet{idx}.xml", ws_xml.encode("utf-8"))

        zf.writestr(
            "[Content_Types].xml",
            (
                '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
                '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
                '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
                '<Default Extension="xml" ContentType="application/xml"/>'
                f'{"".join(ct_overrides)}</Types>'
            ).encode("utf-8"),
        )
        zf.writestr(
            "_rels/.rels",
            (
                '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
                '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
                '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/>'
                '</Relationships>'
            ).encode("utf-8"),
        )
        zf.writestr(
            "xl/workbook.xml",
            (
                '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
                f'<workbook xmlns="{ns_main}" xmlns:r="{ns_r}"><sheets>{"".join(wb_sheets)}</sheets></workbook>'
            ).encode("utf-8"),
        )
        zf.writestr(
            "xl/_rels/workbook.xml.rels",
            (
                '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
                '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
                f'{"".join(wb_rels)}</Relationships>'
            ).encode("utf-8"),
        )


def _xml_esc(text: str) -> str:
    return (
        text.replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
    )


def write_datasets_to_xlsx(
    xlsx_path: Path,
    merged_terms: dict[str, dict[str, str]],
    merged_rules: dict[str, dict[str, str]],
) -> None:
    """Update workbook in place with merged core terms & blacklist rows, preserving untouched sheets (00, 07)."""
    existing = _read_xlsx_stdlib(xlsx_path) if xlsx_path.exists() else {}

    by_sheet: dict[str, list[dict[str, str]]] = {}
    for rec in merged_terms.values():
        s_name = rec.get("所属分表") or "01_产品名称与系列"
        by_sheet.setdefault(s_name, []).append(rec)

    core_headers = ["中文标准术语", "中文别名/俗名", "IEC/标准英文", "英文缩写/符号", "UL/北美对应词", "标准依据与条款（GB 条 / IEC 2024 条）", "正泰内部翻译", "目标位置"]
    bl_headers = ["禁用模式", "缺陷分类 / 作用域或规则类型", "标准推荐译法", "中文说明 / 业务备注", "生效状态", "目标位置"]

    # Try openpyxl first to preserve styling when available
    try:
        import openpyxl  # type: ignore

        if xlsx_path.exists():
            wb = openpyxl.load_workbook(xlsx_path)
            for s_name in wb.sheetnames:
                prefix = s_name[:2]
                ws = wb[s_name]
                if prefix in CORE_SHEETS:
                    # Keep row order of existing keys, append new ones
                    existing_order = []
                    for r in range(2, ws.max_row + 1):
                        zh = _norm(ws.cell(r, 1).value)
                        loc = _norm(ws.cell(r, 8).value)
                        if zh:
                            existing_order.append(make_term_key(s_name, loc, zh))
                    rank = {k: i for i, k in enumerate(existing_order)}
                    rows = sorted(by_sheet.get(s_name, []), key=lambda x: rank.get(make_term_key(s_name, x["目标位置"], x["中文标准术语"]), len(rank)))
                    for r in range(2, ws.max_row + 2):
                        for c in range(1, 9):
                            ws.cell(r, c).value = None
                    for idx, rec in enumerate(rows, 2):
                        vals = [
                            rec["中文标准术语"], rec["中文别名/俗名"] or None, rec["IEC/标准英文"],
                            rec["英文缩写/符号"] or None, rec["UL/北美对应词"] or None,
                            rec["标准依据与条款"] or None, rec["正泰内部翻译"] or None, rec["目标位置"] or None,
                        ]
                        for c, v in enumerate(vals, 1):
                            ws.cell(idx, c).value = v
                elif s_name == BLACKLIST_SHEET or prefix == "08":
                    existing_order = []
                    for r in range(2, ws.max_row + 1):
                        pat = _norm(ws.cell(r, 1).value)
                        loc = _norm(ws.cell(r, 6).value)
                        if pat and loc:
                            existing_order.append(make_rule_key(loc, pat))
                    rank = {k: i for i, k in enumerate(existing_order)}
                    rows = sorted(merged_rules.values(), key=lambda x: rank.get(make_rule_key(x["目标位置"], x["禁用模式"]), len(rank)))
                    for r in range(2, ws.max_row + 2):
                        for c in range(1, 7):
                            ws.cell(r, c).value = None
                    for idx, rec in enumerate(rows, 2):
                        vals = [
                            rec["禁用模式"], rec["缺陷分类或规则类型"], rec["标准推荐译法"],
                            rec["中文说明"], "已发布", rec["目标位置"],
                        ]
                        for c, v in enumerate(vals, 1):
                            ws.cell(idx, c).value = v
            wb.save(xlsx_path)
            return
    except ImportError:
        pass

    # Pure-stdlib fallback writer
    sheet_order = list(existing.keys()) or [
        "00_版本说明", "01_产品名称与系列", "02_电气性能与参数", "03_脱扣器与智能控制器",
        "04_内部与外部附件机构", "05_安装接线与结构尺寸", "06_环境条件与标准认证",
        "07_样本高频句式与栏目", BLACKLIST_SHEET, "09_IEC附录专用术语",
    ]
    out_sheets: list[tuple[str, list[list[str]], set[int]]] = []
    for s_name in sheet_order:
        prefix = s_name[:2]
        if prefix in CORE_SHEETS:
            hdr = existing[s_name][0] if existing.get(s_name) else core_headers
            mat = [hdr]
            for rec in by_sheet.get(s_name, []):
                mat.append([
                    rec["中文标准术语"], rec["中文别名/俗名"], rec["IEC/标准英文"],
                    rec["英文缩写/符号"], rec["UL/北美对应词"], rec["标准依据与条款"],
                    rec["正泰内部翻译"], rec["目标位置"],
                ])
            out_sheets.append((s_name, mat, {8}))
        elif s_name == BLACKLIST_SHEET or prefix == "08":
            hdr = existing[s_name][0] if existing.get(s_name) else bl_headers
            mat = [hdr]
            for rec in merged_rules.values():
                mat.append([
                    rec["禁用模式"], rec["缺陷分类或规则类型"], rec["标准推荐译法"],
                    rec["中文说明"], "已发布", rec["目标位置"],
                ])
            out_sheets.append((s_name, mat, {6}))
        else:
            out_sheets.append((s_name, existing.get(s_name, []), set()))
    _write_xlsx_stdlib(out_sheets, xlsx_path)


# ---------------------------------------------------------------- 3-way merge & PR delta

def three_way_merge(
    base: dict[str, dict[str, str]],
    local: dict[str, dict[str, str]],
    cloud: dict[str, dict[str, str]],
    fields: tuple[str, ...],
    conflict_strategy: str = "abort",
) -> tuple[dict[str, dict[str, str]], dict]:
    """Perform a non-destructive 3-way incremental merge.

    - Keys added/updated in cloud only -> adopted cleanly (no duplicates).
    - Keys added/updated in local only -> preserved cleanly (local-first).
    - Keys modified identically -> converged cleanly.
    - Keys modified differently on both sides -> recorded in `conflicts` (aborts unless strategy is 'cloud' or 'local').
    """
    merged: dict[str, dict[str, str]] = {}
    stats = {"cloud_added": 0, "cloud_updated": 0, "local_preserved": 0, "unchanged": 0, "conflicts": []}

    all_keys = list(dict.fromkeys(list(local.keys()) + list(cloud.keys())))
    for k in all_keys:
        b = canonical_record(base[k], fields) if k in base else None
        l = canonical_record(local[k], fields) if k in local else None
        c = canonical_record(cloud[k], fields) if k in cloud else None

        if l is not None and c is None:
            # Local-only (either newly added locally or deleted in cloud; keep local-first)
            merged[k] = copy.deepcopy(local[k])
            if b is None or l != b:
                stats["local_preserved"] += 1
            else:
                stats["unchanged"] += 1
        elif c is not None and l is None:
            merged[k] = copy.deepcopy(cloud[k])
            stats["cloud_added"] += 1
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


def compute_pr_deltas(
    target_table: str,
    local: dict[str, dict[str, str]],
    cloud: dict[str, dict[str, str]],
    fields: tuple[str, ...],
    pending_fingerprints: set[str],
    author: str,
    note: str,
) -> tuple[list[dict], int]:
    """Compute idempotent PR payloads for local records differing from cloud."""
    proposals: list[dict] = []
    skipped_dup = 0
    now = dt.datetime.now(dt.timezone.utc).astimezone().strftime("%Y-%m-%d %H:%M:%S")

    for k, l_raw in local.items():
        l = canonical_record(l_raw, fields)
        c = canonical_record(cloud[k], fields) if k in cloud else None
        if c is None:
            ctype = "新增"
            changed_fields = list(fields)
            before_json = ""
        elif l != c:
            ctype = "修改"
            changed_fields = [f for f in fields if l.get(f, "") != c.get(f, "")]
            before_json = json.dumps(c, ensure_ascii=False, sort_keys=True)
        else:
            continue

        fp = fingerprint_pr(target_table, k, ctype, l)
        if fp in pending_fingerprints:
            skipped_dup += 1
            continue

        proposals.append({
            "pr_fingerprint": fp,
            "目标表": target_table,
            "记录主键": k,
            "变更类型": ctype,
            "变更字段摘要": ", ".join(changed_fields),
            "变更前内容": before_json,
            "变更后内容": json.dumps(l, ensure_ascii=False, sort_keys=True),
            "提交人": author,
            "提交时间": now,
            "变更说明": note or f"Local {ctype} via feishu_sync.py",
            "审核状态": "待审核",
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
    }
    for k, env_k in env_map.items():
        if os.environ.get(env_k):
            cfg[k] = os.environ[env_k].strip()
    if getattr(args, "base_url", None):
        cfg["base_token"] = parse_base_token(args.base_url)
    for k in env_map:
        val = getattr(args, k, None)
        if val:
            cfg[k] = parse_base_token(val) if k == "base_token" else val.strip()
    return cfg


def _run_lark(cmd: list[str]) -> dict:
    env = dict(os.environ)
    env["LARK_CLI_NO_PROXY_WARN"] = "1"
    res = subprocess.run(["lark-cli", *cmd], capture_output=True, text=True, env=env)
    if res.returncode != 0:
        raise RuntimeError(f"lark-cli failed ({res.returncode}): {res.stderr.strip() or res.stdout.strip()}")
    data = json.loads(res.stdout)
    if isinstance(data, dict) and data.get("ok") is False:
        raise RuntimeError(f"lark-cli API error: {data.get('error')}")
    return data


def discover_tables(base_token: str) -> dict[str, str]:
    resp = _run_lark(["base", "+table-list", "--base-token", base_token, "--json"])
    tables = resp.get("data", resp).get("tables", [])
    name_to_id = {t.get("name", ""): t.get("id", "") for t in tables}
    out: dict[str, str] = {}
    if SCHEMA["terms"]["table_name"] in name_to_id:
        out["terms_table"] = name_to_id[SCHEMA["terms"]["table_name"]]
    if SCHEMA["blacklist"]["table_name"] in name_to_id:
        out["blacklist_table"] = name_to_id[SCHEMA["blacklist"]["table_name"]]
    if SCHEMA["proposals"]["table_name"] in name_to_id:
        out["pr_table"] = name_to_id[SCHEMA["proposals"]["table_name"]]
    return out


def _decode_record_list_matrix(payload: dict) -> list[dict[str, object]]:
    fields = payload.get("fields", [])
    rows = payload.get("data", [])
    out: list[dict[str, object]] = []
    for row in rows:
        rec = {fields[i]: row[i] if i < len(row) else None for i in range(len(fields))}
        out.append(rec)
    return out


def _fetch_table_records(base_token: str, table_id: str) -> list[dict[str, object]]:
    records: list[dict[str, object]] = []
    offset = 0
    limit = 200
    while True:
        cmd = [
            "base", "+record-list",
            "--base-token", base_token,
            "--table-id", table_id,
            "--limit", str(limit),
            "--offset", str(offset),
            "--json",
        ]
        resp = _run_lark(cmd)
        payload = resp.get("data", resp)
        batch = _decode_record_list_matrix(payload)
        records.extend(batch)
        if not payload.get("has_more") or not batch:
            break
        offset += len(batch)
    return records


def _extract_field_text(val: object) -> str:
    if val is None:
        return ""
    if isinstance(val, list):
        return "".join(x.get("text", str(x)) if isinstance(x, dict) else str(x) for x in val).strip()
    if isinstance(val, dict):
        return str(val.get("text", val)).strip()
    return str(val).strip()


def fetch_cloud_state(cfg: dict[str, str]) -> tuple[dict[str, dict[str, str]], dict[str, dict[str, str]], set[str]]:
    base_token = cfg.get("base_token", "")
    if not base_token:
        raise SystemExit(
            "[config] Missing Feishu Bitable base_token. Pass --base-url / --base-token, "
            f"set CHINT_FEISHU_BASE_TOKEN, or save to {DEFAULT_CONFIG}."
        )
    if not (cfg.get("terms_table") and cfg.get("blacklist_table")):
        discovered = discover_tables(base_token)
        for k, v in discovered.items():
            cfg.setdefault(k, v)
    if not cfg.get("terms_table") or not cfg.get("blacklist_table"):
        raise SystemExit(
            "[config] Could not find 主术语表 / 翻译禁忌与防呆表 in Base "
            f"{base_token}. Run init-base first or set table IDs."
        )

    cloud_terms: dict[str, dict[str, str]] = {}
    for f in _fetch_table_records(base_token, cfg["terms_table"]):
        status = _extract_field_text(f.get("生效状态", "已发布"))
        if status and status != "已发布":
            continue
        zh = _extract_field_text(f.get("中文标准术语"))
        sheet = _extract_field_text(f.get("所属分表"))
        loc = _extract_field_text(f.get("目标位置"))
        if not zh:
            continue
        key = _extract_field_text(f.get("term_key")) or make_term_key(sheet, loc, zh)
        cloud_terms[key] = {k: _extract_field_text(f.get(k)) for k in TERM_FIELDS}

    cloud_rules: dict[str, dict[str, str]] = {}
    for f in _fetch_table_records(base_token, cfg["blacklist_table"]):
        status = _extract_field_text(f.get("生效状态", "已发布"))
        if status and status != "已发布":
            continue
        pat = _extract_field_text(f.get("禁用模式"))
        loc = _extract_field_text(f.get("目标位置"))
        if not pat or not loc:
            continue
        key = _extract_field_text(f.get("rule_key")) or make_rule_key(loc, pat)
        cloud_rules[key] = {k: _extract_field_text(f.get(k)) for k in BLACKLIST_FIELDS}

    pending_fps: set[str] = set()
    if cfg.get("pr_table"):
        for f in _fetch_table_records(base_token, cfg["pr_table"]):
            if _extract_field_text(f.get("审核状态")) == "待审核":
                fp = _extract_field_text(f.get("pr_fingerprint"))
                if fp:
                    pending_fps.add(fp)

    return cloud_terms, cloud_rules, pending_fps


# ---------------------------------------------------------------- commands

def cmd_schema() -> int:
    print(json.dumps(SCHEMA, ensure_ascii=False, indent=2))
    return 0


def _format_record_for_lark(table_key: str, raw: dict) -> dict:
    """Omit empty/None fields and wrap select fields as single-element lists for lark-cli."""
    sel = SELECT_FIELDS.get(table_key, set())
    out: dict = {}
    for k, v in raw.items():
        if v in ("", None, []):
            continue
        if k in sel:
            out[k] = v if isinstance(v, list) else [str(v)]
        else:
            out[k] = v
    return out


def _save_config_file(cfg: dict[str, str]) -> None:
    DEFAULT_CONFIG.parent.mkdir(parents=True, exist_ok=True)
    DEFAULT_CONFIG.write_text(json.dumps(cfg, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def cmd_init_base(args: argparse.Namespace) -> int:
    xlsx_path = Path(args.xlsx) if args.xlsx else DEFAULT_XLSX
    terms, rules = extract_datasets_from_xlsx(xlsx_path)
    cfg = _load_config(args)
    target_base = cfg.get("base_token", "")
    plan = {
        "mode": "existing-base" if target_base else "new-base",
        "base_token": target_base or "(new)",
        "title": args.title,
        "delete_table": args.delete_table or "",
        "save_config": bool(args.save_config),
        "tables": [
            {"key": "terms", "name": SCHEMA["terms"]["table_name"], "fields": len(SCHEMA["terms"]["fields"]), "seed_rows": len(terms) if args.seed else 0},
            {"key": "blacklist", "name": SCHEMA["blacklist"]["table_name"], "fields": len(SCHEMA["blacklist"]["fields"]), "seed_rows": len(rules) if args.seed else 0},
            {"key": "proposals", "name": SCHEMA["proposals"]["table_name"], "fields": len(SCHEMA["proposals"]["fields"]), "seed_rows": 0},
        ],
    }
    if args.dry_run:
        print("[DRY-RUN] Planned Feishu Bitable initialization (0 API calls made):")
        print(json.dumps(plan, ensure_ascii=False, indent=2))
        return 0

    if not target_base:
        created_base = _run_lark(["base", "+base-create", "--name", args.title])
        target_base = (
            created_base.get("data", created_base).get("app", {}).get("app_token")
            or created_base.get("data", created_base).get("base_token")
            or created_base.get("app_token")
        )
        if not target_base:
            raise RuntimeError(f"Unexpected +base-create output: {created_base}")

    existing_tables = discover_tables(target_base)
    key_to_cfg = {"terms": "terms_table", "blacklist": "blacklist_table", "proposals": "pr_table"}
    table_ids: dict[str, str] = {}
    for key, spec in SCHEMA.items():
        cfg_k = key_to_cfg[key]
        if cfg_k in existing_tables:
            table_ids[key] = existing_tables[cfg_k]
            continue
        t_resp = _run_lark([
            "base", "+table-create",
            "--base-token", target_base,
            "--name", spec["table_name"],
            "--fields", json.dumps(spec["fields"], ensure_ascii=False),
            "--json",
        ])
        d_obj = t_resp.get("data", t_resp)
        t_id = d_obj.get("table_id") or d_obj.get("table", {}).get("id") or d_obj.get("id")
        if not t_id:
            raise RuntimeError(f"Unexpected +table-create output for {key}: {t_resp}")
        table_ids[key] = t_id

    if args.seed:
        term_records = [
            _format_record_for_lark("terms", {"term_key": k, **v, "生效状态": "已发布"})
            for k, v in terms.items()
        ]
        bl_records = [
            _format_record_for_lark("blacklist", {"rule_key": k, **v, "生效状态": "已发布"})
            for k, v in rules.items()
        ]
        for table_key, recs in (("terms", term_records), ("blacklist", bl_records)):
            for i in range(0, len(recs), 200):
                _run_lark([
                    "base", "+record-batch-create",
                    "--base-token", target_base,
                    "--table-id", table_ids[table_key],
                    "--json", json.dumps({"create_records": recs[i : i + 200]}, ensure_ascii=False),
                ])

    if args.delete_table:
        _run_lark([
            "base", "+table-delete",
            "--base-token", target_base,
            "--table-id", args.delete_table,
            "--yes",
            "--json",
        ])

    if args.save_config:
        _save_config_file({
            "base_token": target_base,
            "terms_table": table_ids["terms"],
            "blacklist_table": table_ids["blacklist"],
            "pr_table": table_ids["proposals"],
        })

    print(json.dumps({
        "base_token": target_base,
        "tables": table_ids,
        "seeded": bool(args.seed),
        "deleted_table": args.delete_table or "",
        "saved_config": str(DEFAULT_CONFIG) if args.save_config else "",
    }, ensure_ascii=False, indent=2))
    return 0


def _load_baseline(path: Path) -> tuple[dict, dict]:
    if not path.is_file():
        return {}, {}
    obj = json.loads(path.read_text(encoding="utf-8"))
    return obj.get("terms", {}), obj.get("rules", {})


def _save_baseline(path: Path, cloud_terms: dict, cloud_rules: dict) -> None:
    payload = {
        "updated_at": dt.datetime.now(dt.timezone.utc).astimezone().isoformat(),
        "terms": cloud_terms,
        "rules": cloud_rules,
    }
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def cmd_status(args: argparse.Namespace) -> int:
    cfg = _load_config(args)
    xlsx_path = Path(args.xlsx) if args.xlsx else DEFAULT_XLSX
    baseline_path = Path(args.baseline) if args.baseline else DEFAULT_BASELINE
    local_terms, local_rules = extract_datasets_from_xlsx(xlsx_path)
    base_terms, base_rules = _load_baseline(baseline_path)
    cloud_terms, cloud_rules, pending_fps = fetch_cloud_state(cfg)

    _, t_stats = three_way_merge(base_terms, local_terms, cloud_terms, TERM_FIELDS, "abort")
    _, r_stats = three_way_merge(base_rules, local_rules, cloud_rules, BLACKLIST_FIELDS, "abort")
    pr_t, dup_t = compute_pr_deltas("主术语表", local_terms, cloud_terms, TERM_FIELDS, pending_fps, "", "")
    pr_r, dup_r = compute_pr_deltas("翻译禁忌与防呆表", local_rules, cloud_rules, BLACKLIST_FIELDS, pending_fps, "", "")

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
    base_terms, base_rules = _load_baseline(baseline_path)
    cloud_terms, cloud_rules, _ = fetch_cloud_state(cfg)

    merged_terms, t_stats = three_way_merge(base_terms, local_terms, cloud_terms, TERM_FIELDS, args.conflict_strategy)
    merged_rules, r_stats = three_way_merge(base_rules, local_rules, cloud_rules, BLACKLIST_FIELDS, args.conflict_strategy)

    if (t_stats["conflicts"] or r_stats["conflicts"]) and args.conflict_strategy == "abort":
        print(json.dumps({"status": "CONFLICT_ABORT", "terms": t_stats, "blacklist": r_stats}, ensure_ascii=False, indent=2), file=sys.stderr)
        return 1

    if args.dry_run:
        print(json.dumps({"status": "DRY_RUN", "terms": t_stats, "blacklist": r_stats}, ensure_ascii=False, indent=2))
        return 0

    write_datasets_to_xlsx(xlsx_path, merged_terms, merged_rules)
    _save_baseline(baseline_path, cloud_terms, cloud_rules)
    print(json.dumps({"status": "PULLED", "terms": t_stats, "blacklist": r_stats}, ensure_ascii=False, indent=2))

    if not args.no_sync:
        sys.path.insert(0, str(SKILL_ROOT / "scripts"))
        import sync_terms  # local sibling pure-stdlib engine
        sync_res = sync_terms.ensure_synced(xlsx_override=str(xlsx_path))
        if sync_res.get("status") == "error":
            return 1
    return 0


def cmd_push_pr(args: argparse.Namespace) -> int:
    cfg = _load_config(args)
    if not cfg.get("pr_table") and not args.dry_run:
        discovered = discover_tables(cfg["base_token"])
        cfg.update({k: v for k, v in discovered.items() if k not in cfg})
    if not cfg.get("pr_table") and not args.dry_run:
        raise SystemExit("[config] Missing CHINT_FEISHU_PR_TABLE for pushing proposals.")
    xlsx_path = Path(args.xlsx) if args.xlsx else DEFAULT_XLSX
    local_terms, local_rules = extract_datasets_from_xlsx(xlsx_path)
    cloud_terms, cloud_rules, pending_fps = fetch_cloud_state(cfg)

    author = args.author or getpass.getuser()
    pr_terms, dup_t = compute_pr_deltas("主术语表", local_terms, cloud_terms, TERM_FIELDS, pending_fps, author, args.message)
    pr_rules, dup_r = compute_pr_deltas("翻译禁忌与防呆表", local_rules, cloud_rules, BLACKLIST_FIELDS, pending_fps, author, args.message)
    all_prs = pr_terms + pr_rules

    if args.dry_run or not all_prs:
        print(json.dumps({"dry_run": args.dry_run, "queued": len(all_prs), "skipped_duplicates": dup_t + dup_r, "proposals": all_prs}, ensure_ascii=False, indent=2))
        return 0

    recs = [_format_record_for_lark("proposals", p) for p in all_prs]
    for i in range(0, len(recs), 200):
        _run_lark([
            "base", "+record-batch-create",
            "--base-token", cfg["base_token"],
            "--table-id", cfg["pr_table"],
            "--json", json.dumps({"create_records": recs[i : i + 200]}, ensure_ascii=False),
        ])
    print(json.dumps({"status": "PUSHED_PR", "submitted": len(all_prs), "skipped_duplicates": dup_t + dup_r}, ensure_ascii=False, indent=2))
    return 0


# ---------------------------------------------------------------- offline self-test

def run_self_test() -> int:
    assert parse_base_token("https://example.feishu.cn/base/DemoBaseToken123456?table=tblDemo123") == "DemoBaseToken123456"
    assert _format_record_for_lark("terms", {"term_key": "k", "目标位置": "", "生效状态": "已发布"}) == {"term_key": "k", "生效状态": ["已发布"]}
    decoded = _decode_record_list_matrix({
        "fields": ["term_key", "目标位置", "生效状态", "备注"],
        "data": [["k1", ["standard/§1"], ["已发布"], None]],
    })
    assert _extract_field_text(decoded[0]["目标位置"]) == "standard/§1" and _extract_field_text(decoded[0]["备注"]) == ""
    assert DEFAULT_XLSX.is_file(), f"Missing built-in workbook: {DEFAULT_XLSX}"
    terms, rules = extract_datasets_from_xlsx(DEFAULT_XLSX)
    assert len(terms) >= 110, len(terms)
    assert len(rules) >= 60, len(rules)

    # 1. Three-way merge: cloud add + cloud update + local-only preserve + no duplicates
    base = {
        "standard/§1::断路器": {
            "所属分表": "01_产品名称与系列", "目标位置": "standard/§1", "中文标准术语": "断路器",
            "中文别名/俗名": "", "IEC/标准英文": "**`circuit-breaker`**", "英文缩写/符号": "",
            "UL/北美对应词": "", "标准依据与条款": "**IEC 3.1** / **GB 2.1**", "正泰内部翻译": "",
        },
        "standard/§1::壳架等级": {
            "所属分表": "01_产品名称与系列", "目标位置": "standard/§1", "中文标准术语": "壳架等级",
            "中文别名/俗名": "", "IEC/标准英文": "**`frame size`**", "英文缩写/符号": "A",
            "UL/北美对应词": "", "标准依据与条款": "**IEC 3.1.1** / **GB 2.1.1**", "正泰内部翻译": "",
        },
    }
    local = copy.deepcopy(base)
    local["standard/§1::本地新增词"] = {
        "所属分表": "01_产品名称与系列", "目标位置": "standard/§1", "中文标准术语": "本地新增词",
        "中文别名/俗名": "", "IEC/标准英文": "**`local term`**", "英文缩写/符号": "",
        "UL/北美对应词": "", "标准依据与条款": "*Industry*", "正泰内部翻译": "",
    }
    cloud = copy.deepcopy(base)
    cloud["standard/§1::壳架等级"]["中文别名/俗名"] = "框架等级"
    cloud["standard/§1::云端新增词"] = {
        "所属分表": "01_产品名称与系列", "目标位置": "standard/§1", "中文标准术语": "云端新增词",
        "中文别名/俗名": "", "IEC/标准英文": "**`cloud term`**", "英文缩写/符号": "",
        "UL/北美对应词": "", "标准依据与条款": "**IEC 1**", "正泰内部翻译": "",
    }

    merged, stats = three_way_merge(base, local, cloud, TERM_FIELDS, "abort")
    assert not stats["conflicts"], stats
    assert stats["cloud_added"] == 1 and stats["cloud_updated"] == 1 and stats["local_preserved"] == 1, stats
    assert len(merged) == 4
    assert "standard/§1::本地新增词" in merged and "standard/§1::云端新增词" in merged
    assert merged["standard/§1::壳架等级"]["中文别名/俗名"] == "框架等级"

    # 2. Conflict safety: both local and cloud edited same record differently -> abort
    conflict_local = copy.deepcopy(local)
    conflict_local["standard/§1::壳架等级"]["中文别名/俗名"] = "本地修改别名"
    _, c_stats = three_way_merge(base, conflict_local, cloud, TERM_FIELDS, "abort")
    assert len(c_stats["conflicts"]) == 1 and c_stats["conflicts"][0]["key"] == "standard/§1::壳架等级", c_stats

    # 3. Idempotent push-pr fingerprinting (0 duplicate PRs on repeat push)
    # Use post-merge local (after pulling cloud updates) so only genuine local-ahead additions/edits emit PRs
    prs_1, dup_1 = compute_pr_deltas("主术语表", merged, cloud, TERM_FIELDS, set(), "tester", "add local term")
    assert len(prs_1) == 1 and dup_1 == 0 and prs_1[0]["变更类型"] == "新增", prs_1
    pending = {p["pr_fingerprint"] for p in prs_1}
    prs_2, dup_2 = compute_pr_deltas("主术语表", merged, cloud, TERM_FIELDS, pending, "tester", "add local term")
    assert len(prs_2) == 0 and dup_2 == 1, (prs_2, dup_2)

    # 4. Excel round-trip into temp copy
    with tempfile.TemporaryDirectory() as td:
        tmp_xlsx = Path(td) / "test_terms.xlsx"
        tmp_xlsx.write_bytes(DEFAULT_XLSX.read_bytes())
        write_datasets_to_xlsx(tmp_xlsx, {**terms, "standard/§1::本地新增词": local["standard/§1::本地新增词"]}, rules)
        rt_terms, rt_rules = extract_datasets_from_xlsx(tmp_xlsx)
        assert "standard/§1::本地新增词" in rt_terms and len(rt_terms) == len(terms) + 1
        assert len(rt_rules) == len(rules)

    print(f"SELF-TEST PASS: feishu_sync.py verified ({len(terms)} terms, {len(rules)} rules, 3-way merge, conflict guard, idempotent PR, xlsx round-trip).")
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

    sub = ap.add_subparsers(dest="cmd")
    sub.add_parser("schema", help="Print 3-table Feishu Bitable schema JSON")
    p_init = sub.add_parser("init-base", help="Create 3-table Feishu Bitable (or initialize inside existing --base-token)")
    p_init.add_argument("--title", default="正泰低压配电翻译术语库")
    p_init.add_argument("--seed", action="store_true", help="Seed cloud tables from built-in workbook")
    p_init.add_argument("--delete-table", default="", help="Optional existing table_id to delete after setup")
    p_init.add_argument("--save-config", action="store_true", help="Save base/table IDs to ~/.config/chint-translation/feishu.json")
    p_init.add_argument("--dry-run", action="store_true")

    sub.add_parser("status", help="Compare local workbook against cloud Feishu Bitable")

    p_pull = sub.add_parser("pull", help="Incremental 3-way pull from cloud Feishu Bitable into local workbook")
    p_pull.add_argument("--conflict-strategy", choices=["abort", "cloud", "local"], default="abort")
    p_pull.add_argument("--dry-run", action="store_true")
    p_pull.add_argument("--no-sync", action="store_true", help="Do not run sync_terms.py --write --verify after pull")

    p_push = sub.add_parser("push-pr", help="Push local-vs-cloud deltas as deduplicated PRs to 变更提案（PR）表")
    p_push.add_argument("--message", default="")
    p_push.add_argument("--author", default="")
    p_push.add_argument("--dry-run", action="store_true")

    args = ap.parse_args()
    if args.self_test:
        return run_self_test()
    if args.cmd == "schema":
        return cmd_schema()
    if args.cmd == "init-base":
        return cmd_init_base(args)
    if args.cmd == "status":
        return cmd_status(args)
    if args.cmd == "pull":
        return cmd_pull(args)
    if args.cmd == "push-pr":
        return cmd_push_pr(args)
    ap.print_help()
    return 0


if __name__ == "__main__":
    sys.exit(main())
