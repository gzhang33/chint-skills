#!/usr/bin/env python3
"""Controlled local editing for existing PPTX packages.

This module is intentionally separate from deck generation. It preserves the
source package, validates edit-manifest guards, and only writes after package,
reopen, and optional brand gates succeed.
"""

from __future__ import annotations

import hashlib
import math
import os
import re
import sys
import tempfile
import zipfile
from copy import deepcopy
from pathlib import Path

from lxml import etree
from pptx import Presentation
from pptx.chart.data import CategoryChartData
from pptx.enum.chart import XL_CHART_TYPE

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PPTX_ROOT = os.path.dirname(SCRIPT_DIR)
for path_entry in (SCRIPT_DIR, PPTX_ROOT):
    if path_entry not in sys.path:
        sys.path.insert(0, path_entry)

from core.common import default_output_dir, ensure_output_path


_EDIT_P_NS = "http://schemas.openxmlformats.org/presentationml/2006/main"
_EDIT_A_NS = "http://schemas.openxmlformats.org/drawingml/2006/main"
_EDIT_C_NS = "http://schemas.openxmlformats.org/drawingml/2006/chart"
_EDIT_P_SP = f"{{{_EDIT_P_NS}}}sp"
_EDIT_P_GRP_SP = f"{{{_EDIT_P_NS}}}grpSp"
_EDIT_P_PIC = f"{{{_EDIT_P_NS}}}pic"
_EDIT_P_GRAPHIC_FRAME = f"{{{_EDIT_P_NS}}}graphicFrame"
_EDIT_A_TBL = f"{{{_EDIT_A_NS}}}tbl"
_EDIT_CNVPR_PATHS = {
    _EDIT_P_SP: f"{{{_EDIT_P_NS}}}nvSpPr/{{{_EDIT_P_NS}}}cNvPr",
    _EDIT_P_GRAPHIC_FRAME: f"{{{_EDIT_P_NS}}}nvGraphicFramePr/{{{_EDIT_P_NS}}}cNvPr",
    f"{{{_EDIT_P_NS}}}pic": f"{{{_EDIT_P_NS}}}nvPicPr/{{{_EDIT_P_NS}}}cNvPr",
    f"{{{_EDIT_P_NS}}}cxnSp": f"{{{_EDIT_P_NS}}}nvCxnSpPr/{{{_EDIT_P_NS}}}cNvPr",
    f"{{{_EDIT_P_NS}}}grpSp": f"{{{_EDIT_P_NS}}}nvGrpSpPr/{{{_EDIT_P_NS}}}cNvPr",
}
_EDIT_FILL_TAGS = {
    f"{{{_EDIT_A_NS}}}{name}"
    for name in ("noFill", "solidFill", "gradFill", "blipFill", "pattFill", "grpFill")
}
_EDIT_RUN_PROPERTY_ORDER = [
    f"{{{_EDIT_A_NS}}}{name}"
    for name in (
        "ln", "noFill", "solidFill", "gradFill", "blipFill", "pattFill", "grpFill",
        "effectLst", "effectDag", "highlight", "uLnTx", "uLn", "latin", "ea", "cs",
        "sym", "hlinkClick", "hlinkMouseOver", "rtl", "extLst",
    )
]
_EDIT_ALIGNMENT = {"left": "l", "center": "ctr", "right": "r", "justify": "just"}
_EDIT_EMU_PER_INCH = 914400
_EDIT_IMAGE_EXTENSIONS = {".png", ".jpg", ".jpeg", ".gif", ".bmp", ".tif", ".tiff"}
_EDIT_SUPPORTED_CHART_TYPES = {
    XL_CHART_TYPE.COLUMN_CLUSTERED,
    XL_CHART_TYPE.COLUMN_STACKED,
    XL_CHART_TYPE.COLUMN_STACKED_100,
    XL_CHART_TYPE.BAR_CLUSTERED,
    XL_CHART_TYPE.BAR_STACKED,
    XL_CHART_TYPE.BAR_STACKED_100,
    XL_CHART_TYPE.LINE,
    XL_CHART_TYPE.LINE_MARKERS,
    XL_CHART_TYPE.PIE,
    XL_CHART_TYPE.DOUGHNUT,
    XL_CHART_TYPE.RADAR,
    XL_CHART_TYPE.RADAR_MARKERS,
    XL_CHART_TYPE.RADAR_FILLED,
}


def _edit_shape_kind(element):
    if element.tag == _EDIT_P_SP and element.find(f"{{{_EDIT_P_NS}}}txBody") is not None:
        return "text"
    if element.tag == _EDIT_P_GRAPHIC_FRAME and element.find(f".//{_EDIT_A_TBL}") is not None:
        return "table"
    if element.tag == _EDIT_P_GRAPHIC_FRAME and element.find(f".//{{{_EDIT_C_NS}}}chart") is not None:
        return "chart"
    if element.tag == _EDIT_P_PIC:
        return "image"
    return "unsupported"


def _edit_text_body_text(text_body):
    paragraphs = []
    for paragraph in text_body.findall(f"./{{{_EDIT_A_NS}}}p"):
        pieces = []
        for child in paragraph:
            if child.tag == f"{{{_EDIT_A_NS}}}br":
                pieces.append("\v")
            elif child.tag in (f"{{{_EDIT_A_NS}}}r", f"{{{_EDIT_A_NS}}}fld"):
                text_node = child.find(f"./{{{_EDIT_A_NS}}}t")
                if text_node is not None:
                    pieces.append(text_node.text or "")
        paragraphs.append("".join(pieces))
    return "\n".join(paragraphs)


def _edit_table_text(table):
    rows = []
    for row in table.findall(f"./{{{_EDIT_A_NS}}}tr"):
        cells = []
        for cell in row.findall(f"./{{{_EDIT_A_NS}}}tc"):
            text_body = cell.find(f"./{{{_EDIT_A_NS}}}txBody")
            cells.append(_edit_text_body_text(text_body) if text_body is not None else "")
        rows.append("\t".join(cells))
    return "\n".join(rows)


