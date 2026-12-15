#!/usr/bin/env python3
"""Extracted unit & integration self-test suite for chint-office-suite scripts."""
from __future__ import annotations

import json
import re
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path
from typing import Optional

SKILL_ROOT = Path(__file__).resolve().parent.parent
SCRIPTS_DIR = SKILL_ROOT / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))


def test_extract_doc() -> int:
    import extract_doc

    fitz = extract_doc._import_fitz()
    openpyxl = extract_doc._import_openpyxl()

    for bad_spec in ("5-2", "abc", "0", "-3", "1-"):
        try:
            extract_doc.parse_page_spec(bad_spec)
            raise AssertionError(f"Expected ValueError for --pages '{bad_spec}'")
        except ValueError:
            pass
    assert extract_doc.parse_page_spec("1-3,5") == {1, 2, 3, 5}

    with tempfile.TemporaryDirectory() as tmp:
        td = Path(tmp)
        pdf_p = td / "sample.pdf"
        doc = fitz.open()
        p1 = doc.new_page()
        p1.insert_text((50, 50), "Section 1: Overview specification body exceeding fifty characters here.")
        doc.new_page()  # blank page 2 (<50 chars)
        doc.save(str(pdf_p))
        doc.close()

        res_pdf = extract_doc.extract_document(str(pdf_p), pages_filter=extract_doc.parse_page_spec("1-2"))
        assert res_pdf["schema"] == extract_doc.SCHEMA_ID
        assert res_pdf["total_units"] == 2 and res_pdf["scanned_units"] == 2
        assert res_pdf["low_text_pages"] == [2], res_pdf
        assert res_pdf["units"][0]["location"] == "P1:L1"
        sum_pdf = extract_doc.build_summary(res_pdf)
        assert sum_pdf["text_unit_count"] == 1 and sum_pdf["recommended_page_batches"] == ["1-2"]
        sum_45 = extract_doc.build_summary({"format": "pdf", "total_units": 45, "scanned_units": 45, "units": []})
        assert sum_45["recommended_page_batches"] == ["1-20", "21-40", "41-45"], sum_45

        docx_p = td / "sample.docx"
        with zipfile.ZipFile(str(docx_p), "w") as zf:
            zf.writestr("word/header1.xml", '<w:hdr xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:p><w:r><w:t>DocHeader</w:t></w:r></w:p></w:hdr>')
            zf.writestr(
                "word/document.xml",
                '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:body>'
                '<w:p><w:r><w:t>250</w:t><w:tab/><w:t>A</w:t><w:br/><w:t>415 V</w:t></w:r></w:p>'
                '<w:p><w:r><w:pict><w:txbxContent><w:p><w:r><w:t>InnerTextbox</w:t></w:r></w:p></w:txbxContent></w:pict></w:r></w:p>'
                '</w:body></w:document>',
            )
            zf.writestr("word/footer1.xml", '<w:ftr xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:p><w:r><w:t>DocFooter</w:t></w:r></w:p></w:ftr>')
        res_docx = extract_doc.extract_document(str(docx_p))
        docx_texts = [u["text"] for u in res_docx["units"]]
        assert res_docx["units"][0]["location"] == "header1:P1" and res_docx["units"][-1]["location"] == "footer1:P1", res_docx
        assert "250\tA\n415 V" in docx_texts, docx_texts
        assert docx_texts.count("InnerTextbox") == 1, docx_texts

        xlsx_p = td / "sample.xlsx"
        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = "Specs"
        ws["A1"] = "Parameter A"
        ws["B1"] = "=10*2"  # uncached formula created programmatically
        wb.save(str(xlsx_p))
        wb.close()
        res_xlsx = extract_doc.extract_document(str(xlsx_p))
        assert res_xlsx["units"][0] == {"location": "Specs!A1", "text": "Parameter A"}, res_xlsx
        assert res_xlsx["uncached_formula_cells"] == ["Specs!B1"], res_xlsx

        # Ruled PDF table extraction (--tables-pages)
        tbl_pdf = td / "table_sample.pdf"
        tdoc = fitz.open()
        tp = tdoc.new_page()
        x0, y0, x1, y1, xm, ym = 60, 60, 300, 120, 180, 90
        tp.draw_rect(fitz.Rect(x0, y0, x1, y1), width=1)
        tp.draw_line((xm, y0), (xm, y1), width=1)
        tp.draw_line((x0, ym), (x1, ym), width=1)
        tp.insert_text((70, 80), "Frame")
        tp.insert_text((190, 80), "Icu")
        tp.insert_text((70, 110), "NXA16")
        tp.insert_text((190, 110), "65kA")
        tdoc.save(str(tbl_pdf))
        tdoc.close()
        tbls = extract_doc.extract_pdf_tables(str(tbl_pdf), {1})
        assert len(tbls) == 1 and tbls[0]["rows"] == [["Frame", "Icu"], ["NXA16", "65kA"]], tbls
        md_tbl = extract_doc.format_tables_md(tbls)
        assert "| Frame | Icu |" in md_tbl and "| NXA16 | 65kA |" in md_tbl, md_tbl

    env_info = extract_doc.check_env()
    assert isinstance(env_info.get("python_version"), str) and env_info["python_version"], env_info
    assert set(env_info.get("dependencies", {})) == {"pymupdf", "openpyxl"}, env_info
    assert env_info["ready"] is True, env_info

    print("SELF-TEST PASS: extract_doc.py verified (.pdf + strict --pages + low_text_pages, .docx separators/txbx, .xlsx uncached formulas, --check-env).")
    return 0




