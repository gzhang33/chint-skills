#!/usr/bin/env python3
"""CHINT 2026 Brand-Themed Word (.docx) & Excel (.xlsx) Generator.

Reads all colors and typography exclusively from `<SKILL_DIR>/pptx/spec/brand_tokens.json`
(synced to `chint-brand-design/scripts/chint_theme.py`), enforcing zero source overwrites
and automatic read-back verification.
"""
from __future__ import annotations

import argparse
import json
import sys
import tempfile
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path
from typing import Any
from xml.sax.saxutils import escape

SKILL_DIR = Path(__file__).resolve().parent.parent
SPEC_PATH = SKILL_DIR / "pptx" / "spec" / "brand_tokens.json"

_SCRIPTS_DIR = str(Path(__file__).resolve().parent)
if _SCRIPTS_DIR not in sys.path:
    sys.path.insert(0, _SCRIPTS_DIR)

from extract_doc import _ensure_utf8_stdio

W_NS = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
R_NS = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"

_STATUS_KEYWORDS: tuple[tuple[tuple[str, ...], str], ...] = (
    (("失败", "错误", "不通过", "high", "fail", "error", "alert", "告警", "阻断"), "alert"),
    (("待确认", "警告", "注意", "pending", "warn", "warning", "medium", "待核实"), "warning"),
    (("通过", "完成", "正常", "pass", "ok", "success", "aligned", "达标", "一致"), "green"),
    (("进行中", "info", "low", "参考"), "blue"),
)


def _normalize_theme_and_palette(theme: dict[Any, Any], palette: list[Any]) -> tuple[dict[str, str], list[str]]:
    norm_theme = {str(k): str(v).lstrip("#").upper() if not str(k).startswith("font") else str(v) for k, v in theme.items()}
    norm_palette = [str(c).lstrip("#").upper() for c in palette]
    return norm_theme, norm_palette


def load_brand_theme(spec_path: Path = SPEC_PATH) -> tuple[dict[str, str], list[str]]:
    """Load the 2026 CHINT theme table and 8-series palette from spec/brand_tokens.json."""
    pptx_scripts = str(SKILL_DIR / "pptx" / "scripts")
    if pptx_scripts not in sys.path:
        sys.path.insert(0, pptx_scripts)
    import _brand_tokens

    theme, palette = _brand_tokens.load_tokens(spec_path)
    return _normalize_theme_and_palette(theme, palette)


def ensure_safe_output(out_path: Path, overwrite: bool = False) -> Path:
    """Block writes inside <SKILL_DIR> and prevent accidental overwrites."""
    resolved = out_path.expanduser().resolve()
    skill_resolved = SKILL_DIR.resolve()
    if resolved == skill_resolved or skill_resolved in resolved.parents:
        raise ValueError(f"Refusing to write inside <SKILL_DIR>: {resolved}")
    if resolved.exists() and not overwrite:
        raise FileExistsError(f"Output already exists (pass --overwrite or use a versioned filename): {resolved}")
    resolved.parent.mkdir(parents=True, exist_ok=True)
    return resolved


def _read_json_spec(spec_arg: str) -> dict[str, Any]:
    if spec_arg == "-":
        raw = sys.stdin.read()
    else:
        raw = Path(spec_arg).expanduser().read_text(encoding="utf-8")
    obj = json.loads(raw)
    if not isinstance(obj, dict):
        raise ValueError("Input spec must be a JSON object.")
    return obj


def _rpr_xml(theme: dict[str, str], *, size_pt: float, color_key: str = "text_dark", bold: bool = False, italic: bool = False) -> str:
    half_pt = int(round(size_pt * 2))
    font_ea = escape(theme["font"])
    font_lat = escape(theme.get("font_latin", theme["font"]))
    color_hex = escape(theme[color_key])
    parts = [
        f'<w:rFonts w:ascii="{font_lat}" w:hAnsi="{font_lat}" w:eastAsia="{font_ea}" w:cs="{font_ea}"/>',
        f'<w:color w:val="{color_hex}"/>',
        f'<w:sz w:val="{half_pt}"/><w:szCs w:val="{half_pt}"/>',
    ]
    if bold:
        parts.insert(0, "<w:b/><w:bCs/>")
    if italic:
        parts.insert(0, "<w:i/><w:iCs/>")
    return f"<w:rPr>{''.join(parts)}</w:rPr>"