def _edit_run_groups(paragraph):
    """Return adjacent editable text runs, separated by fields or other paragraph markup."""
    groups = []
    current = []
    for child in paragraph:
        if child.tag == f"{{{_EDIT_A_NS}}}r":
            text_node = child.find(f"./{{{_EDIT_A_NS}}}t")
            if text_node is not None:
                current.append((child, text_node, text_node.text or ""))
                continue
        if current:
            groups.append(current)
            current = []
    if current:
        groups.append(current)
    return groups


def _edit_create_run(source_run, text):
    run = etree.Element(f"{{{_EDIT_A_NS}}}r")
    if source_run is not None:
        r_pr = source_run.find(f"./{{{_EDIT_A_NS}}}rPr")
        if r_pr is not None:
            run.append(deepcopy(r_pr))
    text_node = etree.SubElement(run, f"{{{_EDIT_A_NS}}}t")
    text_node.text = text
    if text[:1].isspace() or text[-1:].isspace():
        text_node.set("{http://www.w3.org/XML/1998/namespace}space", "preserve")
    return run


def _edit_create_break(source_run):
    line_break = etree.Element(f"{{{_EDIT_A_NS}}}br")
    if source_run is not None:
        r_pr = source_run.find(f"./{{{_EDIT_A_NS}}}rPr")
        if r_pr is not None:
            line_break.append(deepcopy(r_pr))
    return line_break


def _edit_replace_full_text_body(text_body, replacement, operation_number):
    old_paragraphs = text_body.findall(f"./{{{_EDIT_A_NS}}}p")
    paragraph_tags = {
        f"{{{_EDIT_A_NS}}}pPr", f"{{{_EDIT_A_NS}}}r", f"{{{_EDIT_A_NS}}}fld",
        f"{{{_EDIT_A_NS}}}br", f"{{{_EDIT_A_NS}}}endParaRPr",
        f"{{{_EDIT_A_NS}}}extLst",
    }
    for paragraph in old_paragraphs:
        if paragraph.find(f".//{{{_EDIT_A_NS}}}fld") is not None:
            raise ValueError(f"operation {operation_number}: full-text replacement cannot alter fields")
        if any(child.tag not in paragraph_tags for child in paragraph):
            raise ValueError(f"operation {operation_number}: full-text replacement cannot alter custom paragraph markup")
        if any((run.find(f"./{{{_EDIT_A_NS}}}rPr/{{{_EDIT_A_NS}}}hlinkClick") is not None)
               for run in paragraph.findall(f"./{{{_EDIT_A_NS}}}r")):
            raise ValueError(f"operation {operation_number}: full-text replacement cannot alter hyperlinks")

    normalized = replacement.replace("\r\n", "\n").replace("\r", "\n")
    new_paragraphs = []
    for index, paragraph_text in enumerate(normalized.split("\n")):
        source_paragraph = old_paragraphs[min(index, len(old_paragraphs) - 1)] if old_paragraphs else None
        paragraph = etree.Element(f"{{{_EDIT_A_NS}}}p")
        source_run = None
        if source_paragraph is not None:
            p_pr = source_paragraph.find(f"./{{{_EDIT_A_NS}}}pPr")
            if p_pr is not None:
                paragraph.append(deepcopy(p_pr))
            source_runs = source_paragraph.findall(f"./{{{_EDIT_A_NS}}}r")
            source_run = source_runs[0] if source_runs else None

        for line_index, line in enumerate(paragraph_text.split("\v")):
            if line_index:
                paragraph.append(_edit_create_break(source_run))
            if line:
                paragraph.append(_edit_create_run(source_run, line))

        if source_paragraph is not None:
            end_properties = source_paragraph.find(f"./{{{_EDIT_A_NS}}}endParaRPr")
            if end_properties is not None:
                paragraph.append(deepcopy(end_properties))
            extension = source_paragraph.find(f"./{{{_EDIT_A_NS}}}extLst")
            if extension is not None:
                paragraph.append(deepcopy(extension))
        new_paragraphs.append(paragraph)

    insertion_index = (text_body.index(old_paragraphs[0]) if old_paragraphs else len(text_body))
    for paragraph in old_paragraphs:
        text_body.remove(paragraph)
    for offset, paragraph in enumerate(new_paragraphs):
        text_body.insert(insertion_index + offset, paragraph)


def _edit_replace_text(text_body, current_text, old_text, new_text, operation_number):
    if old_text == current_text:
        _edit_replace_full_text_body(text_body, new_text, operation_number)
        return
    if not old_text:
        raise ValueError(f"operation {operation_number}: empty from is allowed only for an empty target")
    if "\n" in old_text or "\r" in old_text or "\v" in old_text:
        raise ValueError(f"operation {operation_number}: a partial replacement cannot cross paragraph or line breaks")

    matches = []
    for paragraph in text_body.findall(f"./{{{_EDIT_A_NS}}}p"):
        for group in _edit_run_groups(paragraph):
            combined = "".join(value for _run, _node, value in group)
            offset = 0
            while True:
                start = combined.find(old_text, offset)
                if start < 0:
                    break
                matches.append((paragraph, group, start, start + len(old_text)))
                offset = start + 1
    if len(matches) != 1:
        raise ValueError(f"operation {operation_number}: from must match exactly once within a paragraph")

    paragraph, group, match_start, match_end = matches[0]
    spans = []
    offset = 0
    for run, text_node, value in group:
        spans.append((run, text_node, value, offset, offset + len(value)))
        offset += len(value)
    affected = [item for item in spans if item[3] < match_end and item[4] > match_start]
    start_run, _start_node, start_value, start_at, _start_end = affected[0]
    end_run, _end_node, end_value, end_at, _end_end = affected[-1]
    prefix = start_value[:match_start - start_at]
    suffix = end_value[match_end - end_at:]

    normalized = new_text.replace("\r\n", "\n").replace("\r", "\n")
    lines = re.split(r"\n|\v", normalized)
    replacement_nodes = []
    first_line = prefix + lines[0]
    if first_line:
        replacement_nodes.append(_edit_create_run(start_run, first_line))
    for line in lines[1:]:
        replacement_nodes.append(_edit_create_break(start_run))
        if line:
            replacement_nodes.append(_edit_create_run(start_run, line))
    if suffix:
        replacement_nodes.append(_edit_create_run(end_run, suffix))

    parent = start_run.getparent()
    siblings = list(parent)
    start_index, end_index = siblings.index(start_run), siblings.index(end_run)
    for child in siblings[start_index:end_index + 1]:
        parent.remove(child)
    for offset, child in enumerate(replacement_nodes):
        parent.insert(start_index + offset, child)


