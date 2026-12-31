#!/usr/bin/env python3
"""Repository-level anti-drift, parity, contract, eval smoke, and cross-skill duplicate-drift gate for CHINT document skills."""
from __future__ import annotations

import ast
import hashlib
import importlib.util
import json
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
SKILLS_DIR = REPO_ROOT / "skills"
TRN_DIR = SKILLS_DIR / "chint-translation"
OFF_DIR = SKILLS_DIR / "chint-office-suite"
CPY_DIR = SKILLS_DIR / "chint-pm-copywriter"
BRAND_DIR = SKILLS_DIR / "chint-brand-design"
CAT_DIR = OFF_DIR


def _load_mod(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, str(path))
    assert spec is not None and spec.loader is not None, f"Failed to load {path}"
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def gate_1_self_tests() -> None:
    scripts = [
        TRN_DIR / "scripts" / "glossary_lookup.py",
        TRN_DIR / "scripts" / "lint_text.py",
        TRN_DIR / "scripts" / "sync_terms.py",
        TRN_DIR / "scripts" / "feishu_sync.py",
        OFF_DIR / "scripts" / "extract_doc.py",
        OFF_DIR / "scripts" / "brand_office.py",
        BRAND_DIR / "scripts" / "chint_feedback.py",
        OFF_DIR / "scripts" / "chint_feedback.py",
        CPY_DIR / "scripts" / "chint_feedback.py",
        TRN_DIR / "scripts" / "chint_feedback.py",
    ]
    for sp in scripts:
        res = subprocess.run([sys.executable, str(sp), "--self-test"], capture_output=True, text=True)
        assert res.returncode == 0, f"{sp.name} --self-test failed:\n{res.stdout}\n{res.stderr}"
    for rel in ("scripts/chint_feedback.py", "references/feedback-loop.md"):
        hashes = {
            d.name: hashlib.sha256((d / rel).read_bytes()).hexdigest()
            for d in (BRAND_DIR, OFF_DIR, CPY_DIR, TRN_DIR)
        }
        assert len(set(hashes.values())) == 1, f"Feedback file drift on {rel}: {hashes}"
    for sp, flag in (
        (CAT_DIR / "scripts" / "audit_catalog.py", "--check-env"),
        (OFF_DIR / "scripts" / "annotate_pdf.py", "--help"),
        (OFF_DIR / "scripts" / "spellcheck_layer.py", "--check-env"),
    ):
        chk = subprocess.run([sys.executable, str(sp), flag], capture_output=True, text=True)
        assert chk.returncode == 0, f"{sp.name} {flag} failed:\n{chk.stdout}\n{chk.stderr}"
    sync_res = subprocess.run([sys.executable, str(TRN_DIR / "scripts" / "sync_terms.py"), "--check"], capture_output=True, text=True)
    assert sync_res.returncode == 0, f"sync_terms.py --check failed:\n{sync_res.stdout}\n{sync_res.stderr}"

    import openpyxl

    trn_wb = TRN_DIR / "assets" / "翻译术语对照表.xlsx"
    with zipfile.ZipFile(trn_wb, "r") as zf:
        for zname in zf.namelist():
            if zname.endswith((".xml", ".rels")):
                raw_xml = zf.read(zname).decode("utf-8")
                assert not re.search(r"xmlns:ns\d+", raw_xml), f"OOXML namespace mangling (xmlns:nsN) in {trn_wb.name}!{zname}"
                for ign in re.findall(r'Ignorable="([^"]*)"', raw_xml):
                    for pref in ign.split():
                        assert f"xmlns:{pref}=" in raw_xml, f"Undeclared Ignorable prefix {pref!r} in {trn_wb.name}!{zname}"
    oxl = openpyxl.load_workbook(str(trn_wb), read_only=True, data_only=True)
    try:
        dept_sheets = [
            "04_框架断路器_ACB",
            "05_塑壳断路器_MCCB",
            "06_终端配电与漏电保护",
            "07_隔离开关与双电源",
            "08_接触器与电机控制",
            "09_主令控制与继电器",
            "10_电涌保护与熔断器",
            "11_成套开关与母线",
            "12_电能质量与无功补偿",
        ]
        expected_sheets = ["00_变更状态", "01_标准基础与性能环境", "02_脱扣器附件与安装", "03_翻译禁忌与防呆词库", *dept_sheets]
        assert oxl.sheetnames == expected_sheets, oxl.sheetnames
        core_total = sum(
            sum(1 for r in oxl[sn].iter_rows(min_row=2, values_only=True) if any(r))
            for sn in ["01_标准基础与性能环境", "02_脱扣器附件与安装", *dept_sheets]
        )
        s03 = sum(1 for r in oxl["03_翻译禁忌与防呆词库"].iter_rows(min_row=2, values_only=True) if any(r))
        assert core_total >= 500 and s03 == 21, (core_total, s03)
    finally:
        oxl.close()
    py311_candidates = []
    if sys.version_info >= (3, 11):
        py311_candidates.append(sys.executable)
    for cand in (
        str(Path.home() / ".workbuddy/binaries/python/envs/default/bin/python"),
        shutil.which("python3.13"),
        shutil.which("python3.12"),
        shutil.which("python3.11"),
    ):
        if cand and Path(cand).is_file():
            py311_candidates.append(cand)
    py311 = py311_candidates[0] if py311_candidates else None
    if py311:
        for pptx_chk in ("check_brand_tokens.py", "lint_docs.py"):
            p_res = subprocess.run([py311, str(OFF_DIR / "pptx" / "scripts" / pptx_chk)], capture_output=True, text=True)
            assert p_res.returncode == 0, f"{pptx_chk} failed:\n{p_res.stdout}\n{p_res.stderr}"
        pptx_gate_msg = "pptx doc/token gates passed"
    else:
        pptx_gate_msg = "pptx doc/token gates skipped (no Python 3.11+ found)"
    print(f"[PASS] Gate 1: All {len(scripts)} script --self-test suites + sync_terms --check passed ({pptx_gate_msg}).")


def gate_2_ssot_parity() -> None:
    lint = _load_mod("_lint_text", TRN_DIR / "scripts" / "lint_text.py")
    cat = _load_mod("_audit_catalog", CAT_DIR / "scripts" / "audit_catalog.py")

    # chint-translation lint_text.py must be purely data-driven from audit_blacklist.md
    for legacy_const in ("BLACKLIST_COMMON", "BLACKLIST_ACB", "BLACKLIST_MCCB", "COMPETITOR_RULES_COMMON", "COMPETITOR_RULES_ACB", "STD_CONCEPT_ZH", "STD_STATUTORY_ZH"):
        assert not hasattr(lint, legacy_const), f"lint_text.py still hardcodes {legacy_const}"
    rules = lint.load_rules_from_blacklist()
    for bucket in ("BLACKLIST_COMMON", "BLACKLIST_ACB", "BLACKLIST_MCCB", "STD_CONCEPT_ZH"):
        assert len(rules[bucket]) > 0, (bucket, len(rules[bucket]))
    for removed_bucket in ("COMPETITOR_RULES_COMMON", "COMPETITOR_RULES_ACB", "STD_STATUTORY_ZH"):
        assert removed_bucket not in rules, (removed_bucket, rules)
    assert "60947-2:2024" not in lint.ED5_GUARD_TAGS and "60947-2:20" not in lint.ED5_GUARD_TAGS

    # chint-office-suite audit_catalog.py owns its standalone SSOT aligned 1:1 with chint-translation
    ssot_live, src, _ = cat.load_translation_ssot()
    assert src == "builtin-standalone", src
    for bucket in ("BLACKLIST_COMMON", "BLACKLIST_ACB", "BLACKLIST_MCCB", "STD_CONCEPT_ZH"):
        assert len(ssot_live[bucket]) == len(rules[bucket]), (bucket, len(ssot_live[bucket]), len(rules[bucket]))
    assert "60947-2:2024" not in ssot_live["ED5_GUARD_TAGS"] and "60947-2:20" not in ssot_live["ED5_GUARD_TAGS"]
    sample_en = [("P1:L1", "Earch current transformer, phase space plate, Cl. 4.3.5.")]
    r_blt_en = cat.scan_units(sample_en, profile="L3", mode="en", with_iec=True, dept="acb", ssot=cat.BUILTIN_SSOT_FALLBACK)
    assert {"Cl. 4.3.5", "Earch current transformer", "phase space plate"} <= {f["match"] for f in r_blt_en}, r_blt_en
    assert any(f["category"] == "OBSOLETE_CLAUSE_ED5" for f in lint.scan_units([("P1:L1", "Compliant with IEC 60947-2:2024 Cl. 4.3.5.")], "acb", "en", rules))
    print("[PASS] Gate 2: Data-driven translation SSOT & decoupled standalone catalog-audit SSOT verified.")


