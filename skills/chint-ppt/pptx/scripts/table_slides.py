#!/usr/bin/env python3
"""TableSlideRenderer extracted from the CHINT presentation generation engine."""

from __future__ import annotations

import os
from copy import deepcopy
from typing import Any, Dict, Optional

from pptx.chart.data import CategoryChartData
from pptx.dml.color import RGBColor
from pptx.enum.chart import XL_CHART_TYPE, XL_LEGEND_POSITION
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Emu, Inches, Pt

from rendering import *  # noqa: F401,F403


class TableSlideRenderer:
    def _render_table(self, slide, s_data: Dict[str, Any], arch: str):
        """ARCH_TABLE: the single generic content layout (multi-level header, zebra rows)."""
        self._add_body_master(slide, s_data.get("title", ""), s_data.get("category"))

        headers = s_data["headers"]
        rows = s_data["rows"]
        levels = s_data.get("levels") or [1]   # one entry per header row
        merge_groups = s_data.get("merge_groups") or []
        aligns = s_data.get("align") or ["center"] * len(headers)
        note = s_data.get("note")

        n_cols = len(headers)
        n_header_rows = len(levels)
        n_body = len(rows)
        left_m = Inches(0.8)
        top_m = Inches(1.55)
        width = Inches(11.73)
        bottom_limit = Inches(6.75 if note else 7.05)
        note_reserve = Inches(0.3) if note else Inches(0)
        avail_h = bottom_limit - top_m - note_reserve

        font_body = 11.0
        font_header = 12.0
        min_body = 8.5
        while True:
            row_h = Inches(0.34) + Inches(0.05) * min(font_body - min_body, 6)
            header_h = row_h * 1.15
            total = header_h * n_header_rows + row_h * n_body
            if total <= avail_h or font_body <= min_body:
                break
            font_body -= 0.5
            font_header = min(13.0, font_body + 1.0)

        row_h = min(row_h, int(avail_h / max(1, n_header_rows + n_body)))
        header_h = int(row_h * 1.15)
        total_h = min(int(avail_h), header_h * n_header_rows + row_h * n_body)

        table_shape = slide.shapes.add_table(
            n_header_rows + n_body, n_cols, left_m, top_m, width, Emu(total_h))
        table = table_shape.table

        # Merge the header groups before any cell text is written.
        for group in merge_groups:
            group_row = group["row"]
            cols = group["columns"]
            table.cell(group_row, cols[0]).merge(table.cell(group_row, cols[-1]))

        for r in range(n_header_rows):
            table.rows[r].height = Emu(header_h)
        for r in range(n_body):
            table.rows[n_header_rows + r].height = Emu(row_h)

        header_labels = s_data.get("header_tree")
        if header_labels:
            for r, level in enumerate(header_labels):
                for c in range(n_cols):
                    cell = table.cell(r, c)
                    cell.fill.solid()
                    cell.fill.fore_color.rgb = C_BLUE
                    label = level[c] if c < len(level) else None
                    self._set_tf_margins(cell.text_frame, top=6, bottom=6, left=8, right=8)
                    set_para(cell.text_frame.paragraphs[0], "" if label is None else str(label),
                             font_size=font_header, bold=True, color_rgb=C_WHITE, align=PP_ALIGN.CENTER)
        else:
            for c, label in enumerate(headers):
                cell = table.cell(0, c)
                cell.fill.solid()
                cell.fill.fore_color.rgb = C_BLUE
                self._set_tf_margins(cell.text_frame, top=6, bottom=6, left=8, right=8)
                set_para(cell.text_frame.paragraphs[0], label, font_size=font_header,
                         bold=True, color_rgb=C_WHITE, align=PP_ALIGN.CENTER)
            for r in range(1, n_header_rows):
                for c in range(n_cols):
                    cell = table.cell(r, c)
                    cell.fill.solid()
                    cell.fill.fore_color.rgb = C_BLUE
                    self._set_tf_margins(cell.text_frame, top=6, bottom=6, left=8, right=8)
                    set_para(cell.text_frame.paragraphs[0], "", font_size=font_header,
                             bold=True, color_rgb=C_WHITE, align=PP_ALIGN.CENTER)

        align_map = {"center": PP_ALIGN.CENTER, "left": PP_ALIGN.LEFT, "right": PP_ALIGN.RIGHT}
        for r_idx, row in enumerate(rows):
            for c_idx, value in enumerate(row):
                cell = table.cell(n_header_rows + r_idx, c_idx)
                cell.fill.solid()
                cell.fill.fore_color.rgb = C_LIGHT_BG if r_idx % 2 == 1 else C_WHITE
                self._set_tf_margins(cell.text_frame, top=6, bottom=6, left=8, right=8)
                text = "" if value is None else str(value)
                set_para(cell.text_frame.paragraphs[0], text, font_size=font_body, bold=False,
                         color_rgb=C_DARK, align=align_map[aligns[c_idx]])

        for c in range(n_cols):
            table.columns[c].width = Emu(int(width / n_cols))

        if note:
            tb_note = slide.shapes.add_textbox(left_m, bottom_limit - Inches(0.05), width, Inches(0.3))
            self._set_tf_margins(tb_note.text_frame, top=0, bottom=0, left=4, right=4)
            set_para(tb_note.text_frame.paragraphs[0], note, font_size=9, bold=False,
                     color_rgb=C_MUTED, align=PP_ALIGN.LEFT)