def _p_xml(
    text: str,
    theme: dict[str, str],
    *,
    size_pt: float = 10.5,
    color_key: str = "text_dark",
    bold: bool = False,
    space_before: int = 0,
    space_after: int = 120,
    border_bottom_key: str | None = None,
    left_bar_key: str | None = None,
    shade_key: str | None = None,
    indent_left: int = 0,
) -> str:
    ppr_parts: list[str] = [f'<w:spacing w:before="{space_before}" w:after="{space_after}" w:line="300" w:lineRule="auto"/>']
    if indent_left > 0:
        ppr_parts.append(f'<w:ind w:left="{indent_left}"/>')
    pbdr: list[str] = []
    if border_bottom_key:
        pbdr.append(f'<w:bottom w:val="single" w:sz="12" w:space="6" w:color="{escape(theme[border_bottom_key])}"/>')
    if left_bar_key:
        pbdr.append(f'<w:left w:val="single" w:sz="24" w:space="8" w:color="{escape(theme[left_bar_key])}"/>')
    if pbdr:
        ppr_parts.append(f"<w:pBdr>{''.join(pbdr)}</w:pBdr>")
    if shade_key:
        ppr_parts.append(f'<w:shd w:val="clear" w:color="auto" w:fill="{escape(theme[shade_key])}"/>')
    rpr = _rpr_xml(theme, size_pt=size_pt, color_key=color_key, bold=bold)
    return f'<w:p><w:pPr>{"".join(ppr_parts)}</w:pPr><w:r>{rpr}<w:t xml:space="preserve">{escape(text)}</w:t></w:r></w:p>'