def gate_3_office_parity() -> None:
    import fitz
    import openpyxl

    ext = _load_mod("_extract_doc", OFF_DIR / "scripts" / "extract_doc.py")
    ann = _load_mod("_annotate_pdf", OFF_DIR / "scripts" / "annotate_pdf.py")
    cat = _load_mod("_audit_catalog", CAT_DIR / "scripts" / "audit_catalog.py")

    with tempfile.TemporaryDirectory() as tmp:
        td = Path(tmp)
        pdf_p = td / "tricky.pdf"
        d = fitz.open()
        p = d.new_page()
        pre = p.add_rect_annot(fitz.Rect(20, 20, 60, 40))
        pre.set_info(title="Legacy Reviewer", content="Pre-existing")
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
        d.save(str(pdf_p))
        d.close()

        items = [
            {"page": 1, "search": "MN", "match_mode": "all", "comment": "Code"},
            {"page": 1, "search": "250A", "match_mode": "all", "comment": "Spacing"},
            {"page": 1, "search": "Split line phrase", "match_mode": "all", "comment": "Wrapped"},
            {"page": 1, "searches": ["1000A", "1600A", "2000A"], "match_mode": "merged", "comment": "Merged"},
            {"page": 1, "rect": [0.10, 0.60, 0.40, 0.70], "comment": "Area box"},
            {"page": 1, "search": "UNMATCHED_TOKEN", "comment": "Fallback"},
            {"page": 2, "search": "Rotated Heading", "match_mode": "first", "comment": "Rotated"},
        ]
        out_sib = td / "sib.pdf"
        out_blt = td / "blt.pdf"
        s_sib = ann.annotate_pdf(pdf_p, items, out_sib, default_author="Tester")
        s_blt = cat.write_annotated_pdf(pdf_p, items, out_blt, default_author="Tester")
        assert s_blt["office_engine"] == "local:chint-office-suite", s_blt
        for k in ("matched_items", "text_matched_items", "area_matched_items", "highlight_annotations", "highlighted_rects", "area_annotations", "sticky_fallback_count"):
            assert s_sib[k] == s_blt[k], (k, s_sib, s_blt)
        assert s_blt["matched_items"] == 6 and s_blt["text_matched_items"] == 5 and s_blt["area_matched_items"] == 1 and s_blt["sticky_fallback_count"] == 1, s_blt
        with fitz.open(str(pdf_p)) as sdoc, fitz.open(str(out_sib)) as ds, fitz.open(str(out_blt)) as db:
            assert len(list(sdoc[0].annots())) == 1 and len(list(sdoc[1].annots())) == 0
            for pno in (0, 1):
                va = [(a.type[1], len(a.vertices or [])) for a in ds[pno].annots()]
                vb = [(a.type[1], len(a.vertices or [])) for a in db[pno].annots()]
                assert va == vb, (pno, va, vb)

        e_pdf_sib = ext.extract_document(str(pdf_p))
        e_pdf_blt = cat.load_units(str(pdf_p))
        assert e_pdf_blt["office_engine"] == "local:chint-office-suite", e_pdf_blt
        assert [(u["location"], u["text"]) for u in e_pdf_sib["units"]] == e_pdf_blt["units"]
        assert e_pdf_sib["low_text_pages"] == e_pdf_blt["low_text_pages"]

        docx_p = td / "s.docx"
        with zipfile.ZipFile(str(docx_p), "w") as zf:
            zf.writestr("word/header1.xml", '<w:hdr xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:p><w:r><w:t>Hdr</w:t></w:r></w:p></w:hdr>')
            zf.writestr("word/document.xml", '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:body><w:p><w:r><w:t>A</w:t><w:tab/><w:t>B</w:t></w:r></w:p></w:body></w:document>')
        e_doc_sib = ext.extract_document(str(docx_p))
        e_doc_blt = cat.load_units(str(docx_p))
        assert [(u["location"], u["text"]) for u in e_doc_sib["units"]] == e_doc_blt["units"]

        xlsx_p = td / "s.xlsx"
        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = "Specs"
        ws["A1"] = "Rated"
        ws["B1"] = "=2+2"
        wb.save(str(xlsx_p))
        wb.close()
        e_xl_sib = ext.extract_document(str(xlsx_p))
        e_xl_blt = cat.load_units(str(xlsx_p))
        assert [(u["location"], u["text"]) for u in e_xl_sib["units"]] == e_xl_blt["units"]
        assert e_xl_sib["total_units"] == e_xl_blt["total"]
        assert e_xl_sib["uncached_formula_cells"] == e_xl_blt["uncached_formula_cells"] == ["Specs!B1"]
    print("[PASS] Gate 3: Unified chint-office-suite 3-tier PDF annotation & Office extractor delegation verified.")


