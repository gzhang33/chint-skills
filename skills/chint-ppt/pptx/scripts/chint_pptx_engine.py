#!/usr/bin/env python3
"""
CHINT PPTX Generation Engine (2026 VI Standard)

Content pages use one layout: `ARCH_TABLE`. Cover, contents, chapter dividers, and
closing are rendered from the 2026 master template; three native charts remain for
trend, composition, and multi-dimension comparison. Any other archetype is rejected
before a slide is created.

- Full 1:1 alignment with the 2026 master template (26年模板拓新体.pptx).
- Official 2026 VI Color Palette Tokens & Multi-series 8-stage Chart Palette.
"""

import os
import json
import math
import re
import sys
import tempfile
import zipfile
import hashlib
from copy import deepcopy
from pathlib import Path
from typing import Dict, Any, Optional

from lxml import etree
from pptx import Presentation
from pptx.util import Inches, Pt, Emu
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE, PP_PLACEHOLDER
from pptx.enum.chart import XL_CHART_TYPE, XL_LEGEND_POSITION
from pptx.chart.data import CategoryChartData


SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
ASSETS_DIR = os.path.join(os.path.dirname(SCRIPT_DIR), "assets")
MEDIA_DIR = os.path.join(ASSETS_DIR, "media")
SKILL_ROOT = os.path.dirname(SCRIPT_DIR)
TEMPLATES_DIR = os.path.join(SKILL_ROOT, "assets", "templates")
if SKILL_ROOT not in sys.path:
    sys.path.insert(0, SKILL_ROOT)
from core.common import TABLE_MAX_ROWS, TOC_MAX_ENTRIES, default_output_dir, ensure_output_path
from rendering import *  # noqa: F401,F403
from payload_contract import (
    ALLOWED_ARCHETYPES,
    _normalize_arch,
    _validate_slide_payload,
)
from frame_slides import FrameSlideRenderer
from table_slides import TableSlideRenderer
from chart_slides import ChartSlideRenderer


# --- Content-page contract (2026-11 revision) -------------------------------
# Only these archetypes produce slides. Anything else is rejected at payload
# validation before a slide is created.


# Frame pages reuse the template's own layout artwork; body layouts inherit the
# interior badge from the master instead of stamping a second picture.
FRAME_LAYOUTS = {
    "ARCH_01_COVER": "标题幻灯片",
    "ARCH_03_CHAPTER": "节标题",
    "ARCH_11_CLOSING": "末尾幻灯片",
    "ARCH_TABLE": "标题和内容",
    "ARCH_16_CHART_BAR_TREND": "标题和内容",
    "ARCH_17_CHART_PIE_DONUT": "标题和内容",
    "ARCH_16_RADAR": "标题和内容",
}


def resolve_template_path(custom_dir: Optional[str] = None) -> Optional[str]:
    """Dynamically resolve the 2026 Master Template path across environments without hardcoded paths."""
    candidates = [
        os.path.join(custom_dir, "26年模板拓新体.pptx") if custom_dir else None,
        os.getenv("CHINT_PPTX_TEMPLATE"),
        os.path.join(TEMPLATES_DIR, "26年模板拓新体.pptx"),
        os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(SCRIPT_DIR))))), "resources", "品牌资产", "26年模板拓新体(1).pptx"),
        os.path.join(os.getcwd(), "resources", "品牌资产", "26年模板拓新体(1).pptx"),
    ]
    for p in candidates:
        if p and os.path.exists(p):
            return p
    return None


