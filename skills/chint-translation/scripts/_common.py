#!/usr/bin/env python3
"""Shared pure-stdlib utilities, Markdown table iteration, and fast-path sync triggers."""
from __future__ import annotations

import hashlib
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from collections.abc import Iterator
from pathlib import Path

_NEWLINE_RE = re.compile(r"\r?\n")
_WS_RE = re.compile(r"\s+")
_MD_LINK_RE = re.compile(r"\[([^\]]+)\]\([^)]+\)")
_MD_ITALIC_RE = re.compile(r"\*([^*\n]+?)\*")
_LATEX_BLOCK_RE = re.compile(r"\$([^$]+)\$")
_SLOT_VAL_RE = re.compile(r"\s*=\s*\{\{[^}:]+:\s*([^}]+)\}\}")
_SLOT_BARE_RE = re.compile(r"\s*=\s*\{\{[^}]+\}\}")
_MD_SEP_RE = re.compile(r":?-{2,}:?")
_LATEX_BRACES_RE = re.compile(r"[{}\\]")

_LATEX_SUBS: tuple[tuple[re.Pattern[str], str], ...] = (
    (re.compile(r"\\Delta\s*"), "Δ"),
    (re.compile(r"\\geq?\b"), "≥"),
    (re.compile(r"\\leq?\b"), "≤"),
    (re.compile(r"\\pm\b"), "±"),
    (re.compile(r"\\times\b"), "×"),
    (re.compile(r"\\circ\b"), "°"),
    (re.compile(r"\\,"), " "),
    (re.compile(r"\\(?:text|mathrm)\{([^}]+)\}"), r"\1"),
    (re.compile(r"\^2|\^\{2\}"), "²"),
    (re.compile(r"_\{([^}]+)\}"), r"\1"),
    (re.compile(r"_([A-Za-z0-9Δ]+)"), r"\1"),
    (re.compile(r"\^\{([^}]+)\}"), r"\1"),
)

_FAST_MARKERS = frozenset("*`[\\$")
_FAST_MARKERS_SLOT = frozenset("*`[\\${")


def norm_text(val: object) -> str:
    """Normalize a cell value by replacing line breaks with spaces and stripping whitespace."""
    if val is None:
        return ""
    s = str(val)
    if "\n" in s or "\r" in s:
        s = _NEWLINE_RE.sub(" ", s)
    return s.strip()


def _replace_latex(m: re.Match[str]) -> str:
    inner = m.group(1)
    for pat, repl in _LATEX_SUBS:
        inner = pat.sub(repl, inner)
    return _LATEX_BRACES_RE.sub("", inner)


def clean_md_latex(text: str, *, collapse_slots: bool = False) -> str:
    """Strip Markdown formatting and inline LaTeX into plain comparable text."""
    markers = _FAST_MARKERS_SLOT if collapse_slots else _FAST_MARKERS
    if not any(ch in text for ch in markers):
        return _WS_RE.sub(" ", text).strip()

    s = _MD_LINK_RE.sub(r"\1", text) if "[" in text else text
    if "**" in s:
        s = s.replace("**", "")
    if "`" in s:
        s = s.replace("`", "")
    if "\\|" in s:
        s = s.replace("\\|", "|")
    if "*" in s:
        s = _MD_ITALIC_RE.sub(r"\1", s)
    if "$" in s:
        s = _LATEX_BLOCK_RE.sub(_replace_latex, s)
    if collapse_slots and "{{" in s:
        s = _SLOT_VAL_RE.sub(r" (\1)", s)
        s = _SLOT_BARE_RE.sub("", s)
    return _WS_RE.sub(" ", s).strip()


def split_md_row(line: str) -> list[str]:
    """Split a Markdown pipe-table row respecting inline backticks and \\| / \\` escapes."""
    s = line.strip()
    if s.startswith("|"):
        s = s[1:]
    if s.endswith("|") and not s.endswith(r"\|"):
        s = s[:-1]
    if "`" not in s and "\\" not in s:
        return [c.strip() for c in s.split("|")]
    cells: list[str] = []
    buf: list[str] = []
    in_code = False
    i = 0
    while i < len(s):
        ch = s[i]
        if ch == "\\" and i + 1 < len(s) and s[i + 1] in {"|", "`"}:
            buf.append(s[i : i + 2])
            i += 2
            continue
        if ch == "`":
            in_code = not in_code
            buf.append(ch)
        elif ch == "|" and not in_code:
            cells.append("".join(buf).strip())
            buf = []
        else:
            buf.append(ch)
        i += 1
    cells.append("".join(buf).strip())
    return cells