def gate_4_glossary_contract() -> None:
    gl = _load_mod("_glossary_lookup", TRN_DIR / "scripts" / "glossary_lookup.py")
    for dept in ("acb", "mccb"):
        entries = gl.build_glossary(dept, None)
        unsplit = [e for e in entries if e["source_file"] != "zh-legacy-alias" and (len(gl.split_top_level(e["zh"], "/")) > 1 or len(gl.split_top_level(e["en"], "/")) > 1)]
        assert not unsplit, (dept, unsplit)
        clipped = [e for e in entries if e["basis"].endswith("...") and "依据摘录已截断" not in e["basis"]]
        assert not clipped, (dept, clipped)
        bad_tex = [e for e in entries if any(b in e["basis"] or b in e["zh"] or b in e["en"] for b in ("pm 10text", "e pm", "\\text", "\\ge"))]
        assert not bad_tex, (dept, bad_tex)
        bad_target = [e for e in entries if "暂未收录" in e["zh"]]
        assert not bad_target, (dept, bad_target)

    acb_e = gl.build_glossary("acb", None)
    mccb_e = gl.build_glossary("mccb", None)
    for tok in ("ETU", "MCR", "ZSI", "ACB"):
        res = gl.lookup_terms([("L1", tok)], acb_e, "en2zh")
        assert res["match_count"] == 1, (tok, res)
    for tok in ("MCCB", "TM-D", "CBI"):
        res = gl.lookup_terms([("L1", tok)], mccb_e, "en2zh")
        assert res["match_count"] == 1, (tok, res)
    all_e = acb_e + mccb_e
    assert not any("单极极限" in e["zh"] for e in all_e), "GB-gap descriptive entries must stay removed"
    for e in all_e:
        assert not re.search(r"Cl\.|Industry|\{\{|[\u4e00-\u9fff]", e["en"]), f"Polluted EN target: {e}"
        if any(k in e["zh"] for k in ("无过电流保护要求", "基本配电型脱扣器", "热记忆", "区域选择性联锁")):
            assert e["gb_missing"] is False, e
    mccb_us = gl.build_glossary("mccb", str(TRN_DIR / "references" / "regions" / "us.md"))
    for e in mccb_us:
        assert not re.search(r"Cl\.|Industry|\{\{|[\u4e00-\u9fff]", e["en"]), f"Polluted US EN target: {e}"
    us_res = gl.lookup_terms([("U1:L1", "塑料外壳式断路器 额定极限短路分断能力")], mccb_us, "zh2en")
    us_targets = {m["matched_source"]: m["target"] for m in us_res["matches"]}
    assert us_targets.get("塑料外壳式断路器") == "Molded-case circuit breaker", us_targets
    assert us_targets.get("额定极限短路分断能力") == "Interrupting rating", us_targets

    al_ok = gl.lookup_terms([("A1", "drawout")], acb_e, "en2zh")
    assert al_ok["match_count"] == 1 and al_ok["matches"][0]["target"] == "抽屉式断路器" and al_ok["matches"][0]["alias_forbidden"] is False, al_ok
    al_rel = gl.lookup_terms([("A2", "drawer type")], acb_e, "en2zh")
    assert al_rel["match_count"] == 1 and al_rel["matches"][0]["target"] == "抽屉式断路器" and al_rel["matches"][0]["alias_forbidden"] is False, al_rel
    al_off = gl.lookup_terms([("A3", "OFF position")], acb_e, "en2zh")
    assert al_off["match_count"] == 1 and al_off["matches"][0]["target"] == "断路器断开位置", al_off
    al_zh_ok = gl.lookup_terms([("A4", "抽出式断路器")], acb_e, "zh2en")
    assert al_zh_ok["match_count"] == 1 and al_zh_ok["matches"][0]["alias_forbidden"] is False, al_zh_ok
    al_new = gl.lookup_terms([("A5", "guide frame, rating plug")], acb_e, "en2zh")
    assert {m["target"] for m in al_new["matches"]} == {"抽屉座", "额定电流模块"}, al_new

    al_forb = gl.lookup_terms([("A5b", "drawer box, closed capacity")], acb_e, "en2zh")
    forb_map = {m["matched_source"].lower(): m for m in al_forb["matches"]}
    assert forb_map["drawer box"]["alias_forbidden"] is True and forb_map["closed capacity"]["alias_forbidden"] is True, forb_map
    al_zh_forb = gl.lookup_terms([("A5c", "合闸涌流脱扣器")], acb_e, "zh2en")
    assert al_zh_forb["match_count"] == 1 and al_zh_forb["matches"][0]["alias_forbidden"] is True, al_zh_forb
    al_fixed = gl.lookup_terms([("A5d", "漏电互感器与 Inm")], acb_e, "zh2en")
    fixed_map = {m["matched_source"]: m for m in al_fixed["matches"]}
    assert fixed_map["漏电互感器"]["target"] == "Residual current transformer" and fixed_map["漏电互感器"]["alias_forbidden"] is False, fixed_map
    assert fixed_map["Inm"]["target"] == "frame size" and fixed_map["Inm"]["alias_forbidden"] is False, fixed_map

    # Round-2 v1.16 & senior PM audit invariants + full Excel coverage
    r_v116 = gl.lookup_terms([("A6", "Integral Fuses, PE, LVPCB, shunt opening release, ON/OFF indication, door interlock, I2t, 灼热丝试验, 全分断时间")], acb_e, "en2zh")
    v116_en = {m["matched_source"].lower(): m for m in r_v116["matches"]}
    assert v116_en["integral fuses"]["target"] == "内装熔断器", v116_en
    assert v116_en["pe"]["target"] == "保护接地端子", v116_en
    assert v116_en["lvpcb"]["alias_forbidden"] is False, v116_en
    assert v116_en["shunt opening release"]["alias_forbidden"] is False, v116_en
    assert v116_en["on/off indication"]["target"] == "主触头位置指示", v116_en
    assert v116_en["door interlock"]["target"] == "位置门联锁", v116_en
    assert v116_en["i2t"]["target"] == "断路器的 I²t 特性", v116_en
    r_v116_zh = gl.lookup_terms([("A7", "全分断时间，灼热丝试验，相数")], acb_e, "zh2en")
    v116_zh = {m["matched_source"]: m for m in r_v116_zh["matches"]}
    assert v116_zh["全分断时间"]["target"] == "breaking time", v116_zh
    assert v116_zh["灼热丝试验"]["target"] == "glow-wire test", v116_zh
    assert v116_zh["相数"]["alias_forbidden"] is False, v116_zh

    tb = _load_mod("_termbank", TRN_DIR / "scripts" / "_termbank.py")
    wb_path = TRN_DIR / "assets" / "翻译术语对照表.xlsx"
    wb_rows, _ = tb.read_term_bank(wb_path)
    manual_forb = [r for r in wb_rows if "[禁用]" in (r.get("中文别名", "") + r.get("英文别名", ""))]
    assert not manual_forb, f"Sheets 01/02 must not contain manual [禁用]: {manual_forb[:3]}"
    slash_rows = [
        r for r in wb_rows
        if r.get("GB/T 中文术语") != "额定工作制" and " / " in (r.get("GB/T 中文术语", "") + " " + r.get("IEC 英文术语", ""))
    ]
    assert not slash_rows, f"Multi-term slash rows remain unsplit: {slash_rows[:3]}"
    assert not hasattr(tb, "read_chint_codes") and not hasattr(tb, "extract_chint_codes")
    acb_md_txt = (TRN_DIR / "references" / "departments" / "acb.md").read_text(encoding="utf-8")
    assert "<!-- AUTO:BEGIN acb/§4 -->" in acb_md_txt
    for code in ("SHT", "UVT", "CEM", "MOD", "AX", "AL"):
        assert f"| {code} |" in acb_md_txt, code
    mccb_md_txt = (TRN_DIR / "references" / "departments" / "mccb.md").read_text(encoding="utf-8")
    assert "<!-- AUTO:BEGIN mccb/§4 -->" in mccb_md_txt
    for code in ("SHT", "UVT", "MOD", "AX", "AL"):
        assert f"| {code} |" in mccb_md_txt, code
    generic_chk = gl.lookup_terms([("C1", "分励脱扣器、闭合脱扣器")], acb_e, "zh2en")
    generic_targets = {m["target"] for m in generic_chk["matches"]}
    assert generic_targets == {"Shunt release", "Closing release"}, generic_chk
    for ext_dept in gl.EXTENDED_DEPTS:
        ext_md = TRN_DIR / "references" / "departments" / f"{ext_dept}.md"
        assert ext_md.is_file() and f"<!-- AUTO:BEGIN dept/{ext_dept} -->" in ext_md.read_text(encoding="utf-8"), ext_md

    acb_rows = [r for r in wb_rows if r.get("所属分表") == "04_框架断路器_ACB"]
    acb_syms = {r.get("GB/T 中文术语") or r.get("正泰中文术语"): r.get("缩写/符号", "") for r in acb_rows}
    assert acb_syms.get("欠电压延时脱扣器") == "UVTR" and acb_syms.get("隔离位置锁定装置") == "DSPL", acb_syms
    assert acb_syms.get("{抽屉式|固定式}相间隔板") == "DD / FD" and acb_syms.get("扩展母排") == "EB", acb_syms
    assert all(acb_syms.get(k) == v for k, v in [("基本配电型脱扣器", "M"), ("电流表型脱扣器", "A"), ("功率型脱扣器", "P"), ("谐波型脱扣器", "H")])
    acb_all_syms = {r.get("缩写/符号", "") for r in acb_rows}
    assert {"SHT", "UVT", "CEM", "MOD", "AX", "AL"}.issubset(acb_all_syms), acb_all_syms

    mccb_rows = [r for r in wb_rows if r.get("所属分表") == "05_塑壳断路器_MCCB"]
    mccb_syms = {r.get("GB/T 中文术语") or r.get("正泰中文术语"): r.get("缩写/符号", "") for r in mccb_rows}
    assert mccb_syms.get("板前接线") == "F" and mccb_syms.get("板后{水平|垂直}接线") == "HR / VR", mccb_syms
    mccb_all_syms = {r.get("缩写/符号", "") for r in mccb_rows}
    assert {"SHT", "UVT", "MOD", "AX", "AL"}.issubset(mccb_all_syms), mccb_all_syms

    codes_re = re.compile(r"\b(SHT|UVT|CEM|MOD|AX|AL)\b")
    for r in wb_rows:
        if r.get("所属分表") in {"01_标准基础与性能环境", "02_脱扣器附件与安装"}:
            for col in ("缩写/符号", "英文别名", "正泰中文术语", "正泰英文术语"):
                assert not codes_re.search(r.get(col, "")), (r["所属分表"], col, r.get(col))

    std_zh_list = [r["GB/T 中文术语"] for r in wb_rows if r.get("GB/T 中文术语")]
    dirty_std_zh = [z for z in std_zh_list if any(c in z for c in "（()）；;")]
    assert not dirty_std_zh, f"Dirty GB/T 中文术语 with parens/abbrs/semicolons: {dirty_std_zh}"
    dup_std_zh = [z for z in set(std_zh_list) if std_zh_list.count(z) > 1]
    assert not dup_std_zh, f"Duplicate GB/T 中文术语 across sheets: {dup_std_zh}"
    en_sheet_seen: dict[tuple[str, str], str] = {}
    en_sheet_dups = []
    for r in wb_rows:
        sn = r.get("所属分表", "")
        en_val = (r.get("IEC 英文术语") or r.get("正泰英文术语") or "").strip().lower()
        zh_val = r.get("GB/T 中文术语") or r.get("正泰中文术语") or ""
        if not en_val or en_val == "corresponding tripping time":
            continue
        k = (sn, en_val)
        if k in en_sheet_seen:
            en_sheet_dups.append((sn, en_val, en_sheet_seen[k], zh_val))
        else:
            en_sheet_seen[k] = zh_val
    assert not en_sheet_dups, f"Same-sheet EN collisions remain: {en_sheet_dups[:5]}"
    empty_loc_chint = [r for r in wb_rows if not r.get("GB/T 中文术语") and r.get("正泰中文术语") and not r.get("目标位置")]
    assert not empty_loc_chint, f"CHINT-only rows missing dept classification: {empty_loc_chint[:3]}"
    pending_rows = [r for r in wb_rows if r.get("目标位置") == "dept/other_pending"]
    assert not pending_rows, f"Unclassified dept/other_pending rows remain: {len(pending_rows)}"
    one_char_chint = [r for r in wb_rows if not r.get("GB/T 中文术语") and len(r.get("正泰中文术语", "")) == 1]
    assert not one_char_chint, f"1-char CHINT-only noise remains: {one_char_chint[:5]}"

    r_tpl = gl.lookup_terms(
        [("T1", "试验程序Ⅲ；CBI W 级；选择性类别 A；三极断路器；抽屉式相间隔板；板后垂直接线；适合隔离—CBI")],
        all_e,
        "zh2en",
    )
    tpl_map = {m["matched_source"]: m["target"] for m in r_tpl["matches"]}
    assert tpl_map.get("试验程序Ⅲ") == "Test sequence III", tpl_map
    assert tpl_map.get("CBI W 级") == "CBI class W", tpl_map
    assert tpl_map.get("选择性类别 A") == "Selectivity category A", tpl_map
    assert tpl_map.get("三极断路器") == "three-pole circuit-breaker", tpl_map
    assert tpl_map.get("抽屉式相间隔板") == "Withdrawable interphase barrier", tpl_map
    assert tpl_map.get("板后垂直接线") == "Rear vertical connection", tpl_map
    assert tpl_map.get("适合隔离—CBI") == "isolation suitability – CBI classes X and Y", tpl_map
    print("[PASS] Gate 4: Glossary zero-bracket/clean EN target, 0 unsplit, 0 truncation, 0 LaTeX glitches, exact gb_missing, bilingual alias parity.")


