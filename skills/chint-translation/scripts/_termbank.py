#!/usr/bin/env python3
"""Deep local Excel term-bank store for chint-translation (single canonical schema).

Workbook changelog invariant (`00_变更状态` -> `变更记录`, cols A:F):
Record ONLY term additions and updates (concise summary + standard basis).
Never log sheet-structure, header, formatting, script, or skill-file changes.
"""
from __future__ import annotations

import re
import sys
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

_SCRIPT_DIR = str(Path(__file__).resolve().parent)
if _SCRIPT_DIR not in sys.path:
    sys.path.insert(0, _SCRIPT_DIR)
import _common  # noqa: E402

CORE_SHEETS = ("01", "02")
BLACKLIST_SHEET = "03_翻译禁忌与防呆词库"

TERM_FIELDS = (
    "所属分表",
    "目标位置",
    "GB/T 中文术语",
    "中文别名",
    "IEC 英文术语",
    "缩写/符号",
    "UL 英文术语",
    "依据条款",
    "正泰中文术语",
    "正泰英文术语",
    "施耐德英文术语",
)

BLACKLIST_FIELDS = (
    "目标位置",
    "缺陷分类或规则类型",
    "禁用模式",
    "标准推荐译法",
    "中文说明",
)

CORE_HEADER_ALIASES: dict[str, set[str]] = {
    "GB/T 中文术语": {"GB/T 中文术语", "中文标准术语"},
    "中文别名": {"中文别名", "中文别名/俗名", "中文别名·俗名"},
    "IEC 英文术语": {"IEC 英文术语", "IEC/标准英文", "IEC·标准英文"},
    "缩写/符号": {"缩写/符号", "英文缩写/符号", "英文缩写·符号"},
    "UL 英文术语": {"UL 英文术语", "UL/北美对应词", "UL·北美对应词"},
    "依据条款": {"依据条款", "标准依据与条款（GB 条 / IEC 2024 条）", "标准依据与条款"},
    "正泰中文术语": {"正泰中文术语", "正泰内部翻译"},
    "正泰英文术语": {"正泰英文术语"},
    "施耐德英文术语": {"施耐德英文术语"},
    "目标位置": {"目标位置"},
}

BL_HEADER_ALIASES: dict[str, set[str]] = {
    "禁用模式": {"禁用模式"},
    "缺陷分类或规则类型": {"缺陷分类 / 规则类型", "缺陷分类 / 作用域或规则类型", "缺陷分类或规则类型"},
    "标准推荐译法": {"标准推荐译法"},
    "中文说明": {"中文说明", "中文说明 / 业务备注"},
    "生效状态": {"生效状态"},
    "目标位置": {"目标位置"},
}

_WS_RE = re.compile(r"\s+")


# ---------------------------------------------------------------- sanitization & keys

def sanitize_pm_text(text: object, *, is_regex: bool = False) -> str:
    """Strip redundant Markdown/LaTeX/template markers for PM-readable Bitable/Excel cells."""
    s = _common.norm_text(text)
    if not s:
        return ""
    if is_regex:
        if s.startswith("`") and s.endswith("`") and s.count("`") == 2:
            s = s[1:-1]
        return s.replace("\\|", "|").strip()
    return _common.clean_md_latex(s, collapse_slots=True)


def sanitize_term_record(rec: dict[str, object]) -> dict[str, str]:
    """Return a sanitized copy of a term record across all canonical TERM_FIELDS."""
    return {k: sanitize_pm_text(rec.get(k, "")) for k in TERM_FIELDS}


def sanitize_rule_record(rec: dict[str, object]) -> dict[str, str]:
    """Return a sanitized copy of a blacklist record across BLACKLIST_FIELDS."""
    loc = sanitize_pm_text(rec.get("目标位置", ""))
    is_zh = loc == "blacklist/zh"
    return {
        k: sanitize_pm_text(rec.get(k, ""), is_regex=(is_zh and k == "禁用模式"))
        for k in BLACKLIST_FIELDS
    }


def make_term_key(sheet: str, loc: str, zh: str, chint_zh: str = "") -> str:
    scope = loc or f"sheet:{sheet}"
    if zh:
        return f"{scope}::{zh}"
    return f"{scope}::chint:{chint_zh}"


def make_rule_key(loc: str, pat: str) -> str:
    return f"{loc}::{pat}"


def canonical_record(rec: dict, fields: tuple[str, ...]) -> dict[str, str]:
    """Normalize a term or blacklist record for equality comparison."""
    is_zh_bl = _common.norm_text(rec.get("目标位置")) == "blacklist/zh"
    return {
        f: sanitize_pm_text(rec.get(f, ""), is_regex=(is_zh_bl and f == "禁用模式"))
        for f in fields
    }


# ---------------------------------------------------------------- stdlib xlsx reader