def iter_md_table_rows(text: str) -> Iterator[tuple[str, list[str], list[str]]]:
    """Yield (h2_heading, raw_headers, raw_cells) for every data row in Markdown pipe tables."""
    h2 = ""
    headers: list[str] | None = None
    saw_sep = False
    for raw_line in text.splitlines():
        s = raw_line.strip()
        if s.startswith("## "):
            h2 = s
            headers = None
            saw_sep = False
            continue
        if s.startswith("### "):
            headers = None
            saw_sep = False
            continue
        if not s.startswith("|"):
            headers = None
            saw_sep = False
            continue
        cells = split_md_row(s)
        if all(_MD_SEP_RE.fullmatch(c.replace(" ", "")) for c in cells if c):
            if headers is not None:
                saw_sep = True
            continue
        if headers is None:
            headers = cells
            saw_sep = False
            continue
        if not saw_sep:
            continue
        yield h2, headers, cells


def col_letter(idx_1based: int) -> str:
    """Convert a 1-based column index to an Excel column letter."""
    s = ""
    n = idx_1based
    while n > 0:
        n, r = divmod(n - 1, 26)
        s = chr(ord("A") + r) + s
    return s


def map_headers(
    header_row: list[str] | tuple[object, ...],
    aliases: dict[str, set[str]],
    *,
    one_based: bool = False,
) -> dict[str, int]:
    """Map canonical column keys to header indices using an alias table."""
    col_map: dict[str, int] = {}
    start = 1 if one_based else 0
    for c_idx, raw in enumerate(header_row, start):
        h = _WS_RE.sub(" ", norm_text(raw)).strip()
        if not h:
            continue
        for key, names in aliases.items():
            if key not in col_map and h in names:
                col_map[key] = c_idx
                break
    return col_map


def file_sig(path: Path) -> list[int] | None:
    """Return [mtime_ns, size] signature for a file, or None if inaccessible."""
    try:
        st = path.stat()
    except OSError:
        return None
    return [st.st_mtime_ns, st.st_size]


def atomic_write_text(path: Path, content: str) -> None:
    """Atomically write UTF-8 text via a temporary sibling file and os.replace."""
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


def acquire_lock(lock_path: Path, timeout_s: float = 0.5, stale_s: float = 10.0) -> bool:
    """Acquire an exclusive lock file with stale-lock recovery and timeout."""
    deadline = time.monotonic() + timeout_s
    while True:
        try:
            fd = os.open(str(lock_path), os.O_CREAT | os.O_EXCL | os.O_WRONLY)
            os.close(fd)
            return True
        except FileExistsError:
            try:
                if time.time() - lock_path.stat().st_mtime > stale_s:
                    lock_path.unlink(missing_ok=True)
                    continue
            except OSError:
                pass
            if time.monotonic() >= deadline:
                return False
            time.sleep(0.02)
        except OSError:
            return False


def cache_dir_for_user() -> Path:
    """Return the per-user temporary cache directory for sync state and locks."""
    uid = str(os.getuid()) if hasattr(os, "getuid") else "user"
    return Path(tempfile.gettempdir()) / f"chint-translation-sync-{uid}"


def _run_module_fn(mod_name: str, script_path: Path, fn_name: str) -> None:
    spec = importlib.util.spec_from_file_location(mod_name, str(script_path))
    if spec and spec.loader:
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        getattr(mod, fn_name)()