def _edit_insert_ordered(parent, child):
    order = {tag: index for index, tag in enumerate(_EDIT_RUN_PROPERTY_ORDER)}
    child_order = order.get(child.tag, len(order))
    for index, existing in enumerate(list(parent)):
        if order.get(existing.tag, len(order)) > child_order:
            parent.insert(index, child)
            return
    parent.append(child)


def _edit_ensure_paragraph_properties(paragraph):
    p_pr = paragraph.find(f"./{{{_EDIT_A_NS}}}pPr")
    if p_pr is None:
        p_pr = etree.Element(f"{{{_EDIT_A_NS}}}pPr")
        paragraph.insert(0, p_pr)
    return p_pr


def _edit_ensure_run_properties(run):
    r_pr = run.find(f"./{{{_EDIT_A_NS}}}rPr")
    if r_pr is None:
        r_pr = etree.Element(f"{{{_EDIT_A_NS}}}rPr")
        run.insert(0, r_pr)
    return r_pr


def _edit_set_run_property(r_pr, style):
    if "font_size_pt" in style:
        r_pr.set("sz", str(round(float(style["font_size_pt"]) * 100)))
    if "bold" in style:
        r_pr.set("b", "1" if style["bold"] else "0")
    if "italic" in style:
        r_pr.set("i", "1" if style["italic"] else "0")
    if "font_color" in style:
        for child in list(r_pr):
            if child.tag in _EDIT_FILL_TAGS:
                r_pr.remove(child)
        solid_fill = etree.Element(f"{{{_EDIT_A_NS}}}solidFill")
        rgb = etree.SubElement(solid_fill, f"{{{_EDIT_A_NS}}}srgbClr")
        rgb.set("val", style["font_color"])
        _edit_insert_ordered(r_pr, solid_fill)
    if "font_family" in style:
        for script in ("latin", "ea", "cs"):
            tag = f"{{{_EDIT_A_NS}}}{script}"
            node = r_pr.find(f"./{tag}")
            if node is None:
                node = etree.Element(tag)
                _edit_insert_ordered(r_pr, node)
            node.set("typeface", style["font_family"])


def _edit_apply_style(text_body, style, operation_number):
    if not isinstance(style, dict):
        raise ValueError(f"operation {operation_number}: style must be an object")
    style = dict(style)
    allowed = {"font_family", "font_size_pt", "font_color", "alignment", "bold", "italic"}
    unknown = set(style) - allowed
    if unknown:
        raise ValueError(f"operation {operation_number}: unsupported style fields: {', '.join(sorted(unknown))}")
    if not style:
        raise ValueError(f"operation {operation_number}: style cannot be empty")
    if "font_family" in style and (not isinstance(style["font_family"], str) or not style["font_family"].strip()):
        raise ValueError(f"operation {operation_number}: font_family must be a non-empty string")
    if "font_size_pt" in style:
        size = style["font_size_pt"]
        if isinstance(size, bool) or not isinstance(size, (int, float)) or not math.isfinite(size) or not 1 <= size <= 200:
            raise ValueError(f"operation {operation_number}: font_size_pt must be between 1 and 200")
    if "font_color" in style:
        if not isinstance(style["font_color"], str):
            raise ValueError(f"operation {operation_number}: font_color must be a six-digit RGB string")
        color = style["font_color"].removeprefix("#")
        if re.fullmatch(r"[0-9A-Fa-f]{6}", color) is None:
            raise ValueError(f"operation {operation_number}: font_color must be a six-digit RGB color")
        style["font_color"] = color.upper()
    if "alignment" in style and (not isinstance(style["alignment"], str)
                                  or style["alignment"] not in _EDIT_ALIGNMENT):
        raise ValueError(f"operation {operation_number}: alignment must be left, center, right, or justify")
    for key in ("bold", "italic"):
        if key in style and not isinstance(style[key], bool):
            raise ValueError(f"operation {operation_number}: {key} must be a boolean")

    paragraphs = text_body.findall(f"./{{{_EDIT_A_NS}}}p")
    if not paragraphs:
        raise ValueError(f"operation {operation_number}: target has no editable paragraphs")
    for paragraph in paragraphs:
        p_pr = paragraph.find(f"./{{{_EDIT_A_NS}}}pPr")
        if "alignment" in style:
            p_pr = p_pr if p_pr is not None else _edit_ensure_paragraph_properties(paragraph)
            p_pr.set("algn", _EDIT_ALIGNMENT[style["alignment"]])
        if set(style) - {"alignment"}:
            run_properties = []
            for run in paragraph:
                if run.tag in (f"{{{_EDIT_A_NS}}}r", f"{{{_EDIT_A_NS}}}fld"):
                    run_properties.append(_edit_ensure_run_properties(run))
            if p_pr is not None:
                default_rpr = p_pr.find(f"./{{{_EDIT_A_NS}}}defRPr")
                if default_rpr is not None:
                    run_properties.append(default_rpr)
            end_rpr = paragraph.find(f"./{{{_EDIT_A_NS}}}endParaRPr")
            if end_rpr is not None:
                run_properties.append(end_rpr)
            if not run_properties:
                p_pr = p_pr if p_pr is not None else _edit_ensure_paragraph_properties(paragraph)
                default_rpr = etree.Element(f"{{{_EDIT_A_NS}}}defRPr")
                p_pr.append(default_rpr)
                run_properties.append(default_rpr)
            for r_pr in run_properties:
                _edit_set_run_property(r_pr, style)