class ChintPresentationEngine(FrameSlideRenderer, TableSlideRenderer, ChartSlideRenderer):
    def __init__(self, media_dir: Optional[str] = None, templates_dir: Optional[str] = None):
        self.media_dir = media_dir or MEDIA_DIR
        self.templates_dir = templates_dir or TEMPLATES_DIR
        self._toc_layout = None
        self._toc_template_shapes = []
        self._toc_template_geometry = []
        
        tmpl_file = resolve_template_path(self.templates_dir)
        if tmpl_file and os.path.exists(tmpl_file):
            self.prs = Presentation(tmpl_file)
            if len(self.prs.slides) < 2:
                raise ValueError("The CHINT template is missing its contents page")
            template_toc = self.prs.slides[1]
            self._toc_layout = template_toc.slide_layout
            self._toc_template_shapes = [deepcopy(shape._element) for shape in template_toc.shapes]
            self._toc_template_geometry = [(shape.left, shape.top, shape.width, shape.height)
                                           for shape in template_toc.shapes]
            for i in range(len(self.prs.slides) - 1, -1, -1):
                r_id = self.prs.slides._sldIdLst[i].rId
                self.prs.part.drop_rel(r_id)
                del self.prs.slides._sldIdLst[i]
        else:
            raise FileNotFoundError(f"Required CHINT template was not found: {os.path.join(self.templates_dir, '26年模板拓新体.pptx')}")

        self.prs.slide_width = Inches(13.333)
        self.prs.slide_height = Inches(7.5)
        self.blank_layout = self.prs.slide_layouts[0]
        # Template frame layouts carry the real artwork (pictures, gradient bands,
        # marks, copyright). Slides are built on them instead of pasting a flat image.
        self.frame_layouts = {layout.name: layout for layout in self.prs.slide_layouts}
        # Detect if master slide already contains the official CHINT logo/badge
        self.has_master_logo = any(
            s.shape_type == 13 and s.left > Inches(10)
            for master in self.prs.slide_masters
            for s in master.shapes
        )


    # =========================================================================
    # 12 CORE COMPOSITION ENGINES (_render_*)
    # =========================================================================


    # =========================================================================
    # BUILD FROM PAYLOAD MAIN ENTRYPOINT & DISPATCH ROUTING
    # =========================================================================

    def build_from_payload(self, payload: Dict[str, Any], output_path: str):
        output_path = str(ensure_output_path(output_path))
        os.makedirs(os.path.dirname(output_path), exist_ok=True)
        if not isinstance(payload, dict):
            raise ValueError("The JSON payload must be an object")
        slides_data = payload.get("slides", [])
        if not isinstance(slides_data, list) or not slides_data:
            raise ValueError("The JSON payload needs a non-empty slides array")
        toc_count = sum(
            1 for slide_data in slides_data
            if isinstance(slide_data, dict)
            and str(slide_data.get("archetype") or slide_data.get("type") or slide_data.get("layout") or slide_data.get("arch") or "").upper().startswith("ARCH_02")
        )
        if toc_count > 1:
            raise ValueError("The presentation supports one single-page ARCH_02 contents slide; combine all section titles into its items list")
        template_path = resolve_template_path(self.templates_dir)
        if template_path and os.path.abspath(output_path) == os.path.abspath(template_path):
            raise ValueError("The CHINT source template cannot be used as the output path")

        # Archetype dispatch for the allowed content contract
        ENGINE_ROUTER = {
            "ARCH_01_COVER": self._render_master_frame,
            "ARCH_02_TOC": self._render_master_frame,
            "ARCH_03_CHAPTER": self._render_master_frame,
            "ARCH_11_CLOSING": self._render_master_frame,
            "ARCH_TABLE": self._render_table,
            "ARCH_16_CHART_BAR_TREND": self._render_chart_bar_trend,
            "ARCH_17_CHART_PIE_DONUT": self._render_chart_pie_donut,
            "ARCH_16_RADAR": self._render_radar_chart,
        }

        for s_data in slides_data:
            arch = (s_data.get("archetype") or s_data.get("type") or s_data.get("layout") or s_data.get("arch") or "").upper()
            _validate_slide_payload(arch, s_data)
            arch = _normalize_arch(arch)
            if arch == "ARCH_TABLE":
                engine_fn = self._render_table
            else:
                engine_fn = ENGINE_ROUTER.get(arch)
            if engine_fn is None:
                raise ValueError(f"Unknown CHINT slide archetype: {arch or '<missing>'}")
            if arch.startswith("ARCH_02"):
                self._add_template_toc_page(s_data["items"])
                continue
            slide = self._add_frame_slide(
                FRAME_LAYOUTS.get(arch, "标题和内容"),
                keep_text=arch.startswith(("ARCH_01", "ARCH_03", "ARCH_11")))
            engine_fn(slide, s_data, arch)

        if payload.get("validation_fixture") is True:
            for slide in self.prs.slides:
                fixture_mark = slide.shapes.add_shape(
                    MSO_SHAPE.ROUNDED_RECTANGLE, Inches(4.9), Inches(0.06), Inches(3.6), Inches(0.3))
                fixture_mark.fill.solid()
                fixture_mark.fill.fore_color.rgb = C_RED_BG
                fixture_mark.line.color.rgb = C_RED_TEXT
                fixture_mark.text_frame.word_wrap = False
                set_para(fixture_mark.text_frame.paragraphs[0],
                         "TEST DATA ONLY · NOT PRODUCT CONTENT", font_size=7,
                         bold=True, color_rgb=C_RED_TEXT, align=PP_ALIGN.CENTER)

        from core.brand import apply_brand
        badge = os.path.join(self.media_dir, "chint_badge.png")
        if not os.path.isfile(badge):
            raise FileNotFoundError("Required CHINT badge assets/media/chint_badge.png is missing")
        apply_brand(self.prs, badge)
        self.prs.save(output_path)

        from check_deck_compliance import check_deck
        report = check_deck(output_path)
        if not report["passed"]:
            for issue in report["issues"]:
                print(f"[FAIL] {issue}", file=sys.stderr)
            raise ValueError(
                f"Deck saved to {output_path} 但未通过结构合规校验，共 {len(report['issues'])} 项。"
                "修正后重跑；校验规则见 scripts/check_deck_compliance.py"
            )
        return output_path