def _table_xml(headers: list[str], rows: list[list[Any]], theme: dict[str, str]) -> str:
    cols = max(len(headers), max((len(r) for r in rows), default=0), 1)
    col_w = max(1200, 9000 // cols)
    border_hex = escape(theme["card_border"])
    tbl_pr = (
        "<w:tblPr>"
        '<w:tblW w:w="9000" w:type="dxa"/>'
        "<w:tblBorders>"
        f'<w:top w:val="single" w:sz="6" w:space="0" w:color="{border_hex}"/>'
        f'<w:bottom w:val="single" w:sz="6" w:space="0" w:color="{border_hex}"/>'
        f'<w:insideH w:val="single" w:sz="4" w:space="0" w:color="{border_hex}"/>'
        f'<w:left w:val="none"/><w:right w:val="none"/>'
        f'<w:insideV w:val="single" w:sz="4" w:space="0" w:color="{border_hex}"/>'
        "</w:tblBorders>"
        "<w:tblCellMar><w:top w:w=\"90\" w:type=\"dxa\"/><w:bottom w:w=\"90\" w:type=\"dxa\"/>"
        "<w:left w:w=\"120\" w:type=\"dxa\"/><w:right w:w=\"120\" w:type=\"dxa\"/></w:tblCellMar>"
        "</w:tblPr>"
    )
    grid_col = f'<w:gridCol w:w="{col_w}"/>'
    grid = f"<w:tblGrid>{grid_col * cols}</w:tblGrid>"

    def _row(cells: list[Any], *, fill_key: str, text_key: str, bold: bool, is_header: bool = False) -> str:
        tr_pr = "<w:trPr><w:tblHeader/></w:trPr>" if is_header else ""
        fill_hex = escape(theme[fill_key])
        cell_xmls = []
        for idx in range(cols):
            val = "" if idx >= len(cells) or cells[idx] is None else str(cells[idx])
            tc_pr = f'<w:tcPr><w:tcW w:w="{col_w}" w:type="dxa"/><w:shd w:val="clear" w:color="auto" w:fill="{fill_hex}"/><w:vAlign w:val="center"/></w:tcPr>'
            p = _p_xml(val, theme, size_pt=10.0, color_key=text_key, bold=bold, space_after=0)
            cell_xmls.append(f"<w:tc>{tc_pr}{p}</w:tc>")
        return f"<w:tr>{tr_pr}{''.join(cell_xmls)}</w:tr>"

    tr_list: list[str] = []
    if headers:
        tr_list.append(_row(headers, fill_key="cyan", text_key="white", bold=True, is_header=True))
    for idx, row in enumerate(rows):
        fill_k = "light_bg" if idx % 2 == 1 else "white"
        tr_list.append(_row(list(row), fill_key=fill_k, text_key="text_dark", bold=False))
    return f"<w:tbl>{tbl_pr}{grid}{''.join(tr_list)}</w:tbl>"


def _styles_xml(theme: dict[str, str]) -> str:
    font_ea = escape(theme["font"])
    font_lat = escape(theme.get("font_latin", theme["font"]))
    text_dark = escape(theme["text_dark"])
    return (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        f'<w:styles xmlns:w="{W_NS}">'
        "<w:docDefaults><w:rPrDefault><w:rPr>"
        f'<w:rFonts w:ascii="{font_lat}" w:hAnsi="{font_lat}" w:eastAsia="{font_ea}" w:cs="{font_ea}"/>'
        f'<w:color w:val="{text_dark}"/><w:sz w:val="21"/><w:szCs w:val="21"/>'
        "</w:rPr></w:rPrDefault></w:docDefaults>"
        '<w:style w:type="paragraph" w:default="1" w:styleId="Normal"><w:name w:val="Normal"/></w:style>'
        "</w:styles>"
    )


def create_branded_docx(spec: dict[str, Any], out_path: Path, *, overwrite: bool = False) -> dict[str, Any]:
    """Generate a CHINT 2026 themed .docx with pure stdlib OOXML and verify via read-back."""
    theme, _ = load_brand_theme()
    target = ensure_safe_output(out_path, overwrite=overwrite)
    body: list[str] = []

    title = str(spec.get("title") or "").strip()
    if title:
        body.append(_p_xml(title, theme, size_pt=18.0, color_key="navy", bold=True, space_after=100, border_bottom_key="blue"))
    subtitle = str(spec.get("subtitle") or "").strip()
    if subtitle:
        body.append(_p_xml(subtitle, theme, size_pt=10.5, color_key="muted", space_after=140))

    meta = spec.get("meta") or []
    if isinstance(meta, list) and meta:
        meta_rows = [[str(m.get("label", "")), str(m.get("value", ""))] for m in meta if isinstance(m, dict)]
        if meta_rows:
            body.append(_table_xml(["项目", "内容"], meta_rows, theme))
            body.append(_p_xml("", theme, size_pt=6.0, space_after=60))

    for sec in spec.get("sections") or []:
        if not isinstance(sec, dict):
            continue
        heading = str(sec.get("heading") or "").strip()
        level = int(sec.get("level") or 1)
        if heading:
            if level <= 1:
                body.append(_p_xml(heading, theme, size_pt=13.5, color_key="navy", bold=True, space_before=160, space_after=80, border_bottom_key="cyan"))
            else:
                body.append(_p_xml(heading, theme, size_pt=11.5, color_key="blue", bold=True, space_before=120, space_after=60))
        for para in sec.get("paragraphs") or []:
            body.append(_p_xml(str(para), theme, size_pt=10.5, color_key="text_dark", space_after=100))
        for item in sec.get("bullets") or []:
            body.append(_p_xml(f"• {item}", theme, size_pt=10.5, color_key="text_soft", space_after=70, indent_left=320))
        callout = sec.get("callout")
        if isinstance(callout, dict) and callout.get("text"):
            tone = str(callout.get("tone") or "info").lower()
            tone_key = tone if tone in {"success", "warning", "alert", "green", "teal", "blue"} else "blue"
            if tone_key == "success":
                tone_key = "green"
            body.append(
                _p_xml(
                    str(callout["text"]),
                    theme,
                    size_pt=10.0,
                    color_key=tone_key,
                    bold=True,
                    space_before=80,
                    space_after=120,
                    left_bar_key=tone_key,
                    shade_key="light_bg",
                    indent_left=180,
                )
            )
        tbl = sec.get("table")
        if isinstance(tbl, dict):
            headers = [str(h) for h in (tbl.get("headers") or [])]
            rows = [list(r) for r in (tbl.get("rows") or [])]
            if headers or rows:
                body.append(_table_xml(headers, rows, theme))
                body.append(_p_xml("", theme, size_pt=6.0, space_after=60))

    if not body:
        body.append(_p_xml("", theme))

    sect_pr = '<w:sectPr><w:pgSz w:w="11906" w:h="16838"/><w:pgMar w:top="1440" w:right="1440" w:bottom="1440" w:left="1440"/></w:sectPr>'
    doc_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        f'<w:document xmlns:w="{W_NS}" xmlns:r="{R_NS}">'
        f"<w:body>{''.join(body)}{sect_pr}</w:body></w:document>"
    )
    content_types = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
        '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
        '<Default Extension="xml" ContentType="application/xml"/>'
        '<Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>'
        '<Override PartName="/word/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.styles+xml"/>'
        "</Types>"
    )
    root_rels = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/>'
        "</Relationships>"
    )
    doc_rels = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/>'
        "</Relationships>"
    )
    with zipfile.ZipFile(str(target), "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("[Content_Types].xml", content_types)
        zf.writestr("_rels/.rels", root_rels)
        zf.writestr("word/_rels/document.xml.rels", doc_rels)
        zf.writestr("word/styles.xml", _styles_xml(theme))
        zf.writestr("word/document.xml", doc_xml)

    # Read-back verification
    with zipfile.ZipFile(str(target), "r") as zf:
        root = ET.fromstring(zf.read("word/document.xml"))
        para_count = len(root.findall(f".//{{{W_NS}}}p"))
        table_count = len(root.findall(f".//{{{W_NS}}}tbl"))
    return {
        "schema": "chint-brand-office/v1",
        "format": "docx",
        "output": str(target),
        "font": theme["font"],
        "accent": theme["cyan"],
        "paragraphs": para_count,
        "tables": table_count,
        "readback_ok": True,
    }


def _match_status_key(val: Any) -> str | None:
    text = str(val or "").strip().lower()
    if not text:
        return None
    for keywords, color_key in _STATUS_KEYWORDS:
        if any(k in text for k in keywords):
            return color_key
    return None


def create_branded_xlsx(spec: dict[str, Any], out_path: Path, *, overwrite: bool = False) -> dict[str, Any]:
    """Generate a new flat CHINT 2026 themed .xlsx workbook and verify via read-back."""
    import openpyxl
    from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
    from openpyxl.utils import get_column_letter

    theme, _ = load_brand_theme()
    target = ensure_safe_output(out_path, overwrite=overwrite)
    wb = openpyxl.Workbook()
    default_ws = wb.active
    sheets_spec = spec.get("sheets") or []
    if not isinstance(sheets_spec, list) or not sheets_spec:
        raise ValueError("Excel spec must contain a non-empty 'sheets' array.")

    thin_side = Side(style="thin", color=theme["card_border"])
    cell_border = Border(left=thin_side, right=thin_side, top=thin_side, bottom=thin_side)
    title_bottom = Border(bottom=Side(style="medium", color=theme["blue"]))
    font_name = theme["font"]

    hdr_fill = PatternFill(start_color=theme["cyan"], end_color=theme["cyan"], fill_type="solid")
    hdr_font = Font(name=font_name, size=11, bold=True, color=theme["white"])
    zebra_fill = PatternFill(start_color=theme["light_bg"], end_color=theme["light_bg"], fill_type="solid")
    white_fill = PatternFill(start_color=theme["white"], end_color=theme["white"], fill_type="solid")
    body_font = Font(name=font_name, size=10, bold=False, color=theme["text_dark"])
    title_font = Font(name=font_name, size=14, bold=True, color=theme["navy"])

    summary_sheets: list[dict[str, Any]] = []
    for s_idx, s_cfg in enumerate(sheets_spec):
        ws = default_ws if s_idx == 0 else wb.create_sheet()
        ws.title = str(s_cfg.get("name") or f"Sheet{s_idx + 1}")[:31]
        ws.views.sheetView[0].showGridLines = True

        headers = [str(h) for h in (s_cfg.get("headers") or [])]
        rows = [list(r) for r in (s_cfg.get("rows") or [])]
        ncols = max(len(headers), max((len(r) for r in rows), default=0), 1)
        status_col = s_cfg.get("status_col")

        cur_row = 1
        title_txt = str(s_cfg.get("title") or "").strip()
        if title_txt:
            ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=ncols)
            tcell = ws.cell(row=1, column=1, value=title_txt)
            tcell.font = title_font
            tcell.alignment = Alignment(horizontal="left", vertical="center")
            for c_i in range(1, ncols + 1):
                ws.cell(row=1, column=c_i).border = title_bottom
            ws.row_dimensions[1].height = 28
            cur_row = 2

        header_row = cur_row
        if headers:
            for c_i in range(ncols):
                cell = ws.cell(row=cur_row, column=c_i + 1, value=headers[c_i] if c_i < len(headers) else "")
                cell.fill = hdr_fill
                cell.font = hdr_font
                cell.border = cell_border
                cell.alignment = Alignment(horizontal="left", vertical="center", wrap_text=True)
            ws.row_dimensions[cur_row].height = 24
            ws.freeze_panes = f"A{cur_row + 1}"
            cur_row += 1

        for r_idx, row in enumerate(rows):
            fill = zebra_fill if r_idx % 2 == 1 else white_fill
            for c_i in range(ncols):
                val = row[c_i] if c_i < len(row) else None
                cell = ws.cell(row=cur_row, column=c_i + 1, value=val)
                cell.fill = fill
                cell.border = cell_border
                cell.alignment = Alignment(horizontal="left", vertical="center", wrap_text=True)
                s_key = _match_status_key(val) if (status_col is not None and c_i == int(status_col)) else None
                cell.font = Font(name=font_name, size=10, bold=True, color=theme[s_key]) if s_key else body_font
            cur_row += 1

        # Auto-fit column widths conservatively
        for c_i in range(1, ncols + 1):
            col_vals = [headers[c_i - 1]] if c_i - 1 < len(headers) else []
            col_vals.extend(str(r[c_i - 1]) for r in rows if c_i - 1 < len(r) and r[c_i - 1] is not None)
            max_len = max((sum(2 if ord(ch) > 127 else 1 for ch in s) for s in col_vals), default=8)
            ws.column_dimensions[get_column_letter(c_i)].width = max(12, min(48, max_len + 4))

        summary_sheets.append({"name": ws.title, "header_row": header_row if headers else None, "rows": len(rows), "cols": ncols})

    wb.save(str(target))
    wb.close()

    # Read-back verification
    ro = openpyxl.load_workbook(str(target), read_only=True, data_only=True)
    verified = [{"name": name, "max_row": ro[name].max_row, "max_column": ro[name].max_column} for name in ro.sheetnames]
    ro.close()
    return {
        "schema": "chint-brand-office/v1",
        "format": "xlsx",
        "output": str(target),
        "font": theme["font"],
        "accent": theme["cyan"],
        "sheets": verified,
        "readback_ok": True,
    }


