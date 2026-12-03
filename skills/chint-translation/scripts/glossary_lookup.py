#!/usr/bin/env python3
"""Pure-stdlib SSOT glossary & conversion lookup engine for chint-translation."""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
from pathlib import Path

_SCRIPT_DIR = str(Path(__file__).resolve().parent)
if _SCRIPT_DIR not in sys.path:
    sys.path.insert(0, _SCRIPT_DIR)
import _common
import _glossary_build
import _glossary_cache

SKILL_ROOT = Path(__file__).resolve().parent.parent
STD_FILE = _glossary_build.STD_FILE
ANNEX_FILE = _glossary_build.ANNEX_FILE
DEPT_DIR = _glossary_build.DEPT_DIR
BLACKLIST_FILE = _glossary_build.BLACKLIST_FILE
ALIASES_FILE = _glossary_build.ALIASES_FILE

GENERIC_EN_STOP = _glossary_build.GENERIC_EN_STOP
SHORT_ALLOW = _glossary_build.SHORT_ALLOW
EXTENDED_DEPTS = _glossary_build.EXTENDED_DEPTS
ALL_DEPT_CHOICES = _glossary_build.ALL_DEPT_CHOICES

expand_template_pair = _glossary_build.expand_template_pair
load_zh_legacy_aliases = _glossary_build.load_zh_legacy_aliases
split_top_level = _glossary_build.split_top_level
split_keys = _glossary_build.split_keys
extract_rows_from_md = _glossary_build.extract_rows_from_md
load_term_aliases = _glossary_build.load_term_aliases
load_excel_iec_supplement = _glossary_build.load_excel_iec_supplement


