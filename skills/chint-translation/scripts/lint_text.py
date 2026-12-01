#!/usr/bin/env python3
"""Pure-stdlib data-driven IEC 60947-2:2024 & GB/T 14048.2—2020 translation linter."""
from __future__ import annotations

import argparse
import importlib.util
import json
import re
import sys
from pathlib import Path

SKILL_ROOT = Path(__file__).resolve().parent.parent
BLACKLIST_FILE = SKILL_ROOT / "references" / "audit_blacklist.md"


def _ensure_utf8_stdio() -> None:
    """Force UTF-8 on stdio streams so piped JSON/text works on Windows cp936 consoles."""
    for stream in (sys.stdin, sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            try:
                stream.reconfigure(encoding="utf-8")
            except (AttributeError, OSError, ValueError):
                pass


ED5_CLAUSE_RE = re.compile(
    r"(?:(?:Cl\.|Clause|subclause)\s*|(?:IEC\s*60947-2(?::20(?:1[0-9]|0[0-9]))?)\s+)"
    r"(?:2\.(?:[1-9]|1\d|2[0-3])(?:\.\d+)?|4\.3\.[1-6](?:\.\d+)?|4\.[6-8](?:\.\d+)?|7\.[12](?:\.\d+)?|8\.3\.[1-9](?:\.\d+)?|8\.[45](?:\.\d+)?)\b",
    re.IGNORECASE,
)
ED5_GUARD_TAGS = ("60947-1", "60947-3", "14048.2", "GB/T", "GB ")


def _split_md_row(line: str) -> list[str]:
    s = line.strip()
    if s.startswith("|"):
        s = s[1:]
    if s.endswith("|") and not s.endswith(r"\|"):
        s = s[:-1]
    cells: list[str] = []
    buf: list[str] = []
    in_code = False
    i = 0
    while i < len(s):
        ch = s[i]
        if ch == "\\" and i + 1 < len(s) and s[i + 1] in {"|", "`"}:
            buf.append(s[i : i + 2])
            i += 2
            continue
        if ch == "`":
            in_code = not in_code
            buf.append(ch)
        elif ch == "|" and not in_code:
            cells.append("".join(buf).strip())
            buf = []
        else:
            buf.append(ch)
        i += 1
    cells.append("".join(buf).strip())
    return cells


def _clean_display(text: str) -> str:
    s = text.replace("**", "").replace("`", "").replace("\\|", "|")
    s = re.sub(r"\*([^*]+)\*", r"\1", s)
    return re.sub(r"\s+", " ", s).strip()


def _extract_backtick_tokens(cell: str) -> list[str]:
    clean_cell = re.sub(r"\*\([^)]*\)\*", "", cell)
    tokens = [t.strip().replace("\\|", "|") for t in re.findall(r"`([^`]+)`", clean_cell)]
    return [t for t in tokens if t]


def _compile_en_pattern(token: str) -> str:
    return rf"\b{re.escape(token)}\b"


def _compile_competitor_pattern(token: str) -> str:
    if token.startswith("(") and token.endswith(")"):
        return re.escape(token)
    if " " in token:
        esc = re.escape(token).replace(r"\ ", r"\s+")
        return rf"\b{esc}\b"
    return rf"(?<![A-Za-z0-9\-]){re.escape(token)}(?![A-Za-z0-9\-])"


def load_rules_from_blacklist(md_path: Path | None = None) -> dict[str, list[tuple[str, str]]]:
    """Parse substantive blacklists, competitor codes, and ZH redlines from audit_blacklist.md."""
    path = md_path or BLACKLIST_FILE
    if not path.is_file():
        raise FileNotFoundError(f"Blacklist SSOT not found: {path}")

    rules: dict[str, list[tuple[str, str]]] = {
        "BLACKLIST_COMMON": [],
        "BLACKLIST_ACB": [],
        "BLACKLIST_MCCB": [],
        "COMPETITOR_RULES_COMMON": [],
        "COMPETITOR_RULES_ACB": [],
        "STD_CONCEPT_ZH": [],
        "STD_STATUTORY_ZH": [],
    }
    section_num = 0
    in_table = False
    saw_sep = False

    for raw_line in path.read_text(encoding="utf-8").splitlines():
        s = raw_line.strip()
        if s.startswith("## "):
            m = re.match(r"##\s*(\d+)\.", s)
            section_num = int(m.group(1)) if m else 0
            in_table = False
            saw_sep = False
            continue
        if not s.startswith("|"):
            in_table = False
            saw_sep = False
            continue
        cells = _split_md_row(s)
        if all(re.fullmatch(r":?-{2,}:?", c.replace(" ", "")) for c in cells if c):
            saw_sep = True
            continue
        if not in_table:
            in_table = True
            continue
        if not saw_sep or len(cells) < 3:
            continue

        if section_num == 1:
            fix = _clean_display(cells[2])
            for tok in _extract_backtick_tokens(cells[0]):
                rules["BLACKLIST_COMMON"].append((_compile_en_pattern(tok), fix))
        elif section_num == 2:
            scope = _clean_display(cells[0]).lower()
            fix = _clean_display(cells[2])
            bucket = "COMPETITOR_RULES_ACB" if scope == "acb" else "COMPETITOR_RULES_COMMON"
            for tok in _extract_backtick_tokens(cells[1]):
                rules[bucket].append((_compile_competitor_pattern(tok), fix))
        elif section_num == 3:
            rtype = _clean_display(cells[0])
            fix = _clean_display(cells[2])
            for pat in _extract_backtick_tokens(cells[1]):
                if rtype == "STD_CONCEPT_ERROR":
                    rules["STD_CONCEPT_ZH"].append((pat, fix))
                elif rtype == "GB_STATUTORY_ZH":
                    rules["STD_STATUTORY_ZH"].append((pat, fix))
        elif section_num == 4:
            fix = _clean_display(cells[2])
            for tok in _extract_backtick_tokens(cells[0]):
                rules["BLACKLIST_ACB"].append((_compile_en_pattern(tok), fix))
        elif section_num == 5:
            fix = _clean_display(cells[2])
            for tok in _extract_backtick_tokens(cells[0]):
                rules["BLACKLIST_MCCB"].append((_compile_en_pattern(tok), fix))

    return rules


def load_units(source: str) -> dict:
    raw = sys.stdin.read() if source == "-" else Path(source).read_text(encoding="utf-8", errors="replace")
    stripped = raw.lstrip()
    if stripped.startswith("{"):
        try:
            obj = json.loads(raw)
            if isinstance(obj, dict) and obj.get("schema") == "chint-office-extract/v1":
                units = [(str(u["location"]), str(u["text"])) for u in obj.get("units", [])]
                return {
                    "source": obj.get("source", source),
                    "total": obj.get("total_units", len(units)),
                    "scanned": obj.get("scanned_units", len(units)),
                    "low_text_pages": obj.get("low_text_pages", []),
                    "units": units,
                }
        except json.JSONDecodeError:
            pass
    lines = raw.splitlines()
    units = [(f"Line {i}", l) for i, l in enumerate(lines, 1) if l.strip()]
    return {"source": source, "total": len(lines), "scanned": len(lines), "low_text_pages": [], "units": units}


HIGH_CATS = {
    "BLACKLIST_CHINGLISH_UL",
    "COMPETITOR_CODE",
    "TECH_CONTRADICTION",
    "OBSOLETE_CLAUSE_ED5",
    "STD_CONCEPT_ERROR",
    "GB_STATUTORY_ZH",
    "UNRESOLVED_SLOT",
    "PARAM_HARD_ERROR",
    "UNIT_CONVENTION",
}


def _severity(cat: str) -> str:
    return "HIGH" if cat in HIGH_CATS else "MEDIUM"


def _to_ka(val_str: str, unit: str) -> float:
    val = float(val_str)
    return val / 1000.0 if unit.upper() == "A" else val


def _to_v(val_str: str, unit: str) -> float:
    val = float(val_str)
    return val * 1000.0 if unit.lower() == "kv" else val


def _scan_param_hard_errors(loc: str, txt: str, add_fn) -> None:
    for m in re.finditer(r"\b\d+(?:\.\d+)?\s*kA\s*r\.m\.s\.?", txt, re.IGNORECASE):
        add_fn(
            loc,
            "UNIT_CONVENTION",
            m.group(0).strip(),
            "IEC 60947-2:2024 uses bare kA (or kA RMS in Table 1 / Fig. K.2–K.6), never dotted r.m.s.",
            txt,
        )

    # 1. Breaking / withstand / conditional short-circuit currents expressed in bare A instead of kA
    for m in re.finditer(
        r"\b(Icu1|Icu|Ics|Icw|Icm|Isu|Icc)\b(?![A-Za-z0-9_])[^;\n]{0,24}?(?:=|:|\s)\s*(\d+(?:\.\d+)?)\s*A(?![A-Za-z])",
        txt,
    ):
        sym, val_s = m.group(1), m.group(2)
        val = float(val_s)
        if 1.0 <= val < 1000.0:
            add_fn(
                loc,
                "PARAM_HARD_ERROR",
                m.group(0).strip(),
                f"Suspected unit error: {sym} expressed in A ({val_s} A) instead of kA — flag in Pending Verification List without modifying source value",
                txt,
            )

    # 2. Uimp unit drop (e.g. Uimp = 8 V) or extreme kV typo (e.g. Uimp = 8000 kV)
    for m in re.finditer(
        r"\bU_?\{?imp\}?\b(?![A-Za-z0-9_])[^;\n]{0,24}?(?:=|:|\s)\s*(\d+(?:\.\d+)?)\s*(k?V)\b",
        txt,
        re.IGNORECASE,
    ):
        val = float(m.group(1))
        unit = m.group(2)
        if (unit.upper() == "V" and val <= 25.0) or (unit.lower() == "kv" and val >= 1000.0):
            add_fn(
                loc,
                "PARAM_HARD_ERROR",
                m.group(0).strip(),
                "Suspected Uimp unit/magnitude error (typically kV, e.g. 4–12 kV) — flag in Pending Verification List without modifying source value",
                txt,
            )

    # 3. Ui / Ue expressed in kV with V-scale value (e.g. Ui = 1000 kV)
    for m in re.finditer(
        r"\b(Ui|Ue)\b(?![A-Za-z0-9_])[^;\n]{0,24}?(?:=|:|\s)\s*(\d+(?:\.\d+)?)\s*kV\b",
        txt,
    ):
        val = float(m.group(2))
        if val >= 100.0:
            add_fn(
                loc,
                "PARAM_HARD_ERROR",
                m.group(0).strip(),
                f"Suspected {m.group(1)} unit error ({m.group(2)} kV instead of V) — flag in Pending Verification List without modifying source value",
                txt,
            )


def _scan_block_param_relations(items: list[tuple[str, str]], add_fn) -> None:
    icu_pat = re.compile(r"\bIcu\b[^;\n]{0,20}?(?:=|:|\s)\s*(\d+(?:\.\d+)?)\s*(k?A)\b", re.IGNORECASE)
    ics_pat = re.compile(r"\bIcs\b[^;\n]{0,20}?(?:=|:|\s)\s*(\d+(?:\.\d+)?)\s*(k?A)\b", re.IGNORECASE)
    ui_pat = re.compile(r"\bUi\b[^;\n]{0,20}?(?:=|:|\s)\s*(\d+(?:\.\d+)?)\s*(k?V)\b", re.IGNORECASE)
    ue_pat = re.compile(r"\bUe\b[^;\n]{0,20}?(?:=|:|\s)\s*(\d+(?:\.\d+)?)\s*(k?V)\b", re.IGNORECASE)

    for idx, (loc, txt) in enumerate(items):
        win_blob = "\n".join(t for _, t in items[idx : min(len(items), idx + 3)])
        m_icu = icu_pat.search(txt)
        m_ics = ics_pat.search(win_blob)
        if m_icu and m_ics:
            icu_ka = _to_ka(m_icu.group(1), m_icu.group(2))
            ics_ka = _to_ka(m_ics.group(1), m_ics.group(2))
            if ics_ka > icu_ka > 0:
                add_fn(
                    loc,
                    "PARAM_HARD_ERROR",
                    f"Ics ({m_ics.group(1)} {m_ics.group(2)}) > Icu ({m_icu.group(1)} {m_icu.group(2)})",
                    "Physical contradiction: Ics cannot exceed Icu (IEC 60947-2:2024 Cl. 5.3.6.2.4) — flag in Pending Verification List",
                    txt,
                )

        m_ui = ui_pat.search(txt)
        m_ue = ue_pat.search(win_blob)
        if m_ui and m_ue:
            ui_v = _to_v(m_ui.group(1), m_ui.group(2))
            ue_v = _to_v(m_ue.group(1), m_ue.group(2))
            if 0 < ui_v < ue_v:
                add_fn(
                    loc,
                    "PARAM_HARD_ERROR",
                    f"Ui ({m_ui.group(1)} {m_ui.group(2)}) < Ue ({m_ue.group(1)} {m_ue.group(2)})",
                    "Physical contradiction: rated insulation voltage Ui must be >= rated operational voltage Ue — flag in Pending Verification List",
                    txt,
                )


def scan_units(
    units: list[tuple[str, str]],
    dept: str,
    mode: str,
    rules: dict[str, list[tuple[str, str]]] | None = None,
) -> list[dict]:
    active_rules = rules if rules is not None else load_rules_from_blacklist()
    findings: list[dict] = []

    def add(loc: str, cat: str, matched: str, fix: str, line: str) -> None:
        findings.append({
            "location": loc,
            "severity": _severity(cat),
            "category": cat,
            "match": matched,
            "fix": fix,
            "excerpt": line[:120],
            "_full_line": line,
        })

    pf_context_re = re.compile(r"(?i)power\s+factor|\bcos\s*[φϕ]?|功率因数")
    torque_mn_re = re.compile(r"MN\s*[·.\*]?\s*m\b")
    ppe_mask_re = re.compile(r"(?i)\b(?:arc[- ]?flash|ppe|protective|respirator|safety)\b")
    cat_a_re = re.compile(
        r"(?:Selectivity[ \t]+category[ \t]*[:：]?[ \t]*A\b|\bCategory[ \t]+A\b|选择性类别[ \t]*[:：]?[ \t]*A\b)(?![ \t]*[/、,])",
        re.IGNORECASE,
    )
    cat_b_re = re.compile(
        r"(?:Selectivity[ \t]+category[ \t]*[:：]?[ \t]*B\b|选择性类别[ \t]*[:：]?[ \t]*B\b|\bCategory[ \t]+B\b)",
        re.IGNORECASE,
    )
    model_hdr_re = re.compile(r"^\s*(?:NX[AMF]\d|NM\d|NA\d)")
    st_re = re.compile(r"\b(?:Isd|I_?sd|t_?sd|tsd)\b")
    icw_re = re.compile(r"(?:\bI_?\{?cw\}?\b|\$I_\{cw\}\$)")

    blocks: dict[str, list[tuple[str, str]]] = {}
    for loc, line in units:
        m_page = re.match(r"^(P\d+):", loc)
        if m_page:
            bkey = m_page.group(1)
        elif len(units) <= 40:
            bkey = "__all__"
        else:
            m_line = re.match(r"^Line\s+(\d+)$", loc)
            bkey = f"__blk_{int(m_line.group(1)) // 12}" if m_line else loc
        blocks.setdefault(bkey, []).append((loc, line))

        if mode == "en":
            raw_bl = list(active_rules["BLACKLIST_COMMON"])
            if dept in {"acb", "all"}:
                raw_bl.extend(active_rules["BLACKLIST_ACB"])
            if dept in {"mccb", "all"}:
                raw_bl.extend(active_rules["BLACKLIST_MCCB"])
            bl: list[tuple[str, str]] = []
            seen_bl_pats: set[str] = set()
            for pat, fix in raw_bl:
                if pat not in seen_bl_pats:
                    seen_bl_pats.add(pat)
                    bl.append((pat, fix))
            for pat, fix in bl:
                for m in re.finditer(pat, line, re.IGNORECASE):
                    if m.group(0).lower() == "face mask" and ppe_mask_re.search(line):
                        continue
                    add(loc, "BLACKLIST_CHINGLISH_UL", m.group(0), fix, line)

            comp_rules = list(active_rules["COMPETITOR_RULES_COMMON"])
            if dept in {"acb", "all"}:
                comp_rules.extend(active_rules["COMPETITOR_RULES_ACB"])
            for c_pat, c_fix in comp_rules:
                for m in re.finditer(c_pat, line):
                    tok = m.group(0)
                    if "(PF)" in tok.upper() and pf_context_re.search(line):
                        continue
                    if tok == "MN" and torque_mn_re.search(line[max(0, m.start()) : min(len(line), m.end() + 6)]):
                        continue
                    add(loc, "COMPETITOR_CODE", tok, c_fix, line)

            for m in ED5_CLAUSE_RE.finditer(line):
                window = line[max(0, m.start() - 80) : min(len(line), m.end() + 40)]
                if not any(tag in window for tag in ED5_GUARD_TAGS):
                    add(loc, "OBSOLETE_CLAUSE_ED5", m.group(0), "Use IEC 60947-2:2024 Ed. 6.0 clause numbers", line)
        else:
            for pat, fix in active_rules["STD_CONCEPT_ZH"]:
                for m in re.finditer(pat, line):
                    add(loc, "STD_CONCEPT_ERROR", m.group(0), fix, line)
            for pat, fix in active_rules["STD_STATUTORY_ZH"]:
                for m in re.finditer(pat, line):
                    add(loc, "GB_STATUTORY_ZH", m.group(0), fix, line)

        _scan_param_hard_errors(loc, line, add)

        for m in re.finditer(r"\{\{[^}]+\}\}", line):
            add(loc, "UNRESOLVED_SLOT", m.group(0), "Resolve value slot from datasheet or rewrite qualitatively", line)

    type_fb_re = re.compile(r"\bType[ \t]+(?:F|B\+)\b", re.IGNORECASE)
    for items in blocks.values():
        _scan_block_param_relations(items, add)
        for idx, (loc, txt) in enumerate(items):
            m_a = cat_a_re.search(txt)
            if m_a:
                win_lines = []
                if idx > 0 and not cat_b_re.search(items[idx - 1][1]):
                    win_lines.append(items[idx - 1][1])
                win_lines.append(txt)
                for fwd in range(idx + 1, min(len(items), idx + 4)):
                    ntxt = items[fwd][1]
                    if cat_b_re.search(ntxt) or model_hdr_re.search(ntxt):
                        break
                    win_lines.append(ntxt)
                win_blob = "\n".join(win_lines)
                m_st = st_re.search(win_blob)
                if m_st and not icw_re.search(win_blob):
                    add(
                        loc,
                        "TECH_CONTRADICTION",
                        f"{m_a.group(0)} + {m_st.group(0)}",
                        "Category A with intentional short-time delay (Isd/tsd) requires a declared Icw verified by Test Sequence IV (or Selectivity category B + IEC Table 2 / GB 表 3 Icw) (IEC 60947-2:2024 Cl. 5.4 / GB/T 14048.2—2020 Cl. 4.4)",
                        txt,
                    )

            m_fb = type_fb_re.search(txt)
            if m_fb:
                lo, hi = max(0, idx - 2), min(len(items), idx + 3)
                local_blob = "\n".join(t for _, t in items[lo:hi])
                if re.search(r"60947-2", local_blob) and not re.search(r"62423|0664", local_blob):
                    add(
                        loc,
                        "TECH_CONTRADICTION",
                        f"{m_fb.group(0)} + IEC 60947-2",
                        "IEC 60947-2 Annex B covers Type AC/A/B only; cite IEC 62423 / VDE 0664-400 for Type F / B+",
                        txt,
                    )
    return findings


def strip_internal_fields(findings: list[dict]) -> list[dict]:
    return [{k: v for k, v in f.items() if not k.startswith("_")} for f in findings]


def build_chunks(units: list[tuple[str, str]], chunk_size: int) -> list[list[tuple[str, str]]]:
    if chunk_size <= 0 or not units:
        return [units] if units else []
    return [units[i:i + chunk_size] for i in range(0, len(units), chunk_size)]


def format_report_md(loaded: dict, findings: list[dict]) -> str:
    high = [f for f in findings if f["severity"] == "HIGH"]
    med = [f for f in findings if f["severity"] != "HIGH"]
    lines = [
        "### Translation Lint Summary",
        "| Total units | Scanned | HIGH hits | MEDIUM hits |",
        "| :--- | :--- | :--- | :--- |",
        f"| {loaded['total']} | {loaded['scanned']} | {len(high)} | {len(med)} |",
        "",
        "### HIGH-Severity Findings (Verbatim, up to 60 rows)",
        "| Location | Category | Quoted Match | Unique Statutory Fix |",
        "| :--- | :--- | :--- | :--- |",
    ]
    if high:
        for f in high[:60]:
            m_clean = f["match"].replace("|", "\\|")
            fix_clean = f["fix"].replace("|", "\\|")
            lines.append(f"| `{f['location']}` | `{f['category']}` | `{m_clean}` | {fix_clean} |")
    else:
        lines.append("| — | — | None | — |")
    return "\n".join(lines)


def run_self_test() -> int:
    rules = load_rules_from_blacklist()
    assert all(len(v) > 0 for v in rules.values()), {k: len(v) for k, v in rules.items()}

    mccb_dirty = [("P1:L1", "NXM-250S Plastic case breaker (IEC 60947-2, Cl. 4.3.5). Shunt Trip (MX). Type F, 380/400/415V.")]
    mccb_res = scan_units(mccb_dirty, "mccb", "en", rules)
    mccb_hits = {f["category"] for f in mccb_res}
    assert {"BLACKLIST_CHINGLISH_UL", "COMPETITOR_CODE", "OBSOLETE_CLAUSE_ED5", "TECH_CONTRADICTION"} <= mccb_hits, mccb_hits

    acb_dirty = [("P2:L1", "Closed electromagnet (XF), Earch current transformer, Closing Preparation Contact (PF), hole opener.")]
    acb_res = scan_units(acb_dirty, "acb", "en", rules)
    assert any(f["match"] == "Closed electromagnet" for f in acb_res), acb_res
    assert any(f["match"] == "XF" for f in acb_res), acb_res

    slot_res = scan_units([("P2:L3", "Supply voltage {{Uc: V}}.")], "acb", "en", rules)
    assert len(slot_res) == 1 and slot_res[0]["category"] == "UNRESOLVED_SLOT", slot_res

    zh_dirty = [("P3:L1", "抽出式断路器（使用类别 A）与塑壳断路器、万能式断路器在 400V 下测量功率损耗与结构差异，含合闸涌流脱扣器与闭合电磁铁。")]
    zh_res = scan_units(zh_dirty, "acb", "zh", rules)
    assert {"STD_CONCEPT_ERROR", "GB_STATUTORY_ZH"} <= {f["category"] for f in zh_res}, zh_res
    assert any(f["match"] == "闭合电磁铁" for f in zh_res), zh_res

    ac22_ok = scan_units([("P3:L2", "CBI 按使用类别 AC-22 与使用类别AC-22 额定电流使用。")], "all", "zh", rules)
    assert len(ac22_ok) == 0, ac22_ok
    use_cat_a = scan_units([("P3:L3", "选择错写为使用类别 A。")], "all", "zh", rules)
    assert len(use_cat_a) == 1 and use_cat_a[0]["category"] == "STD_CONCEPT_ERROR", use_cat_a
    rcd_res = scan_units([("P3:L4", "提供漏电保护与漏电互感器。")], "all", "zh", rules)
    assert any("剩余电流保护" in f["fix"] for f in rcd_res) and any("电流传感器" in f["fix"] for f in rcd_res), rcd_res

    contra_en = [("P7:L1", "Selectivity category: A"), ("P7:L2", "Short-time delay tsd = 0.4 s")]
    contra_zh = [("P8:L1", "选择性类别：A，短时动作电流 Isd = 6 Ir")]
    multi_model_page = [
        ("P9:L1", "NXM-125 Selectivity category: A"),
        ("P9:L2", "NXM-630E Selectivity category: B"),
        ("P9:L3", "Short-time pick-up Isd = 6 Ir; Icw 15 kA"),
    ]
    cat_a_with_icw = [
        ("P10:L1", "Selectivity category: A"),
        ("P10:L2", "Short-time pick-up Isd = 6 Ir; I_cw = 5 kA (Seq IV)"),
    ]
    assert any(f["category"] == "TECH_CONTRADICTION" for f in scan_units(contra_en, "mccb", "en", rules))
    assert any(f["category"] == "TECH_CONTRADICTION" for f in scan_units(contra_zh, "mccb", "zh", rules))
    assert not any(f["category"] == "TECH_CONTRADICTION" for f in scan_units(multi_model_page, "mccb", "en", rules))
    assert not any(f["category"] == "TECH_CONTRADICTION" for f in scan_units(cat_a_with_icw, "mccb", "en", rules))

    # Symbol/typography rules removed + advisory terms pass cleanly (0 findings)
    clean_en = [
        ("P4:L1", "Molded case circuit breaker 250A, color gray, under-voltage, draw-out, ENERGISED, 20000 times, 100% Icu, Icu 36 kA RMS."),
        ("P4:L2", "Ambient -5 °C to +40 °C, shunt trip optional. See Ordering instructions. Cabinet drawer. PPE arc-flash face mask. Torque 10 MN·m."),
    ]
    assert len(scan_units(clean_en, "all", "en", rules)) == 0, scan_units(clean_en, "all", "en", rules)
    clean_zh = [("P5:L1", "GB/T 14048.2—2020 Cl. 2.5 抽屉式断路器 400V -5 °C ~ +40 °C。")]
    assert len(scan_units(clean_zh, "all", "zh", rules)) == 0, scan_units(clean_zh, "all", "zh", rules)

    # P0-3 fix: Ed. 5 obsolete clause MUST still trigger even next to "IEC 60947-2:2024" or "2016"
    for ed5_txt in (
        "Tested per IEC 60947-2 Cl. 4.3.5.",
        "Compliant with IEC 60947-2:2024 Cl. 4.3.5.",
        "IEC 60947-2:2016 Cl. 7.1.2.",
        "Per IEC 60947-2 4.3.5.",
    ):
        ed5_hits = scan_units([("P13:L1", ed5_txt)], "all", "en", rules)
        assert len(ed5_hits) == 1 and ed5_hits[0]["category"] == "OBSOLETE_CLAUSE_ED5", (ed5_txt, ed5_hits)

    for ok_txt in (
        "Compliant with IEC 60947-2:2024 Cl. 3.5, Cl. 4.4, Cl. 5.4, Cl. 8.1.2, Cl. 8.3, Cl. 9.3.11.",
        "GB Cl. 4.3.6.2 applies.",
        "GB/T 14048.2—2020 Cl. 4.3.6.2。",
    ):
        ok_hits = scan_units([("P13:L2", ok_txt)], "all", "en", rules)
        assert len(ok_hits) == 0, (ok_txt, ok_hits)

    # Tier-1 parameter hard-error checks
    bad_params = [
        ("P14:L1", "Icu = 10 A; Uimp = 8 V; Ui = 1000 kV."),
        ("P15:L1", "Icu = 50 kA, Ics = 65 kA; Ui = 400 V, Ue = 690 V."),
    ]
    p_hits = [f for f in scan_units(bad_params, "acb", "en", rules) if f["category"] == "PARAM_HARD_ERROR"]
    assert len(p_hits) == 5, p_hits

    print("SELF-TEST PASS: data-driven lint_text.py verified (audit_blacklist SSOT, 0 symbol false positives, Ed. 5 guard fixed, Tier-1 param hard errors).")
    return 0


def _maybe_auto_sync_terms() -> None:
    sync_path = SKILL_ROOT / "scripts" / "sync_terms.py"
    if not sync_path.is_file():
        return
    try:
        spec = importlib.util.spec_from_file_location("_chint_sync_terms", str(sync_path))
        if spec and spec.loader:
            mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
            mod.ensure_synced()
    except Exception:
        pass


def main() -> int:
    _ensure_utf8_stdio()
    parser = argparse.ArgumentParser(description="Pure-stdlib data-driven translation linter for chint-translation")
    parser.add_argument("source", nargs="?", help="Text file, chint-office-extract/v1 JSON, or '-' for stdin")
    parser.add_argument("--dept", choices=["acb", "mccb", "all"], default="all")
    parser.add_argument("--mode", choices=["en", "zh"], default="en")
    parser.add_argument("--json", action="store_true", help="Output structured JSON")
    parser.add_argument("--report-md", action="store_true", help="Output deduplicated Markdown report")
    parser.add_argument("--chunk-size", type=int, default=0, help="Split units into chunks of N non-empty lines")
    parser.add_argument("--chunk-index", type=int, default=0, help="Inspect 1-based chunk K only")
    parser.add_argument("--chunks-info", action="store_true", help="Print chunk manifest with per-chunk hit counts")
    parser.add_argument("--exit-zero", action="store_true", help="Exit 0 even when findings exist")
    parser.add_argument("--self-test", action="store_true", help="Run built-in verification suite")
    args = parser.parse_args()

    try:
        if args.self_test:
            return run_self_test()
        if not args.source:
            parser.error("source is required unless --self-test is set")

        _maybe_auto_sync_terms()
        loaded = load_units(args.source)
        units = loaded["units"]
        rules = load_rules_from_blacklist()

        if args.chunks_info:
            csize = args.chunk_size if args.chunk_size > 0 else 50
            chunks = build_chunks(units, csize)
            manifest_chunks = []
            for idx, ch in enumerate(chunks, 1):
                cf = scan_units(ch, args.dept, args.mode, rules)
                manifest_chunks.append({
                    "index": idx,
                    "start_location": ch[0][0],
                    "end_location": ch[-1][0],
                    "unit_count": len(ch),
                    "high_hits": sum(1 for f in cf if f["severity"] == "HIGH"),
                    "medium_hits": sum(1 for f in cf if f["severity"] != "HIGH"),
                })
            manifest = {
                "source": loaded["source"],
                "total_units": len(units),
                "chunk_size": csize,
                "total_chunks": len(chunks),
                "chunks": manifest_chunks,
            }
            print(json.dumps(manifest, ensure_ascii=False, indent=2) if args.json else f"Total units: {manifest['total_units']} | Chunks: {manifest['total_chunks']}")
            return 0

        active_units = units
        chunk_meta = None
        if args.chunk_index > 0:
            csize = args.chunk_size if args.chunk_size > 0 else 50
            chunks = build_chunks(units, csize)
            if args.chunk_index > len(chunks):
                raise ValueError(f"--chunk-index {args.chunk_index} out of range 1..{len(chunks)}")
            active_units = chunks[args.chunk_index - 1]
            chunk_meta = {"index": args.chunk_index, "total_chunks": len(chunks), "unit_count": len(active_units)}

        findings = scan_units(active_units, args.dept, args.mode, rules)
        clean_findings = strip_internal_fields(findings)
        report = {
            "source": loaded["source"],
            "dept": args.dept,
            "mode": args.mode,
            "total_units": loaded["total"],
            "scanned_units": loaded["scanned"],
            "finding_count": len(clean_findings),
            "high_count": sum(1 for f in clean_findings if f["severity"] == "HIGH"),
            "medium_count": sum(1 for f in clean_findings if f["severity"] != "HIGH"),
            "findings": clean_findings,
        }
        if chunk_meta:
            report["chunk"] = chunk_meta

        if args.json:
            print(json.dumps(report, ensure_ascii=False, indent=2))
        elif args.report_md:
            print(format_report_md(loaded, clean_findings))
        else:
            print(f"Scanned {report['scanned_units']}/{report['total_units']} units | findings={report['finding_count']} (HIGH={report['high_count']}, MEDIUM={report['medium_count']})")
            for f in clean_findings:
                print(f"[{f['location']}] ({f['severity']}/{f['category']}) '{f['match']}' -> {f['fix']}")
        return 0 if args.exit_zero else (1 if clean_findings else 0)
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