def run_self_test() -> int:
    import openpyxl

    theme, palette = load_brand_theme()
    assert len(palette) == 8 and theme["cyan"] == "50C8FF" and theme["text_dark"] == "191919"

    with tempfile.TemporaryDirectory() as tmp:
        td = Path(tmp)
        docx_out = td / "brand_notice.docx"
        res_d = create_branded_docx(
            {
                "title": "NXA 昆仑系列资料修订通知",
                "subtitle": "市场部 · 产品发展与管理部",
                "meta": [{"label": "生效状态", "value": "待产品经理确认"}],
                "sections": [
                    {
                        "heading": "一、核查结论",
                        "level": 1,
                        "paragraphs": ["正文采用品牌深黑字色与正泰拓新体。"],
                        "bullets": ["列表项自动对齐缩进"],
                        "callout": {"tone": "warning", "text": "待核实项默认不写入 PDF 批注"},
                        "table": {"headers": ["位置", "原文", "替换为"], "rows": [["P2:L1", "海拨", "海拔"], ["P2:L2", "63~32A", "32~63A"]]},
                    }
                ],
            },
            docx_out,
        )
        assert res_d["readback_ok"] and res_d["tables"] == 2
        with zipfile.ZipFile(str(docx_out), "r") as zf:
            doc_txt = zf.read("word/document.xml").decode("utf-8")
            sty_txt = zf.read("word/styles.xml").decode("utf-8")
        for tok in (theme["font"], theme["font_latin"], theme["cyan"], theme["navy"], theme["light_bg"], theme["text_dark"], theme["warning"]):
            assert tok in doc_txt or tok in sty_txt, f"Missing token {tok} in docx XML"

        xlsx_out = td / "brand_checklist.xlsx"
        res_x = create_branded_xlsx(
            {
                "sheets": [
                    {
                        "name": "核查清单",
                        "title": "正泰产品文档核查台账",
                        "headers": ["编号", "检查项", "状态"],
                        "rows": [["C-01", "封面版本日期", "通过"], ["C-02", "短时耐受 Icw", "待确认"], ["C-03", "分断能力倒挂", "失败"]],
                        "status_col": 2,
                    }
                ]
            },
            xlsx_out,
        )
        assert res_x["readback_ok"] and res_x["sheets"][0]["max_row"] == 5
        wb = openpyxl.load_workbook(str(xlsx_out))
        ws = wb["核查清单"]
        assert ws["A2"].fill.start_color.rgb.endswith(theme["cyan"])
        assert ws["A2"].font.color.rgb.endswith(theme["white"]) and ws["A2"].font.name == theme["font"]
        assert ws["A4"].fill.start_color.rgb.endswith(theme["light_bg"])
        assert ws["C3"].font.color.rgb.endswith(theme["green"])
        assert ws["C4"].font.color.rgb.endswith(theme["warning"])
        assert ws["C5"].font.color.rgb.endswith(theme["alert"])
        wb.close()

    print("brand_office.py --self-test PASSED (docx + xlsx CHINT 2026 theme verified).")
    return 0