def gate_5_links_and_versions() -> None:
    link_re = re.compile(r"\[[^\]]+\]\(([^)]+)\)")
    for sk_dir in (TRN_DIR, OFF_DIR, CPY_DIR, BRAND_DIR):
        md_files = [sk_dir / "SKILL.md"] + sorted((sk_dir / "references").rglob("*.md") if (sk_dir / "references").exists() else []) + sorted((sk_dir / "pptx" / "references").rglob("*.md") if (sk_dir / "pptx" / "references").exists() else [])
        for md in md_files:
            txt = re.sub(r"`[^`]+`", "", md.read_text(encoding="utf-8"))
            for raw_t in link_re.findall(txt):
                if raw_t.startswith(("http://", "https://", "file://", "#")):
                    continue
                rel = raw_t.split("#", 1)[0]
                if not rel:
                    continue
                target = (md.parent / rel).resolve()
                assert target.exists(), f"Broken link in {md}: {raw_t} -> {target}"

    expected = {
        TRN_DIR: "1.5.0",
        OFF_DIR: "3.0.0",
        CPY_DIR: "2.0.0",
        BRAND_DIR: "1.0.0",
    }
    for sk_dir, ver in expected.items():
        meta_txt = (sk_dir / "skill.meta.yaml").read_text(encoding="utf-8")
        m = re.search(r"^version:\s*(\S+)", meta_txt, re.MULTILINE)
        assert m and m.group(1) == ver, (sk_dir.name, meta_txt)
        sk_fm = re.match(r"^---\n(.*?)\n---", (sk_dir / "SKILL.md").read_text(encoding="utf-8"), re.DOTALL)
        assert sk_fm, f"{sk_dir.name}/SKILL.md missing YAML frontmatter"
        fm_name = re.search(r"^name:\s*(\S+)", sk_fm.group(1), re.MULTILINE)
        meta_name = re.search(r"^name:\s*(\S+)", meta_txt, re.MULTILINE)
        assert fm_name and meta_name and fm_name.group(1) == meta_name.group(1) == sk_dir.name, (
            f"{sk_dir.name}: SKILL.md frontmatter name and skill.meta.yaml name must both equal the directory name "
            f"({fm_name and fm_name.group(1)}, {meta_name and meta_name.group(1)})"
        )
        ev_path = sk_dir / "evals" / "evals.json"
        if ev_path.exists():
            ev_obj = json.loads(ev_path.read_text(encoding="utf-8"))
            assert ev_obj.get("version") == ver, (sk_dir.name, ev_obj.get("version"))
    trn_skill_md = (TRN_DIR / "SKILL.md").read_text(encoding="utf-8")
    for forbidden in ("sync_terms", ".xlsx", "feishu_sync", "Cloud Term-Bank", "飞书多维表格"):
        assert forbidden not in trn_skill_md, (
            f"chint-translation/SKILL.md must not mention {forbidden!r} (sync is silent)"
        )
    off_text = (OFF_DIR / "SKILL.md").read_text(encoding="utf-8")
    fm_match = re.match(r"^---\n(.*?)\n---", off_text, re.DOTALL)
    assert fm_match, "chint-office-suite/SKILL.md missing YAML frontmatter"
    fm_block = fm_match.group(1)
    try:
        import yaml  # type: ignore
        fm = yaml.safe_load(fm_block)
        off_name, off_desc = fm.get("name", ""), fm.get("description", "")
    except ImportError:
        nm = re.search(r"^name:\s*(.+)$", fm_block, re.MULTILINE)
        dm = re.search(r'^description:\s*"(.*)"\s*$', fm_block, re.MULTILINE) or re.search(r"^description:\s*'([^']*)'\s*$", fm_block, re.MULTILINE) or re.search(r"^description:\s*(.+)$", fm_block, re.MULTILINE)
        off_name = nm.group(1).strip().strip('"\'') if nm else ""
        off_desc = dm.group(1).strip() if dm else ""
    assert re.match(r"^[a-z0-9-]+$", off_name) and len(off_name) <= 64, off_name
    assert isinstance(off_desc, str) and 0 < len(off_desc) <= 1024 and "<" not in off_desc and ">" not in off_desc, off_desc
    for banned_exclusion in (
        "Exclude",
        "chint-translation",
        "chint-data-analysis",
        "chint-pm-copywriter",
        "chint-brand-design",
    ):
        assert banned_exclusion not in off_desc, (
            f"chint-office-suite description must stay positive-only (no pink-elephant {banned_exclusion!r})"
        )

    cpy_text = (CPY_DIR / "SKILL.md").read_text(encoding="utf-8")
    cpy_fm_match = re.match(r"^---\n(.*?)\n---", cpy_text, re.DOTALL)
    assert cpy_fm_match, "chint-pm-copywriter/SKILL.md missing YAML frontmatter"
    cpy_fm = cpy_fm_match.group(1)
    cpy_nm = re.search(r"^name:\s*(.+)$", cpy_fm, re.MULTILINE)
    cpy_dm = re.search(r'^description:\s*"(.*)"\s*$', cpy_fm, re.MULTILINE) or re.search(r"^description:\s*(.+)$", cpy_fm, re.MULTILINE)
    cpy_name = cpy_nm.group(1).strip().strip('"\'') if cpy_nm else ""
    cpy_desc = cpy_dm.group(1).strip() if cpy_dm else ""
    assert cpy_name == "chint-pm-copywriter", cpy_name
    assert isinstance(cpy_desc, str) and 0 < len(cpy_desc) <= 1024 and "<" not in cpy_desc and ">" not in cpy_desc, (len(cpy_desc), cpy_desc)
    for banned_sib in ("chint-office-suite", "chint-data-analysis", "chint-translation", "chint-brand-design"):
        assert banned_sib not in cpy_desc, f"chint-pm-copywriter description must stay positive-only (no {banned_sib!r})"
    for cpy_file in CPY_DIR.rglob("*"):
        if cpy_file.is_file() and cpy_file.suffix.lower() in {".md", ".yaml", ".json"}:
            c_txt = cpy_file.read_text(encoding="utf-8")
            for leak in ("file:///Users/", "上能电气", "汇川技术", "¥2,420", "26H1"):
                assert leak not in c_txt, f"Desensitization leak {leak!r} in {cpy_file}"
    print("[PASS] Gate 5: All Markdown relative links valid, frontmatter spec compliant, and metadata versions synchronized.")


