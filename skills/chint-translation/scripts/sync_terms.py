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
read_xlsx_stdlib = _termbank.read_xlsx_stdlib

# loc -> spec
# Core sections: cols = first 3 cols from excel (`zh`, `en`, `symbol`/`code`/`clause`), total >= 4 (trailing cols preserved).
# Blacklist sections: kind="blacklist", cols = 3 cols from sheet 08 (`pat`, `meta`, `fix`), total = 3.
SPEC: dict[str, dict] = {
    "standard/§1": dict(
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
        cols=("code", "zh", "en"), total=4,
    ),
    "mccb/§2": dict(
        kind="core",
        file="references/departments/mccb.md",
        cols=("zh", "en", "symbol"), total=4,
    ),
    "mccb/§3": dict(
        kind="core",
        file="references/departments/mccb.md",
        cols=("code", "zh", "en"), total=4,
    ),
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
}

WORKBOOK: Path = Path()


# ---------------------------------------------------------------- workbook

def _candidates() -> list[Path]:
    env = os.environ.get("CHINT_TERM_XLSX")
    out: list[Path] = []
    if env:
        out.append(Path(env).expanduser())
    # Portable built-in skill asset (primary SSOT)
    out.append(SKILL_ROOT / "assets")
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


def load_rows(path: Path) -> dict[str, list[dict]]:
    core_rows, bl_rows = _termbank.read_term_bank(path, sanitize=False)
    groups: dict[str, list[dict]] = {k: [] for k in SPEC}
    allowed_core = ", ".join(k for k, v in SPEC.items() if v["kind"] == "core")
    allowed_bl = ", ".join(k for k, v in SPEC.items() if v["kind"] == "blacklist")
    seen_schneider: set[str] = set()
    seen_chint: set[str] = set()

    for r in core_rows:
        if not r["GB/T 中文术语"]:
            continue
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
                f"[input] {r['_sheet']}!{r['_loc_col']}{r['_row']} has unknown core 目标位置 {loc!r}; "
                f"allowed: {allowed_core}"
            )
        groups[loc].append({
            "zh": r["GB/T 中文术语"],
            "alias": r["中文别名"],
            "en": r["IEC 英文术语"],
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
                f"[input] {r['_sheet']}!{r['_loc_col']}{r['_row']} has unknown blacklist 目标位置 {loc!r}; "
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


def render(loc: str, rows: list[dict], tail: dict[str, list[str]], header: list[str]) -> str:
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
        if spec["kind"] == "blacklist":
            out.append("| " + " | ".join(first) + " |")
        else:
            n_cols = len(cols)
            rest = tail.get(row["_key"])
            if rest is None:
                rest = tail.get(_common.clean_md_latex(row["_key"]), [""] * (spec["total"] - n_cols))
            rest = (rest + [""] * (spec["total"] - n_cols))[: spec["total"] - n_cols]
            out.append("| " + " | ".join(first + [_cell(x) for x in rest]) + " |")
    out.append(f"<!-- AUTO:END {loc} -->")
    return "\n".join(out)


def existing_tail(path: Path, loc: str) -> dict[str, list[str]]:
    """Map row key -> trailing cells (or full row for ordering), from AUTO block if present."""
    spec = SPEC[loc]
    text = path.read_text(encoding="utf-8")
    rows: list[list[str]] = []
    bounds = block_bounds(text, loc)
    if bounds is not None:
        inside = [l for l in text[bounds[0] : bounds[1]].splitlines() if l.startswith("|")]
        for line in inside[2:]:
            rows.append(_common.split_md_row(line))

    tail: dict[str, list[str]] = {}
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
        return tail

    n_cols = len(spec["cols"])
    zh_idx = 0 if spec["cols"][0] == "zh" else 1
    for cells in rows:
        if len(cells) < n_cols + 1 or zh_idx >= len(cells):
            continue
        tail[cells[zh_idx]] = cells[n_cols:]
        norm_k = _common.clean_md_latex(cells[zh_idx])
        if norm_k:
            tail.setdefault(norm_k, cells[n_cols:])
    return tail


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

    if not _common.acquire_lock(lock_path):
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
            assert "| Power loss |" in orig_annex
            annex.write_text(orig_annex.replace("| Power loss |", "| TEMP_DRIFT |", 1), encoding="utf-8")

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
            annex.write_text(orig_annex.replace("| Power loss |", "| TEMP_DRIFT_RO |", 1), encoding="utf-8")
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
