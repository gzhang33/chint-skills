#!/usr/bin/env python3
"""Validation contract for supported CHINT presentation payloads."""

from __future__ import annotations

import math
from typing import Any, Dict

from core.common import TABLE_MAX_ROWS, TOC_MAX_ENTRIES


_REQUIRED_FIELDS = {
    "ARCH_01": ("title",), "ARCH_02": ("items",), "ARCH_03": ("title",),
}

ALLOWED_ARCHETYPES = (
    "ARCH_01_COVER",
    "ARCH_02_TOC",
    "ARCH_03_CHAPTER",
    "ARCH_11_CLOSING",
    "ARCH_TABLE",
    "ARCH_16_CHART_BAR_TREND",
    "ARCH_17_CHART_PIE_DONUT",
    "ARCH_16_RADAR",
)

def _normalize_arch(arch: str) -> str:
    return (arch or "").strip().upper()

def _reject_retired(arch: str) -> None:
    raise ValueError(
        f"{arch} 不是受支持的版式。内容页现仅支持："
        + "、".join(ALLOWED_ARCHETYPES)
    )

def _validate_table_payload(arch: str, data: Dict[str, Any]) -> None:
    headers = data.get("headers")
    rows = data.get("rows")
    if not isinstance(headers, list) or not headers:
        raise ValueError(f"{arch} 需要非空 headers 数组")
    if not all(isinstance(h, str) and h.strip() for h in headers):
        raise ValueError(f"{arch}.headers 每项必须是非空字符串")
    if not isinstance(rows, list) or not rows:
        raise ValueError(f"{arch} 需要非空 rows 数组")
    if len(rows) > TABLE_MAX_ROWS:
        raise ValueError(
            f"{arch}.rows 有 {len(rows)} 行，超过单页上限 {TABLE_MAX_ROWS} 行；请拆成多页，不要压缩字号硬塞"
        )
    for index, row in enumerate(rows):
        if not isinstance(row, list):
            raise ValueError(f"{arch}.rows[{index}] 必须是数组")
        if len(row) != len(headers):
            raise ValueError(
                f"{arch}.rows[{index}] 有 {len(row)} 个单元格，与 {len(headers)} 个表头不一致"
            )

    merge_groups = data.get("merge_groups") or []
    if merge_groups:
        if "levels" not in data:
            raise ValueError(f"{arch} 提供 merge_groups 时必须同时提供 levels（多层表头）")
        if "header_tree" not in data:
            raise ValueError(f"{arch} 提供 merge_groups 时必须同时提供 header_tree，否则合并后的表头为空")
        levels = data["levels"]
        if not isinstance(levels, list) or len(levels) != 2:
            raise ValueError(f"{arch}.levels 必须是两层表头的高度列表，例如 [2, 1]")
        if len(headers) > 1 and isinstance(headers[0], list):
            raise ValueError(f"{arch}.headers 必须是扁平字符串数组；多层表头写在 levels/header_tree 中")
        for index, group in enumerate(merge_groups):
            if not isinstance(group, dict) or "row" not in group or "columns" not in group:
                raise ValueError(f"{arch}.merge_groups[{index}] 需要 row 与 columns")
            cols = group["columns"]
            if not isinstance(cols, list) or len(cols) < 2:
                raise ValueError(f"{arch}.merge_groups[{index}].columns 至少两列才能合并")
            if any(not isinstance(c, int) or c < 0 or c >= len(headers) for c in cols):
                raise ValueError(f"{arch}.merge_groups[{index}].columns 越界")
            if any(cols[i] + 1 != cols[i + 1] for i in range(len(cols) - 1)):
                raise ValueError(f"{arch}.merge_groups[{index}].columns 必须是连续列区间")

    aligns = data.get("align")
    if aligns is not None:
        if not isinstance(aligns, list) or len(aligns) not in (len(headers),):
            raise ValueError(f"{arch}.align 长度必须等于列数")
        if any(a not in ("center", "left", "right") for a in aligns):
            raise ValueError(f"{arch}.align 只能取 center / left / right")