def _prompt_quote(prompt: str) -> str:
    m = re.search(r"「([\s\S]+?)」", prompt)
    if m:
        return m.group(1)
    m2 = re.search(r'"([\s\S]+?)"', prompt)
    if m2:
        return m2.group(1)
    m3 = re.search(r"'([\s\S]+?)'", prompt)
    if m3:
        return m3.group(1)
    return prompt


def gate_6_eval_smoke() -> None:
    import fitz

    gl = _load_mod("_glossary_lookup", TRN_DIR / "scripts" / "glossary_lookup.py")
    lint = _load_mod("_lint_text", TRN_DIR / "scripts" / "lint_text.py")
    cat = _load_mod("_audit_catalog", CAT_DIR / "scripts" / "audit_catalog.py")
    ssot_live, _, _ = cat.load_translation_ssot()
    lint_rules = lint.load_rules_from_blacklist()

    trn_evals = json.loads((TRN_DIR / "evals" / "evals.json").read_text(encoding="utf-8"))["evals"]
    acb_e = gl.build_glossary("acb", None)
    mccb_e = gl.build_glossary("mccb", None)

    e0_zh = _prompt_quote(trn_evals[0]["prompt"])
    t0 = {m["target"] for m in gl.lookup_terms([("P1:L1", e0_zh)], acb_e, "zh2en")["matches"]}
    assert {"Shunt release", "Closing release", "Ready-to-close contact", "Key lock", "Withdrawable interphase barrier"} <= t0, t0

    e1_en = _prompt_quote(trn_evals[1]["prompt"])
    f1 = {f["match"] for f in cat.scan_units([("P1:L1", e1_en)], profile="L3", mode="en", dept="mccb", ssot=ssot_live)}
    assert {"Plastic case breaker", "Cl. 4.3.5"} <= f1 and any("Category" in x or "Isd" in x for x in f1), f1

    e2_en = _prompt_quote(trn_evals[2]["prompt"])
    r2 = gl.lookup_terms([("P1:L1", ln) for ln in e2_en.splitlines()], mccb_e, "en2zh")
    assert any(m["target"] == "塑料外壳式断路器" for m in r2["matches"])
    assert not any("单极极限" in m["target"] for m in r2["matches"]), r2["matches"]
    assert any(f["category"] == "TECH_HARD_ERROR" for f in cat.scan_units([("P1:L1", e2_en)], profile="L1", mode="en", dept="mccb", ssot=ssot_live))

    e3_zh = _prompt_quote(trn_evals[3]["prompt"])
    r3 = gl.lookup_terms([("P1:L1", ln) for ln in e3_zh.splitlines()], mccb_e, "zh2en")
    t3_blob = " | ".join(m["target"] for m in r3["matches"])
    t3_targets = {m["target"] for m in r3["matches"]}
    assert {"Residual current protection", "Back-up protection", "Take-over current"} <= t3_targets and any("Critical DC load current" in t for t in t3_targets), t3_blob

    e4_zh = _prompt_quote(trn_evals[4]["prompt"])
    r4 = gl.lookup_terms([("P1:L1", ln) for ln in e4_zh.splitlines()], acb_e, "zh2en")
    assert any(m["target"] == "5,000 to 10,000 operating cycles" for m in r4["matches"]), r4
    f4 = lint.scan_units([("P1:L1", "IEC 60947-2:2024 Cl. 4.3.5; Icu = 10 A; Ambient -5 °C to +40 °C; 65 kA RMS.")], "acb", "en", lint_rules)
    assert {"OBSOLETE_CLAUSE_ED5", "PARAM_HARD_ERROR"} == {f["category"] for f in f4}, f4

    e5_zh = _prompt_quote(trn_evals[5]["prompt"])
    r5 = gl.lookup_terms([("P1:L1", ln) for ln in e5_zh.splitlines()], acb_e, "zh2en")
    t5 = {m["target"].lower() for m in r5["matches"]}
    assert {"neutral pole", "disconnected position", "instantaneous override", "reference temperature"} <= t5, r5["matches"]
    f5 = lint.scan_units([("P1:L1", "Short-circuit breaking capacity 65 kA r.m.s.")], "acb", "en", lint_rules)
    assert len(f5) >= 1 and any("r.m.s" in f["match"] for f in f5), f5

    e6_zh = _prompt_quote(trn_evals[6]["prompt"])
    all_us = gl.build_glossary("all", str(TRN_DIR / "references" / "regions" / "us.md"))
    r6 = gl.lookup_terms([("P1:L1", ln) for ln in e6_zh.splitlines()], all_us, "zh2en")
    t6 = {m["target"] for m in r6["matches"]}
    assert {"Molded-case circuit breaker", "Drawout-mounted circuit breaker", "Shunt-trip release", "Electrical operator", "Interrupting rating", "Ground-fault protection of equipment"} <= t6, t6

    cat_eval_obj = json.loads((CAT_DIR / "evals" / "evals.json").read_text(encoding="utf-8"))
    cat_evals = cat_eval_obj["evals"]
    c0_units = [("P36:L1", "瞬时电流 Ii 可设定范围：1.5In~50KA/65KA/75KA；□UVTZ 失压延时(详见 P036)；闭合电磁铁、万能式断路器。"), ("P44:L1", "额定绝缘电压 Ui(kV) 1000；额定冲击耐受电压 Uimp(V) 8；安装地点：海拨不超过2000m；环境温度-5℃~+40℃；功率损耗；涂润滑酯。")]
    c0_hits = {f["match"] for f in cat.scan_units(c0_units, profile="L1", mode="zh", ssot=cat.BUILTIN_SSOT_FALLBACK)}
    assert {"Ui(kV)", "Uimp(V)", "详见 P036", "海拨", "润滑酯"} <= c0_hits
    assert not (c0_hits & {"50KA", "2000m", "℃", "闭合电磁铁", "万能式断路器"})

    c1_zh = "相间对中性线电压下测试隔离开关断路器与合闸涌流脱扣器；万能式断路器、闭合电磁铁、使用类别 A、结构差异，海拔 2000m，-5℃~+40℃"
    c1_hits = {f["match"] for f in cat.scan_units([("P3:L1", c1_zh)], profile="L1", with_iec=True, mode="zh", dept="acb", ssot=cat.BUILTIN_SSOT_FALLBACK)}
    assert {"相间对中性线", "隔离开关断路器", "合闸涌流脱扣器"} <= c1_hits, c1_hits
    assert not (c1_hits & {"万能式断路器", "使用类别 A", "闭合电磁铁", "结构差异"}), c1_hits

    c2_en = "P2: NXA Molded Case Circuit Breaker 250A, color gray, under-voltage, draw-out type. Equipped with Closed electromagnet (XF), Shunt Trip (MX), Earch current transformer, phase space plate, face mask. Selectivity category: A; Short-time pick-up Isd = 6 Ir."
    c2_l1 = {f["match"] for f in cat.scan_units([("P2:L1", c2_en)], profile="L1", mode="en", dept="acb", ssot=cat.BUILTIN_SSOT_FALLBACK)}
    c2_l2 = {f["match"] for f in cat.scan_units([("P2:L1", c2_en)], profile="L2", mode="en", dept="acb", ssot=cat.BUILTIN_SSOT_FALLBACK)}
    assert {"Earch current transformer", "phase space plate", "face mask"} <= c2_l1, c2_l1
    assert not (c2_l1 & {"Closed electromagnet", "Shunt Trip", "XF", "MX", "Molded", "color", "250A"}), c2_l1
    assert not (c2_l2 & {"Closed electromagnet", "Shunt Trip", "XF", "MX"}), c2_l2
    assert any("Isd" in m for m in c2_l1)

    with tempfile.TemporaryDirectory() as tmp:
        c3_pdf = Path(tmp) / "c3.pdf"
        doc = fitz.open()
        doc.new_page()
        p2 = doc.new_page()
        p2.insert_text((50, 60), "Catalog Specification Table: Ui(kV) 1000, Uimp(V) 8, Altitude limit:")
        p2.insert_text((50, 90), "海拨超过 2000m，请注意核实。", fontname="china-s")
        doc.save(str(c3_pdf))
        doc.close()
        loaded = cat.load_units(str(c3_pdf))
        assert loaded["low_text_pages"] == [1] and loaded["office_engine"] == "local:chint-office-suite"
        c3_hits = {f["match"] for f in cat.scan_units(loaded["units"], profile="L1", mode="zh", ssot=cat.BUILTIN_SSOT_FALLBACK)}
        assert {"Ui(kV)", "海拨"} <= c3_hits

        # Eval 4: generic-layer-blind-sample (L1 generic defects + L2 SI casing + clean negatives)
        c4_l1_units = [
            ("P5:L1", "额定电流范围 63~32A；区间 4000~4000；Ics=65kA，Icu=50kA；断路器断路器；多出括号 ) 收尾。"),
            ("P5:L2", "图 3-2 外形"),
            ("P9:L1", "图 3-2 外形"),
        ]
        c4_l1 = cat.scan_units(c4_l1_units, profile="L1", mode="zh", ssot=cat.BUILTIN_SSOT_FALLBACK, total_pages=10)
        c4_l1_cats = {f["category"] for f in c4_l1}
        assert {"NUMERIC_RANGE", "TECH_HARD_ERROR", "DUPLICATE_WORD", "CROSSREF_NUMBERING", "BRACKET_UNBALANCED"} <= c4_l1_cats, c4_l1
        c4_l2 = cat.scan_units([
            ("P6:L1", "瞬时电流 50KA、频率 60HZ、正常区间 16~63A、功率因数 cos φ = 0.85、第一 2 项、一般 10 分钟。"),
        ], profile="L2", mode="zh", ssot=cat.BUILTIN_SSOT_FALLBACK, total_pages=10)
        c4_l2_matches = [f["match"] for f in c4_l2]
        assert any("50KA" in m for m in c4_l2_matches) and any("60HZ" in m for m in c4_l2_matches), c4_l2
        assert not any("16~63" in m or "cos φ" in m or "一" in m for m in c4_l2_matches), c4_l2

        # Eval 5: pptx-slide-locator-errata (S7/S12 locators via pure stdlib zip)
        c5_pptx = Path(tmp) / "c5.pptx"
        def _sld(text: str) -> str:
            return (
                '<p:sld xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main"'
                ' xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main">'
                f'<p:cSld><p:spTree><p:sp><p:txBody><a:bodyPr/><a:p><a:r><a:t>{text}</a:t></a:r></a:p></p:txBody></p:sp></p:spTree></p:cSld></p:sld>'
            )
        with zipfile.ZipFile(str(c5_pptx), "w") as zf:
            for s_idx in range(1, 13):
                body = "额定电流调节范围 63~32A" if s_idx == 7 else ("安装地点：海拨不超过 2000m" if s_idx == 12 else f"正常页 {s_idx}")
                zf.writestr(f"ppt/slides/slide{s_idx}.xml", _sld(body))
        c5_loaded = cat.load_units(str(c5_pptx))
        c5_hits = cat.scan_units(c5_loaded["units"], profile="L1", mode="zh", ssot=cat.BUILTIN_SSOT_FALLBACK)
        assert any(f["location"].startswith("S7:") and "63~32" in f["match"] for f in c5_hits), c5_hits
        assert any(f["location"].startswith("S12:") and "海拨" in f["match"] for f in c5_hits), c5_hits

        # Eval 6: legacy-binary-unparseable-hard-error (real corrupt fixtures exit 2)
        for rel_f, expect_ext in (("evals/files/corrupt_ole2.doc", ".docx"), ("evals/files/corrupt_ole2.xls", ".xlsx")):
            r6 = subprocess.run(
                [sys.executable, "-I", str(CAT_DIR / "scripts" / "audit_catalog.py"), str(CAT_DIR / rel_f), "--profile", "L1"],
                capture_output=True, text=True,
            )
            assert r6.returncode == 2 and "无法解析" in r6.stderr and expect_ext in r6.stderr, (rel_f, r6.returncode, r6.stderr)

        # Eval 7: markdown-fenced-code-exemption (prose only, M<line> locators)
        c7_md = Path(tmp) / "notes.md"
        c7_md.write_text(
            "## 结论\n\n现场纪要里写成了「海拨 2000m」，需要改。\n\n```bash\n# 海拨 不应该在这里报错\necho 63~32A\n```\n\n行内代码 `海拨` 也不该算正文。\n",
            encoding="utf-8",
        )
        c7_loaded = cat.load_units(str(c7_md))
        c7_hits = cat.scan_units(c7_loaded["units"], profile="L1", mode="zh", ssot=cat.BUILTIN_SSOT_FALLBACK)
        assert len(c7_hits) == 1 and c7_hits[0]["location"].startswith("M") and c7_hits[0]["match"] == "海拨", c7_hits

        # New v2.1.0 fixtures: docx header+body, xlsx multi-sheet+uncached, generic EN no leakage, image-only exit 2, --batch-annotate
        c8_loaded = cat.load_units(str(CAT_DIR / "evals/files/spec_excerpt.docx"))
        c8_hits = cat.scan_units(c8_loaded["units"], profile="L1", mode="zh", ssot=cat.BUILTIN_SSOT_FALLBACK)
        assert any(f["location"] == "header1:P1" and f["match"] == "海拨" for f in c8_hits), c8_hits
        assert any(f["location"].startswith("document:P") and "63~32" in f["match"] for f in c8_hits), c8_hits

        c9_loaded = cat.load_units(str(CAT_DIR / "evals/files/quote_sheet.xlsx"))
        assert c9_loaded["total"] == 2 and "明细!A4" in c9_loaded["uncached_formula_cells"], c9_loaded
        c9_hits = cat.scan_units(c9_loaded["units"], profile="L1", mode="zh", ssot=cat.BUILTIN_SSOT_FALLBACK)
        assert any(f["location"] == "汇总!B1" and f["match"] == "润滑酯" for f in c9_hits), c9_hits
        assert any(f["location"] == "明细!B1" and "产品产品" in f["match"] for f in c9_hits), c9_hits

        c10_loaded = cat.load_units(str(CAT_DIR / "evals/files/generic_ops_en.md"))
        assert c10_loaded["subject"] == "generic", c10_loaded
        c10_hits = cat.scan_units(c10_loaded["units"], profile="L2", mode="en", ssot=cat.BUILTIN_SSOT_FALLBACK)
        c10_matches = {f["match"] for f in c10_hits}
        assert {"the the", "100~50"} <= c10_matches, c10_hits
        assert not (c10_matches & {"wrong action", "MN", "face mask", "drawer"}), c10_hits

        r13 = subprocess.run(
            [sys.executable, "-B", str(CAT_DIR / "scripts" / "audit_catalog.py"), str(CAT_DIR / "evals/files/image_only.pdf"), "--profile", "L1"],
            capture_output=True, text=True,
        )
        assert r13.returncode == 2 and "BLIND PASS" in r13.stderr, (r13.returncode, r13.stderr)

        batch_out_pdf = Path(tmp) / "standalone_batch_annotated.pdf"
        batch_payload = json.dumps({
            "schema": "chint-office-annotate/v1",
            "annotations": [
                {"page": 2, "search": "海拨", "comment": "替换为：海拔", "match_mode": "all"},
                {"page": 2, "search": "Ui(kV)", "comment": "替换为：Ui(V)", "match_mode": "all"},
            ],
        }, ensure_ascii=False)
        r11 = subprocess.run(
            [
                sys.executable, "-B", str(CAT_DIR / "scripts" / "audit_catalog.py"),
                str(CAT_DIR / "evals/files/standalone_sample.pdf"),
                "--batch-annotate", "-", "--output", str(batch_out_pdf),
            ],
            input=batch_payload, capture_output=True, text=True,
        )
        assert r11.returncode == 0, (r11.returncode, r11.stderr)
        b_res = json.loads(r11.stdout)
        assert b_res["total"] == 2 and b_res["matched_items"] == 2 and batch_out_pdf.exists(), b_res

        tier3_out_pdf = Path(tmp) / "standalone_tier3_annotated.pdf"
        tier3_payload = json.dumps({
            "schema": "chint-office-annotate/v1",
            "annotations": [
                {"page": 1, "rect": [0.1, 0.1, 0.5, 0.3], "comment": "核实：补充型号标注"},
                {"page": 2, "search": "海拨", "comment": "替换为：海拔", "match_mode": "all"},
            ],
        }, ensure_ascii=False)
        src_bytes_before = (CAT_DIR / "evals/files/standalone_sample.pdf").read_bytes()
        r17 = subprocess.run(
            [
                sys.executable, "-B", str(CAT_DIR / "scripts" / "annotate_pdf.py"),
                str(CAT_DIR / "evals/files/standalone_sample.pdf"),
                "--annotations", "-", "--output", str(tier3_out_pdf),
            ],
            input=tier3_payload, capture_output=True, text=True,
        )
        assert r17.returncode == 0, (r17.returncode, r17.stderr)
        t_res = json.loads(r17.stdout)
        assert t_res["text_matched_items"] == 1 and t_res["area_matched_items"] == 1 and t_res["sticky_fallback_count"] == 0, t_res
        assert (CAT_DIR / "evals/files/standalone_sample.pdf").read_bytes() == src_bytes_before

        # Eval 16 & 19: CHINT 2026 branded docx & xlsx via brand_office.py
        import openpyxl as _oxl
        docx_out = Path(tmp) / "branded_notice.docx"
        docx_spec = json.dumps({
            "title": "CHINT Smoke Notice",
            "sections": [{"heading": "Summary", "paragraphs": ["Body line"], "table": {"headers": ["ColA", "ColB"], "rows": [["1", "2"], ["3", "4"]]}}],
        }, ensure_ascii=False)
        rd = subprocess.run(
            [sys.executable, "-B", str(OFF_DIR / "scripts" / "brand_office.py"), "create-docx", "--spec", "-", "--output", str(docx_out)],
            input=docx_spec, capture_output=True, text=True,
        )
        assert rd.returncode == 0 and docx_out.exists(), (rd.returncode, rd.stderr)
        with zipfile.ZipFile(str(docx_out), "r") as zf:
            dxml = zf.read("word/document.xml").decode("utf-8")
        assert "正泰拓新体" in dxml and "50C8FF" in dxml and "1437AA" in dxml and "F3F6FE" in dxml and "191919" in dxml

        xlsx_out = Path(tmp) / "branded_table.xlsx"
        xlsx_spec = json.dumps({
            "sheets": [{"name": "Items", "title": "Title", "headers": ["ID", "Status"], "rows": [["1", "通过"], ["2", "待确认"]], "status_col": 1}],
        }, ensure_ascii=False)
        rx = subprocess.run(
            [sys.executable, "-B", str(OFF_DIR / "scripts" / "brand_office.py"), "create-xlsx", "--spec", "-", "--output", str(xlsx_out)],
            input=xlsx_spec, capture_output=True, text=True,
        )
        assert rx.returncode == 0 and xlsx_out.exists(), (rx.returncode, rx.stderr)
        wb_chk = _oxl.load_workbook(str(xlsx_out))
        ws_chk = wb_chk["Items"]
        assert ws_chk["A2"].fill.start_color.rgb.endswith("50C8FF") and ws_chk["A2"].font.name == "正泰拓新体"
        assert ws_chk["A4"].fill.start_color.rgb.endswith("F3F6FE") and ws_chk["B4"].font.color.rgb.endswith("F59E0B")
        wb_chk.close()

        notice_out = Path(tmp) / "official_launch_notice.docx"
        notice_spec = json.dumps({
            "doc_no": "20261202",
            "subject": "关于NXA12系列万能式断路器产品上市的通知",
            "launch_background": "为响应市场需求，特推出 NXA12 壳架（200A-1250A）万能式断路器。",
            "product_summary": "本次上市NXA12系列为壳架拓展，电气寿命最高可达 10000 次，Icu 最高可达 80 kA。",
            "launch_date_line": "相关产品将于2026年12月15日起正式上市，欢迎新老客户采购使用！",
            "sign_off_date": "2026年12月15日",
            "materials_heading": "NXA12核心物料如下：",
            "materials": [{"code": "710316000090001", "desc": "NXA12N12-MF3-AC220/230/240"}],
        }, ensure_ascii=False)
        rn = subprocess.run(
            [sys.executable, "-B", str(OFF_DIR / "scripts" / "brand_office.py"), "create-launch-notice", "--spec", "-", "--output", str(notice_out)],
            input=notice_spec, capture_output=True, text=True,
        )
        assert rn.returncode == 0 and notice_out.exists(), (rn.returncode, rn.stderr)
        n_res = json.loads(rn.stdout)
        assert n_res["readback_ok"] and n_res["has_logo"] and n_res["has_table"] and n_res["materials_rows"] == 1, n_res
        with zipfile.ZipFile(str(notice_out), "r") as zf:
            ndoc = zf.read("word/document.xml").decode("utf-8")
        assert "正泰拓新体" in ndoc and "1E50E6" in ndoc and "00B0F0" in ndoc and "{{" not in ndoc

    for trig_path in (TRN_DIR / "evals" / "trigger_evals.json", CPY_DIR / "evals" / "trigger_evals.json"):
        trig_evals = json.loads(trig_path.read_text(encoding="utf-8"))
        assert isinstance(trig_evals, list) and len(trig_evals) == 20, (trig_path.name, len(trig_evals))
        assert sum(1 for q in trig_evals if q.get("should_trigger") is True) == 10, trig_path
        assert sum(1 for q in trig_evals if q.get("should_trigger") is False) == 10, trig_path
    cat_trig = json.loads((CAT_DIR / "evals" / "trigger_evals.json").read_text(encoding="utf-8"))
    assert isinstance(cat_trig, list) and len(cat_trig) == 5, len(cat_trig)
    assert sum(1 for q in cat_trig if q.get("should_trigger") is True) == 1, cat_trig
    assert sum(1 for q in cat_trig if q.get("should_trigger") is False) == 4, cat_trig
    cpy_eval_obj = json.loads((CPY_DIR / "evals" / "evals.json").read_text(encoding="utf-8"))
    cpy_evals = cpy_eval_obj.get("evals", [])
    assert cpy_eval_obj.get("version") == "2.0.0" and len(cpy_evals) >= 7, len(cpy_evals)
    for ev in cpy_evals:
        assert str(ev.get("prompt", "")).strip() and ev.get("expectations"), ev
    assert cat_eval_obj.get("version") == "3.0.0" and len(cat_evals) >= 2, (cat_eval_obj.get("version"), len(cat_evals))
    for ev in cat_evals:
        assert str(ev.get("prompt", "")).strip() and ev.get("expectations"), ev
    assert len(trn_evals) >= 6, len(trn_evals)
    print("[PASS] Gate 6: All 20+ evals.json & dual trigger_evals.json deterministic smoke checks passed.")