def _edit_apply_geometry(shape, geometry, slide_width, slide_height, operation_number):
    allowed = {"left", "top", "width", "height"}
    unknown = set(geometry) - allowed
    if unknown or not geometry:
        raise ValueError(f"operation {operation_number}: geometry_in accepts left, top, width, height")
    if shape.tag == _EDIT_P_SP:
        xfrm = shape.find(f"./{{{_EDIT_P_NS}}}spPr/{{{_EDIT_A_NS}}}xfrm")
    else:
        xfrm = shape.find(f"./{{{_EDIT_P_NS}}}xfrm")
    if xfrm is None:
        raise ValueError(f"operation {operation_number}: target has no editable geometry")
    offset = xfrm.find(f"./{{{_EDIT_A_NS}}}off")
    extent = xfrm.find(f"./{{{_EDIT_A_NS}}}ext")
    if offset is None or extent is None:
        raise ValueError(f"operation {operation_number}: target geometry is incomplete")
    values = {
        "left": int(offset.get("x")), "top": int(offset.get("y")),
        "width": int(extent.get("cx")), "height": int(extent.get("cy")),
    }
    for key, value in geometry.items():
        if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
            raise ValueError(f"operation {operation_number}: geometry {key} must be a finite number of inches")
        values[key] = round(value * _EDIT_EMU_PER_INCH)
    if (values["left"] < 0 or values["top"] < 0 or values["width"] <= 0 or values["height"] <= 0
            or values["left"] + values["width"] > slide_width
            or values["top"] + values["height"] > slide_height):
        raise ValueError(f"operation {operation_number}: geometry must remain within the slide bounds")
    offset.set("x", str(values["left"]))
    offset.set("y", str(values["top"]))
    extent.set("cx", str(values["width"]))
    extent.set("cy", str(values["height"]))


def _edit_validate_chart_data(chart_data, operation_number):
    if not isinstance(chart_data, dict):
        raise ValueError(f"operation {operation_number}: chart_data must be an object")
    unknown = set(chart_data) - {"categories", "series"}
    if unknown:
        raise ValueError(f"operation {operation_number}: unsupported chart_data fields: {', '.join(sorted(unknown))}")
    categories = chart_data.get("categories")
    series = chart_data.get("series")
    if not isinstance(categories, list) or not categories:
        raise ValueError(f"operation {operation_number}: chart_data.categories must be a non-empty array")
    if any(not isinstance(label, (str, int, float)) or isinstance(label, bool) or str(label).strip() == ""
           for label in categories):
        raise ValueError(f"operation {operation_number}: chart categories must be non-empty labels")
    if not isinstance(series, list) or not series:
        raise ValueError(f"operation {operation_number}: chart_data.series must be a non-empty array")

    normalized_series = []
    names = set()
    for index, item in enumerate(series):
        if not isinstance(item, dict) or set(item) != {"name", "values"}:
            raise ValueError(f"operation {operation_number}: each chart series needs name and values only")
        name = item["name"]
        values = item["values"]
        if not isinstance(name, str) or not name.strip():
            raise ValueError(f"operation {operation_number}: chart series name must be a non-empty string")
        if name in names:
            raise ValueError(f"operation {operation_number}: chart series names must be unique: {name}")
        names.add(name)
        if not isinstance(values, list) or len(values) != len(categories):
            raise ValueError(
                f"operation {operation_number}: series {index + 1} values must match category count"
            )
        if any(isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value)
               for value in values):
            raise ValueError(f"operation {operation_number}: chart values must be finite numbers")
        normalized_series.append((name, list(values)))
    return [str(label) for label in categories], normalized_series


def _edit_iter_shapes(shapes):
    for shape in shapes:
        yield shape
        if getattr(shape, "shape_type", None) == 6:
            yield from _edit_iter_shapes(shape.shapes)


def _resolve_manifest_path(value, base_dir=None):
    path = Path(value).expanduser()
    if base_dir is not None and not path.is_absolute():
        path = Path(base_dir) / path
    return path.resolve()


def _edit_validate_image_path(value, operation_number, base_dir=None):
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"operation {operation_number}: image_path must be a non-empty file path")
    path = _resolve_manifest_path(value, base_dir)
    if not path.is_file():
        raise ValueError(f"operation {operation_number}: image file does not exist: {path}")
    if path.suffix.lower() not in _EDIT_IMAGE_EXTENSIONS:
        raise ValueError(
            f"operation {operation_number}: image format must be one of "
            + ", ".join(sorted(_EDIT_IMAGE_EXTENSIONS))
        )
    if path.stat().st_size <= 0:
        raise ValueError(f"operation {operation_number}: image file is empty: {path}")
    return str(path)


def _edit_validate_full_box(box, slide_width, slide_height, operation_number, field_name):
    if not isinstance(box, dict) or set(box) != {"left", "top", "width", "height"}:
        raise ValueError(
            f"operation {operation_number}: {field_name} must contain left, top, width, and height"
        )
    values = {}
    for key in ("left", "top", "width", "height"):
        value = box[key]
        if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
            raise ValueError(f"operation {operation_number}: {field_name}.{key} must be a number of inches")
        values[key] = round(value * _EDIT_EMU_PER_INCH)
    if (values["left"] < 0 or values["top"] < 0 or values["width"] <= 0 or values["height"] <= 0
            or values["left"] + values["width"] > slide_width
            or values["top"] + values["height"] > slide_height):
        raise ValueError(f"operation {operation_number}: {field_name} must stay within the slide bounds")
    return values


