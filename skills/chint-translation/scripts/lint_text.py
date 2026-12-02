#!/usr/bin/env python3
"""Pure-stdlib data-driven IEC 60947-2:2024 & GB/T 14048.2—2020 translation linter."""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

_SCRIPT_DIR = str(Path(__file__).resolve().parent)
if _SCRIPT_DIR not in sys.path:
    sys.path.insert(0, _SCRIPT_DIR)
import _common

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

_H2_NUM_RE = re.compile(r"##\s*(\d+)\.")
_ITALIC_RE = re.compile(r"\*([^*]+)\*")
_WS_RE = re.compile(r"\s+")
_PAREN_NOTE_RE = re.compile(r"\*\([^)]*\)\*")
_BACKTICK_RE = re.compile(r"`([^`]+)`")
_SKIP_NOTE_RE = re.compile(r"\s*(?:\(skip[^)]*\)|（(?:跳过|不含|除)[^）]*）)", re.IGNORECASE)

_RMS_DOT_RE = re.compile(r"\b\d+(?:\.\d+)?\s*kA\s*r\.m\.s\.?", re.IGNORECASE)
_KA_UNIT_ERR_RE = re.compile(
    r"\b(Icu1|Icu|Ics|Icw|Icm|Isu|Icc)\b(?![A-Za-z0-9_])[^;\n]{0,24}?(?:=|:|\s)\s*(\d+(?:\.\d+)?)\s*A(?![A-Za-z])"
)
_UIMP_UNIT_ERR_RE = re.compile(
    r"\bU_?\{?imp\}?\b(?![A-Za-z0-9_])[^;\n]{0,24}?(?:=|:|\s)\s*(\d+(?:\.\d+)?)\s*(k?V)\b",
    re.IGNORECASE,
)
_UI_UE_KV_RE = re.compile(
    r"\b(Ui|Ue)\b(?![A-Za-z0-9_])[^;\n]{0,24}?(?:=|:|\s)\s*(\d+(?:\.\d+)?)\s*kV\b"
)
_ICU_PAT = re.compile(r"\bIcu\b[^;\n]{0,20}?(?:=|:|\s)\s*(\d+(?:\.\d+)?)\s*(k?A)\b", re.IGNORECASE)
_ICS_PAT = re.compile(r"\bIcs\b[^;\n]{0,20}?(?:=|:|\s)\s*(\d+(?:\.\d+)?)\s*(k?A)\b", re.IGNORECASE)
_UI_PAT = re.compile(r"\bUi\b[^;\n]{0,20}?(?:=|:|\s)\s*(\d+(?:\.\d+)?)\s*(k?V)\b", re.IGNORECASE)
_UE_PAT = re.compile(r"\bUe\b[^;\n]{0,20}?(?:=|:|\s)\s*(\d+(?:\.\d+)?)\s*(k?V)\b", re.IGNORECASE)

_PF_CONTEXT_RE = re.compile(r"(?i)power\s+factor|\bcos\s*[φϕ]?|功率因数")
_TORQUE_MN_RE = re.compile(r"MN\s*[·.\*]?\s*m\b")
_PPE_MASK_RE = re.compile(r"(?i)\b(?:arc[- ]?flash|ppe|protective|respirator|safety)\b")
_CAT_A_RE = re.compile(
    r"(?:Selectivity[ \t]+category[ \t]*[:：]?[ \t]*A\b|\bCategory[ \t]+A\b|选择性类别[ \t]*[:：]?[ \t]*A\b)(?![ \t]*[/、,])",
    re.IGNORECASE,
)
_CAT_B_RE = re.compile(
    r"(?:Selectivity[ \t]+category[ \t]*[:：]?[ \t]*B\b|选择性类别[ \t]*[:：]?[ \t]*B\b|\bCategory[ \t]+B\b)",
    re.IGNORECASE,
)
_MODEL_HDR_RE = re.compile(r"^\s*(?:NX[AMF]\d|NM\d|NA\d)")
_ST_RE = re.compile(r"\b(?:Isd|I_?sd|t_?sd|tsd)\b")
_ICW_RE = re.compile(r"(?:\bI_?\{?cw\}?\b|\$I_\{cw\}\$)")
_UNRESOLVED_SLOT_RE = re.compile(r"\{\{[^}]+\}\}")
_TYPE_FB_RE = re.compile(r"\bType[ \t]+(?:F|B\+)\b", re.IGNORECASE)
_HAS_60947_2_RE = re.compile(r"60947-2")
_HAS_62423_RE = re.compile(r"62423|0664")
_PAGE_LOC_RE = re.compile(r"^(P\d+):")
_LINE_LOC_RE = re.compile(r"^Line\s+(\d+)$")