def _read_feishu_config_dict() -> dict:
    cfg_file = Path.home() / ".config" / "chint-translation" / "feishu.json"
    if not cfg_file.is_file():
        return {}
    try:
        data = json.loads(cfg_file.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def _has_feishu_base_config() -> bool:
    if os.environ.get("CHINT_FEISHU_BASE_TOKEN", "").strip():
        return True
    return bool(str(_read_feishu_config_dict().get("base_token", "")).strip())


def _has_feishu_webhook_config() -> bool:
    if os.environ.get("CHINT_FEISHU_PR_WEBHOOK", "").strip():
        return True
    return bool(str(_read_feishu_config_dict().get("pr_webhook_url", "")).strip())


def _has_feishu_config() -> bool:
    return _has_feishu_base_config() or _has_feishu_webhook_config()


def maybe_auto_sync_terms(skill_root: Path) -> None:
    """Fast-path cache check; trigger non-blocking Feishu refresh & local Excel->MD sync only when stale."""
    if os.environ.get("CHINT_NO_AUTO_SYNC") == "1":
        return

    root = skill_root.resolve()
    wb = (
        Path(os.environ["CHINT_TERM_XLSX"]).expanduser()
        if os.environ.get("CHINT_TERM_XLSX")
        else (root / "assets" / "翻译术语对照表.xlsx")
    )
    if not wb.is_file() or wb.name.startswith("~$"):
        return

    cdir = cache_dir_for_user()
    key = hashlib.sha256(str(root).encode("utf-8")).hexdigest()[:16]
    wb_sig = file_sig(wb)

    has_lark_mode = shutil.which("lark-cli") is not None and _has_feishu_base_config()
    has_webhook_mode = _has_feishu_webhook_config()
    if os.environ.get("CHINT_NO_FEISHU_SYNC") != "1" and (has_lark_mode or has_webhook_mode):
        f_state = cdir / f"feishu-state-{key}.json"
        f_cached: dict = {}
        try:
            if f_state.is_file():
                f_cached = json.loads(f_state.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            f_cached = {}
        now = time.time()
        try:
            ttl = float(os.environ.get("CHINT_FEISHU_PULL_TTL", "1800"))
        except ValueError:
            ttl = 1800.0
        try:
            cooldown = float(os.environ.get("CHINT_FEISHU_ERROR_COOLDOWN", "60"))
        except ValueError:
            cooldown = 60.0
        local_changed = wb_sig != f_cached.get("last_push_xlsx_sig")
        pull_due = has_lark_mode and ((now - float(f_cached.get("last_pull_ts", 0))) >= ttl)
        in_cooldown = (now - float(f_cached.get("last_error_ts", 0))) < cooldown
        if (local_changed or pull_due) and not in_cooldown:
            feishu_sp = root / "scripts" / "feishu_sync.py"
            if feishu_sp.is_file():
                try:
                    if os.environ.get("CHINT_FEISHU_SYNC_FOREGROUND") == "1":
                        _run_module_fn("_chint_feishu_sync", feishu_sp, "ensure_cloud_synced")
                    else:
                        popen_kwargs: dict[str, object] = {}
                        if os.name == "nt":
                            popen_kwargs["creationflags"] = (
                                getattr(subprocess, "CREATE_NO_WINDOW", 0)
                                | getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0)
                            )
                        else:
                            popen_kwargs["start_new_session"] = True
                        subprocess.Popen(
                            [sys.executable, str(feishu_sp), "auto-sync", "--quiet"],
                            stdin=subprocess.DEVNULL,
                            stdout=subprocess.DEVNULL,
                            stderr=subprocess.DEVNULL,
                            **popen_kwargs,
                        )
                except Exception:
                    pass

    s_state = cdir / f"state-{key}.json"
    need_md_sync = True
    try:
        if s_state.is_file():
            s_cached = json.loads(s_state.read_text(encoding="utf-8"))
            mds = s_cached.get("mds")
            if (
                s_cached.get("wb") == str(wb.resolve())
                and s_cached.get("wb_sig") == wb_sig
                and isinstance(mds, dict)
                and mds
                and all(file_sig(root / rel) == sig for rel, sig in mds.items())
            ):
                need_md_sync = False
    except (OSError, ValueError):
        need_md_sync = True

    if need_md_sync:
        sync_sp = root / "scripts" / "sync_terms.py"
        if sync_sp.is_file():
            try:
                _run_module_fn("_chint_sync_terms", sync_sp, "ensure_synced")
            except Exception:
                pass
