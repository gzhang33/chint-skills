#!/usr/bin/env python3
"""FrameSlideRenderer extracted from the CHINT presentation generation engine."""

from __future__ import annotations

import os
from copy import deepcopy
from typing import Any, Dict, Optional

from pptx.chart.data import CategoryChartData
from pptx.dml.color import RGBColor
from pptx.enum.chart import XL_CHART_TYPE, XL_LEGEND_POSITION
from pptx.enum.shapes import MSO_SHAPE, PP_PLACEHOLDER
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Emu, Inches, Pt

from rendering import *  # noqa: F401,F403

from core.common import TOC_MAX_ENTRIES


class FrameSlideRenderer:
    def _frame_layout(self, name: str):
        layout = self.frame_layouts.get(name)
        if layout is None:
            raise ValueError(f"The CHINT template is missing its '{name}' layout")
        return layout

    def _add_frame_slide(self, layout_name: str, keep_text: bool = False):
        """Start a slide on a template frame layout.

        The layout's pictures, gradient bands and marks stay inherited, so the
        frame is real artwork rather than a pasted bitmap. Text placeholders are
        dropped unless the caller fills them.
        """
        slide = self.prs.slides.add_slide(self._frame_layout(layout_name))
        if not keep_text:
            for shape in list(slide.shapes):
                if shape.is_placeholder:
                    shape._element.getparent().remove(shape._element)
        return slide

    def _frame_placeholder(self, slide, ph_type):
        for shape in slide.placeholders:
            if shape.placeholder_format.type == ph_type:
                return shape
        raise ValueError(f"The CHINT template layout has no {ph_type} placeholder")

    @staticmethod
    def _set_existing_text(shape, value: str) -> None:
        paragraph = shape.text_frame.paragraphs[0]
        runs = paragraph.runs
        if runs:
            runs[0].text = value
            for run in runs[1:]:
                run.text = ""
        else:
            paragraph.add_run().text = value

    def _add_template_toc_page(self, items):
        """Fill the original contents artwork on one page; adapt rows and text to fit."""
        if self._toc_layout is None or len(self._toc_template_shapes) != 35:
            raise ValueError("The CHINT contents slide does not match the expected 35-shape template layout")
        if not 1 <= len(items) <= TOC_MAX_ENTRIES:
            raise ValueError("The CHINT contents page supports too many entries to fit one readable page. Condense or group the section names to keep one page.")

        shapes_per_row = 7
        source_row_tops = [self._toc_template_shapes[index * shapes_per_row].xpath("./p:spPr/a:xfrm/a:off")[0]
                           for index in range(5)]
        source_card = self._toc_template_shapes[0].xpath("./p:spPr/a:xfrm/a:ext")[0]
        source_left = int(source_row_tops[0].get("x"))
        source_top = int(source_row_tops[0].get("y"))
        source_card_height = int(source_card.get("cy"))
        content_bottom = int(source_row_tops[4].get("y")) + int(self._toc_template_shapes[28].xpath("./p:spPr/a:xfrm/a:ext")[0].get("cy"))
        content_height = content_bottom - source_top

        row_step = int(content_height / len(items)) if len(items) > 5 else 0
        row_height = min(source_card_height, int(row_step * 0.9)) if len(items) > 5 else source_card_height
        scale_y = row_height / source_card_height

        slide = self.prs.slides.add_slide(self._toc_layout)
        for placeholder in list(slide.placeholders):
            placeholder._element.getparent().remove(placeholder._element)

        from core.common import shell_font_path, text_width_in
        font_path = shell_font_path()
        for index, source_item in enumerate(items):
            target_left = source_left
            source_slot = index % 5
            source_row_top = int(source_row_tops[source_slot].get("y"))
            target_top = (source_top + index * row_step + int((row_step - row_height) / 2)
                          if len(items) > 5 else source_row_top)
            label = source_item.get("title", "") if isinstance(source_item, dict) else str(source_item)

            for shape_slot in range(shapes_per_row):
                source_element = self._toc_template_shapes[source_slot * shapes_per_row + shape_slot]
                element = deepcopy(source_element)
                for metadata in list(element.iter()):
                    if metadata.tag == "{http://schemas.openxmlformats.org/presentationml/2006/main}tags":
                        metadata.getparent().remove(metadata)
                slide.shapes._spTree.append(element)
                shape = slide.shapes[-1]
                source_geometry = self._toc_template_geometry[source_slot * shapes_per_row + shape_slot]
                shape.left = target_left + source_geometry[0] - source_left
                shape.top = target_top + int((source_geometry[1] - source_row_top) * scale_y)
                shape.width = source_geometry[2]
                shape.height = int(source_geometry[3] * scale_y)

            row_start = index * shapes_per_row
            self._set_existing_text(slide.shapes[row_start + 2], f"{index + 1:02d}")
            title_shape = slide.shapes[row_start + 4]
            self._set_existing_text(title_shape, label)
            title_shape.text_frame.word_wrap = False
            title_paragraph = title_shape.text_frame.paragraphs[0]
            source_size = title_paragraph.runs[0].font.size.pt if title_paragraph.runs and title_paragraph.runs[0].font.size else 18.0
            text_box_width = max(0.1, title_shape.width / 914400 - 0.08)
            text_box_height = max(0.1, title_shape.height / 914400 - 0.04)
            font_size = min(source_size * scale_y, text_box_height * 72 * 0.78)
            if font_size < 7.5:
                raise ValueError("TOC entries cannot fit legibly on one page. Reduce the number of sections.")
            measured = text_width_in(label, font_size, font_path)
            while measured is not None and measured > text_box_width and font_size > 7.5:
                font_size -= 0.5
                measured = text_width_in(label, font_size, font_path)
            if measured is not None and measured > text_box_width:
                raise ValueError(f"TOC entry '{label}' is too long to fit legibly on one page. Shorten its title.")
            for run in title_paragraph.runs:
                run.font.size = Pt(max(7.5, font_size))
        return slide

    def _add_body_master(self, slide, title: str, category: Optional[str] = None):
        if not getattr(self, "has_master_logo", False):
            badge_path = os.path.join(self.media_dir, "chint_badge.png")
            if os.path.exists(badge_path):
                slide.shapes.add_picture(badge_path, Inches(11.4), Inches(0.0), Inches(1.53), Inches(1.15))
            
        tb = slide.shapes.add_textbox(Inches(0.8), Inches(0.45), Inches(10.5), Inches(0.8))
        tf = tb.text_frame
        tf.word_wrap = True
        p = tf.paragraphs[0]
        if category:
            set_para(p, f"[{category}]  {title}", font_size=20, bold=True, color_rgb=C_BLUE)
        else:
            set_para(p, title, font_size=22, bold=True, color_rgb=C_BLUE)
            
        tb_foot = slide.shapes.add_textbox(Inches(9.5), Inches(7.0), Inches(3.2), Inches(0.4))
        p_f = tb_foot.text_frame.paragraphs[0]
        set_para(p_f, "Copyright © CHINT GROUP 2025-2026", font_size=9, bold=False, color_rgb=RGBColor(160, 160, 160), align=PP_ALIGN.RIGHT)

    @staticmethod
    def _set_tf_margins(tf, top: float = 8, bottom: float = 8, left: float = 8, right: float = 8):
        tf.margin_top = Pt(top)
        tf.margin_bottom = Pt(bottom)
        tf.margin_left = Pt(left)
        tf.margin_right = Pt(right)

    def _render_master_frame(self, slide, s_data: Dict[str, Any], arch: str):
        """Engine 1: Master Frames (Cover, TOC, Chapter, Closing, Contact).

        Every frame is built from its template layout, so the artwork (KV photo,
        gradient bands, accent line, marks, copyright) is native and editable.
        """
        if arch.startswith("ARCH_01"):
            title_shape = self._frame_placeholder(slide, PP_PLACEHOLDER.CENTER_TITLE)
            set_para(title_shape.text_frame.paragraphs[0],
                     s_data.get("title", "演示文稿标题"), font_size=28, bold=True,
                     color_rgb=C_WHITE)

            sub_shape = self._frame_placeholder(slide, PP_PLACEHOLDER.BODY)
            cover_details = []
            for key in ("subtitle", "date", "author"):
                value = s_data.get(key, "")
                if value:
                    if not isinstance(value, str):
                        raise ValueError(f"ARCH_01_COVER.{key} must be text")
                    cover_details.append(value.strip())
            cover_line = " · ".join(value for value in cover_details if value)
            if cover_line:
                from core.common import shell_font_path, text_width_in
                font_size = 16
                measured = text_width_in(cover_line, font_size, shell_font_path())
                while measured is not None and measured > 6.4 and font_size > 9:
                    font_size -= 0.5
                    measured = text_width_in(cover_line, font_size, shell_font_path())
                if measured is not None and measured > 6.4:
                    raise ValueError("Cover subtitle, date, and author do not fit the template; shorten the supplied text")
                set_para(sub_shape.text_frame.paragraphs[0], cover_line,
                         font_size=font_size, bold=False, color_rgb=C_WHITE)

        elif arch.startswith("ARCH_02"):
            raise RuntimeError("ARCH_02 must use the template-aware single-page contents renderer")

        elif arch == "ARCH_03_CHAPTER":
            # The layout's banner, gradient band and accent line are the artwork;
            # the template suppresses the master badge on this layout already.
            page = s_data.get("subtitle") or s_data.get("category") or ""
            if page:
                label = slide.shapes.add_textbox(Inches(1.0), Inches(2.30), Inches(11.33), Inches(0.55))
                set_para(label.text_frame.paragraphs[0], page.upper(), font_size=13, bold=True,
                         color_rgb=C_ICE_BLUE, align=PP_ALIGN.CENTER)
            title_shape = self._frame_placeholder(slide, PP_PLACEHOLDER.TITLE)
            set_para(title_shape.text_frame.paragraphs[0],
                     s_data.get("title") or s_data.get("headline") or "添加章节标题",
                     font_size=32, bold=True, color_rgb=C_WHITE, align=PP_ALIGN.CENTER)

        elif arch.startswith("ARCH_11"):
            # The closing layout already carries the KV, THANKS, the group mark and
            # the copyright line. Nothing is drawn on top of that artwork.
            pass