def _edit_validate_insert_box(spec, image_path, slide_width, slide_height, operation_number):
    for key in ("left", "top"):
        value = spec.get(key)
        if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
            raise ValueError(f"operation {operation_number}: insert_image.{key} must be a number of inches")

    width = spec.get("width")
    height = spec.get("height")
    if width is None and height is None:
        raise ValueError(f"operation {operation_number}: insert_image needs width or height")
    if width is not None and (
        isinstance(width, bool) or not isinstance(width, (int, float))
        or not math.isfinite(width) or width <= 0
    ):
        raise ValueError(f"operation {operation_number}: insert_image.width must be a positive number")
    if height is not None and (
        isinstance(height, bool) or not isinstance(height, (int, float))
        or not math.isfinite(height) or height <= 0
    ):
        raise ValueError(f"operation {operation_number}: insert_image.height must be a positive number")

    if width is None or height is None:
        try:
            from PIL import Image
            with Image.open(image_path) as image:
                pixel_width, pixel_height = image.size
        except Exception as exc:
            raise ValueError(
                f"operation {operation_number}: cannot read image dimensions for proportional sizing: {exc}"
            ) from exc
        if pixel_width <= 0 or pixel_height <= 0:
            raise ValueError(f"operation {operation_number}: image dimensions are invalid")
        if width is None:
            width = height * pixel_width / pixel_height
        else:
            height = width * pixel_height / pixel_width

    box = {"left": spec["left"], "top": spec["top"], "width": width, "height": height}
    return _edit_validate_full_box(
        box, slide_width, slide_height, operation_number, "insert_image"
    )


def _edit_validate_insert_image(operation, operation_number, slide_width, slide_height, base_dir=None):
    allowed = {"slide", "slide_part", "insert_image"}
    if set(operation) != allowed:
        raise ValueError(
            f"operation {operation_number}: insert_image operations only accept slide, slide_part, "
            "and insert_image"
        )
    spec = operation["insert_image"]
    if not isinstance(spec, dict):
        raise ValueError(f"operation {operation_number}: insert_image must be an object")
    unknown = set(spec) - {"path", "left", "top", "width", "height"}
    if unknown:
        raise ValueError(f"operation {operation_number}: unsupported insert_image fields: {', '.join(sorted(unknown))}")
    image_path = _edit_validate_image_path(spec.get("path"), operation_number, base_dir)
    box = _edit_validate_insert_box(
        spec, image_path, slide_width, slide_height, operation_number
    )
    return {"mode": "insert", "slide_number": operation["slide"], "path": image_path, "box": box}


def _edit_shape_fingerprints(root):
    sp_tree = root.find(f".//{{{_EDIT_P_NS}}}spTree")
    if sp_tree is None:
        return {}
    result = {}
    for element in sp_tree:
        path = _EDIT_CNVPR_PATHS.get(element.tag)
        if path is None:
            continue
        c_nv_pr = element.find(path)
        if c_nv_pr is not None and c_nv_pr.get("id"):
            result[c_nv_pr.get("id")] = etree.tostring(element, method="c14n")
    return result


def _edit_top_level_shape(sp_tree, element):
    """Return the direct spTree child that owns a possibly nested shape."""
    current = element
    while current is not None and current.getparent() is not sp_tree:
        current = current.getparent()
    return current if current is not None and current.getparent() is sp_tree else None