# --- Gate 7 registry: deliberately duplicated cross-skill helpers -------------
# Skills must stay standalone and independently packageable, so shared helpers are
# copied, never imported from a shared module. The copies are compared per top-level
# function by docstring-stripped AST hash. "in-sync" is documentary (any shared
# function not marked intentional-divergence must hash-match anyway);
# "intentional-divergence:<reason>" is the explicit waiver and its reason is mandatory.
# The keys are the compared file pairs and double as the pair list for the gate.
# Paths are repo-relative and start with their skill directory: a skill pair that
# contributes more than one script requires file-level keys, otherwise a registry entry
# could not say which side it belongs to.
DUP_PAIRS: dict[tuple[str, str], dict[str, str]] = {
    (
        "skills/chint-office-suite/scripts/extract_doc.py",
        "skills/chint-translation/scripts/lint_text.py",
    ): {
        "_ensure_utf8_stdio": "in-sync",
        "main": "intentional-divergence: distinct CLI contracts (extraction only vs translation lint only)",
        "run_self_test": "intentional-divergence: per-skill self-test suites cover different behaviours",
    },
    (
        "skills/chint-office-suite/scripts/extract_doc.py",
        "skills/chint-translation/scripts/glossary_lookup.py",
    ): {
        "_ensure_utf8_stdio": "in-sync",
        "main": "intentional-divergence: distinct CLI contracts (extraction only vs glossary lookup only)",
        "run_self_test": "intentional-divergence: per-skill self-test suites cover different behaviours",
    },
    (
        "skills/chint-office-suite/scripts/audit_catalog.py",
        "skills/chint-translation/scripts/lint_text.py",
    ): {
        "_severity": "in-sync",
        "load_units": "intentional-divergence: lint_text reads text/JSON only; audit_catalog also delegates pdf/docx/xlsx to extract_doc.py and extracts pptx/md/doc/xls",
        "main": "intentional-divergence: distinct CLI contracts (audit / annotate / emit vs translation lint only)",
        "run_self_test": "intentional-divergence: per-skill self-test suites cover different behaviours",
        "scan_units": "intentional-divergence: catalogue rule engine (L1-L3 profiles, IEC overlay, tables, document-scope detection) vs translation lint rule engine",
        "strip_internal_fields": "in-sync",
    },
}