def test_brand_office() -> int:
    import openpyxl
    import brand_office

    theme, palette = brand_office.load_brand_theme()
    assert len(palette) == 8 and theme["cyan"] == "50C8FF" and theme["text_dark"] == "191919"

    with tempfile.TemporaryDirectory() as tmp:
        td = Path(tmp)
        docx_out = td / "brand_notice.docx"
        res_d = brand_office.create_branded_docx(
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
        res_x = brand_office.create_branded_xlsx(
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

        notice_with_tbl = td / "launch_notice_with_table.docx"
        res_n1 = brand_office.create_launch_notice_docx(
            {
                "doc_no": "20261202",
                "subject": "关于测试系列万能式断路器产品上市的通知",
                "launch_background": "为响应市场需求，特推出测试系列（200A-1000A）万能式断路器。",
                "product_summary": "本次上市测试系列为壳架补齐，电气寿命最高可达 10000 次，Icu 最高可达 65 kA。",
                "launch_date_line": "相关产品将于2026年12月2日起正式上市，欢迎新老客户采购使用！",
                "sign_off_date": "2026年12月2日",
                "materials_heading": "测试系列核心物料如下：",
                "materials": [
                    {"code": "710000000000001", "desc": "TEST-MF3-AC220/230/240"},
                    ["710000000000002", "TEST-MD4-AC220/230/240"],
                ],
            },
            notice_with_tbl,
        )
        assert res_n1["readback_ok"] and res_n1["has_logo"] and res_n1["has_table"] and res_n1["materials_rows"] == 2
        with zipfile.ZipFile(str(notice_with_tbl), "r") as zf:
            n1_doc = zf.read("word/document.xml").decode("utf-8")
            n1_hdr = zf.read("word/header1.xml").decode("utf-8")
            assert "word/media/image1.png" in zf.namelist()
        assert "文件编号：20261202" in n1_hdr
        assert n1_doc.count("关于测试系列万能式断路器产品上市的通知") == 2
        assert "1E50E6" in n1_doc and "00B0F0" in n1_doc and "正泰拓新体" in n1_doc
        assert "710000000000001" in n1_doc and "710000000000002" in n1_doc

        notice_no_tbl = td / "launch_notice_no_table.docx"
        res_n2 = brand_office.create_launch_notice_docx(
            {
                "doc_no": "20261202",
                "subject": "关于测试系列产品上市的通知",
                "launch_background": "为响应市场需求，特推出测试系列产品。",
                "product_summary": "本次上市测试系列为平台升级，体积更紧凑。",
                "launch_date_line": "相关产品将于2026年12月2日起正式上市，欢迎新老客户采购使用！",
                "sign_off_date": "2026年12月2日",
            },
            notice_no_tbl,
        )
        assert res_n2["readback_ok"] and res_n2["has_logo"] and (not res_n2["has_table"]) and res_n2["materials_rows"] == 0
        with zipfile.ZipFile(str(notice_no_tbl), "r") as zf:
            n2_doc = zf.read("word/document.xml").decode("utf-8")
        assert "<w:tbl" not in n2_doc and "{{" not in n2_doc

    print("brand_office.py --self-test PASSED (docx + xlsx + launch-notice templates verified).")
    return 0

_TEST_RUNNERS = {
    "extract_doc": test_extract_doc,
    "brand_office": test_brand_office,
}


def run_named_self_test(name: str) -> int:
    fn = _TEST_RUNNERS.get(name)
    if fn is None:
        raise ValueError(f"Unknown self-test target: {name}")
    return fn()


def main() -> int:
    for fn in _TEST_RUNNERS.values():
        rc = fn()
        if rc != 0:
            return rc
    return 0


if __name__ == "__main__":
    sys.exit(main())