def _edit_apply_operation(root, operation, operation_number, expected_slide_part,
                          slide_width, slide_height, chart_updates=None, image_updates=None,
                          base_dir=None, original_text_cache=None):
    if not isinstance(operation, dict):
        raise ValueError(f"operation {operation_number} must be an object")
    allowed = {"slide", "slide_part", "shape_id", "shape_name", "target_type", "expected_text",
               "cell", "replace_text", "style", "geometry_in", "chart_data", "image_path"}
    unknown = set(operation) - allowed
    if unknown:
        raise ValueError(f"operation {operation_number} has unsupported fields: {', '.join(sorted(unknown))}")
    slide_number, shape_id = operation.get("slide"), operation.get("shape_id")
    if isinstance(slide_number, bool) or not isinstance(slide_number, int) or slide_number < 1:
        raise ValueError(f"operation {operation_number}: slide must be a one-based integer")
    if isinstance(shape_id, bool) or not isinstance(shape_id, int) or shape_id < 1:
        raise ValueError(f"operation {operation_number}: shape_id must be a positive integer")
    if operation.get("slide_part") != expected_slide_part:
        raise ValueError(f"operation {operation_number}: slide_part does not match the inspected source")
    if not isinstance(operation.get("shape_name"), str):
        raise ValueError(f"operation {operation_number}: shape_name from editable-target inventory is required")
    if operation.get("target_type") not in {"text", "table", "chart", "image"}:
        raise ValueError(f"operation {operation_number}: target_type must be text, table, chart, or image")
    if not any(key in operation for key in (
        "replace_text", "style", "geometry_in", "chart_data", "image_path"
    )):
        raise ValueError(f"operation {operation_number}: no edit action was provided")

    sp_tree = root.find(f".//{{{_EDIT_P_NS}}}spTree")
    if sp_tree is None:
        raise ValueError(f"operation {operation_number}: slide has no shape tree")
    matches = []
    for element in sp_tree.iter():
        path = _EDIT_CNVPR_PATHS.get(element.tag)
        if path is None:
            continue
        c_nv_pr = element.find(path)
        if c_nv_pr is not None and c_nv_pr.get("id") == str(shape_id):
            matches.append((element, c_nv_pr))
    if len(matches) != 1:
        raise ValueError(f"operation {operation_number}: shape_id {shape_id} is missing or ambiguous")
    shape, c_nv_pr = matches[0]
    top_level_shape = _edit_top_level_shape(sp_tree, shape)
    if top_level_shape is None:
        raise ValueError(f"operation {operation_number}: shape is outside the slide shape tree")
    inside_group = top_level_shape.tag == _EDIT_P_GRP_SP and shape is not top_level_shape
    kind = _edit_shape_kind(shape)
    if kind == "unsupported":
        raise ValueError(f"operation {operation_number}: this object type cannot be edited")
    if kind != operation["target_type"]:
        raise ValueError(f"operation {operation_number}: target_type does not match the source object")
    if c_nv_pr.get("name", "") != operation["shape_name"]:
        raise ValueError(f"operation {operation_number}: shape_name no longer matches shape_id {shape_id}")
    if inside_group and ("geometry_in" in operation or operation.get("cell") is not None):
        raise ValueError(
            f"operation {operation_number}: grouped shapes do not support geometry or table-cell edits; "
            "text replacement and text style edits are supported"
        )
    if inside_group and "style" in operation and kind != "text":
        raise ValueError(f"operation {operation_number}: style edits inside groups require a text shape")

    if kind == "chart":
        if any(key in operation for key in ("replace_text", "style", "geometry_in", "cell")):
            raise ValueError(f"operation {operation_number}: chart targets support chart_data only")
        if operation.get("expected_text") not in (None, ""):
            raise ValueError(f"operation {operation_number}: chart expected_text must be empty when provided")
        categories, series = _edit_validate_chart_data(operation.get("chart_data"), operation_number)
        if chart_updates is not None:
            chart_updates.append({
                "slide_number": slide_number,
                "shape_id": shape_id,
                "categories": categories,
                "series": series,
            })
        top_c_nv_pr = top_level_shape.find(_EDIT_CNVPR_PATHS[top_level_shape.tag])
        return top_c_nv_pr.get("id") if top_c_nv_pr is not None else str(shape_id)

    if kind == "image":
        if inside_group:
            raise ValueError(f"operation {operation_number}: grouped image replacement is not enabled")
        if any(key in operation for key in ("replace_text", "style", "cell", "chart_data")):
            raise ValueError(f"operation {operation_number}: image targets support image_path and geometry only")
        if operation.get("expected_text") not in (None, ""):
            raise ValueError(f"operation {operation_number}: image expected_text must be empty when provided")
        image_path = _edit_validate_image_path(
            operation.get("image_path"), operation_number, base_dir
        )
        box = None
        if "geometry_in" in operation:
            box = _edit_validate_full_box(
                operation["geometry_in"], slide_width, slide_height,
                operation_number, "geometry_in",
            )
        if image_updates is not None:
            image_updates.append({
                "mode": "replace",
                "slide_number": slide_number,
                "shape_id": shape_id,
                "path": image_path,
                "box": box,
            })
        top_c_nv_pr = top_level_shape.find(_EDIT_CNVPR_PATHS[top_level_shape.tag])
        return top_c_nv_pr.get("id") if top_c_nv_pr is not None else str(shape_id)

    cell_spec = operation.get("cell")
    text_body = None
    target_text = None
    table = None
    cache_cell = None
    if kind == "text":
        if cell_spec is not None:
            raise ValueError(f"operation {operation_number}: cell is only valid for table targets")
        text_body = shape.find(f"./{{{_EDIT_P_NS}}}txBody")
        target_text = _edit_text_body_text(text_body) if text_body is not None else None
    else:
        table = shape.find(f".//{_EDIT_A_TBL}")
        if table is None:
            raise ValueError(f"operation {operation_number}: table object no longer exists")
        if cell_spec is not None:
            row = cell_spec.get("row") if isinstance(cell_spec, dict) else None
            column = cell_spec.get("column") if isinstance(cell_spec, dict) else None
            if any(isinstance(value, bool) or not isinstance(value, int) or value < 0
                   for value in (row, column)):
                raise ValueError(f"operation {operation_number}: cell requires zero-based row and column integers")
            cache_cell = (row, column)
            rows = table.findall(f"./{{{_EDIT_A_NS}}}tr")
            if row >= len(rows):
                raise ValueError(f"operation {operation_number}: table row {row} does not exist")
            cells = rows[row].findall(f"./{{{_EDIT_A_NS}}}tc")
            if column >= len(cells):
                raise ValueError(f"operation {operation_number}: table column {column} does not exist")
            cell = cells[column]
            try:
                merged = (cell.get("hMerge") == "1" or cell.get("vMerge") == "1"
                          or int(cell.get("gridSpan", "1")) > 1)
            except ValueError as exc:
                raise ValueError(f"operation {operation_number}: table cell gridSpan is invalid") from exc
            if merged:
                raise ValueError(f"operation {operation_number}: merged table cells are unsupported")
            text_body = cell.find(f"./{{{_EDIT_A_NS}}}txBody")
            target_text = _edit_text_body_text(text_body) if text_body is not None else None
        else:
            if "replace_text" in operation or "style" in operation:
                raise ValueError(f"operation {operation_number}: table text/style edits require a cell target")
            target_text = _edit_table_text(table)

    provided_expected = operation.get("expected_text")
    if not isinstance(provided_expected, str):
        raise ValueError(f"operation {operation_number}: expected_text must be a string")
    cache_key = (str(shape_id), cache_cell)
    if original_text_cache is None or cache_key not in original_text_cache:
        if provided_expected != target_text:
            raise ValueError(f"operation {operation_number}: expected_text does not match the inspected source")
        if original_text_cache is not None:
            original_text_cache[cache_key] = target_text
    elif provided_expected != original_text_cache[cache_key]:
        raise ValueError(f"operation {operation_number}: expected_text does not match the inspected source")

    if "replace_text" in operation:
        replacement = operation["replace_text"]
        if not isinstance(replacement, dict) or set(replacement) != {"from", "to"}:
            raise ValueError(f"operation {operation_number}: replace_text needs exact from/to strings")
        old_text, new_text = replacement["from"], replacement["to"]
        if not isinstance(old_text, str) or not isinstance(new_text, str):
            raise ValueError(f"operation {operation_number}: replacement from/to must be strings")
        if text_body is None:
            raise ValueError(f"operation {operation_number}: text replacement needs a text shape or table cell")
        _edit_replace_text(text_body, target_text, old_text, new_text, operation_number)

    if "style" in operation:
        style = operation["style"]
        if not isinstance(style, dict) or not style:
            raise ValueError(f"operation {operation_number}: style must be a non-empty object")
        if text_body is None:
            raise ValueError(f"operation {operation_number}: style edits need a text shape or table cell")
        _edit_apply_style(text_body, style, operation_number)

    if "geometry_in" in operation:
        geometry = operation["geometry_in"]
        if not isinstance(geometry, dict):
            raise ValueError(f"operation {operation_number}: geometry_in must be an object")
        _edit_apply_geometry(shape, geometry, slide_width, slide_height, operation_number)

    top_c_nv_pr = top_level_shape.find(_EDIT_CNVPR_PATHS[top_level_shape.tag])
    return top_c_nv_pr.get("id") if top_c_nv_pr is not None else str(shape_id)