def _clean_display(text: str) -> str:
    s = text.replace("**", "").replace("`", "").replace("\\|", "|")
    if "*" in s:
        s = _ITALIC_RE.sub(r"\1", s)
    return _WS_RE.sub(" ", s).strip()


def _extract_backtick_tokens(cell: str, *, is_regex: bool = False) -> list[str]:
    clean_cell = _PAREN_NOTE_RE.sub("", cell)
    if "`" in clean_cell:
        tokens = [t.strip().replace("\\|", "|") for t in _BACKTICK_RE.findall(clean_cell)]
        return [t for t in tokens if t]
    plain = clean_cell.replace("\\|", "|").strip()
    if not plain:
        return []
    if is_regex:
        return [plain]
    plain = _SKIP_NOTE_RE.sub("", plain).strip()
    return [t.strip() for t in plain.split(",") if t.strip()]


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
    for h2, _, cells in _common.iter_md_table_rows(path.read_text(encoding="utf-8")):
        if len(cells) < 3:
            continue
        m = _H2_NUM_RE.match(h2)
        section_num = int(m.group(1)) if m else 0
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
            for pat in _extract_backtick_tokens(cells[1], is_regex=True):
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
    if "r.m.s" in txt.lower():
        for m in _RMS_DOT_RE.finditer(txt):
            add_fn(
                loc,
                "UNIT_CONVENTION",
                m.group(0).strip(),
                "IEC 60947-2:2024 uses bare kA (or kA RMS in Table 1 / Fig. K.2–K.6), never dotted r.m.s.",
                txt,
            )

    # 1. Breaking / withstand / conditional short-circuit currents expressed in bare A instead of kA
    for m in _KA_UNIT_ERR_RE.finditer(txt):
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
    for m in _UIMP_UNIT_ERR_RE.finditer(txt):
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
    for m in _UI_UE_KV_RE.finditer(txt):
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
    for idx, (loc, txt) in enumerate(items):
        win_blob: str | None = None
        m_icu = _ICU_PAT.search(txt)
        if m_icu:
            win_blob = "\n".join(t for _, t in items[idx : min(len(items), idx + 3)])
            m_ics = _ICS_PAT.search(win_blob)
            if m_ics:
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

        m_ui = _UI_PAT.search(txt)
        if m_ui:
            if win_blob is None:
                win_blob = "\n".join(t for _, t in items[idx : min(len(items), idx + 3)])
            m_ue = _UE_PAT.search(win_blob)
            if m_ue:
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

    if mode == "en":
        raw_bl = list(active_rules["BLACKLIST_COMMON"])
        if dept in {"acb", "all"}:
            raw_bl.extend(active_rules["BLACKLIST_ACB"])
        if dept in {"mccb", "all"}:
            raw_bl.extend(active_rules["BLACKLIST_MCCB"])
        seen_bl_pats: set[str] = set()
        bl_compiled: list[tuple[re.Pattern[str], str]] = []
        for pat, fix in raw_bl:
            if pat not in seen_bl_pats:
                seen_bl_pats.add(pat)
                bl_compiled.append((re.compile(pat, re.IGNORECASE), fix))

        raw_comp = list(active_rules["COMPETITOR_RULES_COMMON"])
        if dept in {"acb", "all"}:
            raw_comp.extend(active_rules["COMPETITOR_RULES_ACB"])
        comp_compiled = [(re.compile(c_pat), c_fix) for c_pat, c_fix in raw_comp]
        zh_concept_compiled: list[tuple[re.Pattern[str], str]] = []
        zh_statutory_compiled: list[tuple[re.Pattern[str], str]] = []
    else:
        bl_compiled = []
        comp_compiled = []
        zh_concept_compiled = [(re.compile(pat), fix) for pat, fix in active_rules["STD_CONCEPT_ZH"]]
        zh_statutory_compiled = [(re.compile(pat), fix) for pat, fix in active_rules["STD_STATUTORY_ZH"]]

    blocks: dict[str, list[tuple[str, str]]] = {}
    small_units = len(units) <= 40
    for loc, line in units:
        m_page = _PAGE_LOC_RE.match(loc)
        if m_page:
            bkey = m_page.group(1)
        elif small_units:
            bkey = "__all__"
        else:
            m_line = _LINE_LOC_RE.match(loc)
            bkey = f"__blk_{int(m_line.group(1)) // 12}" if m_line else loc
        blocks.setdefault(bkey, []).append((loc, line))

        if mode == "en":
            for pat_re, fix in bl_compiled:
                for m in pat_re.finditer(line):
                    if m.group(0).lower() == "face mask" and _PPE_MASK_RE.search(line):
                        continue
                    add(loc, "BLACKLIST_CHINGLISH_UL", m.group(0), fix, line)

            for comp_re, c_fix in comp_compiled:
                for m in comp_re.finditer(line):
                    tok = m.group(0)
                    if "(PF)" in tok.upper() and _PF_CONTEXT_RE.search(line):
                        continue
                    if tok == "MN" and _TORQUE_MN_RE.search(line[max(0, m.start()) : min(len(line), m.end() + 6)]):
                        continue
                    add(loc, "COMPETITOR_CODE", tok, c_fix, line)

            for m in ED5_CLAUSE_RE.finditer(line):
                window = line[max(0, m.start() - 80) : min(len(line), m.end() + 40)]
                if not any(tag in window for tag in ED5_GUARD_TAGS):
                    add(loc, "OBSOLETE_CLAUSE_ED5", m.group(0), "Use IEC 60947-2:2024 Ed. 6.0 clause numbers", line)
        else:
            for pat_re, fix in zh_concept_compiled:
                for m in pat_re.finditer(line):
                    add(loc, "STD_CONCEPT_ERROR", m.group(0), fix, line)
            for pat_re, fix in zh_statutory_compiled:
                for m in pat_re.finditer(line):
                    add(loc, "GB_STATUTORY_ZH", m.group(0), fix, line)

        _scan_param_hard_errors(loc, line, add)

        if "{{" in line:
            for m in _UNRESOLVED_SLOT_RE.finditer(line):
                add(loc, "UNRESOLVED_SLOT", m.group(0), "Resolve value slot from datasheet or rewrite qualitatively", line)

    for items in blocks.values():
        _scan_block_param_relations(items, add)
        for idx, (loc, txt) in enumerate(items):
            m_a = _CAT_A_RE.search(txt)
            if m_a:
                win_lines = []
                if idx > 0 and not _CAT_B_RE.search(items[idx - 1][1]):
                    win_lines.append(items[idx - 1][1])
                win_lines.append(txt)
                for fwd in range(idx + 1, min(len(items), idx + 4)):
                    ntxt = items[fwd][1]
                    if _CAT_B_RE.search(ntxt) or _MODEL_HDR_RE.search(ntxt):
                        break
                    win_lines.append(ntxt)
                win_blob = "\n".join(win_lines)
                m_st = _ST_RE.search(win_blob)
                if m_st and not _ICW_RE.search(win_blob):
                    add(
                        loc,
                        "TECH_CONTRADICTION",
                        f"{m_a.group(0)} + {m_st.group(0)}",
                        "Category A with intentional short-time delay (Isd/tsd) requires a declared Icw verified by Test Sequence IV (or Selectivity category B + IEC Table 2 / GB 表 3 Icw) (IEC 60947-2:2024 Cl. 5.4 / GB/T 14048.2—2020 Cl. 4.4)",
                        txt,
                    )

            m_fb = _TYPE_FB_RE.search(txt)
            if m_fb:
                lo, hi = max(0, idx - 2), min(len(items), idx + 3)
                local_blob = "\n".join(t for _, t in items[lo:hi])
                if _HAS_60947_2_RE.search(local_blob) and not _HAS_62423_RE.search(local_blob):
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