def _validate_slide_payload(arch, data):
    if not isinstance(data, dict):
        raise ValueError(f"Slide payload for {arch} must be an object")

    arch = _normalize_arch(arch)
    if arch not in ALLOWED_ARCHETYPES:
        _reject_retired(arch)

    if arch == "ARCH_TABLE":
        _validate_table_payload(arch, data)

    if not arch.startswith(("ARCH_02", "ARCH_11")) and not (data.get("title") or data.get("headline")):
        raise ValueError(f"{arch} requires a source-backed title")

    required = next((fields for prefix, fields in _REQUIRED_FIELDS.items()
                     if arch.startswith(prefix)), ())
    if arch.startswith("ARCH_17"):
        required = ("slices", "center_metric", "center_label")

    chart_fields = ()
    if arch == "ARCH_16_CHART_BAR_TREND":
        chart_fields = ("categories", "series", "summary_bullets")
    elif arch == "ARCH_16_RADAR":
        chart_fields = ("categories", "series")

    missing = [key for key in (*required, *chart_fields) if key not in data or data[key] is None or data[key] == "" or data[key] == []]
    if missing:
        raise ValueError(f"{arch} is missing source-backed content: {', '.join(dict.fromkeys(missing))}")

    lists = set(required) | set(chart_fields)
    limits = {"slices": 6}

    for key in lists:
        value = data.get(key)
        if isinstance(value, list):
            if not value:
                raise ValueError(f"{arch}.{key} cannot be empty")
            max_count = limits.get(key)
            if max_count is not None and len(value) > max_count:
                raise ValueError(f"{arch}.{key} 超出单页可读上限，请拆分到多页")

    if arch.startswith("ARCH_02"):
        if not isinstance(data["items"], list):
            raise ValueError("ARCH_02.items must be a list of section titles")
        if len(data["items"]) > TOC_MAX_ENTRIES:
            raise ValueError("ARCH_02.items exceeds the one-page capacity; condense or group section names")
        for index, item in enumerate(data["items"]):
            title = item.get("title") if isinstance(item, dict) else item
            if not isinstance(title, str) or not title.strip():
                raise ValueError(f"ARCH_02.items[{index}] needs a title")
    if arch.startswith(("ARCH_16", "ARCH_17")):
        categories = data.get("categories")
        for series in data.get("series", []):
            if not isinstance(series, dict) or not series.get("values"):
                raise ValueError(f"{arch} data series needs source-backed values")
            if categories is not None and len(categories) != len(series["values"]):
                raise ValueError(f"{arch} categories and series do not match")

    if arch == "ARCH_16_RADAR":
        categories = data.get("categories")
        series_data = data.get("series")
        if not isinstance(categories, list) or not 3 <= len(categories) <= 6:
            raise ValueError("Radar charts require 3 to 6 source-backed categories")
        if any(not isinstance(label, str) or not label.strip() for label in categories):
            raise ValueError("Radar chart categories must be non-empty strings")
        if not isinstance(series_data, list) or not series_data:
            raise ValueError("Radar charts require at least one source-backed series")
        for index, series in enumerate(series_data):
            if not isinstance(series, dict) or not isinstance(series.get("name"), str) or not series["name"].strip():
                raise ValueError(f"Radar series {index} needs a source-backed name")
            values = series.get("values")
            if not isinstance(values, list) or len(values) != len(categories):
                raise ValueError(f"Radar series {index} needs one value for every category")
            if any(isinstance(value, bool) or not isinstance(value, (int, float))
                   or not math.isfinite(value) for value in values):
                raise ValueError(f"Radar series {index} values must be finite numbers")

    if arch == "ARCH_16_RADAR" and not data.get("full_width", False):
        if not (data.get("insights") or data.get("bullets")):
            raise ValueError(f"{arch} requires source-backed insights for its insight panel")

    if arch.startswith("ARCH_11"):
        extras = [key for key in ("tagline", "team", "call_to_action", "contact", "title")
                  if data.get(key)]
        if extras:
            raise ValueError(
                "ARCH_11_CLOSING 使用模板原生尾页图版，页面已自带 THANKS、标记与版权行，"
                f"不接受额外文字字段：{', '.join(extras)}"
            )