def _edit_apply_chart_updates(pptx_path, chart_updates):
    presentation = Presentation(pptx_path)
    for update in chart_updates:
        slide = presentation.slides[update["slide_number"] - 1]
        shape = next(
            (candidate for candidate in _edit_iter_shapes(slide.shapes)
             if candidate.shape_id == update["shape_id"]),
            None,
        )
        if shape is None or not getattr(shape, "has_chart", False):
            raise ValueError(
                f"slide {update['slide_number']} shape {update['shape_id']} is no longer a chart"
            )
        chart = shape.chart
        if chart.chart_type not in _EDIT_SUPPORTED_CHART_TYPES:
            raise ValueError(
                f"slide {update['slide_number']} chart type {chart.chart_type} does not support "
                "category data replacement"
            )
        chart_data = CategoryChartData()
        chart_data.categories = update["categories"]
        for name, values in update["series"]:
            chart_data.add_series(name, values)
        chart.replace_data(chart_data)

    fd, temporary_path = tempfile.mkstemp(prefix=".chint-chart-", suffix=".pptx",
                                          dir=str(Path(pptx_path).parent))
    os.close(fd)
    try:
        presentation.save(temporary_path)
        os.replace(temporary_path, pptx_path)
    except Exception:
        if os.path.exists(temporary_path):
            os.unlink(temporary_path)
        raise


def _edit_apply_image_updates(pptx_path, image_updates):
    presentation = Presentation(pptx_path)
    p_ns = _EDIT_P_NS
    for update in image_updates:
        slide = presentation.slides[update["slide_number"] - 1]
        if update["mode"] == "insert":
            box = update["box"]
            slide.shapes.add_picture(
                update["path"], box["left"], box["top"], box["width"], box["height"]
            )
            continue

        shape = next(
            (candidate for candidate in slide.shapes
             if candidate.shape_id == update["shape_id"]),
            None,
        )
        if shape is None or shape._element.tag != _EDIT_P_PIC:
            raise ValueError(
                f"slide {update['slide_number']} shape {update['shape_id']} is no longer a top-level image"
            )
        box = update["box"] or {
            "left": shape.left, "top": shape.top,
            "width": shape.width, "height": shape.height,
        }
        new_picture = slide.shapes.add_picture(
            update["path"], box["left"], box["top"], box["width"], box["height"]
        )
        old_element = shape._element
        old_element.addprevious(new_picture._element)
        old_element.getparent().remove(old_element)

    fd, temporary_path = tempfile.mkstemp(prefix=".chint-image-", suffix=".pptx",
                                          dir=str(Path(pptx_path).parent))
    os.close(fd)
    try:
        presentation.save(temporary_path)
        os.replace(temporary_path, pptx_path)
    except Exception:
        if os.path.exists(temporary_path):
            os.unlink(temporary_path)
        raise


