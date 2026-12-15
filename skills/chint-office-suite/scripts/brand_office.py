#!/usr/bin/env python3
"""CHINT 2026 Brand-Themed Word (.docx) & Excel (.xlsx) Generator.

Reads all colors and typography exclusively from `<SKILL_DIR>/spec/brand_tokens.json`
(synced to `chint-brand-design/scripts/chint_theme.py`), enforcing zero source overwrites
and automatic read-back verification.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import xml.etree.ElementTree as ET
import zipfile
from datetime import date
from pathlib import Path
from typing import Any
from xml.sax.saxutils import escape

SKILL_DIR = Path(__file__).resolve().parent.parent
SPEC_PATH = SKILL_DIR / "spec" / "brand_tokens.json"
LAUNCH_NOTICE_TEMPLATE = SKILL_DIR / "assets" / "templates" / "product_launch_notice_template.docx"
# English / overseas PCN layout (CHINT ELECTRIC letterhead + navy Subject block,
# mirrors the customer's reference file "PCN for NXA and NA1 series of ACB")
LAUNCH_NOTICE_TEMPLATE_EN = SKILL_DIR / "assets" / "templates" / "product_launch_notice_template_en.docx"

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
    pptx_scripts = str(SKILL_DIR / "scripts")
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


def _normalize_materials(materials: Any) -> list[tuple[str, str, str]]:
    """Normalize optional material rows into (index, code, description) tuples."""
    if not materials:
        return []
    if not isinstance(materials, list):
        raise ValueError("'materials' must be a list of objects or rows.")
    rows: list[tuple[str, str, str]] = []
    for idx, item in enumerate(materials, start=1):
        if isinstance(item, dict):
            row_idx = str(item.get("index") or idx)
            code = str(item.get("code") or item.get("物料编码") or "").strip()
            desc = str(item.get("desc") or item.get("description") or item.get("物料描述") or "").strip()
        elif isinstance(item, (list, tuple)):
            if len(item) >= 3:
                row_idx, code, desc = str(item[0]).strip(), str(item[1]).strip(), str(item[2]).strip()
            elif len(item) == 2:
                row_idx, code, desc = str(idx), str(item[0]).strip(), str(item[1]).strip()
            else:
                raise ValueError("Each material row must contain [code, desc] or [index, code, desc].")
        else:
            raise ValueError("Unsupported material row entry.")
        rows.append((row_idx, code, desc))
    return rows


def _clone_material_rows(row_template: str, rows: list[tuple[str, str, str]]) -> str:
    """Clone the template <w:tr> for each material item with unique w14:paraId values."""
    rendered: list[str] = []
    for r_num, (row_idx, code, desc) in enumerate(rows, start=1):
        pid_counter = 0

        def _next_pid(_match: re.Match[str]) -> str:
            nonlocal pid_counter
            pid_counter += 1
            return f'w14:paraId="{r_num:04X}{pid_counter:04X}"'

        row_xml = re.sub(r'w14:paraId="[0-9A-Fa-f]{8}"', _next_pid, row_template)
        row_xml = (
            row_xml.replace("{{ROW_INDEX}}", escape(row_idx))
            .replace("{{ROW_CODE}}", escape(code))
            .replace("{{ROW_DESC}}", escape(desc))
        )
        rendered.append(row_xml)
    return "".join(rendered)


def create_launch_notice_docx(spec: dict[str, Any], out_path: Path, *, overwrite: bool = False) -> dict[str, Any]:
    """Generate an official CHINT product launch notice .docx from the faithful template."""
    if not LAUNCH_NOTICE_TEMPLATE.exists():
        raise FileNotFoundError(f"Launch notice template missing: {LAUNCH_NOTICE_TEMPLATE}")
    target = ensure_safe_output(out_path, overwrite=overwrite)

    subject = str(spec.get("subject") or "").strip()
    launch_bg = str(spec.get("launch_background") or "").strip()
    summary = str(spec.get("product_summary") or "").strip()
    date_line = str(spec.get("launch_date_line") or "").strip()
    sign_date = str(spec.get("sign_off_date") or "").strip()
    for req_name, req_val in (
        ("subject", subject),
        ("launch_background", launch_bg),
        ("product_summary", summary),
        ("launch_date_line", date_line),
        ("sign_off_date", sign_date),
    ):
        if not req_val:
            raise ValueError(f"Launch notice spec missing required field: {req_name!r}")

    doc_no = str(spec.get("doc_no") or "").strip() or "".join(re.findall(r"\d+", sign_date)) or "20260101"
    sender = str(spec.get("sender") or "浙江正泰电器股份有限公司市场部").strip()
    replacements = {
        "{{DOC_NO}}": doc_no,
        "{{FOOTER_ORG}}": str(spec.get("footer_org") or "浙江正泰电器股份有限公司 市场部").strip(),
        "{{RECIPIENT}}": str(spec.get("recipient") or "浙江正泰电器股份有限公司各区办、各经销商、各终端客户").strip(),
        "{{SENDER}}": sender,
        "{{SUBJECT}}": subject,
        "{{SALUTATION}}": str(spec.get("salutation") or "尊敬的客户：").strip(),
        "{{BRAND_INTRO}}": str(
            spec.get("brand_intro")
            or "您好！正泰致力于成为全球领先的智慧能源解决方案提供商，一直坚持技术创新，提升客户价值。"
        ).strip(),
        "{{LAUNCH_BACKGROUND}}": launch_bg,
        "{{PRODUCT_SUMMARY}}": summary,
        "{{LAUNCH_DATE_LINE}}": date_line,
        "{{SERVICE_LINE}}": str(
            spec.get("service_line")
            or "如有任何产品问题，请拨打400-817-7777或登录正泰客户服务微信小程序【人工在线客服】。客户服务团队竭诚为您服务，感谢您对正泰的信任与支持!"
        ).strip(),
        "{{SIGN_OFF_ORG}}": str(spec.get("sign_off_org") or sender).strip(),
        "{{SIGN_OFF_DATE}}": sign_date,
    }
    materials = _normalize_materials(spec.get("materials"))
    materials_heading = str(spec.get("materials_heading") or "核心物料如下：").strip()

    with zipfile.ZipFile(str(LAUNCH_NOTICE_TEMPLATE), "r") as zin:
        entries = {name: zin.read(name) for name in zin.namelist()}

    hdr = entries["word/header1.xml"].decode("utf-8")
    ftr = entries["word/footer1.xml"].decode("utf-8")
    doc = entries["word/document.xml"].decode("utf-8")

    if materials:
        tr_m = re.search(r"<w:tr\b(?:(?!</w:tr>).)*?\{\{ROW_INDEX\}\}.*?</w:tr>", doc, re.DOTALL)
        if not tr_m:
            raise ValueError("Template material row marker missing from document.xml")
        cloned_rows = _clone_material_rows(tr_m.group(0), materials)
        doc = doc[:tr_m.start()] + cloned_rows + doc[tr_m.end():]
        replacements["{{MATERIALS_HEADING}}"] = materials_heading
    else:
        opt_m = re.search(
            r"(</w:p>)(?:<w:p\b[^>]*>(?:(?!</w:p>).)*?</w:p>){2}<w:p\b[^>]*>(?:(?!</w:p>).)*?\{\{MATERIALS_HEADING\}\}.*?</w:tbl>",
            doc,
            re.DOTALL,
        )
        if not opt_m:
            raise ValueError("Optional materials block pattern not found in template document.xml")
        doc = doc[:opt_m.start()] + opt_m.group(1) + doc[opt_m.end():]

    for placeholder, value in replacements.items():
        esc = escape(value)
        hdr = hdr.replace(placeholder, esc)
        ftr = ftr.replace(placeholder, esc)
        doc = doc.replace(placeholder, esc)

    entries["word/header1.xml"] = hdr.encode("utf-8")
    entries["word/footer1.xml"] = ftr.encode("utf-8")
    entries["word/document.xml"] = doc.encode("utf-8")

    with zipfile.ZipFile(str(target), "w", compression=zipfile.ZIP_DEFLATED) as zout:
        for name, data in entries.items():
            zout.writestr(name, data)

    # Read-back verification
    with zipfile.ZipFile(str(target), "r") as zf:
        names = set(zf.namelist())
        has_logo = "word/media/image1.png" in names
        for part in ("word/header1.xml", "word/footer1.xml", "word/document.xml"):
            xml_txt = zf.read(part).decode("utf-8")
            assert "{{" not in xml_txt, f"Unresolved placeholder in {part}"
            ET.fromstring(xml_txt.encode("utf-8"))
        doc_root = ET.fromstring(zf.read("word/document.xml"))
        has_table = len(doc_root.findall(f".//{{{W_NS}}}tbl")) > 0

    return {
        "schema": "chint-brand-office/v1",
        "format": "docx",
        "template": "product_launch_notice_template",
        "output": str(target),
        "has_logo": has_logo,
        "has_table": has_table,
        "materials_rows": len(materials),
        "readback_ok": True,
    }


def _keep_spacing(val: Any, default: str) -> str:
    """Keep the caller's leading/trailing spaces (they glue text to a bold run), drop newlines."""
    if val is None or str(val) == "":
        return default
    return str(val).replace("\n", " ")


