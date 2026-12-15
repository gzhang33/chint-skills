#!/usr/bin/env python3
"""Shared rendering constants and low-level text helpers for PPT generation."""

from __future__ import annotations

from typing import Optional

from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN
from pptx.util import Pt

from _brand_tokens import CHART_PALETTE as _BRAND_CHART_PALETTE, TOKENS as _BRAND_TOKENS

_theme_hex = _BRAND_TOKENS
C_BLUE = RGBColor.from_string(_theme_hex["blue"])
C_RED_TEXT = RGBColor.from_string(_theme_hex["alert"])
C_RED_BG = RGBColor(255, 235, 238)        # Soft Red Alert Background #FFEBEB
C_BLUE_BG = RGBColor(235, 243, 255)       # Soft Blue Container #EBF3FF
C_ICE_BLUE = RGBColor.from_string(_theme_hex["ice"])
C_DARK = RGBColor.from_string(_theme_hex["text_dark"])
C_MUTED = RGBColor.from_string(_theme_hex["muted"])
C_LIGHT_BG = RGBColor.from_string(_theme_hex["light_bg"])
C_BORDER = RGBColor.from_string(_theme_hex["card_border"])
C_WHITE = RGBColor.from_string(_theme_hex["white"])
C_CARD_HEADER_BG = RGBColor(228, 238, 255)# Card Header Light Blue #E4EEFF
CHART_PALETTE = [RGBColor.from_string(h) for h in _BRAND_CHART_PALETTE]
FONT_FAMILY = _theme_hex["font"]


def calc_autofit_fontsize(text: str, base_size: float = 11.0, min_size: float = 9.5,
                          threshold_len: int = 40, step: float = 0.5) -> float:
    """Dynamically scale font size based on text character length to prevent card overflow."""
    if not text:
        return base_size
    length = len(text)
    if length <= threshold_len:
        return base_size
    excess = length - threshold_len
    reduction = (excess // 15 + 1) * step
    return max(min_size, base_size - reduction)

def set_para(p, text: str, font_name: str = FONT_FAMILY, font_size: Optional[float] = None,
             bold: Optional[bool] = None, color_rgb: Optional[RGBColor] = None,
             align: Optional[PP_ALIGN] = None):
    p.text = text
    if font_name: p.font.name = font_name
    if font_size: p.font.size = Pt(font_size)
    if bold is not None: p.font.bold = bold
    if color_rgb: p.font.color.rgb = color_rgb
    if align: p.alignment = align
    for r in p.runs:
        if font_name: r.font.name = font_name
        if font_size: r.font.size = Pt(font_size)
        if bold is not None: r.font.bold = bold
        if color_rgb: r.font.color.rgb = color_rgb