def _group_lint_findings(findings: list[dict]) -> list[dict]:
    """Group repeated lint findings by (severity, category, match, fix) with bounded sample locations."""
    buckets: dict[tuple[str, str, str, str], dict] = {}
    for f in findings:
        key = (f["severity"], f["category"], f["match"], f["fix"])
        g = buckets.get(key)
        if g is None:
            loc = str(f.get("location", ""))
            buckets[key] = {
                "severity": f["severity"],
                "category": f["category"],
                "match": f["match"],
                "fix": f["fix"],
                "count": 1,
                "sample_locations": [loc] if loc else [],
                "sample_excerpt": str(f.get("excerpt", "")),
            }
        else:
            g["count"] += 1
            loc = str(f.get("location", ""))
            if loc and len(g["sample_locations"]) < 5 and loc not in g["sample_locations"]:
                g["sample_locations"].append(loc)
    return sorted(
        buckets.values(),
        key=lambda g: (g["severity"] != "HIGH", -g["count"], g["category"], g["match"]),
    )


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

    rep_units = [(f"P{i}:L1", "闭合电磁铁与功率损耗。") for i in range(1, 121)]
    rep_clean = strip_internal_fields(scan_units(rep_units, "acb", "zh", rules))
    rep_groups = _group_lint_findings([f for f in rep_clean if f["match"] == "闭合电磁铁"])
    assert len(rep_groups) == 1 and rep_groups[0]["count"] == 120 and len(rep_groups[0]["sample_locations"]) == 5, rep_groups

    print("SELF-TEST PASS: data-driven lint_text.py verified (audit_blacklist SSOT, 0 symbol false positives, Ed. 5 guard fixed, Tier-1 param hard errors, grouped summary).")
    return 0


