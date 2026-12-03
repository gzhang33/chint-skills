#!/usr/bin/env python3
"""Disk JSON index cache for chint-translation glossary lookups (zero skill-dir writes)."""
from __future__ import annotations

import hashlib
import json
import os
import sys
from pathlib import Path

_SCRIPT_DIR = str(Path(__file__).resolve().parent)
if _SCRIPT_DIR not in sys.path:
    sys.path.insert(0, _SCRIPT_DIR)
import _common
import _glossary_build

CACHE_SCHEMA_VERSION = 1
_SET_FIELDS = ("forbidden_zh_keys", "forbidden_en_keys")


def _serialize_entries(entries: list[dict]) -> list[dict]:
    out: list[dict] = []
    for e in entries:
        rec = dict(e)
        for sf in _SET_FIELDS:
            if sf in rec and isinstance(rec[sf], set):
                rec[sf] = sorted(rec[sf])
        out.append(rec)
    return out


def _deserialize_entries(raw_entries: list[dict]) -> list[dict]:
    out: list[dict] = []
    for e in raw_entries:
        rec = dict(e)
        for sf in _SET_FIELDS:
            if sf in rec and isinstance(rec[sf], list):
                rec[sf] = set(rec[sf])
        out.append(rec)
    return out


def cache_file_path(
    skill_root: Path,
    dept: str,
    region_path: str | None,
    cache_dir: Path | None = None,
) -> Path:
    cdir = cache_dir if cache_dir is not None else _common.cache_dir_for_user()
    reg_key = str(Path(region_path).resolve()) if region_path else ""
    raw_key = f"{skill_root.resolve()}|{dept}|{reg_key}|v{CACHE_SCHEMA_VERSION}"
    digest = hashlib.sha256(raw_key.encode("utf-8")).hexdigest()[:16]
    return cdir / f"glossary-index-{digest}.json"


def _compute_sig(files: list[Path]) -> dict[str, list[int] | None]:
    return {str(p): _common.file_sig(p) for p in files}


def load_or_build_glossary(
    skill_root: Path,
    dept: str,
    region_path: str | None,
    *,
    use_cache: bool = True,
    cache_dir: Path | None = None,
    input_files: list[Path] | None = None,
    builder=None,
) -> tuple[list[dict], bool]:
    """Return (entries, cache_hit) using external temp JSON cache invalidated by input signatures."""
    if region_path and not Path(region_path).exists():
        raise FileNotFoundError(f"Region override file not found: {region_path}")

    build_fn = builder or _glossary_build.build_glossary_uncached
    if not use_cache or os.environ.get("CHINT_NO_GLOSSARY_CACHE") == "1":
        return build_fn(dept, region_path), False

    files = input_files if input_files is not None else _glossary_build.glossary_input_files(dept, region_path)
    sig = _compute_sig(files)
    cpath = cache_file_path(skill_root, dept, region_path, cache_dir=cache_dir)

    try:
        if cpath.is_file():
            obj = json.loads(cpath.read_text(encoding="utf-8"))
            if (
                isinstance(obj, dict)
                and obj.get("version") == CACHE_SCHEMA_VERSION
                and obj.get("sig") == sig
                and isinstance(obj.get("entries"), list)
            ):
                return _deserialize_entries(obj["entries"]), True
    except (OSError, ValueError):
        pass

    entries = build_fn(dept, region_path)
    try:
        cpath.parent.mkdir(parents=True, exist_ok=True)
        payload = {
            "version": CACHE_SCHEMA_VERSION,
            "dept": dept,
            "sig": sig,
            "entries": _serialize_entries(entries),
        }
        _common.atomic_write_text(cpath, json.dumps(payload, ensure_ascii=False))
    except OSError:
        pass
    return entries, False
