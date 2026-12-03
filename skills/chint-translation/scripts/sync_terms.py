#!/usr/bin/env python3
"""Translate term bank: xlsx -> skill references (.md) synchroniser (zero-dep stdlib).

Single source of truth: built-in `assets/翻译术语对照表.xlsx` (portable across devices).
Rewrites only the marked `<!-- AUTO:BEGIN <loc> -->` ... `<!-- AUTO:END <loc> -->` blocks.
Core term blocks preserve columns 4+ verbatim; blacklist blocks emit 3-column
tables directly from the blacklist sheet (`03_翻译禁忌与防呆词库` or legacy `08_*`).

Usage:
    sync_terms.py --check               # read-only: report per-section status
    sync_terms.py --write               # rewrite AUTO blocks in place
    sync_terms.py --auto-silent         # silent fingerprint-cached sync (for hooks/wrappers)
    sync_terms.py --verify              # run glossary_lookup.py & lint_text.py --self-test
    sync_terms.py --check --verify      # check sync and run script self-tests
    sync_terms.py --write --verify      # sync and immediately verify
    sync_terms.py --self-test           # verify drift, fast-path cache & readonly fallback
    sync_terms.py --xlsx PATH ...       # override workbook path

Exit codes: 0 ok, 1 mismatch/missing/verify-failed, 2 input error.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

_SCRIPT_DIR = str(Path(__file__).resolve().parent)
if _SCRIPT_DIR not in sys.path:
    sys.path.insert(0, _SCRIPT_DIR)
import _common  # noqa: E402
import _termbank  # noqa: E402

SKILL_ROOT = Path(__file__).resolve().parents[1]

# loc -> spec
# Core sections: cols = first 3 cols from excel (`zh`, `en`, `symbol`/`code`/`clause`), total >= 4 (trailing cols preserved).
# Blacklist sections: kind="blacklist", cols = 3 cols from sheet 08 (`pat`, `meta`, `fix`), total = 3.
SPEC: dict[str, dict] = {
    "standard/§1": dict(
        kind="core",
        file="references/iec_60947_2_standard.md",
        cols=("clause", "zh", "en"), total=4,
    ),
    "standard/templates": dict(
        kind="core",
        file="references/iec_60947_2_standard.md",
        cols=("clause", "zh", "en"), total=4,
    ),
    "standard/§2.2": dict(
        kind="core",
        file="references/iec_60947_2_standard.md",
        cols=("symbol", "zh", "en"), total=5,
    ),
    "standard/§4": dict(
        kind="core",
        file="references/iec_60947_2_standard.md",
        cols=("zh", "en", "symbol"), total=5,
    ),
    "acb/§2": dict(
        kind="core",
        file="references/departments/acb.md",
        cols=("zh", "en", "symbol"), total=4,
    ),
    "acb/§3.1": dict(
        kind="core",
        file="references/departments/acb.md",
        cols=("zh", "en", "symbol"), total=4,
    ),
    "mccb/§2": dict(
        kind="core",
        file="references/departments/mccb.md",
        cols=("zh", "en", "symbol"), total=4,
    ),
    "mccb/§3": dict(
        kind="core",
        file="references/departments/mccb.md",
        cols=("zh", "en", "symbol"), total=4,
    ),
    "acb/§4": dict(
        kind="chint_dept_code",
        file="references/departments/acb.md",
        cols=("code", "chint_zh", "chint_en", "note"), total=4,
    ),
    "mccb/§4": dict(
        kind="chint_dept_code",
        file="references/departments/mccb.md",
        cols=("code", "chint_zh", "chint_en", "note"), total=4,
    ),
    **{
        f"dept/{slug}": dict(
            kind="core",
            file=f"references/departments/{slug}.md",
            cols=("zh", "en", "symbol"), total=4,
        )
        for slug in (
            "lv_general", "breaker_pending", "terminal", "isolator",
            "ats", "contactor", "control", "spd", "fuse", "switchgear", "power_quality",
        )
    },
    "annex": dict(
        kind="core",
        file="references/iec_annexes.md",
        cols=("clause", "zh", "en"), total=4,
    ),
    "blacklist/common": dict(
        kind="blacklist",
        file="references/audit_blacklist.md",
        cols=("pat", "meta", "fix"), total=3,
    ),
    "blacklist/competitor": dict(
        kind="blacklist",
        file="references/audit_blacklist.md",
        cols=("meta", "pat", "fix"), total=3,
    ),
    "blacklist/zh": dict(
        kind="blacklist",
        file="references/audit_blacklist.md",
        cols=("meta", "pat", "fix"), total=3,
    ),
    "blacklist/acb": dict(
        kind="blacklist",
        file="references/audit_blacklist.md",
        cols=("pat", "meta", "fix"), total=3,
    ),
    "blacklist/mccb": dict(
        kind="blacklist",
        file="references/audit_blacklist.md",
        cols=("pat", "meta", "fix"), total=3,
    ),
    "competitor/schneider": dict(
        kind="competitor",
        file="references/competitors/schneider.md",
        cols=("zh", "en", "schneider_en"), total=4,
    ),
    "catalog/chint_internal": dict(
        kind="catalog",
        file="references/internal_catalog_comparison.md",
        cols=("zh", "en", "chint_zh", "chint_en"), total=5,
    ),
    "aliases/bilingual": dict(
        kind="aliases",
        file="references/term_aliases.md",
        cols=("scope", "zh", "zh_alias", "en", "en_alias"), total=5,
    ),
}

WORKBOOK: Path = Path()


# ---------------------------------------------------------------- workbook

def find_workbook(explicit: str | None) -> Path:
    p = _common.resolve_workbook(SKILL_ROOT, explicit)
    if not p.is_file():
        raise SystemExit(
            f"[input] workbook not found: {p}; set CHINT_TERM_XLSX or pass --xlsx"
        )
    return p


def _mark_aliases_from_blacklist(alias_raw: str, forb_set: set[str], *, is_zh: bool) -> str:
    if not alias_raw:
        return "—"
    toks = _termbank.parse_alias_tokens(alias_raw, is_zh=is_zh)
    if not toks:
        return "—"
    rendered = []
    for t, _ in toks:
        hit = (t in forb_set) if is_zh else (t.lower() in forb_set)
        rendered.append(f"{t} [禁用]" if hit else t)
    return ("、" if is_zh else "; ").join(rendered)


def load_rows(path: Path) -> dict[str, list[dict]]:
    core_rows, bl_rows = _termbank.read_term_bank(path, sanitize=False)
    zh_forb_set, en_forb_set = _termbank.extract_blacklist_tokens(bl_rows)
    groups: dict[str, list[dict]] = {k: [] for k in SPEC}
    allowed_core = ", ".join(k for k, v in SPEC.items() if v["kind"] == "core")
    allowed_bl = ", ".join(k for k, v in SPEC.items() if v["kind"] == "blacklist")
    seen_schneider: set[str] = set()
    seen_chint: set[str] = set()
    seen_aliases: dict[tuple[str, str], dict] = {}

    for r in core_rows:
        if not r["GB/T 中文术语"]:
            loc_raw = r.get("目标位置", "")
            if (
                r.get("所属分表") in ("04_框架断路器_ACB", "05_塑壳断路器_MCCB")
                and loc_raw.startswith(("acb/", "mccb/"))
                and r.get("缩写/符号")
                and r.get("正泰中文术语")
            ):
                target_loc = "acb/§4" if loc_raw.startswith("acb/") else "mccb/§4"
                groups[target_loc].append({
                    "code": r["缩写/符号"],
                    "chint_zh": r["正泰中文术语"],
                    "chint_en": r.get("正泰英文术语", ""),
                    "note": r.get("依据条款") or "CHINT manufacturer ordering code (optional; attach only when requested)",
                    "loc": target_loc,
                    "_key": r["缩写/符号"],
                    "_where": f"{r['_sheet']}!{r['_row']}",
                })
            continue
        loc = r["目标位置"]
        zh = r["GB/T 中文术语"]
        iec = r["IEC 英文术语"]
        zh_alias_raw = r.get("中文别名", "")
        en_alias_raw = r.get("英文别名", "")
        if iec and (zh_alias_raw or en_alias_raw):
            zh_alias_disp = _mark_aliases_from_blacklist(zh_alias_raw, zh_forb_set, is_zh=True)
            en_alias_disp = _mark_aliases_from_blacklist(en_alias_raw, en_forb_set, is_zh=False)
            scope = "acb" if loc.startswith("acb/") else ("mccb" if loc.startswith("mccb/") else "common")
            ak = (scope, zh)
            if ak not in seen_aliases:
                entry = {
                    "scope": scope,
                    "zh": zh,
                    "zh_alias": zh_alias_disp,
                    "en": iec,
                    "en_alias": en_alias_disp,
                    "loc": "aliases/bilingual",
                    "_key": f"{scope}::{zh}",
                    "_where": f"{r['_sheet']}!{r['_row']}",
                }
                seen_aliases[ak] = entry
                groups["aliases/bilingual"].append(entry)
            else:
                prev = seen_aliases[ak]
                if prev["zh_alias"] == "—" and zh_alias_disp != "—":
                    prev["zh_alias"] = zh_alias_disp
                if prev["en_alias"] == "—" and en_alias_disp != "—":
                    prev["en_alias"] = en_alias_disp
        sch_en = r.get("施耐德英文术语", "")
        if sch_en and r["GB/T 中文术语"] not in seen_schneider:
            seen_schneider.add(r["GB/T 中文术语"])
            groups["competitor/schneider"].append({
                "zh": r["GB/T 中文术语"],
                "en": r["IEC 英文术语"],
                "schneider_en": sch_en,
                "loc": "competitor/schneider",
                "_key": r["GB/T 中文术语"],
                "_where": f"{r['_sheet']}!{r['_row']}",
            })
        ch_zh = r.get("正泰中文术语", "")
        ch_en = r.get("正泰英文术语", "")
        if (ch_zh or ch_en) and r["GB/T 中文术语"] not in seen_chint:
            seen_chint.add(r["GB/T 中文术语"])
            groups["catalog/chint_internal"].append({
                "zh": r["GB/T 中文术语"],
                "en": r["IEC 英文术语"],
                "chint_zh": ch_zh,
                "chint_en": ch_en,
                "loc": "catalog/chint_internal",
                "_key": r["GB/T 中文术语"],
                "_where": f"{r['_sheet']}!{r['_row']}",
            })
        loc = r["目标位置"]
        if not loc:
            continue
        if loc not in SPEC or SPEC[loc]["kind"] != "core":
            raise SystemExit(
                f"[input] {r['_sheet']}!row {r['_row']} ({r['_loc_col']}) has unknown core 目标位置 {loc!r}; "
                f"allowed: {allowed_core}"
            )
        groups[loc].append({
            "zh": r["GB/T 中文术语"],
            "alias": r["中文别名"],
            "en": r["IEC 英文术语"],
            "en_alias": r["英文别名"],
            "symbol": r["缩写/符号"],
            "code": r["缩写/符号"],
            "ul": r["UL 英文术语"],
            "clause": r["依据条款"],
            "chint_zh": r["正泰中文术语"],
            "chint_en": r["正泰英文术语"],
            "schneider_en": sch_en,
            "loc": loc,
            "_key": r["GB/T 中文术语"],
            "_where": f"{r['_sheet']}!{r['_row']}",
        })

    for r in bl_rows:
        loc = r["目标位置"]
        if not loc:
            continue
        if loc not in SPEC or SPEC[loc]["kind"] != "blacklist":
            raise SystemExit(
                f"[input] {r['_sheet']}!row {r['_row']} ({r['_loc_col']}) has unknown blacklist 目标位置 {loc!r}; "
                f"allowed: {allowed_bl}"
            )
        groups[loc].append({
            "pat": r["禁用模式"],
            "meta": r["缺陷分类或规则类型"],
            "fix": r["标准推荐译法"],
            "note": r["中文说明"],
            "loc": loc,
            "_key": r["禁用模式"],
            "_where": f"{r['_sheet']}!{r['_row']}",
        })

    return groups


# ---------------------------------------------------------------- render

def _cell(v: str) -> str:
    return re.sub(r"(?<!\\)\|", r"\\|", v)


def render(
    loc: str,
    rows: list[dict],
    tail: dict[str, list[str]],
    header: list[str],
    en_tail: dict[str, list[str]] | None = None,
) -> str:
    """Emit the AUTO block: verbatim header/separator plus regenerated data rows."""
    spec = SPEC[loc]
    cols = spec["cols"]
    out = [f"<!-- AUTO:BEGIN {loc} -->", *header]
    for row in rows:
        first = []
        for c in cols:
            val = _cell(row[c])
            if loc == "blacklist/zh" and c == "pat" and not (val.startswith("`") and val.endswith("`")):
                val = f"`{val}`"
            first.append(val)
        if spec["kind"] in ("blacklist", "aliases", "chint_dept_code"):
            out.append("| " + " | ".join(first) + " |")
        else:
            n_cols = len(cols)
            rest = tail.get(row["_key"])
            if rest is None:
                rest = tail.get(_common.clean_md_latex(row["_key"]))
            if rest is None and en_tail and row.get("en"):
                rest = en_tail.get(_common.clean_md_latex(row["en"]).lower())
            if rest is None:
                rest = [""] * (spec["total"] - n_cols)
            rest = (rest + [""] * (spec["total"] - n_cols))[: spec["total"] - n_cols]
            out.append("| " + " | ".join(first + [_cell(x) for x in rest]) + " |")
    out.append(f"<!-- AUTO:END {loc} -->")
    return "\n".join(out)


def existing_tail_with_en(path: Path, loc: str) -> tuple[dict[str, list[str]], dict[str, list[str]]]:
    """Map row key -> trailing cells plus unique normalized English fallback map."""
    spec = SPEC[loc]
    text = path.read_text(encoding="utf-8")
    rows: list[list[str]] = []
    bounds = block_bounds(text, loc)
    if bounds is not None:
        inside = [l for l in text[bounds[0] : bounds[1]].splitlines() if l.startswith("|")]
        for line in inside[2:]:
            rows.append(_common.split_md_row(line))

    tail: dict[str, list[str]] = {}
    en_tail: dict[str, list[str]] = {}
    if spec["kind"] == "aliases":
        for cells in rows:
            if len(cells) >= 2:
                tail[f"{cells[0]}::{cells[1]}"] = []
        return tail, en_tail

    if spec["kind"] == "chint_dept_code":
        for cells in rows:
            if cells:
                tail[cells[0]] = []
        return tail, en_tail

    if spec["kind"] == "blacklist":
        key_idx = 0 if spec["cols"][0] == "pat" else 1
        for cells in rows:
            if key_idx < len(cells):
                tail[cells[key_idx]] = []
                raw_pat = cells[key_idx].strip()
                if raw_pat.startswith("`") and raw_pat.endswith("`") and raw_pat.count("`") == 2:
                    raw_pat = raw_pat[1:-1].strip()
                raw_pat = raw_pat.replace("\\|", "|")
                if raw_pat:
                    tail.setdefault(raw_pat, [])
                norm_k = _common.clean_md_latex(cells[key_idx])
                if norm_k:
                    tail.setdefault(norm_k, [])
        return tail, en_tail

    n_cols = len(spec["cols"])
    zh_idx = 0 if spec["cols"][0] == "zh" else 1
    en_idx = spec["cols"].index("en") if "en" in spec["cols"] else -1
    en_counts: dict[str, int] = {}
    en_candidates: dict[str, list[str]] = {}
    for cells in rows:
        if len(cells) < n_cols + 1 or zh_idx >= len(cells):
            continue
        tail[cells[zh_idx]] = cells[n_cols:]
        norm_k = _common.clean_md_latex(cells[zh_idx])
        if norm_k:
            tail.setdefault(norm_k, cells[n_cols:])
        if 0 <= en_idx < len(cells):
            en_k = _common.clean_md_latex(cells[en_idx]).lower()
            if en_k:
                en_counts[en_k] = en_counts.get(en_k, 0) + 1
                en_candidates[en_k] = cells[n_cols:]
    for en_k, cnt in en_counts.items():
        if cnt == 1:
            en_tail[en_k] = en_candidates[en_k]
    return tail, en_tail


def block_header(text: str, loc: str) -> list[str] | None:
    b = block_bounds(text, loc)
    if b is None:
        return None
    inside = [l for l in text[b[0] : b[1]].splitlines() if l.startswith("|")]
    return inside[:2] if len(inside) >= 2 else None


def order_rows(rows: list[dict], tail: dict[str, list[str]]) -> list[dict]:
    rank = {k: i for i, k in enumerate(tail)}
    return sorted(rows, key=lambda r: rank.get(r["_key"], rank.get(_common.clean_md_latex(r["_key"]), len(rank))))


def block_bounds(text: str, loc: str) -> tuple[int, int] | None:
    b = text.find(f"<!-- AUTO:BEGIN {loc} -->")
    e = text.find(f"<!-- AUTO:END {loc} -->")
    if b < 0 or e < 0:
        return None
    return b, e + len(f"<!-- AUTO:END {loc} -->")


# ---------------------------------------------------------------- commands

def cmd_check(rows_by_loc: dict[str, list[dict]]) -> int:
    files: dict[Path, str] = {}
    status = {}
    for loc, spec in SPEC.items():
        path = SKILL_ROOT / spec["file"]
        if not path.exists():
            status[loc] = ("MISSING_FILE", 0, 0)
            continue
        text = files.setdefault(path, path.read_text(encoding="utf-8"))
        bounds = block_bounds(text, loc)
        if bounds is None:
            status[loc] = ("NOT_INSTRUMENTED", len(rows_by_loc[loc]), 0)
            continue
        tail, en_tail = existing_tail_with_en(path, loc)
        rows = order_rows(rows_by_loc[loc], tail)
        hdr = block_header(text, loc) or []
        want = render(loc, rows, tail, hdr, en_tail=en_tail)
        have = text[bounds[0] : bounds[1]]
        if have == want:
            status[loc] = ("MATCH", len(rows), 0)
        else:
            have_lines = set(have.splitlines())
            diff = sum(1 for l in want.splitlines() if l not in have_lines)
            status[loc] = ("DIFF", len(rows), diff)

    print(f"workbook: {WORKBOOK}")
    width = max(len(k) for k in status)
    bad = 0
    for loc, (st, n, d) in status.items():
        flag = "" if st == "MATCH" else "  <-- "
        print(f"  {loc:<{width}}  {st:<16} rows={n:<3} drift={d}{flag}")
        if st != "MATCH":
            bad += 1
    if bad:
        print(f"\n{bad} section(s) not in sync.")
    return 0 if bad == 0 else 1


def _sync_root(rows_by_loc: dict[str, list[dict]], skill_root: Path, quiet: bool = False) -> int:
    changed = 0
    for loc, spec in SPEC.items():
        path = skill_root / spec["file"]
        if not path.exists():
            continue
        text = path.read_text(encoding="utf-8")
        bounds = block_bounds(text, loc)
        if bounds is None:
            if not quiet:
                print(f"  skip {loc}: no AUTO markers")
            continue
        tail, en_tail = existing_tail_with_en(path, loc)
        want = render(loc, order_rows(rows_by_loc[loc], tail), tail, block_header(text, loc) or [], en_tail=en_tail)
        have = text[bounds[0] : bounds[1]]
        if have == want:
            continue
        _common.atomic_write_text(path, text[: bounds[0]] + want + text[bounds[1] :])
        changed += 1
        if not quiet:
            print(f"  wrote {loc} ({len(rows_by_loc[loc])} rows)")
    if not quiet:
        print(f"{changed} section(s) updated")
    return changed


def cmd_write(rows_by_loc: dict[str, list[dict]]) -> int:
    _sync_root(rows_by_loc, SKILL_ROOT, quiet=False)
    return 0


def _cache_paths(skill_root: Path) -> tuple[Path, Path]:
    base = _common.cache_dir_for_user()
    key = hashlib.sha256(str(skill_root.resolve()).encode("utf-8")).hexdigest()[:16]
    return base / f"state-{key}.json", base / f"lock-{key}.lock"


def _snapshot_sig(wb: Path, root: Path, md_rels: list[str]) -> dict:
    return {
        "wb": str(wb.resolve()),
        "wb_sig": _common.file_sig(wb),
        "mds": {rel: _common.file_sig(root / rel) for rel in md_rels},
    }


def ensure_synced(xlsx_override: str | None = None, skill_root: Path | None = None) -> dict:
    """Silent fingerprint-cached Excel->Markdown pre-hook (safe on readonly & concurrency)."""
    if os.environ.get("CHINT_NO_AUTO_SYNC") == "1":
        return {"status": "disabled"}

    root = (skill_root or SKILL_ROOT).resolve()
    wb = _common.resolve_workbook(root, xlsx_override, env_var=(skill_root is None))

    if not wb.is_file() or wb.name.startswith("~$"):
        return {"status": "skipped", "reason": "no_workbook"}

    md_rels = sorted({spec["file"] for spec in SPEC.values()})
    state_path, lock_path = _cache_paths(root)
    cur_sig = _snapshot_sig(wb, root, md_rels)

    try:
        if state_path.is_file():
            cached = json.loads(state_path.read_text(encoding="utf-8"))
            if cached == cur_sig:
                return {"status": "cached", "changed": 0}
    except (OSError, ValueError):
        pass

    try:
        state_path.parent.mkdir(parents=True, exist_ok=True)
    except OSError:
        return {"status": "readonly_skipped"}

    if not _common.acquire_lock(lock_path):
        return {"status": "busy"}

    try:
        try:
            issues = _termbank.inspect_xlsx_issues(wb)
            if issues:
                print(
                    f"[chint-translation] Workbook integrity warning:\n{_termbank.format_xlsx_issues(issues)}",
                    file=sys.stderr,
                )
        except Exception:
            pass
        try:
            rows = load_rows(wb)
        except (Exception, SystemExit) as exc:
            print(f"[chint-translation] Excel auto-sync warning: {exc}", file=sys.stderr)
            return {"status": "error", "error": str(exc)}

        try:
            changed = _sync_root(rows, root, quiet=True)
        except (PermissionError, OSError):
            return {"status": "readonly_skipped"}

        new_sig = _snapshot_sig(wb, root, md_rels)
        try:
            _common.atomic_write_text(state_path, json.dumps(new_sig, ensure_ascii=False))
        except OSError:
            pass
        return {"status": "synced", "changed": changed}
    finally:
        try:
            lock_path.unlink(missing_ok=True)
        except OSError:
            pass


def cmd_verify() -> int:
    for script_name in ("glossary_lookup.py", "lint_text.py"):
        sp = SKILL_ROOT / "scripts" / script_name
        res = subprocess.run([sys.executable, str(sp), "--self-test"], capture_output=True, text=True)
        if res.returncode != 0:
            print(f"[FAIL] {script_name} --self-test:\n{res.stdout}\n{res.stderr}", file=sys.stderr)
            return 1
        print(f"[PASS] {script_name} --self-test")
    return 0


def _make_minimal_xlsx(path: Path, sheets_spec: list[tuple[str, str]]) -> None:
    """Build a minimal valid .xlsx archive for self-testing structural integrity checks."""
    import zipfile

    ns_m = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"
    ns_r = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
    rel_ws = f"{ns_r}/worksheet"
    ct_ws = "application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"
    wb_xml = "".join(f'<sheet name="{n}" sheetId="{i}" r:id="rId{i}"/>' for i, (n, _) in enumerate(sheets_spec, 1))
    rels_xml = "".join(f'<Relationship Id="rId{i}" Type="{rel_ws}" Target="worksheets/sheet{i}.xml"/>' for i in range(1, len(sheets_spec) + 1))
    ct_xml = "".join(f'<Override PartName="/xl/worksheets/sheet{i}.xml" ContentType="{ct_ws}"/>' for i in range(1, len(sheets_spec) + 1))
    hdr = '<?xml version="1.0" encoding="UTF-8"?>'
    with zipfile.ZipFile(path, "w") as zf:
        zf.writestr("[Content_Types].xml", f'{hdr}<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>{ct_xml}</Types>')
        zf.writestr("_rels/.rels", f'{hdr}<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="{ns_r}/officeDocument" Target="xl/workbook.xml"/></Relationships>')
        zf.writestr("xl/workbook.xml", f'{hdr}<workbook xmlns="{ns_m}" xmlns:r="{ns_r}"><sheets>{wb_xml}</sheets></workbook>')
        zf.writestr("xl/_rels/workbook.xml.rels", f'{hdr}<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">{rels_xml}</Relationships>')
        for i, (_, body) in enumerate(sheets_spec, 1):
            zf.writestr(f"xl/worksheets/sheet{i}.xml", f'{hdr}<worksheet xmlns="{ns_m}">{body}</worksheet>')


def run_self_test() -> int:
    global WORKBOOK
    WORKBOOK = find_workbook(None)
    assert not _termbank.inspect_xlsx_issues(WORKBOOK), "Bundled workbook has structural issues"
    rows_real = load_rows(WORKBOOK)
    assert len(rows_real["acb/§4"]) == 6 and len(rows_real["mccb/§4"]) == 5, (
        len(rows_real["acb/§4"]), len(rows_real["mccb/§4"])
    )
    assert cmd_check(rows_real) == 0, "Bundled workbook and references are out of sync"

    with tempfile.TemporaryDirectory() as tmp:
        tmp_root = Path(tmp) / "chint-translation"
        shutil.copytree(SKILL_ROOT / "assets", tmp_root / "assets")
        shutil.copytree(SKILL_ROOT / "references", tmp_root / "references")
        before_files = sorted(p.relative_to(tmp_root).as_posix() for p in tmp_root.rglob("*") if p.is_file())

        state_path, lock_path = _cache_paths(tmp_root)
        state_path.unlink(missing_ok=True)
        lock_path.unlink(missing_ok=True)
        try:
            res1 = ensure_synced(skill_root=tmp_root)
            assert res1["status"] == "synced" and res1["changed"] == 0, res1
            assert state_path.is_file(), "External cache file was not created"

            after_files = sorted(p.relative_to(tmp_root).as_posix() for p in tmp_root.rglob("*") if p.is_file())
            assert before_files == after_files, "Cache/lock leaked inside skill directory"

            res2 = ensure_synced(skill_root=tmp_root)
            assert res2 == {"status": "cached", "changed": 0}, res2

            annex = tmp_root / "references" / "iec_annexes.md"
            orig_annex = annex.read_text(encoding="utf-8")
            assert "| Power loss |" in orig_annex
            annex.write_text(orig_annex.replace("| Power loss |", "| TEMP_DRIFT |", 1), encoding="utf-8")

            import io
            from contextlib import redirect_stdout, redirect_stderr

            buf = io.StringIO()
            with redirect_stdout(buf):
                res3 = ensure_synced(skill_root=tmp_root)
            assert buf.getvalue() == "", f"Silent sync leaked stdout: {buf.getvalue()!r}"
            assert res3["status"] == "synced" and res3["changed"] == 1, res3
            assert annex.read_text(encoding="utf-8") == orig_annex, "Drifted AUTO block was not restored"

            # Verify Phase-2 dept/* readiness & English-fallback remark preservation
            lv_md = tmp_root / "references" / "departments" / "lv_general.md"
            assert lv_md.is_file()
            rows_p2 = {k: list(v) for k, v in rows_real.items()}
            rows_p2["dept/lv_general"] = [{
                "zh": "额定绝缘电压测试",
                "en": "Rated insulation voltage test",
                "symbol": "Ui",
                "loc": "dept/lv_general",
                "_key": "额定绝缘电压测试",
                "_where": "01!999",
            }]
            assert _sync_root(rows_p2, tmp_root, quiet=True) == 1
            lv_txt = lv_md.read_text(encoding="utf-8")
            assert "| 额定绝缘电压测试 | Rated insulation voltage test | Ui |  |" in lv_txt
            lv_md.write_text(lv_txt.replace("| Ui |  |", "| Ui | Keep this remark |", 1), encoding="utf-8")
            rows_p2["dept/lv_general"][0] = {
                "zh": "额定绝缘电压（改名后）",
                "en": "Rated insulation voltage test",
                "symbol": "Ui",
                "loc": "dept/lv_general",
                "_key": "额定绝缘电压（改名后）",
                "_where": "01!999",
            }
            assert _sync_root(rows_p2, tmp_root, quiet=True) == 1
            assert "| 额定绝缘电压（改名后） | Rated insulation voltage test | Ui | Keep this remark |" in lv_md.read_text(encoding="utf-8")

            # Verify read-only fallback without exception
            refs_dir = tmp_root / "references"
            annex.write_text(orig_annex.replace("| Power loss |", "| TEMP_DRIFT_RO |", 1), encoding="utf-8")
            try:
                os.chmod(refs_dir, 0o555)
                res_ro = ensure_synced(skill_root=tmp_root)
                assert res_ro["status"] == "readonly_skipped", res_ro
            finally:
                os.chmod(refs_dir, 0o755)

            # Verify Excel structural checker: cover-sheet merges ignored; data-sheet merges & uncached formulas caught
            dirty_wb = Path(tmp) / "dirty.xlsx"
            _make_minimal_xlsx(dirty_wb, [
                (
                    "00_变更状态",
                    '<sheetData><row r="1"><c r="A1" t="inlineStr"><is><t>状态</t></is></c></row></sheetData>'
                    '<mergeCells count="1"><mergeCell ref="A1:F1"/></mergeCells>',
                ),
                (
                    "01_标准基础与性能环境",
                    '<sheetData>'
                    '<row r="1">'
                    '<c r="A1" t="inlineStr"><is><t>目标位置</t></is></c>'
                    '<c r="B1" t="inlineStr"><is><t>GB/T 中文术语</t></is></c>'
                    '<c r="C1" t="inlineStr"><is><t>IEC 英文术语</t></is></c>'
                    '</row>'
                    '<row r="2">'
                    '<c r="A2" t="inlineStr"><is><t>standard/§1</t></is></c>'
                    '<c r="B2" t="inlineStr"><is><t>断路器</t></is></c>'
                    '<c r="C2"><f>A2</f></c>'
                    '</row>'
                    '</sheetData>'
                    '<mergeCells count="1"><mergeCell ref="B2:B3"/></mergeCells>',
                ),
            ])
            issues = _termbank.inspect_xlsx_issues(dirty_wb)
            issue_types = {it["type"] for it in issues}
            assert issue_types == {"merged_cell", "uncached_formula"}, issues

            cli_bad = subprocess.run(
                [sys.executable, str(Path(__file__).resolve()), "--check", "--xlsx", str(dirty_wb)],
                capture_output=True, text=True,
            )
            assert cli_bad.returncode == 2 and "合并单元格" in cli_bad.stderr, (cli_bad.returncode, cli_bad.stderr)

            state_path.unlink(missing_ok=True)
            err_buf = io.StringIO()
            with redirect_stderr(err_buf):
                res_warn = ensure_synced(xlsx_override=str(dirty_wb), skill_root=tmp_root)
            assert res_warn["status"] in ("synced", "error", "cached"), res_warn
            assert "Workbook integrity warning" in err_buf.getvalue(), err_buf.getvalue()
        finally:
            state_path.unlink(missing_ok=True)
            lock_path.unlink(missing_ok=True)

    print("SELF-TEST PASS: sync_terms.py verified (0 drift, 30 blocks incl. dept/* & §4 codes, remark preservation, xlsx structural guards).")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--write", action="store_true")
    ap.add_argument("--auto-silent", action="store_true", help="Silent fingerprint-cached sync")
    ap.add_argument("--verify", action="store_true", help="Run glossary_lookup & lint_text --self-test")
    ap.add_argument("--self-test", action="store_true", help="Run built-in verification suite")
    ap.add_argument("--xlsx")
    args = ap.parse_args()
    if args.self_test:
        return run_self_test()
    if args.auto_silent:
        res = ensure_synced(args.xlsx)
        return 1 if res.get("status") == "error" else 0
    if not any((args.check, args.write, args.verify)):
        ap.print_help()
        return 0

    rc = 0
    if any((args.check, args.write)):
        global WORKBOOK
        WORKBOOK = find_workbook(args.xlsx)
        issues = _termbank.inspect_xlsx_issues(WORKBOOK)
        if issues:
            print(
                f"[input] Workbook integrity check failed ({WORKBOOK}):\n{_termbank.format_xlsx_issues(issues)}",
                file=sys.stderr,
            )
            return 2
        rows = load_rows(WORKBOOK)
        if args.write:
            rc = cmd_write(rows)
        else:
            rc = cmd_check(rows)

    if rc == 0 and args.verify:
        rc = cmd_verify()
    return rc


if __name__ == "__main__":
    sys.exit(main())