def _en_inline(value: Any) -> str:
    """Escape text for a <w:t>; turn line breaks into <w:br/> keeping the run's rPr."""
    return escape(str(value if value is not None else "")).replace(
        "\n", '</w:t><w:br/><w:t xml:space="preserve">'
    )


_EN_MONTHS = (
    "January", "February", "March", "April", "May", "June",
    "July", "August", "September", "October", "November", "December",
)


def _en_format_date(value: Any) -> str:
    """Render 2026年12月15日 / 2026-12-15 / 2026/12/15 as 'December 15, 2026'.

    Text that is already an English-style date (no parseable Y-M-D triple) is returned
    unchanged so callers can pass an explicit display string.
    """
    s = str(value or "").strip()
    if not s:
        return ""
    m = re.fullmatch(r"(\d{4})(\d{2})(\d{2})", s) or re.search(
        r"(\d{4})\D+(\d{1,2})\D+(\d{1,2})", s
    )
    if not m:
        return s
    year, month, day = (int(g) for g in m.groups())
    if not 1 <= month <= 12 or not 1 <= day <= 31:
        return s
    return f"{_EN_MONTHS[month - 1]} {day}, {year}"


_EN_DEPARTMENT = "Product Development & Management Department"
_EN_COMPANY = "Zhejiang CHINT Electrics Co., Ltd."