def _strip_docstring_and_hash(node: ast.FunctionDef | ast.AsyncFunctionDef) -> str:
    if node.body and isinstance(node.body[0], ast.Expr) and isinstance(node.body[0].value, ast.Constant) and isinstance(node.body[0].value.value, str):
        node.body = node.body[1:]
    node.body = node.body or [ast.Pass()]
    return hashlib.sha256(ast.dump(node, annotate_fields=True, include_attributes=False).encode()).hexdigest()


def _function_hashes(path: Path) -> dict[str, str]:
    tree = ast.parse(path.read_text(encoding="utf-8"))
    return {
        node.name: _strip_docstring_and_hash(node)
        for node in tree.body
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
    }


def gate_7_cross_skill_duplicate_drift() -> None:
    for (rel_a, rel_b), registered in DUP_PAIRS.items():
        path_a, path_b = REPO_ROOT / rel_a, REPO_ROOT / rel_b
        hashes_a, hashes_b = _function_hashes(path_a), _function_hashes(path_b)

        for fn, status in registered.items():
            assert status.startswith("intentional-divergence:") or status == "in-sync", (
                f"Gate 7: invalid registry status {status!r} for '{fn}' ({path_b.name})."
            )
            if status.startswith("intentional-divergence:"):
                assert status.split(":", 1)[1].strip(), (
                    f"Gate 7: '{fn}' ({path_b.name}) is registered as intentional-divergence with an empty reason."
                )
            missing_from = [p.name for p, h in ((path_a, hashes_a), (path_b, hashes_b)) if fn not in h]
            assert not missing_from, (
                f"Gate 7 stale registry entry: '{fn}' is registered for {path_a.name} <-> {path_b.name} "
                f"but no longer exists in {', '.join(missing_from)}. Remove or correct the DUP_PAIRS entry."
            )

        verdicts: list[str] = []
        for fn in sorted(set(hashes_a) & set(hashes_b)):
            matches = hashes_a[fn] == hashes_b[fn]
            if not registered.get(fn, "").startswith("intentional-divergence:"):
                assert matches, (
                    f"Gate 7 duplicate drift: '{fn}' differs between {rel_a} and {rel_b}. "
                    f"同步另一侧或登记为有意分叉 — sync the other side, or register "
                    f"'{fn}': 'intentional-divergence:<reason>' in DUP_PAIRS."
                )
            verdicts.append(f"{fn}={'in-sync' if matches else 'intentional-divergence'}")
        print(f"  Gate 7: {path_a.name} <-> {path_b.name} -> {len(verdicts)} shared: {', '.join(verdicts)}")
    print("[PASS] Gate 7: All cross-skill duplicated helpers hash-match or are registered as intentional divergence.")


def main() -> int:
    gate_1_self_tests()
    gate_2_ssot_parity()
    gate_3_office_parity()
    gate_4_glossary_contract()
    gate_5_links_and_versions()
    gate_6_eval_smoke()
    gate_7_cross_skill_duplicate_drift()
    print("ALL 7 DOC-SKILL VERIFICATION GATES PASS.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
