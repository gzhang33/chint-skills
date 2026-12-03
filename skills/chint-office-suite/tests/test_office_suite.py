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


def test_annotate_pdf() -> int:
    import annotate_pdf

    fitz = annotate_pdf._import_fitz()

    with tempfile.TemporaryDirectory() as tmp:
        td = Path(tmp)
        src, dst = td / "orig.pdf", td / "orig_annotated.pdf"
        d = fitz.open()
        p = d.new_page()
        pre = p.add_rect_annot(fitz.Rect(20, 20, 60, 40))
        pre.set_info(title="Legacy Reviewer", content="Pre-existing square")
        pre.update()
        p.insert_text((72, 100), "Column MN Omni autumn")
        p.insert_text((72, 125), "Rating 250A and 1250A")
        p.insert_text((72, 150), "Split line")
        p.insert_text((72, 165), "phrase; Split line")
        p.insert_text((72, 180), "phrase")
        p.insert_text((72, 210), "Frame 1000A, 1600A and 2000A")
        p2 = d.new_page()
        p2.set_rotation(90)
        p2.insert_text((72, 100), "Rotated Heading")
        d.save(str(src))
        d.close()

        items = [
            {"page": 1, "search": "MN", "rect": [0.10, 0.50, 0.30, 0.55], "match_mode": "all", "comment": "Replace standalone code"},
            {"page": 1, "search": "250A", "match_mode": "all", "comment": "Exact token spacing"},
            {"page": 1, "search": "Split line phrase", "match_mode": "all", "comment": "Wrapped phrase"},
            {"page": 1, "searches": ["1000A", "1600A", "2000A"], "match_mode": "merged", "comment": "Merged spacing (3 items)"},
            {"page": 1, "rect": [0.10, 0.60, 0.40, 0.70], "comment": "Single ratio area box"},
            {"page": 1, "rects": [[72, 480, 180, 505], [200, 480, 300, 505]], "rect_unit": "pt", "comment": "Multi pt area boxes"},
            {"page": 1, "search": "OUTLINED_CURVE", "rect": [0.10, 0.72, 0.40, 0.78], "comment": "Area fallback over sticky"},
            {"page": 1, "search": "UNMATCHED_TOKEN", "comment": "Fallback sticky note"},
            {"page": 2, "search": "Rotated Heading", "match_mode": "first", "comment": "Rotated page check"},
            {"page": 2, "rect": [0.20, 0.30, 0.50, 0.45], "comment": "Rotated area box"},
        ]
        summary = annotate_pdf.annotate_pdf(src, items, dst, default_author="Office Reviewer")
        assert summary["matched_items"] == 9 and summary["sticky_fallback_count"] == 1, summary
        assert summary["text_matched_items"] == 5 and summary["area_matched_items"] == 4, summary
        assert summary["highlight_annotations"] == 6 and summary["highlighted_rects"] == 10, summary
        assert summary["area_annotations"] == 5, summary
        with fitz.open(str(src)) as sdoc, fitz.open(str(dst)) as ddoc:
            assert len(list(sdoc[0].annots())) == 1, "Original PDF was modified!"
            p1_ann = [(a.type[1], len(a.vertices or []), a.colors.get("stroke"), a.info.get("title"), a.info.get("content"), a.opacity) for a in ddoc[0].annots()]
            assert len(p1_ann) == 11, f"Expected 1 legacy + 10 new annots on P1, got {len(p1_ann)}: {p1_ann}"
            assert p1_ann[0][3] == "Legacy Reviewer", p1_ann[0]
            assert p1_ann[1][0] == "Highlight" and p1_ann[1][1] == 4, f"MN must prefer Highlight over rect: {p1_ann[1]}"
            assert p1_ann[2][0] == "Highlight" and p1_ann[2][1] == 4, f"250A must not match 1250A: {p1_ann[2]}"
            assert p1_ann[3][1] == 8 and p1_ann[4][1] == 8, f"Wrapped phrase must emit 2 2-quad highlights: {p1_ann[3:5]}"
            assert p1_ann[5][1] == 12, p1_ann[5]
            assert p1_ann[6][0] == "Square" and abs(p1_ann[6][5] - annotate_pdf.AREA_OPACITY) < 0.05, p1_ann[6]
            assert p1_ann[7][0] == "Square" and p1_ann[8][0] == "Square", p1_ann[7:9]
            assert p1_ann[9][0] == "Square" and p1_ann[9][4] == "Area fallback over sticky", p1_ann[9]
            assert p1_ann[10][0] == "Text" and "[UNMATCHED_TOKEN]" in (p1_ann[10][4] or ""), p1_ann[10]
            p2_ann = [a.type[1] for a in ddoc[1].annots()]
            assert p2_ann == ["Highlight", "Square"], f"Rotated page unexpected annots: {p2_ann}"
        try:
            annotate_pdf.annotate_pdf(src, [{"page": 1, "rect": [0.6, 0.2, 0.3, 0.4], "comment": "bad"}], dst)
            raise AssertionError("Invalid rect should have raised ValueError")
        except ValueError:
            pass
    print("SELF-TEST PASS: annotate_pdf.py verified (word-boundary/case guard, wrapped multi-line, area rect boxes, legacy preserved, rotated page, sticky margin).")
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