def main(argv: list[str] | None = None) -> int:
    _ensure_utf8_stdio()
    ap = argparse.ArgumentParser(description="CHINT 2026 Brand-Themed Word & Excel Generator")
    ap.add_argument("--self-test", action="store_true", help="Run built-in docx/xlsx brand theme self-tests")
    sub = ap.add_subparsers(dest="cmd")

    sub.add_parser("show-theme", help="Print resolved CHINT 2026 theme tokens and chart palette")

    for cmd_name in ("create-docx", "create-xlsx"):
        p = sub.add_parser(cmd_name)
        p.add_argument("--spec", required=True, help="JSON spec file path or '-' for stdin")
        p.add_argument("--output", required=True, help="Output file path (outside <SKILL_DIR>)")
        p.add_argument("--overwrite", action="store_true", help="Allow overwriting an existing output path")

    args = ap.parse_args(argv)
    if args.self_test:
        return run_self_test()
    if args.cmd == "show-theme":
        theme, palette = load_brand_theme()
        print(json.dumps({"schema": "chint-brand-tokens/1", "theme": theme, "chart_palette": palette}, ensure_ascii=False, indent=2))
        return 0
    if args.cmd in ("create-docx", "create-xlsx"):
        spec = _read_json_spec(args.spec)
        res = create_branded_docx(spec, Path(args.output), overwrite=args.overwrite) if args.cmd == "create-docx" else create_branded_xlsx(spec, Path(args.output), overwrite=args.overwrite)
        print(json.dumps(res, ensure_ascii=False, indent=2))
        return 0
    ap.print_help()
    return 2


if __name__ == "__main__":
    sys.exit(main())
