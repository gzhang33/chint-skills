#!/usr/bin/env python3
"""Brand token loader for CHINT Office document generation.

Reads the office skill's standalone runtime copy of
``spec/brand_tokens.json``. This JSON is synchronized from the validated
``chint-ppt/pptx/spec/brand_tokens.json`` snapshot in the skills monorepo; do not
hand-edit the office copy independently. The skill root is resolved relative to
this file:

    <skill root>/scripts/_brand_tokens.py  ->  parents[1] is <skill root>

Snapshot missing / invalid JSON / theme table missing / required keys missing ->
print the expected absolute path (and missing key names) to stderr, then
``sys.exit(2)``. No silent fallback of any kind.

Exposes:
    THEME_KEYS    -- the 20 required theme key names
    TOKENS        -- dict of raw string values from the snapshot theme table
    CHART_PALETTE -- list of 8 hex color strings for multi-series charts
"""

from __future__ import annotations

import json
import os
import pathlib
import sys

THEME_KEYS = (
    "font", "font_latin", "blue", "primary_dark", "navy", "bright_blue",
    "cyan", "ice", "white", "background", "text_dark", "text_soft", "muted",
    "light_bg", "card_border", "green", "grass_green", "teal", "warning", "alert",
)


def _spec_path() -> pathlib.Path:
    """Resolve the brand snapshot path. Explicit env overrides win, then the skill copy."""
    for env_name in ("CHINT_OFFICE_BRAND_TOKENS", "CHINT_BRAND_TOKENS"):
        override = os.getenv(env_name)
        if override:
            return pathlib.Path(override)
    # __file__ = <skill root>/scripts/_brand_tokens.py
    skill_root = pathlib.Path(__file__).resolve().parents[1]
    return skill_root / "spec" / "brand_tokens.json"


def load_tokens(spec_path: pathlib.Path | None = None) -> tuple[dict[str, str], list[str]]:
    """Load and validate CHINT 2026 theme keys and 8-color chart palette from JSON."""
    spec_path = pathlib.Path(spec_path) if spec_path is not None else _spec_path()
    if not spec_path.exists():
        print(f"[FAIL] 品牌 token 快照缺失: {spec_path}", file=sys.stderr)
        sys.exit(2)
    try:
        spec = json.loads(spec_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        print(f"[FAIL] 品牌 token 快照不是合法 JSON: {spec_path}\n       {exc}",
              file=sys.stderr)
        sys.exit(2)
    theme = spec.get("theme")
    if not isinstance(theme, dict):
        print(f"[FAIL] 品牌 token 快照缺少 theme 表: {spec_path}", file=sys.stderr)
        sys.exit(2)
    missing = [k for k in THEME_KEYS if k not in theme]
    if missing:
        print(f"[FAIL] 品牌 token 快照 theme 缺少必需键: {', '.join(missing)}\n"
              f"       路径: {spec_path}", file=sys.stderr)
        sys.exit(2)
    palette = spec.get("chart_palette")
    if not isinstance(palette, list) or len(palette) != 8 or not all(isinstance(c, str) and len(c.lstrip("#")) == 6 for c in palette):
        print(f"[FAIL] 品牌 token 快照 chart_palette 缺失或格式非法: {spec_path}", file=sys.stderr)
        sys.exit(2)
    return {k: theme[k] for k in THEME_KEYS}, [c.lstrip("#").upper() for c in palette]


TOKENS, CHART_PALETTE = load_tokens()