def _en_expand_subject_acb(subject: str) -> str:
    """Expand the first plural ACB abbreviation in an email/PCN subject."""
    s = str(subject or "").strip()
    if re.search(r"Air Circuit Breakers?\s*\(", s, flags=re.IGNORECASE):
        return s
    return re.sub(r"\bACBs\b", "Air Circuit Breakers (ACBs)", s)


def _en_short_footer_org(value: Any) -> str:
    """Footer keeps only the legal company name; department belongs to From/sign-off."""
    s = str(value or "").strip()
    if not s:
        return _EN_COMPANY

    dept = re.escape(_EN_DEPARTMENT)
    # Department-first legacy default:
    # "Product Development & Management Department of Zhejiang CHINT ..."
    m = re.fullmatch(rf"{dept}\s+of\s+(.+)", s, flags=re.IGNORECASE)
    if m:
        company = m.group(1).strip(" \t,|-")
        if company:
            return company

    # Company-first sender/sign-off string:
    # "Zhejiang CHINT ... Product Development & Management Department"
    m = re.fullmatch(rf"(.+?)(?:\s*[,\-|]\s*|\s+){dept}", s, flags=re.IGNORECASE)
    if m:
        company = m.group(1).strip(" \t,|-")
        if company:
            return company

    return s


# Character budgets measured at the template's fixed widths (Arial). Exceeding them makes
# a grey tab grow into a thick block or the navy Subject box push body text down.
_EN_BUDGETS = {
    "recipient": (95, "To line wraps to 2 lines and the grey tab grows"),
    "sender": (95, "From line wraps to 2 lines and the grey tab grows"),
    "footer_org": (90, "footer wraps to 2 lines"),
    "subject": (112, "Subject exceeds ~2 lines at 14pt; drop to 12pt or shorten"),
    "series_value": (240, "series paragraph becomes very long; consider a mapping table"),
}