def _maybe_auto_sync_terms() -> None:
    _common.maybe_auto_sync_terms(SKILL_ROOT)


def main() -> int:
    _ensure_utf8_stdio()
    parser = argparse.ArgumentParser(description="Pure-stdlib data-driven translation linter for chint-translation")
    parser.add_argument("source", nargs="?", help="Text file, chint-office-extract/v1 JSON, or '-' for stdin")
    parser.add_argument("--dept", choices=["acb", "mccb", "all"], default="all")
    parser.add_argument("--mode", choices=["en", "zh"], default="en")
    parser.add_argument("--json", action="store_true", help="Output structured JSON")
    parser.add_argument("--summary", action="store_true", help="Emit deduplicated grouped summary instead of per-occurrence findings")
    parser.add_argument("--max-findings", type=int, default=50, help="Cap per-occurrence findings emitted (0 = unlimited)")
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

        findings = scan_units(units, args.dept, args.mode, rules)
        clean_findings = strip_internal_fields(findings)
        grouped = _group_lint_findings(clean_findings)
        is_over_cap = (not args.summary) and args.max_findings > 0 and len(clean_findings) > args.max_findings
        if args.summary:
            shown_findings: list[dict] = []
            truncated = bool(clean_findings)
            omitted = len(clean_findings)
        elif is_over_cap:
            shown_findings = clean_findings[: args.max_findings]
            truncated = True
            omitted = len(clean_findings) - len(shown_findings)
        else:
            shown_findings = clean_findings
            truncated = False
            omitted = 0

        report: dict[str, object] = {
            "source": loaded["source"],
            "dept": args.dept,
            "mode": args.mode,
            "total_units": loaded["total"],
            "scanned_units": loaded["scanned"],
            "finding_count": len(clean_findings),
            "unique_issue_count": len(grouped),
            "high_count": sum(1 for f in clean_findings if f["severity"] == "HIGH"),
            "medium_count": sum(1 for f in clean_findings if f["severity"] != "HIGH"),
            "truncated": truncated,
            "omitted_findings": omitted,
            "findings": shown_findings,
        }
        if args.summary or truncated:
            report["grouped_summary"] = grouped

        if args.json:
            print(json.dumps(report, ensure_ascii=False, indent=2))
        else:
            print(
                f"Scanned {report['scanned_units']}/{report['total_units']} units | "
                f"findings={report['finding_count']} (HIGH={report['high_count']}, MEDIUM={report['medium_count']}) "
                f"unique={report['unique_issue_count']}"
            )
            if args.summary or is_over_cap:
                for g in grouped:
                    samples = ", ".join(g["sample_locations"])
                    print(
                        f"[{g['severity']}/{g['category']}] '{g['match']}' x{g['count']} -> {g['fix']} (samples: {samples})"
                    )
                if clean_findings:
                    print("Hint: pass --max-findings 0 for the full per-line list.")
            else:
                for f in shown_findings:
                    print(f"[{f['location']}] ({f['severity']}/{f['category']}) '{f['match']}' -> {f['fix']}")
        return 0 if args.exit_zero else (1 if clean_findings else 0)
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