def test_spellcheck_layer() -> int:
    import spellcheck_layer

    probe = spellcheck_layer.probe_spellcheck_backends()
    assert "zh" in probe and "en" in probe, probe

    masked, spans = spellcheck_layer.mask_protected_spans(
        "型号 NXA16N16-MF3，料号 710316000090001，Icu=65kA，依据 GB/T 14048.2—2020，详见 https://chint.com/docs"
    )
    for token in ("NXA16N16-MF3", "710316000090001", "Icu", "GB/T 14048.2—2020", "https://chint.com/docs"):
        assert token not in masked, (token, masked)
    assert spans, "Expected protected spans"

    rules_path = SKILL_ROOT / "references" / "zh_typo_rules.json"
    wl = json.loads(rules_path.read_text(encoding="utf-8"))["spellcheck_whitelist"]

    def _mock_zh(seg: str) -> list[tuple[str, str]]:
        out: list[tuple[str, str]] = []
        if "零飞弧" in seg:
            out.append(("零飞弧", "零飞狐"))
        if "今田" in seg:
            out.append(("今田", "今天"))
        if "海拨" in seg:
            out.append(("海拨", "海拔"))
        return out

    def _mock_en(word: str) -> Optional[str]:
        return {"documnt": "document", "withdrawable": "withdraw", "escutcheon": "escutcheons"}.get(word.lower())

    units = [
        ("P1:L1", "正泰 NXA16N16-MF3 具备零飞弧特性，海拨高度正常，今田交付。"),
        ("P2:L1", "Check this documnt for withdrawable escutcheon ACB and URL https://example.com/typo."),
    ]
    existing = [{"location": "P1:L1", "match": "海拨"}]
    hits, meta = spellcheck_layer.run_spellcheck_layer(
        units,
        mode="zh",
        spellcheck_opt="both",
        whitelist=wl,
        existing_findings=existing,
        zh_checker=_mock_zh,
        en_checker=_mock_en,
    )
    assert meta["status"] == "ok" and set(meta["backends"]) == {"zh", "en"}, meta
    matched = {(h["category"], h["match"]) for h in hits}
    assert matched == {("SPELLCHECK_ZH", "今田"), ("SPELLCHECK_EN", "documnt")}, matched
    assert all(h["severity"] == "MEDIUM" for h in hits), hits

    off_hits, off_meta = spellcheck_layer.run_spellcheck_layer(units, mode="zh", spellcheck_opt="off")
    assert not off_hits and off_meta["status"] == "off", (off_hits, off_meta)

    print("SELF-TEST PASS: spellcheck_layer passed protected-span masking, CHINT whitelist suppression, Layer 1 dedup, and status reporting.")
    return 0