def _en_capacity_warnings(replacements: dict[str, str], rows: list) -> list[str]:
    warnings: list[str] = []
    for key, (limit, effect) in _EN_BUDGETS.items():
        n = len(replacements.get("{{" + key.upper() + "}}", ""))
        if n > limit:
            warnings.append(f"{key}: {n} chars > {limit} — {effect}")
    for i, row in enumerate(rows, start=1):
        if not isinstance(row, dict):
            continue
        model = str(row.get("model") or "")
        if model.count("\n") >= 4 or len(model) > 160:
            warnings.append(f"row {i} model cell is very tall ({len(model)} chars); it may not fit 4 rows/page")
        for img_key in ("before_image", "after_image"):
            img = row.get(img_key)
            if img and not Path(str(img)).exists():
                warnings.append(f"row {i} {img_key} not found: {img}")
    return warnings


def _en_embed_images(target: Path, rows: list) -> int:
    """Embed local before/after photos into attachment cells and harden row geometry.

    Runs after raw-XML templating via python-docx so image parts/relationships are managed
    by the library (hand-rolled drawing XML was the source of earlier Word repair prompts).
    """
    import docx
    from docx.shared import Cm, Pt
    from docx.enum.text import WD_ALIGN_PARAGRAPH
    from docx.enum.table import WD_ALIGN_VERTICAL
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn

    max_w = {3: 5.42, 4: 3.82}
    max_h = 3.2
    embedded = 0
    d = docx.Document(str(target))
    tbl = next((t for t in d.tables if t.rows[0].cells[1].text.strip() == "Product Series"), None)
    if tbl is None:
        return 0

    def image_size(path: str) -> tuple[int, int]:
        try:
            from PIL import Image
            with Image.open(path) as im:
                return im.size
        except Exception:
            return (4, 3)

    for i, row in enumerate(rows, start=1):
        if i >= len(tbl.rows) or not isinstance(row, dict):
            continue
        tr = tbl.rows[i]
        trPr = tr._tr.get_or_add_trPr()
        if trPr.find(qn("w:cantSplit")) is None:
            trPr.append(OxmlElement("w:cantSplit"))
        for ci, key in ((3, "before_image"), (4, "after_image")):
            img = row.get(key)
            if not img or not Path(str(img)).exists():
                continue
            w_px, h_px = image_size(str(img))
            # source px -> cm at 96dpi, then fit the cell box preserving aspect ratio
            w_cm = w_px / 96 * 2.54
            h_cm = h_px / 96 * 2.54
            sc = min(max_w[ci] / w_cm, max_h / h_cm)
            cell = tr.cells[ci]
            cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
            p = cell.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            pf = p.paragraph_format
            pf.space_before = Pt(4)
            pf.space_after = Pt(4)
            pf.line_spacing = 1.0
            p.add_run().add_picture(str(img), width=Cm(w_cm * sc), height=Cm(h_cm * sc))
            embedded += 1

    # docPr ids must be unique across body/header/footer (duplicates trigger Word repair).
    WP = "{http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing}"

    def renumber(root, start=1):
        n = start
        for e in root.iter(WP + "docPr"):
            e.set("id", str(n))
            n += 1
        return n

    n = renumber(d.element)
    for sec in d.sections:
        for hf in (sec.header, sec.footer):
            n = renumber(hf.part.element, n)
    d.save(str(target))
    return embedded