def _col_index_from_ref(ref: str) -> int:
    idx = 0
    for ch in ref:
        if "A" <= ch <= "Z":
            idx = idx * 26 + (ord(ch) - 64)
        elif "a" <= ch <= "z":
            idx = idx * 26 + (ord(ch) - 96)
    return idx


def _parse_shared_strings(zf: zipfile.ZipFile) -> list[str]:
    if "xl/sharedStrings.xml" not in zf.namelist():
        return []
    root = ET.fromstring(zf.read("xl/sharedStrings.xml"))
    ns = {"s": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}
    t_tag = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}t"
    return ["".join(t.text or "" for t in si.iter(t_tag)) for si in root.findall("s:si", ns)]


def read_xlsx_stdlib(path: Path) -> dict[str, list[list[str]]]:
    """Read all sheets of an .xlsx workbook into {sheet_name: [[col1, ...], ...]} using stdlib only."""
    ns_main = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"
    ns_rel = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
    row_tag = f".//{{{ns_main}}}sheetData/{{{ns_main}}}row"
    cell_tag = f"{{{ns_main}}}c"
    val_tag = f"{{{ns_main}}}v"
    t_tag = f"{{{ns_main}}}t"
    sheets: dict[str, list[list[str]]] = {}

    with zipfile.ZipFile(path, "r") as zf:
        shared = _parse_shared_strings(zf)
        wb_root = ET.fromstring(zf.read("xl/workbook.xml"))
        rels_root = ET.fromstring(zf.read("xl/_rels/workbook.xml.rels"))
        rid_to_target: dict[str, str] = {}
        for rel in rels_root:
            rid = rel.attrib.get("Id", "")
            tgt = rel.attrib.get("Target", "").lstrip("/")
            if not tgt.startswith("xl/"):
                tgt = f"xl/{tgt}"
            rid_to_target[rid] = tgt

        namelist = set(zf.namelist())
        for sh in wb_root.findall(f".//{{{ns_main}}}sheet"):
            name = sh.attrib.get("name", "")
            rid = sh.attrib.get(f"{{{ns_rel}}}id", "")
            target = rid_to_target.get(rid, "")
            if not name or not target or target not in namelist:
                continue
            ws_root = ET.fromstring(zf.read(target))
            rows_map: dict[int, dict[int, str]] = {}
            max_col = 0
            max_row = 0
            for row_el in ws_root.findall(row_tag):
                r_attr = row_el.attrib.get("r")
                r_idx = int(r_attr) if r_attr and r_attr.isdigit() else (max_row + 1)
                max_row = max(max_row, r_idx)
                row_cells: dict[int, str] = {}
                next_col = 1
                for c_el in row_el.findall(cell_tag):
                    ref = c_el.attrib.get("r", "")
                    c_idx = _col_index_from_ref(ref) if ref else next_col
                    next_col = c_idx + 1
                    if c_idx > max_col:
                        max_col = c_idx
                    ctype = c_el.attrib.get("t", "")
                    val = ""
                    if ctype == "s":
                        v_el = c_el.find(val_tag)
                        if v_el is not None and v_el.text is not None:
                            s_idx = int(v_el.text)
                            val = shared[s_idx] if 0 <= s_idx < len(shared) else ""
                    elif ctype == "inlineStr":
                        val = "".join(t.text or "" for t in c_el.iter(t_tag))
                    else:
                        v_el = c_el.find(val_tag)
                        if v_el is not None and v_el.text is not None:
                            val = v_el.text
                    row_cells[c_idx] = val
                rows_map[r_idx] = row_cells

            sheets[name] = [
                [rows_map.get(r_i, {}).get(c_i, "") for c_i in range(1, max_col + 1)]
                for r_i in range(1, max_row + 1)
            ]
    return sheets


# ---------------------------------------------------------------- term-bank read/write

def classify_sheet(sheet_name: str, header_row: list[str] | tuple[object, ...]) -> str:
    """Classify an Excel sheet as 'core', 'blacklist', or 'other'."""
    prefix = sheet_name[:2]
    if prefix in ("00", "07"):
        return "other"
    hdr_set = {_WS_RE.sub(" ", _common.norm_text(c)).strip() for c in header_row}
    if "禁用模式" in hdr_set or sheet_name == BLACKLIST_SHEET or prefix in ("03", "08"):
        return "blacklist"
    if (hdr_set & CORE_HEADER_ALIASES["GB/T 中文术语"]) or prefix in CORE_SHEETS:
        return "core"
    return "other"


def _cell_val(row: list[str], idx: int | None) -> str:
    if idx is None or idx >= len(row):
        return ""
    return _common.norm_text(row[idx])