def test_audit_catalog() -> int:
    import openpyxl
    import audit_catalog as ac

    # 1. Standalone SSOT sanity check
    ssot_live, ssot_src, _ = ac.load_translation_ssot()
    assert ssot_src == "builtin-standalone"
    for key in ("BLACKLIST_COMMON", "BLACKLIST_ACB", "BLACKLIST_MCCB", "STD_CONCEPT_ZH", "ED5_GUARD_TAGS", "ED5_CLAUSE_RE"):
        assert key in ssot_live and ssot_live[key], f"Missing SSOT key: {key}"
    for empty_key in ("COMPETITOR_RULES_COMMON", "COMPETITOR_RULES_ACB", "STD_STATUTORY_ZH"):
        assert empty_key in ssot_live and ssot_live[empty_key] == [], f"Expected empty SSOT key: {empty_key}"
    assert "60947-2:2024" not in ssot_live["ED5_GUARD_TAGS"] and "60947-2:20" not in ssot_live["ED5_GUARD_TAGS"]

    # 2. Pure solo-mode test on synthetic PDF & DOCX
    fitz = ac._import_fitz()
    ssot_solo, solo_src, solo_path = ac.load_translation_ssot()
    assert solo_src == "builtin-standalone" and solo_path is None

    with tempfile.TemporaryDirectory() as td:
        tdir = Path(td)
        pdf_p = tdir / "solo_sample.pdf"
        doc = fitz.open()
        doc.new_page()  # P1 visual-only (<50 chars)
        p2 = doc.new_page()
        p2.insert_text((50, 60), "Ui(kV) 1000, Uimp(V) 8, 50KA, 2000m.")
        p2.insert_text((50, 90), "Earch current transformer, motor hand, Closed electromagnet (XF), Shunt Trip (MX).")
        doc.save(str(pdf_p))
        doc.close()

        loaded_pdf = ac.load_units(str(pdf_p))
        assert loaded_pdf["office_engine"] == "local:chint-office-suite"
        assert loaded_pdf["low_text_pages"] == [1], loaded_pdf
        res_solo_en = ac.scan_units(loaded_pdf["units"], profile="L1", mode="en", dept="acb", ssot=ssot_solo)
        matches_en = {f["match"] for f in res_solo_en}
        assert {"Ui(kV)", "Uimp(V)", "Earch current transformer"} <= matches_en, matches_en
        assert not any(m in matches_en for m in ("50KA", "2000m")), matches_en
        assert not ({"Closed electromagnet", "Shunt Trip", "XF", "MX"} & matches_en), matches_en
        res_mccb_en = ac.scan_units([("P2:L1", "NXM motor hand.")], profile="L1", mode="en", dept="mccb", ssot=ssot_solo)
        assert any(f["match"] == "motor hand" for f in res_mccb_en), res_mccb_en
        res_l2_en = ac.scan_units(loaded_pdf["units"], profile="L2", mode="en", dept="acb", ssot=ssot_solo)
        assert not ({"Closed electromagnet", "Shunt Trip", "XF", "MX"} & {f["match"] for f in res_l2_en}), res_l2_en

        ann_payload = ac.build_annotate_payload(res_solo_en)
        out_pdf = tdir / "solo_sample_annotated.pdf"
        ann_sum = ac.write_annotated_pdf(pdf_p, ann_payload["annotations"], out_pdf)
        assert ann_sum["office_engine"] == "local:chint-office-suite" and ann_sum["matched_items"] >= 2, ann_sum
        with fitz.open(str(pdf_p)) as sdoc, fitz.open(str(out_pdf)) as ddoc:
            assert len(list(sdoc[1].annots())) == 0, "Source PDF must remain untouched!"
            assert len(list(ddoc[1].annots())) >= 2, "Output PDF missing highlight annotations!"

        wb_pdf = tdir / "wb_wrap.pdf"
        wb_doc = fitz.open()
        wb_p1 = wb_doc.new_page()
        wb_p1.insert_text((72, 100), "Column MN Omni autumn")
        wb_p1.insert_text((72, 125), "Rating 250A and 1250A")
        wb_p1.insert_text((72, 150), "Split line")
        wb_p1.insert_text((72, 165), "phrase")
        wb_doc.save(str(wb_pdf))
        wb_doc.close()
        wb_out = tdir / "wb_wrap_annotated.pdf"
        wb_items = [
            {"page": 1, "search": "MN", "match_mode": "all", "comment": "Code"},
            {"page": 1, "search": "250A", "match_mode": "all", "comment": "Exact token"},
            {"page": 1, "search": "Split line phrase", "match_mode": "all", "comment": "Wrapped"},
        ]
        wb_sum = ac.write_annotated_pdf(wb_pdf, wb_items, wb_out)
        assert wb_sum["office_engine"] == "local:chint-office-suite" and wb_sum["matched_items"] == 3 and wb_sum["highlight_annotations"] == 3, wb_sum
        with fitz.open(str(wb_out)) as wddoc:
            w_annots = [(a.type[1], len(a.vertices or [])) for a in wddoc[0].annots()]
            assert w_annots == [("Highlight", 4), ("Highlight", 4), ("Highlight", 8)], w_annots

        docx_p = tdir / "solo_sample.docx"
        with zipfile.ZipFile(str(docx_p), "w") as zf:
            zf.writestr("word/document.xml", '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:body><w:p><w:r><w:t>海拨不超过2000m，涂润滑酯。</w:t></w:r></w:p></w:body></w:document>')
        loaded_docx = ac.load_units(str(docx_p))
        assert loaded_docx["office_engine"] == "local:chint-office-suite"
        res_docx = ac.scan_units(loaded_docx["units"], profile="L1", mode="zh", ssot=ssot_solo)
        assert {"海拨", "润滑酯"} <= {f["match"] for f in res_docx}, res_docx

    # 3. Profile threshold calibration tests
    zh_units = [
        ("P36:L1", "瞬时电流 Ii 可设定范围：1.5In~50KA/65KA/75KA"),
        ("P36:L2", "□UVTZ 失压延时(详见 P036)"),
        ("P36:L3", "万能式断路器、闭合电磁铁、功率损耗、Inm=2000A、海拔不超过2000m、-5℃~+40℃。"),
        ("P44:L1", "额定绝缘电压 Ui(kV) 1000；额定冲击耐受电压 Uimp(V) 8；安装地点：海拨不超过2000m；涂润滑酯。"),
        ("P34:L1", "输入交流(AC220V)或直流(DC110V、"),
        ("P34:L2", "AC220V)电源。"),
        ("P32:L1", "6.10 透明保护罩（仅 NA1-2000X 抽屉式可提供），参见图：透明防护罩。"),
        ("P48:L1", "图 3"),
        ("P48:L2", "图 3"),
        ("P9:L1", "Sb1 分励按钮、其它、部分部份、订做。"),
    ]
    res_l1 = ac.scan_units(zh_units, profile="L1", mode="zh", ssot=ssot_solo)
    for must_have in ("海拨", "润滑酯", "Ui(kV)", "Uimp(V)", "详见 P036", "图3"):
        assert any(must_have in f["match"] for f in res_l1), (must_have, res_l1)
    for must_suppress in ("50KA", "Sb1", "2000m", "℃", "万能式断路器", "闭合电磁铁", "功率损耗", "Inm", "部份", "订做", "其它"):
        assert not any(must_suppress in f["match"] for f in res_l1), (must_suppress, res_l1)

    res_l2 = ac.scan_units(zh_units, profile="L2", mode="zh", ssot=ssot_solo)
    assert any("50KA" in f["match"] for f in res_l2) and any("Sb1" in f["match"] for f in res_l2)
    assert not any("2000m" in f["match"] or "℃" in f["match"] for f in res_l2)

    iec_units = [("P3:L1", "相间对中性线电压下测试隔离开关断路器与合闸涌流脱扣器；万能式断路器，使用类别 A，闭合电磁铁，结构差异，2000m，-5℃。")]
    res_iec = ac.scan_units(iec_units, profile="L1", mode="zh", with_iec=True, dept="acb", ssot=ssot_solo)
    assert {"STD_CONCEPT_ERROR"} == {f["category"] for f in res_iec}, res_iec
    assert {"相间对中性线", "隔离开关断路器", "合闸涌流脱扣器"} <= {f["match"] for f in res_iec}, res_iec
    assert not any(m in f["match"] for f in res_iec for m in ("2000m", "℃", "万能式断路器", "使用类别", "闭合电磁铁", "结构差异")), res_iec

    cat_a_no_icw = ac.scan_units([("P10:L1", "Selectivity category: A"), ("P10:L2", "Short-time pick-up Isd = 6 Ir")], profile="L1", mode="en", dept="mccb", ssot=ssot_solo)
    cat_a_with_icw = ac.scan_units([("P10:L1", "Selectivity category: A"), ("P10:L2", "Short-time pick-up Isd = 6 Ir; Icw = 5 kA")], profile="L1", mode="en", dept="mccb", ssot=ssot_solo)
    assert any(f["category"] == "TECH_HARD_ERROR" for f in cat_a_no_icw), cat_a_no_icw
    assert not any(f["category"] == "TECH_HARD_ERROR" for f in cat_a_with_icw), cat_a_with_icw

    hard_en = [("P10:L3", "Closed capacity, Rated heating current, Statu door interlock.")]
    res_hard_en = ac.scan_units(hard_en, profile="L1", mode="en", dept="acb", ssot=ssot_solo)
    assert {f["match"].lower() for f in res_hard_en} == {"closed capacity", "rated heating current", "statu door interlock"}, res_hard_en

    relaxed_en = [("P11:L1", "closing magnet, shunt opening release, LVPCB, ELCB, motor circuit protector, refuses to open, hole opener, interphased, irrelevant to, drawer type, wrong action, insert installation.")]
    for prof in ("L1", "L2", "L3"):
        assert not ac.scan_units(relaxed_en, profile=prof, mode="en", with_iec=True, dept="all", ssot=ssot_solo, subject="electrical")

    gb_guard_hits = ac.scan_units([("P12:L1", "GB Cl. 4.3.6.2 applies.")], profile="L1", mode="en", with_iec=True, dept="all", ssot=ssot_solo)
    assert not any(f["category"] == "OBSOLETE_CLAUSE_ED5" for f in gb_guard_hits), gb_guard_hits

    ac22_hits = ac.scan_units([("P13:L1", "使用类别 AC-22 额定电流；漏电互感器。")], profile="L1", mode="zh", with_iec=True, dept="all", ssot=ssot_solo)
    assert ac22_hits == [], ac22_hits

    en_inm_hits = ac.scan_units([("P14:L1", "Inm=250A")], profile="L1", mode="en", with_iec=True, dept="all", ssot=ssot_solo)
    assert not any(f["category"] == "STD_STATUTORY_ZH" for f in en_inm_hits), en_inm_hits

    # 4. Generic algorithm layer
    assert ac.load_catalog_rules()["version"], "catalog_rules.json not loaded"
    generic = ac.scan_units([
        ("P1:L1", "额定电流范围 63~32A；Ics=65kA，Icu=50kA；断路器断路器。"),
        ("P1:L2", "另一区间 4000~4000；多出括号 ) 收尾。"),
        ("P1:L3", "图 4-1 外形一"),
        ("P1:L4", "图 4-2 外形二"),
        ("P1:L5", "图 4-3 外形三"),
        ("P1:L6", "图 4-5 外形五"),
        ("P2:L1", "图 3-2 抽屉式断路器外形"),
        ("P2:L2", "详见 P999"),
        ("P4:L1", "图 3-2 抽屉式断路器外形"),
    ], profile="L1", mode="zh", ssot=ssot_solo, total_pages=20)
    generic_cats = {f["category"] for f in generic}
    assert {"NUMERIC_RANGE", "TECH_HARD_ERROR", "DUPLICATE_WORD", "BRACKET_UNBALANCED", "CROSSREF_NUMBERING", "NUMBERING_GAP"} <= generic_cats, generic
    assert sum(1 for f in generic if f["category"] == "NUMERIC_RANGE") >= 2, generic

    clean_generic = ac.scan_units([("P5:L1", "额定电流 16~63A；Icu=50kA，Ics=50kA。")], profile="L1", mode="zh", ssot=ssot_solo, total_pages=10)
    assert not clean_generic, clean_generic

    # 5. Standard relation & notation layer
    relations = ac.scan_units([
        ("P6:L1", "In=250A，Inm=160A；Ue=690V，Ui=500V。"),
        ("P6:L2", "额定电流 16-63A；脱扣范围 50~100%；功率因数 CosΦ = 0.85；范围 16 一 63A。"),
        ("P7:L1", "额定电流 16~63A；脱扣范围 50%~100%；功率因数 cos φ = 0.85；cos ϕ = 0.9；第一 2 项，一般 10 分钟。"),
    ], profile="L2", mode="zh", ssot=ssot_solo, total_pages=10)
    assert sum(1 for f in relations if f["category"] == "TECH_HARD_ERROR") == 2, relations
    notation = [f["match"] for f in relations if f["category"] == "SYMBOL_CASE_NOTATION"]
    assert any("16-63A" in m for m in notation) and any("50~100%" in m for m in notation), relations
    assert any("CosΦ" in m for m in notation) and any("一" in m for m in notation), relations
    assert not any(f["location"] == "P7:L1" for f in relations), relations

    assert not any(
        f["category"] == "COMPETITOR_CODE"
        for f in ac.scan_units([("P8:L0", "CHINT NXA16 with MX and XF.")], profile="L1", mode="en", dept="acb", ssot=ssot_solo)
    )
    custom_comp_ssot = dict(
        ssot_solo,
        COMPETITOR_RULES_COMMON=[(r"(?<![A-Za-z0-9\-])MX(?![A-Za-z0-9\-])", "SHT (Shunt release)")],
        COMPETITOR_RULES_ACB=[(r"(?<![A-Za-z0-9\-])XF(?![A-Za-z0-9\-])", "CEM (Closing release)")],
    )
    chint_mention_peer = ac.scan_units(
        [("P8:L1", "CHINT NXA16 compatible with Siemens Modbus; Shunt Trip (MX) and XF.")],
        profile="L1", mode="en", dept="acb", ssot=custom_comp_ssot,
    )
    assert {"MX", "XF"} <= {f["match"] for f in chint_mention_peer if f["category"] == "COMPETITOR_CODE"}, chint_mention_peer
    ext_flag_suppressed = ac.scan_units(
        [("P8:L2", "CHINT NXA16 with MX and XF.")],
        profile="L1", mode="en", dept="acb", ssot=custom_comp_ssot, external_reference=True,
    )
    assert not any(f["category"] == "COMPETITOR_CODE" for f in ext_flag_suppressed), ext_flag_suppressed
    peer_auto_suppressed = ac.scan_units(
        [("P8:L3", "ABB Emax2 ABB SACE ABB Tmax MX XF")],
        profile="L1", mode="en", dept="acb", ssot=custom_comp_ssot,
    )
    assert not any(f["category"] == "COMPETITOR_CODE" for f in peer_auto_suppressed), peer_auto_suppressed

    # 9. Table-level detector
    tbl_bad = {"page": 8, "index": 0, "rows": [["", "", "Icu", "380V", "", "40", ""], ["", "", "Ics", "380V", "", "65", ""]]}
    tbl_ok = {"page": 7, "index": 0, "rows": [["", "", "Icu", "380V", "", "42", ""], ["", "", "Ics", "380V", "", "42", ""]]}
    tbl_far = {"page": 9, "index": 0, "rows": [["", "", "Icu", "380V", "", "20", ""], ["Iu", "", "", "", "", "2000", ""], ["", "", "Ics", "380V", "", "65", ""]]}
    assert len(ac._table_findings([tbl_bad])) == 1, ac._table_findings([tbl_bad])
    assert ac._table_findings([tbl_ok]) == [], ac._table_findings([tbl_ok])
    assert ac._table_findings([tbl_far]) == [], ac._table_findings([tbl_far])

    # 10. Regression guards
    assert ac.scan_units([("P1:L1", "In 800 A ratings, Inm = 630 A.")], profile="L1", mode="en", ssot=ssot_solo) == [], "EN preposition"
    assert ac.scan_units([("P1:L1", "IEC 60947-2 applies.")], profile="L1", mode="en", ssot=ssot_solo, total_pages=50) == [], "std number"
    assert ac.scan_units([("P1:L2", "Icu：42/65/95/kA\nIcs = 100% Icu")], profile="L1", mode="zh", subject="electrical", ssot=ssot_solo) == [], "Ics % Icu"
    assert ac.scan_units([("P1:L1", "G NXA16S12-AF3-AC220/230/240-3P+N (RF)")], profile="L1", mode="zh", ssot=ssot_solo) == [], "model code"
    assert any(f["category"] == "NUMERIC_RANGE" for f in ac.scan_units([("P1:L1", "额定电流 100-63A")], profile="L1", mode="zh", ssot=ssot_solo)), "hyphen inversion"
    assert any(f["category"] == "NUMERIC_RANGE" for f in ac.scan_units([("P1:L1", "6300~250A")], profile="L1", mode="zh", ssot=ssot_solo)), "wide inversion"
    assert any("左括号未闭合" in f["fix"] for f in ac.scan_units([("P1:L1", "耐压 （100A")], profile="L1", mode="zh", ssot=ssot_solo)), "unclosed opener"
    assert ac.scan_units([("P1:L1", "转矩 40 ～ 1.2In")], profile="L1", mode="zh", ssot=ssot_solo) == [], "relative multiple"
    assert ac.scan_units([("P1:L1", "过载长延时延时时间可调")], profile="L1", mode="zh", ssot=ssot_solo) == [], "legit reduplication"
    assert any(f["category"] == "CROSSREF_NUMBERING" for f in ac.scan_units([("P1:L1", "Fig. 1 view"), ("P2:L1", "Fig. 1 view")], profile="L1", mode="en", ssot=ssot_solo)), "EN caption dup"
    assert any(f["category"] == "NUMERIC_RANGE" for f in ac.scan_units([("P1:L1", "12 500～20 000元")], profile="L1", mode="zh", ssot=ssot_solo)) is False, "grouped thousands"
    assert ac.scan_units([("P1:L1", "地址必须在0x03~0x64之间")], profile="L1", mode="zh", ssot=ssot_solo) == [], "hex range"

    # 11. PPTX extraction + 12. Markdown + 13. Legacy OLE2 + 14. Subject/batch/chunking + 15-17
    with tempfile.TemporaryDirectory() as td:
        tdir = Path(td)
        pptx_p = tdir / "deck.pptx"

        def _slide(body: str) -> str:
            return (
                '<p:sld xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main"'
                ' xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main">'
                f"<p:cSld><p:spTree>{body}</p:spTree></p:cSld></p:sld>"
            )

        def _sp(*paras: str) -> str:
            return "<p:sp><p:txBody><a:bodyPr/>" + "".join(f"<a:p>{p}</a:p>" for p in paras) + "</p:txBody></p:sp>"

        with zipfile.ZipFile(str(pptx_p), "w") as zf:
            zf.writestr("ppt/slides/slide2.xml", _slide(_sp("<a:r><a:t>Second</a:t></a:r>")))
            zf.writestr("ppt/slides/slide10.xml", _slide(_sp("<a:r><a:t>Tenth</a:t></a:r>")))
            zf.writestr("ppt/slides/slide1.xml", _slide(
                _sp("<a:r><a:t>A&amp;B</a:t></a:r><a:br/><a:r><a:t>C</a:t></a:r>")
                + f"<p:grpSp>{_sp('<a:r><a:t>Grouped</a:t></a:r>')}</p:grpSp>"
            ))
            zf.writestr("ppt/slides/slide3.xml", _slide(""))
            zf.writestr("ppt/notesSlides/notesSlide1.xml", _slide(_sp("<a:r><a:t>NOT BODY TEXT</a:t></a:r>")))
        loaded_pptx = ac.load_units(str(pptx_p))
        assert loaded_pptx["format"] == "pptx" and loaded_pptx["doc_type"] == "office-generic", loaded_pptx
        assert loaded_pptx["total"] == 4 and loaded_pptx["low_text_pages"] == [3], loaded_pptx
        locs_pptx = [loc for loc, _ in loaded_pptx["units"]]
        assert locs_pptx == ["S1:T1:P1", "S1:T2:P1", "S2:T1:P1", "S10:T1:P1"], locs_pptx
        texts_pptx = dict(loaded_pptx["units"])
        assert texts_pptx["S1:T1:P1"] == "A&B\nC", texts_pptx
        assert texts_pptx["S1:T2:P1"] == "Grouped", texts_pptx
        assert not any("NOT BODY TEXT" in t for t in texts_pptx.values()), "notes slide leaked into body"
        assert not ac._PAGE_LOC_RE.match(locs_pptx[0]), "pptx locators must stay document-scoped"
        deck = tdir / "blind.pptx"
        with zipfile.ZipFile(str(deck), "w") as zf:
            zf.writestr("ppt/slides/slide1.xml", _slide(_sp("<a:r><a:t> </a:t></a:r>")))
            zf.writestr("ppt/slides/slide2.xml", _slide(""))
        blind = ac.load_units(str(deck))
        assert blind["units"] == [] and blind["low_text_pages"] == [1, 2], blind
        assert bool(blind["low_text_pages"]) and len(blind["low_text_pages"]) >= blind["total"], "blind guard would not fire"

        md_p = tdir / "doc.md"
        md_p.write_text(
            "# 标题 海拨\n\n"
            "正文海拨错误，行内 `海拨` 不查，链接 `https://x/海拨` 不查。\n\n"
            "```\n海拨围栏内\n```\n\n"
            "~~~text\n海拨波浪围栏内\n~~~\n\n"
            "结尾海拨。\n",
            encoding="utf-8",
        )
        loaded_md = ac.load_units(str(md_p))
        assert loaded_md["format"] == "md" and loaded_md["doc_type"] == "markdown", loaded_md
        assert [loc for loc, _ in loaded_md["units"]] == ["M1", "M3", "M13"], loaded_md["units"]
        assert loaded_md["low_text_pages"] == [], "plain text has no pages to blind-guard"
        md_hits = ac.scan_units(loaded_md["units"], profile="L1", mode="zh", ssot=ssot_solo)
        assert len([f for f in md_hits if f["match"] == "海拨"]) == 3, md_hits
        fenced_p = tdir / "all_fenced.md"
        fenced_p.write_text("```\n海拨\n```\n", encoding="utf-8")
        loaded_fenced = ac.load_units(str(fenced_p))
        assert loaded_fenced["units"] == [] and loaded_fenced["low_text_pages"] == [], loaded_fenced
        txt_p = tdir / "plain.txt"
        txt_p.write_text("海拨\n", encoding="utf-8")
        loaded_txt = ac.load_units(str(txt_p))
        assert loaded_txt["doc_type"] == "text" and loaded_txt["units"] == [("Line 1", "海拨")], loaded_txt

        # 13. Legacy OLE2 (.doc/.xls) header/fallback guards
        corrupt_doc = tdir / "corrupt.doc"
        corrupt_doc.write_bytes(b"not an ole2 file" * 12)
        try:
            ac.load_units(str(corrupt_doc))
            raise AssertionError("corrupt .doc must raise")
        except ValueError as exc:
            assert "无法解析 .doc" in str(exc) and ".docx" in str(exc), exc

        corrupt_xls = tdir / "corrupt.xls"
        corrupt_xls.write_bytes(b"\x00" * 200)
        try:
            ac.load_units(str(corrupt_xls))
            raise AssertionError("corrupt .xls must raise")
        except ValueError as exc:
            assert "无法解析 .xls" in str(exc) and ".xlsx" in str(exc), exc

        fake_ole2 = tdir / "fake_valid.doc"
        fake_ole2.write_bytes(ac._OLE2_MAGIC + b"\x00" * (512 - len(ac._OLE2_MAGIC)))
        orig_find_soffice = ac._find_soffice
        try:
            ac._find_soffice = lambda: None
            env_no_lo = ac.check_env()
            assert env_no_lo["libreoffice"]["available"] is False, env_no_lo
            assert env_no_lo["ready_by_format"]["doc"] is False, env_no_lo
            assert env_no_lo["ready_by_format"]["xls"] is False, env_no_lo
            try:
                ac.load_units(str(fake_ole2))
                raise AssertionError("missing LibreOffice must raise clear ValueError")
            except ValueError as exc:
                msg = str(exc)
                assert "无法解析 .doc" in msg and "LibreOffice" in msg and ".docx" in msg, msg
        finally:
            ac._find_soffice = orig_find_soffice

        lfs_doc = tdir / "lfs_pointer.doc"
        lfs_doc.write_text(
            "version https://git-lfs.github.com/spec/v1\noid sha256:0000000000000000\nsize 12345\n",
            encoding="utf-8",
        )
        try:
            ac.load_units(str(lfs_doc))
            raise AssertionError("Git LFS pointer must raise")
        except ValueError as exc:
            assert "Git LFS" in str(exc), exc

        ext_json = tdir / "extract_cat.json"
        ext_json.write_text(json.dumps({
            "schema": "chint-office-extract/v1",
            "source": "cat.pdf",
            "format": "pdf",
            "total_units": 1,
            "scanned_units": 1,
            "low_text_pages": [],
            "units": [{"location": "P1:L1", "text": "NXA 断路器 额定电流 Icu 65kA"}],
        }, ensure_ascii=False), encoding="utf-8")
        loaded_ext = ac.load_units(str(ext_json))
        assert loaded_ext["doc_type"] == "catalogue" and loaded_ext["subject"] == "electrical", loaded_ext
        md_out = ac.format_report_md(loaded_ext, [], "L1", False, ssot_source="builtin:parity")
        assert "doc_type=catalogue" in md_out and "subject=electrical" in md_out and "office=pre-extracted-json" in md_out and "ssot=builtin:parity" in md_out, md_out

        # 14. Subject gating, container isolation, quote pairing, P<n>:Table exclusion, xlsx container count, batch annotate, chunking
        gen_en_hits = ac.scan_units(
            [
                ("M1", "This operations note covers wrong action, MN, face mask, drawer, and the the team."),
                ("M2", "Budget target is 100~50 units; 海拨 issue."),
            ],
            profile="L2", mode="en", ssot=ssot_solo,
        )
        gen_matches = {f["match"] for f in gen_en_hits}
        assert not (gen_matches & {"wrong action", "MN", "face mask", "drawer"}), gen_en_hits
        assert {"the the", "100~50", "海拨"} <= gen_matches, gen_en_hits

        iso_pptx = tdir / "isolated.pptx"
        with zipfile.ZipFile(str(iso_pptx), "w") as zf:
            zf.writestr("ppt/slides/slide1.xml", _slide(_sp("<a:r><a:t>透明保护罩</a:t></a:r>")))
            zf.writestr("ppt/slides/slide2.xml", _slide(_sp("<a:r><a:t>Open (only</a:t></a:r>")))
            zf.writestr("ppt/slides/slide3.xml", _slide(_sp("<a:r><a:t>透明防护罩</a:t></a:r>")))
            zf.writestr("ppt/slides/slide5.xml", _slide(_sp("<a:r><a:t>Stray ) only</a:t></a:r>")))
        iso_loaded = ac.load_units(str(iso_pptx))
        iso_hits = ac.scan_units(iso_loaded["units"], profile="L1", mode="zh", ssot=ssot_solo, subject="electrical")
        assert sum(1 for f in iso_hits if f["category"] == "BRACKET_UNBALANCED") == 2, iso_hits
        assert not any(f["category"] == "SAME_PAGE_INCONSISTENCY" for f in iso_hits), iso_hits

        q_hits = ac.scan_units([
            ("P1:L1", "颜色为“黑色“，且”产品”不对，但“正常引用”无误。"),
        ], profile="L1", mode="zh", ssot=ssot_solo)
        assert sum(1 for f in q_hits if f["category"] == "QUOTE_UNBALANCED") == 2, q_hits

        tbl_payload = ac.build_annotate_payload([
            {"location": "P8:Table", "severity": "HIGH", "category": "TECH_HARD_ERROR", "match": "Icu / Ics", "fix": "表列 1：Ics 65 不得大于 Icu 40"},
            {"location": "P8:L1", "severity": "HIGH", "category": "NUMERIC_RANGE", "match": "63~32A", "fix": "区间上下限倒挂"},
        ])
        assert len(tbl_payload["annotations"]) == 1 and tbl_payload["annotations"][0]["comment"].startswith("核实："), tbl_payload

        wb_t = openpyxl.Workbook()
        ws1 = wb_t.active
        ws1.title = "S1"
        ws1["A1"] = "ok"
        ws2 = wb_t.create_sheet("S2")
        ws2["A1"] = "海拨"
        xlsx_t = tdir / "sheets.xlsx"
        wb_t.save(str(xlsx_t))
        wb_t.close()
        loaded_xlsx_t = ac.load_units(str(xlsx_t))
        assert loaded_xlsx_t["total"] == 2 and loaded_xlsx_t["scanned"] == 2, loaded_xlsx_t

        batch_pdf = tdir / "batch_src.pdf"
        bdoc = fitz.open()
        bp1 = bdoc.new_page()
        bp1.insert_text((72, 100), "Manual item alpha")
        bdoc.save(str(batch_pdf))
        bdoc.close()
        batch_json = tdir / "batch.json"
        batch_json.write_text(json.dumps({
            "schema": "chint-office-annotate/v1",
            "annotations": [
                {"page": 1, "search": "alpha", "comment": "替换为：beta", "match_mode": "all"},
                {"page": 1, "rect": [0.1, 0.4, 0.5, 0.5], "comment": "替换为：框选修正"},
                {"page": 1, "search": "MISSING_TXT", "comment": "核实：手动补充"},
            ],
        }, ensure_ascii=False), encoding="utf-8")
        batch_out = tdir / "batch_out.pdf"
        b_items = ac._load_and_validate_batch_annotations(str(batch_json), batch_pdf, default_author="Tester")
        b_sum = ac.write_annotated_pdf(batch_pdf, b_items, batch_out, default_author="Tester")
        assert b_sum["matched_items"] == 2 and b_sum["text_matched_items"] == 1 and b_sum["area_matched_items"] == 1, b_sum
        assert b_sum["area_annotations"] == 1 and b_sum["sticky_fallback_count"] == 1, b_sum
        with fitz.open(str(batch_pdf)) as s_b, fitz.open(str(batch_out)) as d_b:
            assert len(list(s_b[0].annots())) == 0
            assert [a.type[1] for a in d_b[0].annots()] == ["Highlight", "Square", "Text"]

        chunk_md = tdir / "chunk_test.md"
        chunk_md.write_text("第1行 透明保护罩\n第2行 海拨\n第3行 海拨\n第4行 透明防护罩\n", encoding="utf-8")
        c2_out = subprocess.run(
            [sys.executable, "-B", str(SCRIPTS_DIR / "audit_catalog.py"), str(chunk_md), "--subject", "electrical", "--chunk-size", "2", "--chunk-index", "2", "--json", "--exit-zero"],
            capture_output=True, text=True, check=True,
        )
        c2_obj = json.loads(c2_out.stdout)
        assert len(c2_obj["units"]) == 2 and [u["location"] for u in c2_obj["units"]] == ["M3", "M4"], c2_obj
        assert c2_obj["high_count"] == 2 and c2_obj["medium_count"] == 0, c2_obj

        # 15. Layer 1 expanded zh_typo_rules.json
        zh_rules = ac.load_zh_typo_rules()
        assert len(zh_rules.get("zh_typos", [])) >= 250 and len(zh_rules.get("zh_context_warnings", [])) >= 20, "Expanded rules too small"
        seen_r: set[tuple[str, str]] = set()
        for entry in zh_rules["zh_typos"] + zh_rules["zh_context_warnings"]:
            re.compile(entry["pattern"])
            rk = (entry.get("domain", "generic"), entry["pattern"])
            assert rk not in seen_r, f"Duplicate rule: {rk}"
            seen_r.add(rk)

        l1_pos = ac.scan_units([
            ("P1:L1", "阀值设置与布署完成，反回数据回朔，做为参考。"),
            ("P1:L2", "截止2026年3月登陆系统后配制参数，按装在配电室，即然以经确认就签暑。"),
            ("P1:L3", "正太电器昆论系列断陆器壳价等级 1600A，分段能力 65kA。"),
        ], profile="L1", mode="zh", subject="electrical", ssot=ssot_solo)
        l1_pos_matches = {f["match"] for f in l1_pos}
        for expected in ("阀值", "布署", "反回", "回朔", "做为", "截止", "登陆", "配制", "按装", "即然", "以经", "签暑", "正太", "昆论", "断陆器", "壳价", "分段"):
            assert expected in l1_pos_matches, (expected, l1_pos_matches)

        l1_neg = ac.scan_units([
            ("P2:L1", "上海正泰电气股份有限公司按装机容量统计：截止日期为 2026 年 12 月 31 日。"),
            ("P2:L2", "截至2026年11月台风登陆海岸，可以经常经过核实后配置参数，配制溶液，其他一部分订做 50KA Sb1 2000m -5℃。"),
        ], profile="L1", mode="zh", subject="electrical", ssot=ssot_solo)
        assert not l1_neg, f"Unexpected L1 false positives: {l1_neg}"

        ctx_pos_units = [("P3:L1", "帐号与模版必需进行确认，这是必须品；即时通信反应问题。")]
        ctx_l1 = ac.scan_units(ctx_pos_units, profile="L1", mode="zh", ssot=ssot_solo)
        assert not ctx_l1, f"L2 context warnings leaked into L1: {ctx_l1}"
        ctx_l2 = ac.scan_units(ctx_pos_units, profile="L2", mode="zh", ssot=ssot_solo)
        ctx_matches = {f["match"] for f in ctx_l2 if f["category"] == "ZH_CONTEXT_WARN"}
        assert {"帐号", "模版", "必需", "必须", "即时", "反应"} <= ctx_matches, ctx_l2
        assert all(f["severity"] == "MEDIUM" for f in ctx_l2 if f["category"] == "ZH_CONTEXT_WARN")
        ctx_neg = ac.scan_units([("P3:L2", "账号与模板必须进行确认，这是必需品；实时通信反映问题，反应速度很快；正泰股份内销、省份内、月份内；型号 NA1-2000X、NA17-1600A、NM8N-250S。")], profile="L2", mode="zh", ssot=ssot_solo)
        assert not ctx_neg, f"Unexpected L2 context/model-code false positives: {ctx_neg}"
        notation_pos = ac.scan_units([("P3:L3", "额定电流 16-63A；分内工作与份内之事。")], profile="L2", mode="zh", ssot=ssot_solo)
        assert any("16-63A" in f["match"] for f in notation_pos if f["category"] == "SYMBOL_CASE_NOTATION"), notation_pos
        assert any("份内" in f["match"] for f in notation_pos if f["category"] == "ZH_CONTEXT_WARN"), notation_pos

        # 16. Layer 2 spellcheck integration
        env_info = ac.check_env()
        assert "optional_spellcheck" in env_info and env_info["ready_by_format"]["md"] is True, env_info
        assert test_spellcheck_layer() == 0, "spellcheck_layer self-test failed"
        sc_auto_cmd = subprocess.run(
            [sys.executable, "-B", str(SCRIPTS_DIR / "audit_catalog.py"), str(chunk_md), "--spellcheck", "auto", "--json", "--exit-zero"],
            capture_output=True, text=True, check=True,
        )
        sc_auto_obj = json.loads(sc_auto_cmd.stdout)
        assert sc_auto_obj["spellcheck"]["requested"] == "auto" and sc_auto_obj["finding_count"] >= 2, sc_auto_obj

        # 17. Layer 3 container-aware chunking & semantic verification pack
        l3_units = [
            ("P1:L1", "# 一、总体目标"),
            ("P1:L2", "本季度共提出 3 项核心措施：一是降本，二是增效。"),
            ("P1:L3", "2026年同比增长 15.2%，预计上市日期为 2026年5月。"),
            ("P2:L1", "# 二、执行进度"),
            ("P2:L2", "复核数据显示同比增长 18.0%，计划上市日期调整为 2026年6月。"),
            ("P2:L3", "第 2 页发现阀值配置错误。"),
        ]
        c_chunks = ac.build_container_chunks(l3_units, max_units=4)
        assert len(c_chunks) == 2 and all(u[0].startswith("P1:") for u in c_chunks[0]) and all(u[0].startswith("P2:") for u in c_chunks[1]), c_chunks
        l3_findings = ac.scan_units(l3_units, profile="L2", mode="zh", ssot=ssot_solo)
        sem_pack = ac.build_semantic_pack(l3_units, l3_findings, chunk_size=4)
        assert sem_pack["total_chunks"] == 2 and len(sem_pack["headings_outline"]) == 2, sem_pack
        assert len(sem_pack["stated_counts"]) == 1 and "3 项" in sem_pack["stated_counts"][0]["text"], sem_pack
        var_keys = {v["key"] for v in sem_pack["numeric_claims"]["cross_container_variants"]}
        assert {"同比增长", "上市日期"} <= var_keys, sem_pack
        big_xl_units = [(f"Sheet1!A{i}", f"SKU-{i}") for i in range(1, 2501)]
        big_pack = ac.build_semantic_pack(big_xl_units, [], chunk_size=60, doc_format="xlsx")
        assert len(big_pack["chunks"]) == ac.MAX_SEMANTIC_CHUNKS and big_pack["chunks_truncated"] is True and big_pack["advisory"], big_pack

    print("SELF-TEST PASS: 17/17 suites passed (anti-drift/solo-PDF-write/solo-DOCX/L1-strict/L2-drift/L1+IEC/generic-layer/standard-relations/table-checks/defect-guards/pptx/markdown/legacy-ole2/subject-container-batch/L1-expanded-zh/L2-spellcheck-hook/L3-semantic-pack).")
    return 0


_TEST_RUNNERS = {
    "extract_doc": test_extract_doc,
    "annotate_pdf": test_annotate_pdf,
    "brand_office": test_brand_office,
    "spellcheck_layer": test_spellcheck_layer,
    "audit_catalog": test_audit_catalog,
}


def run_named_self_test(name: str) -> int:
    fn = _TEST_RUNNERS.get(name)
    if fn is None:
        raise ValueError(f"Unknown self-test target: {name}")
    return fn()


def main() -> int:
    for name, fn in _TEST_RUNNERS.items():
        rc = fn()
        if rc != 0:
            return rc
    return 0


if __name__ == "__main__":
    sys.exit(main())
