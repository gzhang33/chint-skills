#!/usr/bin/env python3
"""ChartSlideRenderer extracted from the CHINT presentation generation engine."""

from __future__ import annotations

import os
from copy import deepcopy
from typing import Any, Dict, Optional

from pptx.chart.data import CategoryChartData
from pptx.dml.color import RGBColor
from pptx.enum.chart import XL_CHART_TYPE, XL_LEGEND_POSITION
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Emu, Inches, Pt

from rendering import *  # noqa: F401,F403


class ChartSlideRenderer:
    def _render_chart_bar_trend(self, slide, s_data: Dict[str, Any], arch: str):
        """Native Bar & Trend Chart Engine (ARCH_16)"""
        self._add_body_master(slide, s_data.get("title", "核心指标趋势与对比分析"), s_data.get("category", "数据量化"))
        top_m, box_h = Inches(1.6), Inches(5.0)
        
        left_w = Inches(4.2)
        left_bg = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.8), top_m, left_w, box_h)
        left_bg.fill.solid()
        left_bg.fill.fore_color.rgb = C_LIGHT_BG
        left_bg.line.color.rgb = C_BORDER
        left_bg.line.width = Pt(1)
        
        tb_l = slide.shapes.add_textbox(Inches(1.0), top_m + Inches(0.25), left_w - Inches(0.4), box_h - Inches(0.5))
        tf_l = tb_l.text_frame
        tf_l.word_wrap = True
        self._set_tf_margins(tf_l, top=8, bottom=8, left=8, right=8)
        set_para(tf_l.paragraphs[0], s_data.get("summary_title", "数据洞察与业务启示"), font_size=14, bold=True, color_rgb=C_BLUE)
        
        summary_bullets = s_data["summary_bullets"]
        for j, b in enumerate(summary_bullets):
            p = tf_l.add_paragraph()
            set_para(p, f"• {b}", font_size=11.5, bold=False, color_rgb=C_DARK)
            p.space_before = Pt(10)
            p.space_after = Pt(2)
        
        right_w, right_left = Inches(7.2), Inches(5.33)
        cats = s_data.get("categories", ["2023", "2024", "2025", "2026E"])
        series_data = s_data.get("series", [
            {"name": "主营业务收入 (亿元)", "values": [120, 150, 185, 220]},
            {"name": "战略新品产值 (亿元)", "values": [45, 68, 95, 130]}
        ])
        
        try:
            cdata = CategoryChartData()
            cdata.categories = cats
            for s in series_data:
                cdata.add_series(s.get("name", "系列"), tuple(s.get("values", [])))
            
            chart_shape = slide.shapes.add_chart(
                XL_CHART_TYPE.COLUMN_CLUSTERED,
                right_left, top_m, right_w, box_h, cdata
            )
            chart = chart_shape.chart
            chart.has_legend = True
            chart.legend.position = XL_LEGEND_POSITION.TOP
            chart.legend.include_in_layout = False
            
            # Enable value data labels on columns
            if chart.plots and len(chart.plots) > 0:
                plot = chart.plots[0]
                plot.has_data_labels = True
                data_labels = plot.data_labels
                data_labels.font.name = FONT_FAMILY
                data_labels.font.size = Pt(9.5)
                data_labels.font.color.rgb = C_DARK

            for s_idx, series in enumerate(chart.series):
                color = CHART_PALETTE[s_idx % len(CHART_PALETTE)]
                fill = series.format.fill
                fill.solid()
                fill.fore_color.rgb = color
        except Exception as e:
            right_bg = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, right_left, top_m, right_w, box_h)
            right_bg.fill.solid()
            right_bg.fill.fore_color.rgb = C_WHITE
            right_bg.line.color.rgb = C_BORDER
            right_bg.line.width = Pt(1)
            
            tb_fb = slide.shapes.add_textbox(right_left + Inches(0.3), top_m + Inches(0.3), right_w - Inches(0.6), box_h - Inches(0.6))
            tf_fb = tb_fb.text_frame
            self._set_tf_margins(tf_fb, top=8, bottom=8, left=8, right=8)
            set_para(tf_fb.paragraphs[0], s_data.get("chart_title", "核心业务指标量化看板"), font_size=14, bold=True, color_rgb=C_BLUE)
            for idx, cat in enumerate(cats):
                p = tf_fb.add_paragraph()
                val_str = " | ".join([f"{s.get('name', '指标')}: {s.get('values', [])[idx]}" for s in series_data if idx < len(s.get('values', []))])
                set_para(p, f"【{cat}】 {val_str}", font_size=12, bold=False, color_rgb=C_DARK)
                p.space_before = Pt(8)

    def _render_chart_pie_donut(self, slide, s_data: Dict[str, Any], arch: str):
        """Native Doughnut & Pie Chart Breakdown Engine with Dynamic Reflow (ARCH_17, 2-6 Slices)"""
        self._add_body_master(slide, s_data.get("title", "业务结构与占比分布"), s_data.get("category", "结构拆解"))
        top_m, box_h = Inches(1.6), Inches(5.0)
        
        slices = s_data["slices"]
        num_s = max(1, min(len(slices), 6))
        
        left_w = Inches(5.0)
        chart_top = top_m + Inches(0.2)
        chart_h = Inches(4.6)

        cdata = CategoryChartData()
        cdata.categories = [sl.get("label", "") for sl in slices[:num_s]]
        cdata.add_series("", tuple(sl.get("value", 0) for sl in slices[:num_s]))
        
        try:
            chart_shape = slide.shapes.add_chart(
                XL_CHART_TYPE.DOUGHNUT,
                Inches(0.8), chart_top, left_w, chart_h, cdata
            )
            chart = chart_shape.chart
            chart.has_legend = False
            chart.has_title = False

            # Explicitly color each slice to match right-hand card palette
            if chart.series and len(chart.series) > 0:
                series = chart.series[0]
                for p_idx, pt in enumerate(series.points):
                    fill = pt.format.fill
                    fill.solid()
                    fill.fore_color.rgb = CHART_PALETTE[p_idx % len(CHART_PALETTE)]

            # Precisely compute doughnut center
            cx = Inches(0.8) + left_w / 2
            cy = chart_top + chart_h / 2
            hole_w, hole_h = Inches(1.85), Inches(1.85)
            center_left = cx - hole_w / 2
            center_top = cy - hole_h / 2
            
            center_circle = slide.shapes.add_shape(MSO_SHAPE.OVAL, center_left, center_top, hole_w, hole_h)
            center_circle.fill.solid()
            center_circle.fill.fore_color.rgb = C_WHITE
            center_circle.line.color.rgb = C_BLUE_BG
            center_circle.line.width = Pt(2)
            
            tf_c = center_circle.text_frame
            tf_c.word_wrap = True
            tf_c.vertical_anchor = MSO_ANCHOR.MIDDLE
            self._set_tf_margins(tf_c, top=0, bottom=0, left=2, right=2)
            set_para(tf_c.paragraphs[0], s_data.get("center_metric", "100%"), font_size=20, bold=True, color_rgb=C_BLUE, align=PP_ALIGN.CENTER)
            p_clbl = tf_c.add_paragraph()
            set_para(p_clbl, s_data.get("center_label", "核心业务分布"), font_size=10.0, bold=False, color_rgb=C_MUTED, align=PP_ALIGN.CENTER)
            p_clbl.space_before = Pt(2)
        except Exception as e:
            print(f"[WARN] ARCH_17 doughnut chart rendering fallback: {e}")
        
        right_w, right_left = Inches(6.3), Inches(6.2)
        if num_s <= 3:
            card_h, gap_y = Inches(1.35), Inches(0.25)
            f_pct, f_lbl, f_desc = 22, 14, 11.5
        elif num_s == 4:
            card_h, gap_y = Inches(1.08), Inches(0.18)
            f_pct, f_lbl, f_desc = 20, 13, 11.0
        elif num_s == 5:
            card_h, gap_y = Inches(0.85), Inches(0.12)
            f_pct, f_lbl, f_desc = 17, 12, 10.0
        else: # 6 slices
            card_h, gap_y = Inches(0.70), Inches(0.10)
            f_pct, f_lbl, f_desc = 15, 11, 9.5

        for idx, sl in enumerate(slices[:num_s]):
            cur_top = top_m + idx * (card_h + gap_y)
            bg = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, right_left, cur_top, right_w, card_h)
            bg.fill.solid()
            bg.fill.fore_color.rgb = C_LIGHT_BG
            bg.line.color.rgb = C_BORDER
            bg.line.width = Pt(1)
            
            bar = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, right_left + Inches(0.1), cur_top + Inches(0.12), Inches(0.1), card_h - Inches(0.24))
            bar.fill.solid()
            bar.fill.fore_color.rgb = CHART_PALETTE[idx % len(CHART_PALETTE)]
            bar.line.fill.background()
            
            tb_pct = slide.shapes.add_textbox(right_left + Inches(0.25), cur_top + Inches(0.08), Inches(1.2), card_h - Inches(0.16))
            tf_pct = tb_pct.text_frame
            self._set_tf_margins(tf_pct, top=2, bottom=2, left=2, right=2)
            set_para(tf_pct.paragraphs[0], f"{sl.get('value', '')}%", font_size=f_pct, bold=True, color_rgb=C_BLUE)
            
            tb_txt = slide.shapes.add_textbox(right_left + Inches(1.5), cur_top + Inches(0.08), right_w - Inches(1.6), card_h - Inches(0.16))
            tf_txt = tb_txt.text_frame
            tf_txt.word_wrap = True
            self._set_tf_margins(tf_txt, top=2, bottom=2, left=4, right=4)
            set_para(tf_txt.paragraphs[0], sl.get("label", ""), font_size=f_lbl, bold=True, color_rgb=C_DARK)
            p_d = tf_txt.add_paragraph()
            f_auto = calc_autofit_fontsize(sl.get("desc", ""), base_size=f_desc, min_size=8.5, threshold_len=25)
            set_para(p_d, sl.get("desc", ""), font_size=f_auto, bold=False, color_rgb=C_MUTED)
            p_d.space_before = Pt(2)

    def _render_radar_chart(self, slide, s_data: Dict[str, Any], arch: str):
        """ARCH_16_RADAR: the only retained rich chart, rendered as an editable native radar."""
        self._add_body_master(slide, s_data.get("title", "多维能力对标"), s_data.get("category", "对标"))
        top_m = Inches(1.6)
        full_width = s_data.get("full_width", False)
        chart_w = Inches(11.73) if full_width else Inches(6.5)
        chart_h = Inches(5.0)

        chart_data = CategoryChartData()
        chart_data.categories = s_data["categories"]
        for series in s_data["series"]:
            chart_data.add_series(series["name"], series["values"])
        chart = slide.shapes.add_chart(
            XL_CHART_TYPE.RADAR, Inches(0.8), top_m, chart_w, chart_h, chart_data
        ).chart
        chart.has_legend = True
        chart.legend.position = XL_LEGEND_POSITION.BOTTOM
        chart.legend.include_in_layout = False
        chart.value_axis.minimum_scale = min(0, min(min(series["values"]) for series in s_data["series"]))
        for index, series in enumerate(chart.series):
            series.format.line.color.rgb = CHART_PALETTE[index % len(CHART_PALETTE)]
            series.format.line.width = Pt(2)
        plot = chart.plots[0]
        plot.has_data_labels = True
        plot.data_labels.show_value = True
        plot.data_labels.font.name = FONT_FAMILY
        plot.data_labels.font.size = Pt(8.5)
        plot.data_labels.font.color.rgb = C_DARK

        if not full_width:
            right_w = Inches(4.9)
            right_left = Inches(7.63)

            card_bg = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, right_left, top_m, right_w, chart_h)
            card_bg.fill.solid()
            card_bg.fill.fore_color.rgb = C_LIGHT_BG
            card_bg.line.color.rgb = C_BORDER
            card_bg.line.width = Pt(1)

            h_bg = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, right_left, top_m, right_w, Inches(0.65))
            h_bg.fill.solid()
            h_bg.fill.fore_color.rgb = C_CARD_HEADER_BG
            h_bg.line.fill.background()

            tb_h = slide.shapes.add_textbox(right_left + Inches(0.15), top_m + Inches(0.1), right_w - Inches(0.3), Inches(0.5))
            tf_h = tb_h.text_frame
            tf_h.word_wrap = True
            self._set_tf_margins(tf_h, top=4, bottom=4, left=6, right=6)
            set_para(tf_h.paragraphs[0], s_data.get("insight_header", "核心发现与战略洞察"), font_size=13.5, bold=True, color_rgb=C_BLUE, align=PP_ALIGN.CENTER)

            tb_body = slide.shapes.add_textbox(right_left + Inches(0.2), top_m + Inches(0.8), right_w - Inches(0.4), chart_h - Inches(0.95))
            tf_b = tb_body.text_frame
            tf_b.word_wrap = True
            self._set_tf_margins(tf_b, top=6, bottom=6, left=6, right=6)

            takeaways = s_data.get("insights") or s_data.get("bullets") or []

            for j, t in enumerate(takeaways[:4]):
                p = tf_b.paragraphs[0] if j == 0 else tf_b.add_paragraph()
                f_auto = calc_autofit_fontsize(t, base_size=11.0, min_size=9.0, threshold_len=30)
                set_para(p, f"• {t}", font_size=f_auto, bold=False, color_rgb=C_DARK)
                p.space_before = Pt(8)
                p.space_after = Pt(2)