def _ensure_utf8_stdio() -> None:
    """Force UTF-8 on stdio streams so piped JSON/text works on Windows cp936 consoles."""
    for stream in (sys.stdin, sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            try:
                stream.reconfigure(encoding="utf-8")
            except (AttributeError, OSError, ValueError):
                pass


_RANGE_WAN_RE = re.compile(r"(\d+(?:\.\d+)?)\s*(万)?\s*[~～\-–]\s*(\d+(?:\.\d+)?)\s*万\s*次")
_SINGLE_WAN_RE = re.compile(r"(\d+(?:\.\d+)?)\s*万\s*次")
_AL_CONDUCTOR_RE = re.compile(r"(?i)AL/CU|CU/AL|\bmarked\s+AL\b|aluminium|aluminum|\bD\.5\.2\b")


def build_glossary(dept: str, region_path: str | None, *, use_cache: bool = True) -> list[dict]:
    entries, _ = _glossary_cache.load_or_build_glossary(
        SKILL_ROOT,
        dept,
        region_path,
        use_cache=use_cache,
    )
    return entries


def load_text_units(source: str) -> tuple[str, list[tuple[str, str]]]:
    loaded = _common.load_extract_units(source)
    return loaded["source"], loaded["units"]


def _role_prio(role: str) -> int:
    if role == "region":
        return 0
    if role.startswith("dept"):
        return 1
    if role == "standard":
        return 2
    if role == "alias:dept":
        return 3
    if role == "alias:common":
        return 4
    if role == "alias:term_dept":
        return 5
    if role == "alias:term_common":
        return 6
    return 7


def lookup_terms(units: list[tuple[str, str]], entries: list[dict], direction: str) -> dict:
    full_text = "\n".join(t for _, t in units)
    full_text_low = full_text.lower()
    same_len_casefold = len(full_text_low) == len(full_text)
    matched: list[dict] = []
    seen_targets: set[tuple[str, str]] = set()
    covered_mask = bytearray(len(full_text))

    is_zh2en = direction == "zh2en"
    key_field = "zh_keys" if is_zh2en else "en_keys"
    candidates = sorted(
        ((k, e) for e in entries for k in e[key_field]),
        key=lambda x: (-len(x[0]), _role_prio(x[1]["role"])),
    )
    seen_keys: set[str] = set()
    units_low = [(loc, txt.lower()) for loc, txt in units] if (is_zh2en and same_len_casefold) else None

    for key, e in candidates:
        k_low = key.lower()
        dedup_key = key if is_zh2en else k_low
        if dedup_key in seen_keys:
            continue

        pat_re: re.Pattern[str] | None = None
        is_al = False
        if is_zh2en:
            if k_low not in full_text_low:
                continue
            if same_len_casefold:
                klen = len(k_low)
                hits: list[tuple[int, int]] = []
                pos = 0
                while True:
                    idx = full_text_low.find(k_low, pos)
                    if idx < 0:
                        break
                    end = idx + klen
                    if 0 in covered_mask[idx:end]:
                        hits.append((idx, end))
                    pos = end
            else:
                pat_re = re.compile(re.escape(key), re.IGNORECASE)
                hits = [(m.start(), m.end()) for m in pat_re.finditer(full_text) if 0 in covered_mask[m.start():m.end()]]
        else:
            is_short = len(key) <= 3 and key in SHORT_ALLOW
            if (key not in full_text) if is_short else (k_low not in full_text_low):
                continue
            pat_re = re.compile(rf"(?<![A-Za-z0-9]){re.escape(key)}(?![A-Za-z0-9])", 0 if is_short else re.IGNORECASE)
            spans = [m for m in pat_re.finditer(full_text) if 0 in covered_mask[m.start():m.end()]]
            is_al = key == "AL"
            if is_al and spans:
                spans = [h for h in spans if not _AL_CONDUCTOR_RE.search(full_text[max(0, h.start() - 40) : min(len(full_text), h.end() + 40)])]
            hits = [(h.start(), h.end()) for h in spans]

        if not hits:
            continue
        sig = (key, e["en"]) if is_zh2en else (e["zh"], e["en"])
        if sig in seen_targets:
            continue
        seen_keys.add(dedup_key)
        seen_targets.add(sig)
        for h_start, h_end in hits:
            covered_mask[h_start:h_end] = b"\x01" * (h_end - h_start)

        locs: list[str] = []
        if units_low is not None:
            for loc, txt_low in units_low:
                if k_low in txt_low:
                    locs.append(loc)
                    if len(locs) == 3:
                        break
        else:
            assert pat_re is not None
            for loc, txt in units:
                if pat_re.search(txt) and (not is_al or not _AL_CONDUCTOR_RE.search(txt)):
                    locs.append(loc)
                    if len(locs) == 3:
                        break

        src_sample = full_text[hits[0][0] : hits[0][1]]
        forb_set = e.get("forbidden_zh_keys" if is_zh2en else "forbidden_en_keys") or set()
        alias_forbidden = (key in forb_set) if is_zh2en else (k_low in forb_set)
        if is_zh2en:
            item = {
                "matched_source": src_sample,
                "target": e["en"],
                "statutory_zh": e["zh"],
                "code": e["code"],
                "basis": e["basis"],
                "source_file": e["source_file"],
                "locations": locs,
                "alias_forbidden": alias_forbidden,
            }
        else:
            item = {
                "matched_source": src_sample,
                "target": e["zh"],
                "canonical_en": e["en"],
                "gb_missing": e["gb_missing"],
                "basis": e["basis"],
                "source_file": e["source_file"],
                "locations": locs,
                "alias_forbidden": alias_forbidden,
            }
        if e.get("zh_aliases"):
            item["zh_aliases"] = e["zh_aliases"]
        if e.get("en_aliases"):
            item["en_aliases"] = e["en_aliases"]
        if alias_forbidden:
            item["warning"] = "命中禁用别名，严禁用于新译正文，请使用标准规范词"
        matched.append(item)

    if is_zh2en and "万" in full_text:
        range_seen: dict[tuple[int, int], tuple[str, list[str]]] = {}
        single_seen: dict[int, tuple[str, list[str]]] = {}
        for loc, txt in units:
            if "万" not in txt:
                continue
            rcov: list[tuple[int, int]] = []
            for m in _RANGE_WAN_RE.finditer(txt):
                rcov.append((m.start(), m.end()))
                g1_val, g3_val = float(m.group(1)), float(m.group(3))
                v1 = int(round(g1_val * 10000)) if (m.group(2) or (g1_val < 100 and g1_val <= g3_val)) else int(round(g1_val))
                v2 = int(round(g3_val * 10000))
                rk = (v1, v2)
                if rk not in range_seen:
                    range_seen[rk] = (m.group(0), [loc])
                elif len(range_seen[rk][1]) < 3 and loc not in range_seen[rk][1]:
                    range_seen[rk][1].append(loc)
            for m in _SINGLE_WAN_RE.finditer(txt):
                ms, me = m.start(), m.end()
                if any(cs <= ms and me <= ce for cs, ce in rcov):
                    continue
                val = int(round(float(m.group(1)) * 10000))
                if val not in single_seen:
                    single_seen[val] = (m.group(0), [loc])
                elif len(single_seen[val][1]) < 3 and loc not in single_seen[val][1]:
                    single_seen[val][1].append(loc)

        basis_cycles = "IEC 60947-2:2024 Cl. 8.2.4.2, Table 7 / GB/T 14048.2—2020 Cl. 7.2.4.2, 表 8"
        for (v1, v2), (raw_expr, locs) in range_seen.items():
            matched.append({
                "matched_source": raw_expr,
                "target": f"{v1:,} to {v2:,} operating cycles",
                "statutory_zh": "操作循环次数",
                "code": "",
                "basis": basis_cycles,
                "source_file": "numeric-rule",
                "locations": locs,
            })
        for val, (raw_expr, locs) in single_seen.items():
            matched.append({
                "matched_source": raw_expr,
                "target": f"{val:,} operating cycles",
                "statutory_zh": "操作循环次数",
                "code": "",
                "basis": basis_cycles,
                "source_file": "numeric-rule",
                "locations": locs,
            })

    return {"direction": direction, "match_count": len(matched), "matches": matched}


def run_self_test() -> int:
    import tempfile

    before_skill_files = sorted(p.relative_to(SKILL_ROOT).as_posix() for p in SKILL_ROOT.rglob("*") if p.is_file())
    acb_entries = build_glossary("acb", None)
    assert all(len(e["code"]) <= 28 or "/" in e["code"] for e in acb_entries), [e for e in acb_entries if len(e["code"]) > 28]
    ax_entry = next(e for e in acb_entries if e["zh"] == "辅助触头" and e["source_file"] == "iec_60947_2_standard.md")
    assert "4.6" in ax_entry["basis"] or "O/I" in ax_entry["basis"], ax_entry
    assert lookup_terms([("P0:L1", "Series fuse per line pole.")], acb_entries, "en2zh")["match_count"] == 0

    zh_sample = [("P1:L1", "分励脱扣器、闭合电磁铁、抽屉式断路器、抽屉式空气断路器、开孔器与合闸准备就绪触点，机械操作 2万次，电寿命 1万~2万次，另测 5000~1万次 与 1~2万次。"), ("P1:L2", "另测 2 万次。")]
    r_zh = lookup_terms(zh_sample, acb_entries, "zh2en")
    targets_zh = " | ".join(m["target"] for m in r_zh["matches"])
    sources_zh = [m["matched_source"] for m in r_zh["matches"]]
    assert "Shunt release" in targets_zh, targets_zh
    assert "Closing release" in targets_zh, targets_zh
    assert "panel hole saw" in targets_zh, targets_zh
    assert "withdrawable circuit-breaker" in targets_zh.lower(), targets_zh
    assert "withdrawable air circuit-breaker" in targets_zh.lower(), targets_zh
    assert "断路器" not in sources_zh, sources_zh
    assert "Ready-to-close contact" in targets_zh, targets_zh
    assert "20,000 operating cycles" in targets_zh, targets_zh
    assert "10,000 to 20,000 operating cycles" in targets_zh, targets_zh
    assert "5,000 to 10,000 operating cycles" in targets_zh, targets_zh
    assert "50,000,000" not in targets_zh, targets_zh

    for e in acb_entries + build_glossary("mccb", None):
        assert not re.search(r"Cl\.|Industry|\{\{|[\u4e00-\u9fff]", e["en"]), e
    al_cond = lookup_terms([("P1:L3", "Terminals marked AL or AL/CU per D.5.2.")], build_glossary("mccb", None), "en2zh")
    assert not any(m["target"] == "报警开关" for m in al_cond["matches"]), al_cond
    al_lowercase = lookup_terms([("P1:L4", "et al. reference")], acb_entries, "en2zh")
    assert not any(m["target"] == "报警开关" for m in al_lowercase["matches"]), al_lowercase
    two_wan = [m for m in r_zh["matches"] if m["target"] == "20,000 operating cycles"]
    assert len(two_wan) == 1 and two_wan[0]["locations"] == ["P1:L1", "P1:L2"], two_wan
    assert "Withdrawable interphase barrier (DD)" not in targets_zh, targets_zh
    shunt_matches = [m for m in r_zh["matches"] if m["matched_source"] == "分励脱扣器"]
    assert len(shunt_matches) == 1 and shunt_matches[0]["target"] == "Shunt release", shunt_matches

    assert "≥ ± 10 K" == _common.clean_md_latex(r"$\ge \pm 10\text{ K}$"), _common.clean_md_latex(r"$\ge \pm 10\text{ K}$")

    mccb_entries = build_glossary("mccb", None)
    en_sample = [("P2:L1", "Moulded-case circuit-breaker (MCCB) Icu1 18 kA; short-circuit breaking capacity; power loss 42 W.")]
    r_en = lookup_terms(en_sample, mccb_entries, "en2zh")
    targets_en = " | ".join(f"{m['target']} [{m['basis']}]" for m in r_en["matches"])
    assert "塑料外壳式断路器" in targets_en, targets_en
    assert "功耗" in targets_en, targets_en
    assert not any("单极极限" in m["target"] for m in r_en["matches"]), r_en
    assert not any("暂未收录" in m["basis"] for m in r_en["matches"]), r_en
    ult_hit = next(m for m in r_en["matches"] if m["target"] == "短路分断能力")
    assert ult_hit["gb_missing"] is False, ult_hit

    r_ult_icu = lookup_terms([("P2:L1b", "ultimate short-circuit breaking capacity")], mccb_entries, "en2zh")
    assert r_ult_icu["match_count"] == 1 and r_ult_icu["matches"][0]["target"] == "额定极限短路分断能力", r_ult_icu

    cbi_hit = lookup_terms([("P2:L2", "CBI and Circuit-breakers not fulfilling the requirements for overcurrent protection (CBIs)")], mccb_entries, "en2zh")
    assert cbi_hit["match_count"] == 1 and cbi_hit["matches"][0]["gb_missing"] is False, cbi_hit
    annex_abbr = lookup_terms([("P2:L4", "CBR, CBI, MRCD, ICB, CBAR and PLC")], mccb_entries, "en2zh")
    assert {m["matched_source"].upper() for m in annex_abbr["matches"]} == {"CBR", "CBI", "MRCD", "ICB", "CBAR", "PLC"}, annex_abbr

    ext_hit = lookup_terms([("P2:L3", "Basic distribution trip unit and Thermal memory")], acb_entries, "en2zh")
    ext_map = {m["matched_source"]: m for m in ext_hit["matches"]}
    assert ext_map["Basic distribution trip unit"]["target"] == "基本配电型脱扣器" and ext_map["Basic distribution trip unit"]["gb_missing"] is False, ext_map
    assert ext_map["Thermal memory"]["target"] == "热记忆" and ext_map["Thermal memory"]["gb_missing"] is False, ext_map

    r_codes = lookup_terms([("P3:L1", "ETU, MCR, ZSI and ACB")], acb_entries, "en2zh")
    code_map = {m["matched_source"].upper(): m["target"] for m in r_codes["matches"]}
    assert code_map.get("ETU") == "电子脱扣器", r_codes
    assert code_map.get("MCR") == "接通电流脱扣器", r_codes
    assert code_map.get("ZSI") == "区域选择性联锁", r_codes
    assert code_map.get("ACB") == "空气断路器", r_codes

    r_mccb_codes = lookup_terms([("P3:L2", "MCCB with TM-D release")], mccb_entries, "en2zh")
    mc_map = {m["matched_source"].upper(): m["target"] for m in r_mccb_codes["matches"]}
    assert mc_map.get("MCCB") == "塑料外壳式断路器", r_mccb_codes
    assert mc_map.get("TM-D") == "热磁脱扣器", r_mccb_codes

    try:
        build_glossary("acb", "/nonexistent_region_path_xyz.md")
        raise AssertionError("Expected FileNotFoundError for missing --region")
    except FileNotFoundError:
        pass

    aliases = load_zh_legacy_aliases()
    assert len(aliases["acb"]) == 8 and len(aliases["mccb"]) == 5 and len(aliases["common"]) == 18, {
        k: len(v) for k, v in aliases.items()
    }

    us_entries = build_glossary("mccb", str(SKILL_ROOT / "references" / "regions" / "us.md"))
    r_us = lookup_terms(
        [("U1:L1", "塑料外壳式断路器配分励脱扣器和电动机操作机构，额定极限短路分断能力 65 kA。")],
        us_entries,
        "zh2en",
    )
    us_map = {m["matched_source"]: m["target"] for m in r_us["matches"]}
    assert us_map.get("塑料外壳式断路器") == "Molded-case circuit breaker", us_map
    assert us_map.get("分励脱扣器") == "Shunt-trip release", us_map
    assert us_map.get("电动机操作机构") == "Electrical operator", us_map
    assert us_map.get("额定极限短路分断能力") == "Interrupting rating", us_map

    with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False, encoding="utf-8") as tf:
        json.dump({"schema": "chint-office-extract/v1", "source": "cat.pdf", "total_units": 1, "scanned_units": 1, "low_text_pages": [], "units": [{"location": "P1:L1", "text": "分励脱扣器"}]}, tf)
        tpath = Path(tf.name)
    try:
        _, units = load_text_units(str(tpath))
        r_pipe = lookup_terms(units, acb_entries, "zh2en")
        assert any("Shunt release" in m["target"] for m in r_pipe["matches"]), r_pipe
    finally:
        tpath.unlink(missing_ok=True)

    bulk_zh = [(f"B{i}:L1", "抽屉式断路器配分励脱扣器、闭合电磁铁、欠电压脱扣器与报警开关。") for i in range(1, 1001)]
    r_bulk_zh = lookup_terms(bulk_zh, acb_entries, "zh2en")
    bulk_zh_targets = {m["target"] for m in r_bulk_zh["matches"]}
    assert "Shunt release" in bulk_zh_targets and "断路器" not in [m["matched_source"] for m in r_bulk_zh["matches"]], r_bulk_zh
    bulk_en = [(f"B{i}:L1", "Withdrawable air circuit-breaker with Shunt release and Closing release.") for i in range(1, 1001)]
    r_bulk_en = lookup_terms(bulk_en, acb_entries, "en2zh")
    assert any(m["target"] == "分励脱扣器" for m in r_bulk_en["matches"]), r_bulk_en

    r_alias_en = lookup_terms(
        [("A1:L1", "Drawout breaker with shunt trip, power dissipation 42 W, and Closed electromagnet.")],
        acb_entries,
        "en2zh",
    )
    a_en_map = {m["matched_source"].lower(): m for m in r_alias_en["matches"]}
    assert a_en_map["drawout"]["target"] == "抽屉式断路器" and a_en_map["drawout"]["alias_forbidden"] is False, a_en_map
    assert a_en_map["shunt trip"]["target"] == "分励脱扣器" and a_en_map["shunt trip"]["alias_forbidden"] is False, a_en_map
    assert a_en_map["power dissipation"]["target"] == "功耗" and a_en_map["power dissipation"]["alias_forbidden"] is False, a_en_map
    assert a_en_map["closed electromagnet"]["target"] == "闭合脱扣器" and a_en_map["closed electromagnet"]["alias_forbidden"] is False, a_en_map
    r_alias_drawer = lookup_terms([("A1:L1b", "drawer type")], acb_entries, "en2zh")
    assert r_alias_drawer["match_count"] == 1 and r_alias_drawer["matches"][0]["target"] == "抽屉式断路器" and r_alias_drawer["matches"][0]["alias_forbidden"] is False, r_alias_drawer

    r_forb_en = lookup_terms(
        [("A1:L2", "Drawer box with shunting release, Earch current transformer, and closed capacity.")],
        acb_entries,
        "en2zh",
    )
    f_en_map = {m["matched_source"].lower(): m for m in r_forb_en["matches"]}
    assert f_en_map["drawer box"]["target"] == "抽屉座" and f_en_map["drawer box"]["alias_forbidden"] is True, f_en_map
    assert f_en_map["shunting release"]["target"] == "分励脱扣器" and f_en_map["shunting release"]["alias_forbidden"] is True, f_en_map
    assert f_en_map["earch current transformer"]["target"] == "地电流互感器" and f_en_map["earch current transformer"]["alias_forbidden"] is True, f_en_map
    assert f_en_map["closed capacity"]["target"] == "额定短路接通能力" and f_en_map["closed capacity"]["alias_forbidden"] is True, f_en_map

    r_rct = lookup_terms([("A1:L2b", "漏电互感器与 Inm")], acb_entries, "zh2en")
    rct_map = {m["matched_source"]: m for m in r_rct["matches"]}
    assert rct_map["漏电互感器"]["target"] == "Residual current transformer" and rct_map["漏电互感器"]["alias_forbidden"] is False, rct_map
    assert rct_map["Inm"]["target"] == "frame size" and rct_map["Inm"]["alias_forbidden"] is False, rct_map

    r_off = lookup_terms([("A1:L3", "OFF position")], acb_entries, "en2zh")
    assert r_off["match_count"] == 1 and r_off["matches"][0]["target"] == "断路器断开位置", r_off

    r_new = lookup_terms([("A1:L4", "guide frame, rating plug, breaking time")], acb_entries, "en2zh")
    new_map = {m["matched_source"].lower(): m for m in r_new["matches"]}
    assert new_map["guide frame"]["target"] == "抽屉座" and new_map["guide frame"]["alias_forbidden"] is False, new_map
    assert new_map["rating plug"]["target"] == "额定电流模块" and new_map["rating plug"]["alias_forbidden"] is False, new_map
    assert new_map["breaking time"]["target"] == "分断时间" and new_map["breaking time"]["alias_forbidden"] is False, new_map

    r_alias_zh = lookup_terms([("A2:L1", "框架断路器、抽出式断路器、合闸涌流脱扣器")], acb_entries, "zh2en")
    a_zh_map = {m["matched_source"]: m for m in r_alias_zh["matches"]}
    assert a_zh_map["框架断路器"]["target"].lower().startswith("air circuit-breaker") and a_zh_map["框架断路器"]["alias_forbidden"] is False, a_zh_map
    assert a_zh_map["抽出式断路器"]["target"] == "withdrawable circuit-breaker" and a_zh_map["抽出式断路器"]["alias_forbidden"] is False, a_zh_map
    assert a_zh_map["合闸涌流脱扣器"]["target"] == "making-current release" and a_zh_map["合闸涌流脱扣器"]["alias_forbidden"] is True, a_zh_map

    r_can_ref = lookup_terms([("A3:L1", "抽屉式断路器")], acb_entries, "zh2en")
    assert "drawout" in r_can_ref["matches"][0].get("en_aliases", ""), r_can_ref

    assert "T 14048.2" not in split_keys("GB/T 14048.2", is_zh=False)
    assert split_keys("ON/OFF indication", is_zh=False) == ["ON/OFF indication"]
    r_r1 = {m["matched_source"]: m["target"] for m in lookup_terms([("R1", "Integral Fuses and PE")], acb_entries, "en2zh")["matches"]}
    assert r_r1.get("Integral Fuses") == "内装熔断器" and r_r1.get("PE") == "保护接地端子", r_r1
    r_r2 = lookup_terms([("R2", "全分断时间")], acb_entries, "zh2en")
    assert r_r2["match_count"] == 1 and r_r2["matches"][0]["target"] == "breaking time" and not r_r2["matches"][0]["alias_forbidden"], r_r2
    r_r34 = lookup_terms([("R3", "LVPCB with shunt opening release and ON/OFF indication")], acb_entries, "en2zh")
    m_r34 = {m["matched_source"].lower(): m for m in r_r34["matches"]}
    assert m_r34["lvpcb"]["alias_forbidden"] is False and m_r34["lvpcb"]["target"] == "空气断路器", m_r34
    assert m_r34["shunt opening release"]["alias_forbidden"] is False and m_r34["shunt opening release"]["target"] == "分励脱扣器", m_r34
    assert m_r34["on/off indication"]["target"] == "主触头位置指示", m_r34
    r_r12 = lookup_terms([("R12", "door interlock")], acb_entries, "en2zh")
    assert r_r12["match_count"] == 1 and r_r12["matches"][0]["target"] == "位置门联锁", r_r12
    r_r13 = lookup_terms([("R13", "I2t and I2t protection")], acb_entries, "en2zh")
    m_r13 = {m["matched_source"]: m["target"] for m in r_r13["matches"]}
    assert m_r13.get("I2t") == "断路器的 I²t 特性" and m_r13.get("I2t protection") == "短路短延时保护", m_r13
    r_sup_zh = lookup_terms([("R15", "灼热丝试验")], acb_entries, "zh2en")
    assert r_sup_zh["match_count"] == 1 and r_sup_zh["matches"][0]["target"] == "glow-wire test", r_sup_zh
    r_sup_en = lookup_terms([("R16", "glow-wire test")], acb_entries, "en2zh")
    assert r_sup_en["match_count"] == 1 and r_sup_en["matches"][0]["target"] == "灼热丝试验", r_sup_en

    r_ovr = lookup_terms([("CR1", "Override")], acb_entries, "zh2en")
    assert r_ovr["match_count"] == 1 and r_ovr["matches"][0]["target"] == "instantaneous override", r_ovr
    r_tsym = lookup_terms([("CR2", "Tr, Tsd, Tg")], acb_entries, "en2zh")
    m_tsym = {m["matched_source"]: m for m in r_tsym["matches"]}
    assert m_tsym["Tr"]["target"] == "过载脱扣时间" and m_tsym["Tr"]["alias_forbidden"] is False, m_tsym
    assert m_tsym["Tsd"]["target"] == "短延时脱扣时间" and m_tsym["Tsd"]["alias_forbidden"] is False, m_tsym
    assert m_tsym["Tg"]["target"] == "接地故障脱扣时间" and m_tsym["Tg"]["alias_forbidden"] is False, m_tsym
    r_mccb_sde = lookup_terms([("CR3", "Alarm Contact")], mccb_entries, "en2zh")
    assert len(r_mccb_sde["matches"]) == 1 and r_mccb_sde["matches"][0]["target"] == "报警开关", r_mccb_sde
    r_mccb_sde2 = lookup_terms([("CR3b", "SDE")], mccb_entries, "en2zh")
    assert len(r_mccb_sde2["matches"]) == 1 and r_mccb_sde2["matches"][0]["target"] == "报警开关", r_mccb_sde2
    r_mccb_zh = lookup_terms([("CR4", "报警触头、接线端子防护罩、防尘罩")], mccb_entries, "zh2en")
    m_mzh = {m["matched_source"]: m["target"] for m in r_mccb_zh["matches"]}
    assert m_mzh.get("报警触头") == "Alarm switch", m_mzh
    assert m_mzh.get("接线端子防护罩") == "Extended terminal shield" and m_mzh.get("防尘罩") == "Terminal shield", m_mzh

    r_tpl_zh = lookup_terms(
        [("TPL1", "试验程序Ⅲ；试验程序 II；B 型 CBR 和 MRCD；选择性类别 A；CBI W 级；三极断路器；真空中分断；不间断工作制；固定式空气断路器；抽屉式相间隔板；插入式底座；板后垂直接线；适合隔离—CBI")],
        acb_entries + [e for e in mccb_entries if e["zh"] not in {x["zh"] for x in acb_entries}],
        "zh2en",
    )
    tpl_zh = {m["matched_source"]: m["target"] for m in r_tpl_zh["matches"]}
    assert tpl_zh.get("试验程序Ⅲ") == "Test sequence III" and tpl_zh.get("试验程序 II") == "Test sequence II", tpl_zh
    assert tpl_zh.get("B 型 CBR 和 MRCD") == "CBRs and MRCDs of type B", tpl_zh
    assert tpl_zh.get("选择性类别 A") == "Selectivity category A", tpl_zh
    assert tpl_zh.get("CBI W 级") == "CBI class W", tpl_zh
    assert tpl_zh.get("三极断路器") == "three-pole circuit-breaker", tpl_zh
    assert tpl_zh.get("真空中分断") == "vacuum" and tpl_zh.get("不间断工作制") == "uninterrupted duty", tpl_zh
    assert tpl_zh.get("固定式空气断路器") == "Fixed air circuit-breaker", tpl_zh
    assert tpl_zh.get("抽屉式相间隔板") == "Withdrawable interphase barrier", tpl_zh
    assert tpl_zh.get("插入式底座") == "Plug-in base" and tpl_zh.get("板后垂直接线") == "Rear vertical connection", tpl_zh
    assert tpl_zh.get("适合隔离—CBI") == "isolation suitability – CBI classes X and Y", tpl_zh

    r_tpl_en = lookup_terms(
        [("TPL2", "Test sequence IV; CBRs and MRCDs of type A; Selectivity category B; CBI class Y; two-pole circuit-breaker")],
        acb_entries,
        "en2zh",
    )
    tpl_en = {m["matched_source"]: m["target"] for m in r_tpl_en["matches"]}
    assert tpl_en.get("Test sequence IV") == "试验程序Ⅳ", tpl_en
    assert tpl_en.get("CBRs and MRCDs of type A") == "A 型 CBR 和 MRCD", tpl_en
    assert tpl_en.get("Selectivity category B") == "选择性类别 B", tpl_en
    assert tpl_en.get("CBI class Y") == "CBI Y 级", tpl_en
    assert tpl_en.get("two-pole circuit-breaker") == "二极断路器", tpl_en

    # Extended dept isolation & disk index cache verification
    lv_entries = build_glossary("lv_general", None)
    assert not any(e["role"] in ("dept:acb", "dept:mccb") for e in lv_entries)
    assert not any(e["role"].startswith("dept:lv_general") for e in acb_entries)
    with tempfile.TemporaryDirectory() as td:
        td_path = Path(td)
        cdir = td_path / "cache"
        watched = td_path / "watched.md"
        watched.write_text("v1", encoding="utf-8")
        c1, hit1 = _glossary_cache.load_or_build_glossary(
            SKILL_ROOT, "acb", None, cache_dir=cdir, input_files=[watched],
            builder=lambda d, r: acb_entries,
        )
        c2, hit2 = _glossary_cache.load_or_build_glossary(
            SKILL_ROOT, "acb", None, cache_dir=cdir, input_files=[watched],
            builder=lambda d, r: (_ for _ in ()).throw(AssertionError("Cache should have hit")),
        )
        assert hit1 is False and hit2 is True and c1 == c2, (hit1, hit2)
        assert all(isinstance(e.get("forbidden_zh_keys", set()), set) for e in c2)
        watched.write_text("v2-modified", encoding="utf-8")
        _, hit3 = _glossary_cache.load_or_build_glossary(
            SKILL_ROOT, "acb", None, cache_dir=cdir, input_files=[watched],
            builder=lambda d, r: acb_entries,
        )
        assert hit3 is False, "Cache did not invalidate on file change"

        ro_dir = td_path / "ro_cache"
        ro_dir.mkdir()
        try:
            os.chmod(ro_dir, 0o555)
            c_ro, hit_ro = _glossary_cache.load_or_build_glossary(
                SKILL_ROOT, "acb", None, cache_dir=ro_dir / "nested", input_files=[watched],
                builder=lambda d, r: acb_entries,
            )
            assert hit_ro is False and c_ro == acb_entries
        finally:
            os.chmod(ro_dir, 0o755)

    after_skill_files = sorted(p.relative_to(SKILL_ROOT).as_posix() for p in SKILL_ROOT.rglob("*") if p.is_file())
    assert before_skill_files == after_skill_files, "Cache leaked inside SKILL_ROOT"

    print("SELF-TEST PASS: glossary_lookup.py verified (modularized build+cache, extended depts, clean table cols, span dedup, range 万次, alias SSOT, bilingual aliases, excel supplement, templates, missing --region error, 1000-line mask).")
    return 0