def edit_existing_presentation(config, output_override=None, base_dir=None, brand_gate=None):
    """Apply safe text/style/geometry/chart/image edits to a copy of an existing PPTX package."""
    if not isinstance(config, dict):
        raise ValueError("The edit config must be a JSON object")
    unknown_config = set(config) - {"source", "source_sha256", "output", "edits", "brand_gate"}
    if unknown_config:
        raise ValueError(f"unsupported edit config fields: {', '.join(sorted(unknown_config))}")
    if brand_gate is None:
        brand_gate = config.get("brand_gate", False)
    if not isinstance(brand_gate, bool):
        raise ValueError("brand_gate must be a boolean when provided")
    source_value = config.get("source")
    edits = config.get("edits")
    if not isinstance(source_value, str) or not source_value:
        raise ValueError("The edit config needs a source PPTX path")
    if not isinstance(edits, list) or not edits:
        raise ValueError("The edit config needs a non-empty edits array")
    expected_digest = config.get("source_sha256")
    if not isinstance(expected_digest, str) or re.fullmatch(r"[0-9a-fA-F]{64}", expected_digest) is None:
        raise ValueError("The edit config needs the source_sha256 from --edit-targets")

    source_path = _resolve_manifest_path(source_value, base_dir)
    if not source_path.is_file() or source_path.suffix.lower() != ".pptx":
        raise ValueError("source must be an existing .pptx file")
    actual_digest = hashlib.sha256(source_path.read_bytes()).hexdigest()
    if actual_digest.lower() != expected_digest.lower():
        raise ValueError("source_sha256 does not match the inspected source; inspect the current file again")

    output_value = output_override or config.get("output")
    if output_value:
        output_path = ensure_output_path(output_value)
    else:
        output_path = ensure_output_path(default_output_dir() / f"{source_path.stem}_edited.pptx")
    same_file = output_path == source_path
    if output_path.exists():
        same_file = same_file or os.path.samefile(source_path, output_path)
    if same_file:
        raise ValueError("source and output must be different files; the source deck is never overwritten")
    if output_path.suffix.lower() != ".pptx":
        raise ValueError("output must use the .pptx extension")

    try:
        source_prs = Presentation(str(source_path))
    except Exception as exc:
        raise ValueError(f"source PPTX could not be opened: {exc}") from exc
    slide_parts = [str(slide.part.partname).lstrip("/") for slide in source_prs.slides]
    slide_width, slide_height = source_prs.slide_width, source_prs.slide_height
    modified_parts = {}
    targeted_ids = {}
    roots = {}
    chart_updates = []
    image_updates = []
    original_text_caches = {}
    original_shape_fingerprints = {}
    temp_path = None

    try:
        with zipfile.ZipFile(source_path, "r") as source_zip:
            if any(name.lower().startswith("_xmlsignatures/") for name in source_zip.namelist()):
                raise ValueError("digitally signed PPTX files cannot be edited without invalidating the signature")
            for operation_number, operation in enumerate(edits, 1):
                if not isinstance(operation, dict):
                    raise ValueError(f"operation {operation_number} must be an object")
                slide_number = operation.get("slide")
                if isinstance(slide_number, bool) or not isinstance(slide_number, int) or not 1 <= slide_number <= len(slide_parts):
                    raise ValueError(f"operation {operation_number}: slide is outside the source deck")
                part_name = slide_parts[slide_number - 1]
                if part_name not in roots:
                    if part_name not in source_zip.namelist():
                        raise ValueError(f"source slide part is missing: {part_name}")
                    parser = etree.XMLParser(resolve_entities=False, no_network=True, recover=False,
                                             remove_blank_text=False)
                    roots[part_name] = etree.fromstring(source_zip.read(part_name), parser)
                    targeted_ids[part_name] = set()
                    original_text_caches[part_name] = {}
                    original_shape_fingerprints[part_name] = _edit_shape_fingerprints(roots[part_name])
                if operation.get("slide_part") != part_name:
                    raise ValueError(f"operation {operation_number}: slide_part does not match the inspected source")
                if "insert_image" in operation:
                    image_updates.append(_edit_validate_insert_image(
                        operation, operation_number, slide_width, slide_height, base_dir
                    ))
                    continue
                shape_id = operation.get("shape_id")
                if isinstance(shape_id, bool) or not isinstance(shape_id, int):
                    raise ValueError(f"operation {operation_number}: shape_id must be an integer")
                targeted_ids[part_name].add(str(shape_id))
                targeted_top_id = _edit_apply_operation(
                    roots[part_name], operation, operation_number, part_name,
                    slide_width, slide_height, chart_updates, image_updates,
                    base_dir, original_text_caches[part_name],
                )
                targeted_ids[part_name].add(str(targeted_top_id))

            for part_name, root in roots.items():
                original_shapes = original_shape_fingerprints[part_name]
                edited_shapes = _edit_shape_fingerprints(root)
                if list(original_shapes) != list(edited_shapes):
                    raise ValueError(f"shape order or count changed unexpectedly in {part_name}")
                for shape_id, fingerprint in original_shapes.items():
                    if shape_id not in targeted_ids[part_name] and edited_shapes[shape_id] != fingerprint:
                        raise ValueError(f"an unselected shape changed unexpectedly in {part_name}: shape_id {shape_id}")
                modified_parts[part_name] = etree.tostring(
                    root, encoding="UTF-8", xml_declaration=True, standalone=True)

            os.makedirs(str(output_path.parent), exist_ok=True)
            fd, temp_path = tempfile.mkstemp(prefix=".chint-edit-", suffix=".pptx", dir=str(output_path.parent))
            os.close(fd)
            try:
                with zipfile.ZipFile(temp_path, "w") as output_zip:
                    for info in source_zip.infolist():
                        payload = modified_parts.get(info.filename)
                        if payload is None:
                            payload = source_zip.read(info.filename)
                        output_zip.writestr(deepcopy(info), payload)
                with zipfile.ZipFile(temp_path, "r") as output_zip:
                    bad_part = output_zip.testzip()
                    if bad_part:
                        raise ValueError(f"edited PPTX package failed CRC validation at {bad_part}")
                    for info in source_zip.infolist():
                        if info.filename not in modified_parts and source_zip.read(info.filename) != output_zip.read(info.filename):
                            raise ValueError(f"an untouched package part changed unexpectedly: {info.filename}")
                if chart_updates:
                    _edit_apply_chart_updates(temp_path, chart_updates)
                if image_updates:
                    _edit_apply_image_updates(temp_path, image_updates)
                output_prs = Presentation(temp_path)
                if len(output_prs.slides) != len(source_prs.slides):
                    raise ValueError("slide count changed during local edit")
            except Exception:
                if temp_path is not None and os.path.exists(temp_path):
                    os.unlink(temp_path)
                raise
    except (zipfile.BadZipFile, etree.XMLSyntaxError) as exc:
        raise ValueError(f"source PPTX contains an unreadable package part: {exc}") from exc

    if brand_gate:
        from check_deck_compliance import check_deck
        report = check_deck(temp_path)
        if not report["passed"]:
            for issue in report["issues"]:
                print(f"[FAIL] {issue}", file=sys.stderr)
            quarantine = output_path.with_name(
                f"{output_path.stem}.gate-failed-{os.getpid()}.pptx"
            )
            suffix = 1
            while quarantine.exists():
                quarantine = output_path.with_name(
                    f"{output_path.stem}.gate-failed-{os.getpid()}-{suffix}.pptx"
                )
                suffix += 1
            os.replace(temp_path, quarantine)
            raise ValueError(
                f"Edited content was generated but did not pass CHINT brand compliance; "
                f"the requested output was not replaced. Failed package retained at: {quarantine}. "
                f"共 {len(report['issues'])} 项；校验规则见 scripts/check_deck_compliance.py"
            )

    os.replace(temp_path, output_path)
    return str(output_path)