def read_term_bank(
    xlsx_path: Path,
    *,
    sanitize: bool = False,
) -> tuple[list[dict[str, str]], list[dict[str, str]]]:
    """Read core and published blacklist rows using canonical Chinese field keys."""
    sheets = read_xlsx_stdlib(xlsx_path)
    core_rows: list[dict[str, str]] = []
    blacklist_rows: list[dict[str, str]] = []

    for sheet_name, matrix in sheets.items():
        if not matrix:
            continue
        hdr_row = matrix[0]
        kind = classify_sheet(sheet_name, hdr_row)
        if kind == "core":
            cmap = _common.map_headers(hdr_row, CORE_HEADER_ALIASES)
            zh_idx = cmap.get("GB/T 中文术语")
            if zh_idx is None:
                continue
            loc_idx = cmap.get("目标位置")
            loc_col = f"col{loc_idx + 1}" if loc_idx is not None else ""
            for r_idx, row in enumerate(matrix[1:], 2):
                zh = _cell_val(row, zh_idx)
                chint_zh = _cell_val(row, cmap.get("正泰中文术语"))
                if not zh and not chint_zh:
                    continue
                rec = {
                    "所属分表": sheet_name,
                    "目标位置": _cell_val(row, loc_idx),
                    "GB/T 中文术语": zh,
                    "中文别名": _cell_val(row, cmap.get("中文别名")),
                    "IEC 英文术语": _cell_val(row, cmap.get("IEC 英文术语")),
                    "缩写/符号": _cell_val(row, cmap.get("缩写/符号")),
                    "UL 英文术语": _cell_val(row, cmap.get("UL 英文术语")),
                    "依据条款": _cell_val(row, cmap.get("依据条款")),
                    "正泰中文术语": chint_zh,
                    "正泰英文术语": _cell_val(row, cmap.get("正泰英文术语")),
                    "施耐德英文术语": _cell_val(row, cmap.get("施耐德英文术语")),
                }
                if sanitize:
                    rec = sanitize_term_record(rec)
                rec["_sheet"] = sheet_name
                rec["_row"] = str(r_idx)
                rec["_loc_col"] = loc_col
                core_rows.append(rec)
        elif kind == "blacklist":
            cmap = _common.map_headers(hdr_row, BL_HEADER_ALIASES)
            pat_idx = cmap.get("禁用模式")
            loc_idx = cmap.get("目标位置")
            if pat_idx is None or loc_idx is None:
                continue
            loc_col = f"col{loc_idx + 1}"
            status_idx = cmap.get("生效状态")
            for r_idx, row in enumerate(matrix[1:], 2):
                pat = _cell_val(row, pat_idx)
                loc = _cell_val(row, loc_idx)
                status = _cell_val(row, status_idx)
                if not pat:
                    continue
                if status and status != "已发布":
                    continue
                rec = {
                    "目标位置": loc,
                    "缺陷分类或规则类型": _cell_val(row, cmap.get("缺陷分类或规则类型")),
                    "禁用模式": pat,
                    "标准推荐译法": _cell_val(row, cmap.get("标准推荐译法")),
                    "中文说明": _cell_val(row, cmap.get("中文说明")),
                }
                if sanitize:
                    rec = sanitize_rule_record(rec)
                rec["_sheet"] = sheet_name
                rec["_row"] = str(r_idx)
                rec["_loc_col"] = loc_col
                blacklist_rows.append(rec)

    return core_rows, blacklist_rows


def extract_datasets(
    xlsx_path: Path,
) -> tuple[dict[str, dict[str, str]], dict[str, dict[str, str]]]:
    """Return (terms_by_key, rules_by_key) from local workbook with PM-clean sanitization."""
    core_rows, bl_rows = read_term_bank(xlsx_path, sanitize=True)
    terms: dict[str, dict[str, str]] = {}
    rules: dict[str, dict[str, str]] = {}

    for row in core_rows:
        rec = {k: row[k] for k in TERM_FIELDS}
        key = make_term_key(rec["所属分表"], rec["目标位置"], rec["GB/T 中文术语"], rec["正泰中文术语"])
        terms[key] = rec

    for row in bl_rows:
        if not row["目标位置"]:
            continue
        rec = {k: row[k] for k in BLACKLIST_FIELDS}
        key = make_rule_key(rec["目标位置"], rec["禁用模式"])
        rules[key] = rec

    return terms, rules


def read_workbook_version(xlsx_path: Path) -> str:
    """Return the version string from sheet `00_变更状态` (`文件版本` row), or '' if absent."""
    sheets = read_xlsx_stdlib(xlsx_path)
    target_names: list[str] = []
    if "00_变更状态" in sheets:
        target_names.append("00_变更状态")
    for s_name in sheets:
        if s_name.startswith("00") and s_name not in target_names:
            target_names.append(s_name)
    for s_name in target_names:
        for row in sheets[s_name]:
            if len(row) >= 2 and _common.norm_text(row[0]) == "文件版本":
                return _common.norm_text(row[1])
    return ""