def main() -> int:
    _ensure_utf8_stdio()
    parser = argparse.ArgumentParser(description="SSOT Markdown glossary lookup for chint-translation")
    parser.add_argument("source", nargs="?", help="Text file, chint-office-extract/v1 JSON, or '-'")
    parser.add_argument("--dir", choices=["zh2en", "en2zh"], default="zh2en")
    parser.add_argument("--dept", choices=list(ALL_DEPT_CHOICES), default="all")
    parser.add_argument("--region", help="Optional isolated region override Markdown path")
    parser.add_argument("--json", action="store_true", help="Emit JSON output")
    parser.add_argument("--self-test", action="store_true", help="Run built-in verification suite")
    args = parser.parse_args()

    try:
        if args.self_test:
            return run_self_test()
        if not args.source:
            parser.error("source is required unless --self-test is set")

        _common.maybe_auto_sync_terms(SKILL_ROOT)
        src_name, units = load_text_units(args.source)
        entries = build_glossary(args.dept, args.region)
        res = lookup_terms(units, entries, args.dir)
        res["source"] = src_name
        res["dept"] = args.dept

        if args.json:
            print(json.dumps(res, ensure_ascii=False, indent=2))
        else:
            print("| Source Match | Canonical Target | Bilingual Aliases (Ref) | Clause / Standard Basis | Origin | Locations |")
            print("| :--- | :--- | :--- | :--- | :--- | :--- |")
            for m in res["matches"]:
                locs = ", ".join(m["locations"])
                alias_parts = []
                if m.get("zh_aliases"):
                    alias_parts.append(f"ZH: {m['zh_aliases']}")
                if m.get("en_aliases"):
                    alias_parts.append(f"EN: {m['en_aliases']}")
                alias_col = " / ".join(alias_parts) or "—"
                badge = " ⚠️ `[禁用别名]`" if m.get("alias_forbidden") else ""
                print(f"| `{m['matched_source']}`{badge} | **{m['target']}** | {alias_col} | {m['basis']} | `{m['source_file']}` | `{locs}` |")
        return 0
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