def create_launch_notice_docx_en(spec: dict[str, Any], out_path: Path, *, overwrite: bool = False) -> dict[str, Any]:
    """Generate the ENGLISH / overseas PCN notice (CHINT ELECTRIC layout).

    Mirrors the customer's reference sheet: letterhead + File No., grey To/From tabs,
    navy Subject block, six body paragraphs, 5-column "Before / After" attachment table.
    Rows may carry local ``before_image`` / ``after_image`` paths to embed photos.
    """
    if not LAUNCH_NOTICE_TEMPLATE_EN.exists():
        raise FileNotFoundError(f"English launch notice template missing: {LAUNCH_NOTICE_TEMPLATE_EN}")
    target = ensure_safe_output(out_path, overwrite=overwrite)

    sign_date = str(spec.get("sign_off_date") or "").strip()
    subject = _en_expand_subject_acb(str(spec.get("subject") or "").strip())
    if not subject:
        raise ValueError("Launch notice (en) spec missing required field: 'subject'")

    # File No. = issue date as 8 digits; default to today when neither doc_no nor date given.
    today_iso = date.today().strftime("%Y%m%d")
    doc_no = (
        str(spec.get("doc_no") or "").strip()
        or "".join(re.findall(r"\d+", sign_date))
        or today_iso
    )
    sender = str(spec.get("sender") or "Zhejiang CHINT Electrics Co., Ltd. Product Development & Management Department").strip()
    # End-of-page-1 sign-off: department sender + human-readable issue date.
    sign_org = str(spec.get("sign_off_org") or sender).strip()
    sign_date_en = (
        str(spec.get("sign_off_date_en") or "").strip()
        or _en_format_date(sign_date)
        or _en_format_date(today_iso)
    )
    footer_org = _en_short_footer_org(spec.get("footer_org") or sender)

    replacements = {
        "{{DOC_NO}}": doc_no,
        "{{RECIPIENT}}": str(spec.get("recipient") or "All offices, distributors and customers").strip(),
        "{{SENDER}}": sender,
        "{{SIGN_OFF_ORG}}": sign_org,
        "{{SIGN_OFF_DATE}}": sign_date_en,
        "{{SUBJECT}}": subject,
        "{{SALUTATION}}": str(spec.get("salutation") or "Dear All:").strip(),
        "{{BRAND_INTRO}}": str(
            spec.get("brand_intro")
            or "CHINT is committed to becoming a globally leading provider of smart energy solutions, "
               "consistently adhering to technological innovation and enhancing customer value."
        ).strip(),
        "{{CHANGE_BACKGROUND}}": str(spec.get("change_background") or "").strip(),
        "{{SERIES_VALUE}}": str(spec.get("series_value") or "").strip(),
        "{{EFFECTIVE_PREFIX}}": _keep_spacing(
            spec.get("effective_prefix"), "The above change will be officially effective on "
        ),
        "{{EFFECTIVE_DATE}}": str(spec.get("effective_date") or "").strip(),
        "{{EFFECTIVE_SUFFIX}}": str(spec.get("effective_suffix") or "").strip(),
        "{{SERVICE_LINE}}": str(
            spec.get("service_line")
            or "For any product inquiries, please contact our Customer Service Center at 400-817-7777."
        ).strip(),
        "{{ATTACHMENT_TITLE}}": str(
            spec.get("attachment_title") or "Attachment: Comparison Before and After Improvement"
        ).strip(),
        "{{FOOTER_ORG}}": footer_org,
    }

    rows = spec.get("rows") or []
    if not isinstance(rows, list):
        raise ValueError("Launch notice (en) 'rows' must be a list")

    warnings = _en_capacity_warnings(replacements, rows)
    if not replacements["{{EFFECTIVE_DATE}}"]:
        warnings.append("effective_date is empty; the sentence will read 'effective on .'")

    with zipfile.ZipFile(str(LAUNCH_NOTICE_TEMPLATE_EN), "r") as zin:
        entries = {name: zin.read(name) for name in zin.namelist()}

    doc = entries["word/document.xml"].decode("utf-8")

    # Drop whole optional paragraphs when their value is empty, otherwise the letter keeps
    # visible blank 1.5-spaced lines (no change background / no affected series).
    for marker, value in (
        ("{{CHANGE_BACKGROUND}}", replacements["{{CHANGE_BACKGROUND}}"]),
        ("{{SERIES_VALUE}}", replacements["{{SERIES_VALUE}}"]),
        ("{{SIGN_OFF_ORG}}", replacements["{{SIGN_OFF_ORG}}"]),
        ("{{SIGN_OFF_DATE}}", replacements["{{SIGN_OFF_DATE}}"]),
    ):
        if not value:
            doc = re.sub(
                r"<w:p\b(?:(?!</w:p>).)*?" + re.escape(marker) + r".*?</w:p>",
                "", doc, flags=re.DOTALL,
            )

    tr_m = re.search(r"<w:tr\b(?:(?!</w:tr>).)*?\{\{ROW_NO\}\}.*?</w:tr>", doc, re.DOTALL)
    if not tr_m:
        raise ValueError("English template attachment row marker missing from document.xml")

    blank_cells = {"{{ROW_NO}}": "", "{{ROW_MODEL}}": "", "{{ROW_ITEM}}": "",
                   "{{ROW_BEFORE}}": "", "{{ROW_AFTER}}": ""}

    def _tidy_body_row(tr: str) -> str:
        """Green-field rows are text-only: shrink the photo-height row and left-align prose cells.

        Photos pasted in later re-grow the row because hRule becomes 'atLeast'.
        """
        tr = re.sub(r'<w:trHeight[^/]*/>',
                    '<w:trHeight w:val="567" w:hRule="atLeast"/>', tr, count=1)
        parts = re.split(r"(<w:tc>.*?</w:tc>)", tr, flags=re.DOTALL)
        for i, part in enumerate(parts):
            if not part.startswith("<w:tc>"):
                continue
            tc_index = sum(1 for q in parts[: i + 1] if q.startswith("<w:tc>")) - 1
            if tc_index in (1, 2):  # Product Series / Changed Items read as prose
                part = part.replace('<w:jc w:val="center"/>', '<w:jc w:val="left"/>')
                parts[i] = part
        return "".join(parts)
    cloned = []
    for idx, row in enumerate(rows, start=1):
        if not isinstance(row, dict):
            raise ValueError("each attachment row must be an object")
        tr = tr_m.group(0)
        vals = {
            "{{ROW_NO}}": str(row.get("no") or idx),
            "{{ROW_MODEL}}": str(row.get("model") or ""),
            "{{ROW_ITEM}}": str(row.get("item") or ""),
            "{{ROW_BEFORE}}": str(row.get("before") or ""),
            "{{ROW_AFTER}}": str(row.get("after") or ""),
        }
        for placeholder, value in vals.items():
            # keep the cell's Arial/size rPr: soft line breaks become <w:br/>, never new runs
            tr = tr.replace(placeholder, _en_inline(value))
        cloned.append(_tidy_body_row(tr))
    if not cloned:
        tr = tr_m.group(0)
        for placeholder, value in blank_cells.items():
            tr = tr.replace(placeholder, value)
        cloned = [_tidy_body_row(tr)]
    doc = doc[: tr_m.start()] + "".join(cloned) + doc[tr_m.end():]

    header = entries["word/header1.xml"].decode("utf-8")
    footer = entries["word/footer1.xml"].decode("utf-8")
    for placeholder, value in replacements.items():
        rendered = _en_inline(value)
        doc = doc.replace(placeholder, rendered)
        header = header.replace(placeholder, rendered)
        footer = footer.replace(placeholder, rendered)

    # Word drops leading/trailing spaces inside <w:t> unless xml:space="preserve" is set,
    # which silently glues "effective on" to the bold date run.
    doc = re.sub(r'<w:t( xml:space="preserve")?>(\s+|[^<]*?\s+)</w:t>',
                 lambda m: '<w:t xml:space="preserve">' + m.group(2) + "</w:t>", doc)

    entries["word/document.xml"] = doc.encode("utf-8")
    entries["word/header1.xml"] = header.encode("utf-8")
    entries["word/footer1.xml"] = footer.encode("utf-8")

    with zipfile.ZipFile(str(target), "w", compression=zipfile.ZIP_DEFLATED) as zout:
        for name, data in entries.items():
            zout.writestr(name, data)

    with zipfile.ZipFile(str(target), "r") as zf:
        names = set(zf.namelist())
        for part in ("word/document.xml", "word/header1.xml", "word/footer1.xml"):
            assert part in names, f"missing {part}"
            xml_txt = zf.read(part).decode("utf-8")
            assert "{{" not in xml_txt, f"Unresolved placeholder in {part}"
            ET.fromstring(xml_txt.encode("utf-8"))
        doc_root = ET.fromstring(zf.read("word/document.xml"))
        tables = doc_root.findall(f".//{{{W_NS}}}tbl")

    images_embedded = 0
    image_rows = [r for r in rows if isinstance(r, dict) and (r.get("before_image") or r.get("after_image"))]
    if image_rows:
        images_embedded = _en_embed_images(target, rows)
        # re-validate after the python-docx save
        with zipfile.ZipFile(str(target), "r") as zf:
            final_names = zf.namelist()
            assert len(final_names) == len(set(final_names)), "duplicate zip entries after image embed"
            for part in ("word/document.xml", "word/header1.xml", "word/footer1.xml"):
                ET.fromstring(zf.read(part))
            media = [n for n in final_names if n.startswith("word/media/")]
    else:
        media = [n for n in names if n.startswith("word/media/")]

    return {
        "schema": "chint-brand-office/v1",
        "format": "docx",
        "lang": "en",
        "template": "product_launch_notice_template_en",
        "output": str(target),
        "has_logo": bool(media),
        "media_files": len(media),
        "tables": len(tables),
        "attachment_rows": len(rows),
        "images_embedded": images_embedded,
        "warnings": warnings,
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
    tests_dir = str(Path(__file__).resolve().parent.parent / "tests")
    if tests_dir not in sys.path:
        sys.path.insert(0, tests_dir)
    import test_office_suite
    return test_office_suite.run_named_self_test("brand_office")


def main(argv: list[str] | None = None) -> int:
    _ensure_utf8_stdio()
    ap = argparse.ArgumentParser(description="CHINT 2026 Brand-Themed Word & Excel Generator")
    ap.add_argument("--self-test", action="store_true", help="Run built-in docx/xlsx brand theme self-tests")
    sub = ap.add_subparsers(dest="cmd")

    sub.add_parser("show-theme", help="Print resolved CHINT 2026 theme tokens and chart palette")

    for cmd_name in ("create-docx", "create-xlsx", "create-launch-notice"):
        p = sub.add_parser(cmd_name)
        p.add_argument("--spec", required=True, help="JSON spec file path or '-' for stdin")
        p.add_argument("--output", required=True, help="Output file path (outside <SKILL_DIR>)")
        p.add_argument("--overwrite", action="store_true", help="Allow overwriting an existing output path")
        if cmd_name == "create-launch-notice":
            p.add_argument("--lang", choices=("cn", "en"), default="cn",
                           help="cn = domestic notice (红蓝 VI), en = overseas PCN (CHINT ELECTRIC layout)")

    args = ap.parse_args(argv)
    if args.self_test:
        return run_self_test()
    if args.cmd == "show-theme":
        theme, palette = load_brand_theme()
        print(json.dumps({"schema": "chint-brand-tokens/1", "theme": theme, "chart_palette": palette}, ensure_ascii=False, indent=2))
        return 0
    if args.cmd in ("create-docx", "create-xlsx", "create-launch-notice"):
        spec = _read_json_spec(args.spec)
        if args.cmd == "create-docx":
            res = create_branded_docx(spec, Path(args.output), overwrite=args.overwrite)
        elif args.cmd == "create-xlsx":
            res = create_branded_xlsx(spec, Path(args.output), overwrite=args.overwrite)
        elif getattr(args, "lang", "cn") == "en":
            res = create_launch_notice_docx_en(spec, Path(args.output), overwrite=args.overwrite)
        else:
            res = create_launch_notice_docx(spec, Path(args.output), overwrite=args.overwrite)
        print(json.dumps(res, ensure_ascii=False, indent=2))
        return 0
    ap.print_help()
    return 2


if __name__ == "__main__":
    sys.exit(main())