# Local edit behavior lives in local_edit_engine.py; re-exported here for the
# established CLI and test import path.
from local_edit_engine import edit_existing_presentation


def main(argv=None):
    import argparse

    parser = argparse.ArgumentParser(description="Create or locally edit an editable CHINT presentation using JSON data.")
    parser.add_argument("payload_pos", nargs="?", help=argparse.SUPPRESS)
    parser.add_argument("output_pos", nargs="?", help=argparse.SUPPRESS)
    parser.add_argument("--config", dest="payload", help="JSON payload file")
    parser.add_argument("--edit-config", dest="edit_config", help="JSON edit manifest for supported local edits to an existing PPTX")
    parser.add_argument("--output", dest="output", help="output .pptx path")
    parser.add_argument("--brand-gate", action="store_true", help="run the full CHINT generated-deck compliance gate after editing")
    args = parser.parse_args(argv)
    if args.edit_config:
        if args.payload or args.payload_pos or args.output_pos:
            parser.error("Use --edit-config alone; do not combine it with creation payload paths")
        try:
            edit_config_path = Path(args.edit_config).expanduser().resolve()
            with open(edit_config_path, "r", encoding="utf-8") as source:
                edit_config = json.load(source)
            result = edit_existing_presentation(
                edit_config,
                args.output,
                base_dir=edit_config_path.parent,
                brand_gate=True if args.brand_gate else None,
            )
        except (OSError, json.JSONDecodeError, ValueError) as exc:
            print(f"[FAIL] {exc}", file=sys.stderr)
            return 1
        print(f"Edited {result} successfully.")
        return 0
    if args.brand_gate:
        parser.error("--brand-gate is only supported with --edit-config")
    if (args.payload and args.payload_pos) or (args.output and args.output_pos):
        parser.error("Do not combine a named option with its positional equivalent")
    payload_path = args.payload or args.payload_pos
    output_path = args.output or args.output_pos
    if not payload_path or not output_path:
        parser.error("Provide --config and --output, or the two legacy positional paths")
    try:
        payload_path = Path(payload_path).expanduser().resolve()
        with open(payload_path, "r", encoding="utf-8") as source:
            payload = json.load(source)
        result = ChintPresentationEngine().build_from_payload(payload, output_path)
    except (OSError, json.JSONDecodeError, ValueError) as exc:
        print(f"[FAIL] {exc}", file=sys.stderr)
        return 1
    print(f"Generated {result} successfully.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
