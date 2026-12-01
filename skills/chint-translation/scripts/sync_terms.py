#!/usr/bin/env python3
"""Translate term bank: xlsx -> skill references (.md) synchroniser (zero-dep stdlib).

Single source of truth: built-in `assets/翻译术语对照表.xlsx` (portable across devices).
Rewrites only the marked `<!-- AUTO:BEGIN <loc> -->` ... `<!-- AUTO:END <loc> -->` blocks.
Core term blocks preserve columns 4+ verbatim; blacklist blocks (`08_*`) emit 3-column
tables directly from Sheet `08_翻译禁忌与防呆词库`.

Usage:
    sync_terms.py --check               # read-only: report per-section status
    sync_terms.py --coverage            # read-only: term-bank coverage of core sections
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
import time
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

SKILL_ROOT = Path(__file__).resolve().parents[1]
CORE_SHEETS = ("01", "02", "03", "04", "05", "06", "09")
BLACKLIST_SHEETS = ("08",)

# loc -> spec
# Core sections: cols = first 3 cols from excel (`zh`, `en`, `symbol`/`code`/`clause`), total >= 4 (trailing cols preserved).
# Blacklist sections: kind="blacklist", cols = 3 cols from sheet 08 (`pat`, `meta`, `fix`), total = 3.
SPEC: dict[str, dict] = {
    "standard/§1": dict(
        kind="core",
        file="references/iec_60947_2_standard.md",
        cols=("clause", "zh", "en"), total=4,
        anchor="## 1. Core Terms & Definitions",
    ),
    "standard/§2.2": dict(
        kind="core",
        file="references/iec_60947_2_standard.md",
        cols=("symbol", "zh", "en"), total=5,
        anchor="### 2.2 Main-Circuit, Control & Release Characteristics",
    ),
    "standard/§4": dict(
        kind="core",
        file="references/iec_60947_2_standard.md",
        cols=("zh", "en", "symbol"), total=5,
        anchor="## 4. Coordination, Selectivity & Back-up Protection",
    ),
    "acb/§2": dict(
        kind="core",
        file="references/departments/acb.md",
        cols=("zh", "en", "symbol"), total=4,
        anchor="## 2. ACB Product Taxonomy, Electronic Trip Units & Protection",
    ),
    "acb/§3.1": dict(
        kind="core",
        file="references/departments/acb.md",
        cols=("code", "zh", "en"), total=4,
        anchor="### 3.1 Official CHINT ACB Accessory & Component Matrix",
    ),
    "mccb/§2": dict(
        kind="core",
        file="references/departments/mccb.md",
        cols=("zh", "en", "symbol"), total=4,
        anchor="## 2. MCCB Department Taxonomy & Protection Terms",
    ),
    "mccb/§3": dict(
        kind="core",
        file="references/departments/mccb.md",
        cols=("code", "zh", "en"), total=4,
        anchor="## 3. CHINT MCCB Mounting, Connections & Exclusive Accessories",
    ),
    "annex": dict(
        kind="core",
        file="references/iec_annexes.md",
        cols=("clause", "zh", "en"), total=4,
        anchor="| Annex & Status |",
    ),
    "blacklist/common": dict(
        kind="blacklist",
        file="references/audit_blacklist.md",
        cols=("pat", "meta", "fix"), total=3,
        anchor="## 1. Substantive IEC & Anti-Chinglish Blacklist (Common)",
    ),
    "blacklist/competitor": dict(
        kind="blacklist",
        file="references/audit_blacklist.md",
        cols=("meta", "pat", "fix"), total=3,
        anchor="## 2. Competitor Accessory Codes (Common & ACB)",
    ),
    "blacklist/zh": dict(
        kind="blacklist",
        file="references/audit_blacklist.md",
        cols=("meta", "pat", "fix"), total=3,
        anchor="## 3. `GB/T 14048.2—2020` Statutory Chinese Redlines",
    ),
    "blacklist/acb": dict(
        kind="blacklist",
        file="references/audit_blacklist.md",
        cols=("pat", "meta", "fix"), total=3,
        anchor="## 4. ACB Substantive Blacklist",
    ),
    "blacklist/mccb": dict(
        kind="blacklist",
        file="references/audit_blacklist.md",
        cols=("pat", "meta", "fix"), total=3,
        anchor="## 5. MCCB Substantive Blacklist",
    ),
}

WORKBOOK: Path = Path()


# ---------------------------------------------------------------- stdlib xlsx reader

def _col_index_from_ref(ref: str) -> int:
    letters = "".join(ch for ch in ref if ch.isalpha()).upper()
    idx = 0
    for ch in letters:
        idx = idx * 26 + (ord(ch) - ord("A") + 1)
    return idx


def _parse_shared_strings(zf: zipfile.ZipFile) -> list[str]:
    if "xl/sharedStrings.xml" not in zf.namelist():
        return []
    root = ET.fromstring(zf.read("xl/sharedStrings.xml"))
    ns = {"s": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}
    out: list[str] = []
    for si in root.findall("s:si", ns):
        parts = [t.text or "" for t in si.iter("{http://schemas.openxmlformats.org/spreadsheetml/2006/main}t")]
        out.append("".join(parts))
    return out


def read_xlsx_stdlib(path: Path) -> dict[str, list[list[str]]]:
    """Read all sheets of an .xlsx workbook into {sheet_name: [[col1, ...], ...]} using stdlib only."""
    ns_main = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"
    ns_rel = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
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

        for sh in wb_root.findall(f".//{{{ns_main}}}sheet"):
            name = sh.attrib.get("name", "")
            rid = sh.attrib.get(f"{{{ns_rel}}}id", "")
            target = rid_to_target.get(rid, "")
            if not name or not target or target not in zf.namelist():
                continue
            ws_root = ET.fromstring(zf.read(target))
            rows_map: dict[int, dict[int, str]] = {}
            max_col = 0
            max_row = 0
            for row_el in ws_root.findall(f".//{{{ns_main}}}sheetData/{{{ns_main}}}row"):
                r_attr = row_el.attrib.get("r")
                r_idx = int(r_attr) if r_attr and r_attr.isdigit() else (max_row + 1)
                max_row = max(max_row, r_idx)
                row_cells: dict[int, str] = {}
                next_col = 1
                for c_el in row_el.findall(f"{{{ns_main}}}c"):
                    ref = c_el.attrib.get("r", "")
                    c_idx = _col_index_from_ref(ref) if ref else next_col
                    next_col = c_idx + 1
                    max_col = max(max_col, c_idx)
                    ctype = c_el.attrib.get("t", "")
                    val = ""
                    if ctype == "s":
                        v_el = c_el.find(f"{{{ns_main}}}v")
                        if v_el is not None and v_el.text is not None:
                            s_idx = int(v_el.text)
                            val = shared[s_idx] if 0 <= s_idx < len(shared) else ""
                    elif ctype == "inlineStr":
                        parts = [t.text or "" for t in c_el.iter(f"{{{ns_main}}}t")]
                        val = "".join(parts)
                    else:
                        v_el = c_el.find(f"{{{ns_main}}}v")
                        if v_el is not None and v_el.text is not None:
                            val = v_el.text
                    row_cells[c_idx] = val
                rows_map[r_idx] = row_cells

            matrix: list[list[str]] = []
            for r_i in range(1, max_row + 1):
                rc = rows_map.get(r_i, {})
                matrix.append([rc.get(c_i, "") for c_i in range(1, max_col + 1)])
            sheets[name] = matrix
    return sheets


# ---------------------------------------------------------------- workbook

def _candidates() -> list[Path]:
    env = os.environ.get("CHINT_TERM_XLSX")
    out: list[Path] = []
    if env:
        out.append(Path(env).expanduser())
    # Portable built-in skill asset (primary SSOT)
    out.append(SKILL_ROOT / "assets")
    # Legacy main repo fallback
    out.append(SKILL_ROOT.parents[2] / "agent database")
    out.append(SKILL_ROOT.parents[0].parents[0] / "resources" / "agent database")
    out.append(Path.home() / "Documents" / "chint" / "resources" / "agent database")
    return out


def find_workbook(explicit: str | None) -> Path:
    if explicit:
        p = Path(explicit).expanduser()
        if not p.exists():
            raise SystemExit(f"[input] workbook not found: {p}")
        return p
    for base in _candidates():
        if not base.exists():
            continue
        if base.is_file():
            return base
        fixed = base / "翻译术语对照表.xlsx"
        if fixed.is_file():
            return fixed
        hits = sorted(base.glob("翻译术语对照表_v*.xlsx"))
        hits = [h for h in hits if not h.name.startswith("~$")]
        if hits:
            return hits[-1]
    raise SystemExit(
        "[input] 翻译术语对照表.xlsx not found in assets/; set CHINT_TERM_XLSX or pass --xlsx"
    )


CORE_COL = {"zh": 1, "alias": 2, "en": 3, "symbol": 4, "code": 4, "ul": 5, "clause": 6, "internal": 7, "loc": 8}
BL_COL = {"pat": 1, "meta": 2, "fix": 3, "note": 4, "status": 5, "loc": 6}


def load_rows(path: Path) -> dict[str, list[dict]]:
    sheets = read_xlsx_stdlib(path)
    groups: dict[str, list[dict]] = {k: [] for k in SPEC}
    for name, matrix in sheets.items():
        prefix = name[:2]
        if not prefix.isdigit():
            continue
        if prefix in CORE_SHEETS:
            for r_idx, raw_row in enumerate(matrix[1:], 2):
                def _get(c: int) -> str:
                    return raw_row[c - 1] if c - 1 < len(raw_row) else ""

                loc = _get(CORE_COL["loc"]).strip()
                zh = _get(CORE_COL["zh"]).strip()
                if not loc or not zh:
                    continue
                if loc not in SPEC or SPEC[loc]["kind"] != "core":
                    raise SystemExit(
                        f"[input] {name}!H{r_idx} has unknown core 目标位置 {loc!r}; "
                        f"allowed: {', '.join(k for k, v in SPEC.items() if v['kind'] == 'core')}"
                    )
                row = {k: re.sub(r"\r?\n", " ", _get(c)).strip() for k, c in CORE_COL.items()}
                row["_key"] = row["zh"]
                row["_where"] = f"{name}!{r_idx}"
                groups[loc].append(row)
        elif prefix in BLACKLIST_SHEETS:
            for r_idx, raw_row in enumerate(matrix[1:], 2):
                def _get(c: int) -> str:
                    return raw_row[c - 1] if c - 1 < len(raw_row) else ""

                loc = _get(BL_COL["loc"]).strip()
                pat = _get(BL_COL["pat"]).strip()
                status = _get(BL_COL["status"]).strip()
                if not loc or not pat:
                    continue
                if status and status != "已发布":
                    continue
                if loc not in SPEC or SPEC[loc]["kind"] != "blacklist":
                    raise SystemExit(
                        f"[input] {name}!F{r_idx} has unknown blacklist 目标位置 {loc!r}; "
                        f"allowed: {', '.join(k for k, v in SPEC.items() if v['kind'] == 'blacklist')}"
                    )
                row = {k: re.sub(r"\r?\n", " ", _get(c)).strip() for k, c in BL_COL.items()}
                row["_key"] = row["pat"]
                row["_where"] = f"{name}!{r_idx}"
                groups[loc].append(row)
    return groups


# ---------------------------------------------------------------- render

def _cell(v: str) -> str:
    return re.sub(r"(?<!\\)\|", r"\\|", v)


def render(loc: str, rows: list[dict], tail: dict[str, list[str]], header: list[str]) -> str:
    """Emit the AUTO block: verbatim header/separator plus regenerated data rows."""
    spec = SPEC[loc]
    cols = spec["cols"]
    out = [f"<!-- AUTO:BEGIN {loc} -->", *header]
    for row in rows:
        first = [_cell(row[c]) for c in cols]
        if spec["kind"] == "blacklist":
            out.append("| " + " | ".join(first) + " |")
        else:
            rest = tail.get(row["_key"], [""] * (spec["total"] - 3))
            rest = (rest + [""] * (spec["total"] - 3))[: spec["total"] - 3]
            out.append("| " + " | ".join(first + [_cell(x) for x in rest]) + " |")
    out.append(f"<!-- AUTO:END {loc} -->")
    return "\n".join(out)


def split_row(line: str) -> list[str]:
    s = line.strip()
    if s.startswith("|"):
        s = s[1:]
    if s.endswith("|") and not s.endswith(r"\|"):
        s = s[:-1]
    cells, buf, code = [], [], False
    i = 0
    while i < len(s):
        ch = s[i]
        if ch == "\\" and i + 1 < len(s) and s[i + 1] in {"|", "`"}:
            buf.append(s[i : i + 2])
            i += 2
            continue
        if ch == "`":
            code = not code
            buf.append(ch)
        elif ch == "|" and not code:
            cells.append("".join(buf).strip())
            buf = []
        else:
            buf.append(ch)
        i += 1
    cells.append("".join(buf).strip())
    return cells


def existing_tail(path: Path, loc: str) -> dict[str, list[str]]:
    """Map row key -> trailing cells (or full row for ordering), from AUTO block if present."""
    spec = SPEC[loc]
    text = path.read_text(encoding="utf-8")
    rows: list[list[str]] = []
    bounds = block_bounds(text, loc)
    if bounds is not None:
        inside = [l for l in text[bounds[0] : bounds[1]].splitlines() if l.startswith("|")]
        for line in inside[2:]:
            rows.append(split_row(line))
    else:
        lines = text.splitlines()
        start = 0
        for i, line in enumerate(lines):
            if line.startswith(spec["anchor"]):
                start = i
                break
        seen_header = False
        for line in lines[start:]:
            if not line.startswith("|"):
                if seen_header:
                    break
                continue
            cells = split_row(line)
            if all(re.fullmatch(r":?-{2,}:?", c.replace(" ", "")) for c in cells if c):
                continue
            if not seen_header:
                seen_header = True
                continue
            rows.append(cells)

    tail: dict[str, list[str]] = {}
    if spec["kind"] == "blacklist":
        key_idx = 0 if spec["cols"][0] == "pat" else 1
        for cells in rows:
            if key_idx < len(cells):
                tail[cells[key_idx]] = []
        return tail

    zh_idx = 0 if spec["cols"][0] == "zh" else 1
    for cells in rows:
        if len(cells) < 4 or zh_idx >= len(cells):
            continue
        tail[cells[zh_idx]] = cells[3:]
    return tail


def block_header(text: str, loc: str) -> list[str] | None:
    b = block_bounds(text, loc)
    if b is None:
        return None
    inside = [l for l in text[b[0] : b[1]].splitlines() if l.startswith("|")]
    return inside[:2] if len(inside) >= 2 else None


def order_rows(rows: list[dict], tail: dict[str, list[str]]) -> list[dict]:
    rank = {k: i for i, k in enumerate(tail)}
    return sorted(rows, key=lambda r: rank.get(r["_key"], len(rank)))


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
        tail = existing_tail(path, loc)
        rows = order_rows(rows_by_loc[loc], tail)
        hdr = block_header(text, loc) or []
        want = render(loc, rows, tail, hdr)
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


def cmd_coverage(rows_by_loc: dict[str, list[dict]]) -> int:
    total_md = total_hit = 0
    print(f"workbook: {WORKBOOK}")
    for loc, spec in SPEC.items():
        path = SKILL_ROOT / spec["file"]
        md_rows = existing_tail(path, loc)
        bank = {r["_key"] for r in rows_by_loc[loc]}
        miss = [z for z in md_rows if z not in bank]
        total_md += len(md_rows)
        total_hit += len(md_rows) - len(miss)
        print(f"\n{loc}  —  md {len(md_rows)} 行 / 词库 {len(bank)} 条 / 缺 {len(miss)}")
        for z in miss[:8]:
            print(f"    - {z[:70]}")
        if len(miss) > 8:
            print(f"    … 另 {len(miss) - 8} 条")
    print(f"\n合计 md {total_md} 行，已覆盖 {total_hit}，缺 {total_md - total_hit}")
    return 0


def cmd_instrument() -> int:
    """Wrap the current table body (header + rows) of each unmarked section in AUTO markers."""
    for loc, spec in SPEC.items():
        path = SKILL_ROOT / spec["file"]
        text = path.read_text(encoding="utf-8")
        if block_bounds(text, loc) is not None:
            print(f"  skip {loc}: already instrumented")
            continue
        lines = text.splitlines()
        start = next(
            (i for i, l in enumerate(lines) if l.startswith(spec["anchor"])), None
        )
        if start is None:
            raise SystemExit(f"[instrument] anchor not found for {loc}: {spec['anchor']}")
        h = next((i for i in range(start, len(lines)) if lines[i].startswith("|")), None)
        if h is None:
            raise SystemExit(f"[instrument] table not found for {loc}")
        d0 = h
        d1 = h + 2
        while d1 < len(lines) and lines[d1].startswith("|"):
            d1 += 1
        if d1 <= h + 2:
            raise SystemExit(f"[instrument] no data rows for {loc}")
        lines[d0:d1] = [f"<!-- AUTO:BEGIN {loc} -->", *lines[d0:d1], f"<!-- AUTO:END {loc} -->"]
        path.write_text("\n".join(lines) + "\n", encoding="utf-8")
        print(f"  instrumented {loc} ({d1 - h - 2} rows)")
    return 0


def _atomic_write_text(path: Path, content: str) -> None:
    tmp_name: str | None = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            dir=str(path.parent),
            prefix=".sync_",
            suffix=".tmp",
            delete=False,
        ) as tf:
            tf.write(content)
            tmp_name = tf.name
        os.replace(tmp_name, path)
    except Exception:
        if tmp_name:
            Path(tmp_name).unlink(missing_ok=True)
        raise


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
        tail = existing_tail(path, loc)
        want = render(loc, order_rows(rows_by_loc[loc], tail), tail, block_header(text, loc) or [])
        have = text[bounds[0] : bounds[1]]
        if have == want:
            continue
        _atomic_write_text(path, text[: bounds[0]] + want + text[bounds[1] :])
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
    uid = str(os.getuid()) if hasattr(os, "getuid") else "user"
    base = Path(tempfile.gettempdir()) / f"chint-translation-sync-{uid}"
    key = hashlib.sha256(str(skill_root.resolve()).encode("utf-8")).hexdigest()[:16]
    return base / f"state-{key}.json", base / f"lock-{key}.lock"


def _file_sig(p: Path) -> list[int] | None:
    try:
        st = p.stat()
    except OSError:
        return None
    return [st.st_mtime_ns, st.st_size]


def _snapshot_sig(wb: Path, root: Path, md_rels: list[str]) -> dict:
    return {
        "wb": str(wb.resolve()),
        "wb_sig": _file_sig(wb),
        "mds": {rel: _file_sig(root / rel) for rel in md_rels},
    }


def _acquire_lock(lock_path: Path, timeout_s: float = 0.5) -> bool:
    deadline = time.monotonic() + timeout_s
    while True:
        try:
            fd = os.open(str(lock_path), os.O_CREAT | os.O_EXCL | os.O_WRONLY)
            os.close(fd)
            return True
        except FileExistsError:
            try:
                if time.time() - lock_path.stat().st_mtime > 10.0:
                    lock_path.unlink(missing_ok=True)
                    continue
            except OSError:
                pass
            if time.monotonic() >= deadline:
                return False
            time.sleep(0.02)
        except OSError:
            return False


def ensure_synced(xlsx_override: str | None = None, skill_root: Path | None = None) -> dict:
    """Silent fingerprint-cached Excel->Markdown pre-hook (safe on readonly & concurrency)."""
    if os.environ.get("CHINT_NO_AUTO_SYNC") == "1":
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

    if not _acquire_lock(lock_path):
        return {"status": "busy"}

    try:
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
            _atomic_write_text(state_path, json.dumps(new_sig, ensure_ascii=False))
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


def run_self_test() -> int:
    global WORKBOOK
    WORKBOOK = find_workbook(None)
    assert cmd_check(load_rows(WORKBOOK)) == 0, "Bundled workbook and references are out of sync"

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
            assert "**`Power loss`**" in orig_annex
            annex.write_text(orig_annex.replace("**`Power loss`**", "**`TEMP_DRIFT`**", 1), encoding="utf-8")

            import io
            from contextlib import redirect_stdout

            buf = io.StringIO()
            with redirect_stdout(buf):
                res3 = ensure_synced(skill_root=tmp_root)
            assert buf.getvalue() == "", f"Silent sync leaked stdout: {buf.getvalue()!r}"
            assert res3["status"] == "synced" and res3["changed"] == 1, res3
            assert annex.read_text(encoding="utf-8") == orig_annex, "Drifted AUTO block was not restored"

            # Verify read-only fallback without exception
            refs_dir = tmp_root / "references"
            annex.write_text(orig_annex.replace("**`Power loss`**", "**`TEMP_DRIFT_RO`**", 1), encoding="utf-8")
            try:
                os.chmod(refs_dir, 0o555)
                res_ro = ensure_synced(skill_root=tmp_root)
                assert res_ro["status"] == "readonly_skipped", res_ro
            finally:
                os.chmod(refs_dir, 0o755)
        finally:
            state_path.unlink(missing_ok=True)
            lock_path.unlink(missing_ok=True)

    print("SELF-TEST PASS: sync_terms.py verified (0 drift, fast-path cache, silent atomic auto-sync, read-only fallback).")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--coverage", action="store_true")
    ap.add_argument("--write", action="store_true")
    ap.add_argument("--auto-silent", action="store_true", help="Silent fingerprint-cached sync")
    ap.add_argument("--instrument", action="store_true")
    ap.add_argument("--verify", action="store_true", help="Run glossary_lookup & lint_text --self-test")
    ap.add_argument("--self-test", action="store_true", help="Run built-in verification suite")
    ap.add_argument("--xlsx")
    args = ap.parse_args()
    if args.self_test:
        return run_self_test()
    if args.auto_silent:
        res = ensure_synced(args.xlsx)
        return 1 if res.get("status") == "error" else 0
    if args.instrument:
        rc = cmd_instrument()
        return cmd_verify() if (rc == 0 and args.verify) else rc
    if not any((args.check, args.coverage, args.write, args.verify)):
        ap.print_help()
        return 0

    rc = 0
    if any((args.check, args.coverage, args.write)):
        global WORKBOOK
        WORKBOOK = find_workbook(args.xlsx)
        rows = load_rows(WORKBOOK)
        if args.write:
            rc = cmd_write(rows)
        elif args.check:
            rc = cmd_check(rows)
        else:
            rc = cmd_coverage(rows)

    if rc == 0 and args.verify:
        rc = cmd_verify()
    return rc


if __name__ == "__main__":
    sys.exit(main())
