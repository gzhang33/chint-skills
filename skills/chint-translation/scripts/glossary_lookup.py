#!/usr/bin/env python3
"""Pure-stdlib SSOT glossary & conversion lookup engine for chint-translation."""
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
STD_FILE = SKILL_ROOT / "references" / "iec_60947_2_standard.md"
ANNEX_FILE = SKILL_ROOT / "references" / "iec_annexes.md"
DEPT_DIR = SKILL_ROOT / "references" / "departments"
BLACKLIST_FILE = SKILL_ROOT / "references" / "audit_blacklist.md"


def _ensure_utf8_stdio() -> None:
    """Force UTF-8 on stdio streams so piped JSON/text works on Windows cp936 consoles."""
    for stream in (sys.stdin, sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            try:
                stream.reconfigure(encoding="utf-8")
            except (AttributeError, OSError, ValueError):
                pass

GENERIC_EN_STOP = {
    "base", "fixed", "type", "class", "status", "tests", "mode", "unit",
    "duty", "items", "aux", "releases", "environment", "type tests",
}
SHORT_ALLOW = {"Ue", "Ui", "In", "Ir", "Ii", "Ig", "Is", "IB", "KL", "DD", "FD", "EB", "AX", "AL", "MI", "RU"}

_WS_RE = re.compile(r"\s+")
_GB_GAP_RE = re.compile(r"\s*[（(][^）)]*暂未收录[^）)]*[)）]")
_EN_PAREN_META_RE = re.compile(r"\s*[（(](?:Cl\.|IEC\s|GB\s|Industry|\{\{)[^）)]*[)）]")
_EN_PAREN_CJK_RE = re.compile(r"\s*[（(][^）)]*[\u4e00-\u9fff][^）)]*[)）]")
_H2_NUM_RE = re.compile(r"##\s*(\d+)\.")
_PAREN_RE = re.compile(r"\s*[（(][^）)]+[)）]")
_ABBR_RE = re.compile(r"(?<=\()([A-Z]{3,6})(?:s(?=\)))?(?=[\s);,)])")
_CJK_RE = re.compile(r"[\u4e00-\u9fff]")
_CODE_TOKEN_RE = re.compile(r"[A-Za-z][A-Za-z0-9Δ_-]{1,7}")
_RANGE_WAN_RE = re.compile(r"(\d+(?:\.\d+)?)\s*(万)?\s*[~～\-–]\s*(\d+(?:\.\d+)?)\s*万\s*次")
_SINGLE_WAN_RE = re.compile(r"(\d+(?:\.\d+)?)\s*万\s*次")
_AL_CONDUCTOR_RE = re.compile(r"(?i)AL/CU|CU/AL|\bmarked\s+AL\b|aluminium|aluminum|\bD\.5\.2\b")


def clean_md(text: str) -> str:
    return _common.clean_md_latex(text)


def _strip_gb_gap_note(text: str) -> str:
    if "暂未收录" not in text:
        return _WS_RE.sub(" ", text).strip()
    cleaned = _GB_GAP_RE.sub("", text)
    return _WS_RE.sub(" ", cleaned).strip()


def _sanitize_en_target(text: str) -> str:
    if "(" not in text and "（" not in text:
        return _WS_RE.sub(" ", text).strip()
    cleaned = _EN_PAREN_META_RE.sub("", text)
    cleaned = _EN_PAREN_CJK_RE.sub("", cleaned)
    return _WS_RE.sub(" ", cleaned).strip()


def load_zh_legacy_aliases(md_path: Path | None = None) -> dict[str, list[dict[str, str]]]:
    """Parse Section 6 legacy Chinese alias mapping from audit_blacklist.md."""
    path = md_path or BLACKLIST_FILE
    if not path.is_file():
        raise FileNotFoundError(f"Blacklist SSOT not found: {path}")

    aliases: dict[str, list[dict[str, str]]] = {"acb": [], "mccb": [], "common": []}
    for h2, _, cells in _common.iter_md_table_rows(path.read_text(encoding="utf-8")):
        m = _H2_NUM_RE.match(h2)
        if not m or int(m.group(1)) != 6 or len(cells) < 5:
            continue
        scope = cells[0].strip().lower()
        zh = cells[1].strip()
        en = cells[2].strip()
        code = cells[3].strip()
        basis = cells[4].strip()
        if code in {"—", "-"}:
            code = ""
        if scope and zh and en:
            aliases.setdefault(scope, []).append({
                "zh": zh,
                "en": en,
                "code": code,
                "basis": basis,
            })
    return aliases


def split_top_level(text: str, seps: str = "/;；") -> list[str]:
    parts: list[str] = []
    buf: list[str] = []
    depth = 0
    for ch in text:
        if ch in "(（[":
            depth += 1
        elif ch in ")）]" and depth > 0:
            depth -= 1
        if depth == 0 and ch in seps:
            piece = "".join(buf).strip(" ;；，,")
            if piece:
                parts.append(piece)
            buf = []
        else:
            buf.append(ch)
    tail = "".join(buf).strip(" ;；，,")
    if tail:
        parts.append(tail)
    return parts


def split_keys(text: str, is_zh: bool) -> list[str]:
    cleaned = clean_md(text)
    if not cleaned or cleaned in {"—", "-", "N/A"}:
        return []
    if "暂未收录" in cleaned:
        cleaned = _GB_GAP_RE.sub("", cleaned).strip()
    parts = split_top_level(cleaned, seps="/;；")
    keys: list[str] = []
    for p in parts:
        keys.append(p)
        if "(" in p or "（" in p:
            bare = _PAREN_RE.sub("", p).strip()
            if bare and bare != p:
                keys.append(bare)
        if is_zh:
            if "：" in p:
                head = p.split("：", 1)[0].strip()
                if len(head) >= 2:
                    keys.append(head)
        elif "(" in p:
            for abbr in _ABBR_RE.findall(p):
                keys.append(abbr)
    out: list[str] = []
    for k in keys:
        if k in {"—", "-", "N/A"}:
            continue
        if is_zh:
            if len(k) >= 2 and _CJK_RE.search(k):
                out.append(k)
        else:
            if k.lower() in GENERIC_EN_STOP:
                continue
            if len(k) >= 3 or k in SHORT_ALLOW:
                out.append(k)
    return list(dict.fromkeys(out))


def extract_rows_from_md(md_path: Path, role: str) -> list[dict]:
    entries: list[dict] = []
    if not md_path.exists():
        return entries

    prev_raw_headers: list[str] | None = None
    zh_col = en_col = code_col = clause_col = note_col = None

    for h2, raw_headers, cells in _common.iter_md_table_rows(md_path.read_text(encoding="utf-8")):
        if "Blacklist" in h2 or "Guardrails" in h2:
            continue
        if len(cells) < 2 or all(c in {"—", "-", ""} for c in cells):
            continue

        if raw_headers is not prev_raw_headers:
            prev_raw_headers = raw_headers
            headers = [clean_md(c).lower() for c in raw_headers]
            zh_col = en_col = code_col = clause_col = note_col = None
            for idx, h in enumerate(headers):
                if "chinese" in h:
                    zh_col = idx
                elif "english" in h:
                    en_col = idx
                elif "code" in h or ("symbol" in h and "note" not in h):
                    if code_col is None:
                        code_col = idx
                elif "note" in h or "meaning" in h or "rule" in h or "function" in h or "slot" in h:
                    note_col = idx
                elif "clause" in h or "2024" in h:
                    clause_col = idx

        if zh_col is None or en_col is None or zh_col >= len(cells) or en_col >= len(cells):
            continue

        zh_raw, en_raw = cells[zh_col], cells[en_col]
        code_raw = cells[code_col] if code_col is not None and code_col < len(cells) else ""
        clause_raw = cells[clause_col] if clause_col is not None and clause_col < len(cells) else ""
        note_raw = cells[note_col] if note_col is not None and note_col < len(cells) else ""

        zh_full = clean_md(zh_raw)
        en_full = clean_md(en_raw)
        if not zh_full or not en_full or zh_full in {"—", "-"} or en_full in {"—", "-"}:
            continue
        if zh_full.startswith("(") or zh_full.startswith("（"):
            continue

        base_basis_parts = [p for p in [clean_md(clause_raw), clean_md(note_raw)] if p and p != "—"]
        base_basis = "; ".join(base_basis_parts)
        # Truncate on a clause boundary and mark the cut explicitly, so a downstream
        # contract check can distinguish "shortened with notice" from a corrupted tail.
        if len(base_basis) > 260:
            cut = base_basis[:257]
            boundary = max(cut.rfind("; "), cut.rfind(" / "), cut.rfind(", "))
            if boundary > 120:
                cut = cut[:boundary]
            base_basis = cut.rstrip(" ;,") + " …（依据摘录已截断）"

        zh_slash = split_top_level(zh_full, seps="/")
        en_slash = split_top_level(en_full, seps="/")
        code_clean = clean_md(code_raw)
        if len(code_clean) > 28 and "/" not in code_clean:
            code_clean = ""
        code_slash = split_top_level(code_clean, seps="/") if code_clean and code_clean not in {"—", "-"} else []
        if len(zh_slash) > 1 and len(zh_slash) == len(en_slash):
            pairs = [(z, e) for z, e in zip(zh_slash, en_slash)]
        else:
            pairs = [(zh_full, en_full)]

        for idx, (z_txt, e_txt) in enumerate(pairs):
            pair_code = code_slash[idx] if len(pairs) > 1 and len(code_slash) == len(pairs) else code_clean
            if pair_code in {"—", "-"}:
                pair_code = ""
            pair_gb_gap = ("暂未收录" in z_txt) or ("暂未收录" in e_txt)
            clean_z = _strip_gb_gap_note(z_txt)
            clean_e = _sanitize_en_target(_strip_gb_gap_note(e_txt))
            pair_basis = base_basis
            if pair_gb_gap and "暂未收录" not in pair_basis:
                pair_basis = f"GB/T 14048.2—2020 暂未收录（IEC 2024 新增）; {pair_basis}".strip("; ")
            zh_keys = split_keys(clean_z, is_zh=True)
            en_keys = split_keys(clean_e, is_zh=False)
            if pair_code:
                for ck in split_keys(pair_code, is_zh=False):
                    if _CODE_TOKEN_RE.fullmatch(ck) and ck.lower() not in GENERIC_EN_STOP:
                        en_keys.append(ck)
            entries.append({
                "role": role,
                "source_file": md_path.name,
                "zh": clean_z,
                "en": clean_e,
                "code": pair_code,
                "gb_missing": pair_gb_gap,
                "basis": pair_basis,
                "zh_keys": list(dict.fromkeys(zh_keys)),
                "en_keys": list(dict.fromkeys(en_keys)),
            })
    return entries


def _alias_entries(scope: str, role: str, aliases: dict[str, list[dict[str, str]]] | None = None) -> list[dict]:
    table = aliases if aliases is not None else load_zh_legacy_aliases()
    out: list[dict] = []
    for item in table.get(scope, []):
        out.append({
            "role": role,
            "source_file": "zh-legacy-alias",
            "zh": item["zh"],
            "en": item["en"],
            "code": item["code"],
            "gb_missing": False,
            "basis": item["basis"],
            "zh_keys": [item["zh"]],
            "en_keys": [],
        })
    return out


def build_glossary(dept: str, region_path: str | None) -> list[dict]:
    entries: list[dict] = []
    if dept in {"acb", "all"}:
        entries.extend(extract_rows_from_md(DEPT_DIR / "acb.md", "dept:acb"))
    if dept in {"mccb", "all"}:
        entries.extend(extract_rows_from_md(DEPT_DIR / "mccb.md", "dept:mccb"))
    entries.extend(extract_rows_from_md(STD_FILE, "standard"))
    if ANNEX_FILE.exists():
        entries.extend(extract_rows_from_md(ANNEX_FILE, "standard"))
    if region_path:
        rp = Path(region_path)
        if not rp.exists():
            raise FileNotFoundError(f"Region override file not found: {region_path}")
        entries.extend(extract_rows_from_md(rp, "region"))
    aliases = load_zh_legacy_aliases()
    if dept in {"acb", "all"}:
        entries.extend(_alias_entries("acb", "alias:dept", aliases))
    if dept in {"mccb", "all"}:
        entries.extend(_alias_entries("mccb", "alias:dept", aliases))
    entries.extend(_alias_entries("common", "alias:common", aliases))
    return entries


def load_text_units(source: str) -> tuple[str, list[tuple[str, str]]]:
    raw = sys.stdin.read() if source == "-" else Path(source).read_text(encoding="utf-8", errors="replace")
    stripped = raw.lstrip()
    if stripped.startswith("{"):
        try:
            obj = json.loads(raw)
            if isinstance(obj, dict) and obj.get("schema") == "chint-office-extract/v1":
                units = [(str(u["location"]), str(u["text"])) for u in obj.get("units", [])]
                return str(obj.get("source", source)), units
        except json.JSONDecodeError:
            pass
    lines = raw.splitlines()
    return source, [(f"Line {i}", l) for i, l in enumerate(lines, 1) if l.strip()]


def _role_prio(role: str) -> int:
    if role == "region":
        return 0
    if role.startswith("dept"):
        return 1
    if role == "standard":
        return 2
    if role == "alias:dept":
        return 3
    return 4


def lookup_terms(units: list[tuple[str, str]], entries: list[dict], direction: str) -> dict:
    full_text = "\n".join(t for _, t in units)
    full_text_low = full_text.lower()
    same_len_casefold = len(full_text_low) == len(full_text)
    matched: list[dict] = []
    seen_targets: set[tuple[str, str]] = set()
    covered_mask = bytearray(len(full_text))

    if direction == "zh2en":
        candidates: list[tuple[str, dict]] = []
        for e in entries:
            for k in e["zh_keys"]:
                candidates.append((k, e))
        candidates.sort(key=lambda x: (-len(x[0]), _role_prio(x[1]["role"])))
        seen_keys: set[str] = set()
        units_low: list[tuple[str, str]] | None = None
        for key, e in candidates:
            if key in seen_keys:
                continue
            key_low = key.lower()
            if key_low not in full_text_low:
                continue
            if same_len_casefold:
                klen = len(key_low)
                hits: list[tuple[int, int]] = []
                pos = 0
                while True:
                    idx = full_text_low.find(key_low, pos)
                    if idx < 0:
                        break
                    end = idx + klen
                    if 0 in covered_mask[idx:end]:
                        hits.append((idx, end))
                    pos = end
            else:
                pat_re = re.compile(re.escape(key), re.IGNORECASE)
                hits = [(m.start(), m.end()) for m in pat_re.finditer(full_text) if 0 in covered_mask[m.start():m.end()]]
            if hits:
                sig = (key, e["en"])
                if sig in seen_targets:
                    continue
                seen_keys.add(key)
                seen_targets.add(sig)
                for h_start, h_end in hits:
                    covered_mask[h_start:h_end] = b"\x01" * (h_end - h_start)
                if units_low is None:
                    units_low = [(loc, txt.lower()) for loc, txt in units]
                locs: list[str] = []
                for loc, txt_low in units_low:
                    if key_low in txt_low:
                        locs.append(loc)
                        if len(locs) == 3:
                            break
                matched.append({
                    "matched_source": full_text[hits[0][0] : hits[0][1]],
                    "target": e["en"],
                    "statutory_zh": e["zh"],
                    "code": e["code"],
                    "basis": e["basis"],
                    "source_file": e["source_file"],
                    "locations": locs,
                })

        if "万" in full_text:
            range_seen: dict[tuple[int, int], tuple[str, list[str]]] = {}
            single_seen: dict[int, tuple[str, list[str]]] = {}
            for loc, txt in units:
                if "万" not in txt:
                    continue
                rcov: list[tuple[int, int]] = []
                for m in _RANGE_WAN_RE.finditer(txt):
                    rcov.append((m.start(), m.end()))
                    g1_val = float(m.group(1))
                    g3_val = float(m.group(3))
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
    else:
        candidates = []
        for e in entries:
            for k in e["en_keys"]:
                candidates.append((k, e))
        candidates.sort(key=lambda x: (-len(x[0]), _role_prio(x[1]["role"])))
        seen_en_keys: set[str] = set()
        for key, e in candidates:
            k_low = key.lower()
            if k_low in seen_en_keys:
                continue
            is_short_code = len(key) <= 3 and key in SHORT_ALLOW
            if is_short_code:
                if key not in full_text:
                    continue
                flags = 0
            else:
                if k_low not in full_text_low:
                    continue
                flags = re.IGNORECASE
            pat_re = re.compile(rf"(?<![A-Za-z0-9]){re.escape(key)}(?![A-Za-z0-9])", flags)
            hits = [m for m in pat_re.finditer(full_text) if 0 in covered_mask[m.start():m.end()]]
            if key == "AL" and hits:
                hits = [
                    h
                    for h in hits
                    if not _AL_CONDUCTOR_RE.search(full_text[max(0, h.start() - 40) : min(len(full_text), h.end() + 40)])
                ]
            if hits:
                sig = (e["zh"], e["en"])
                if sig in seen_targets:
                    continue
                seen_en_keys.add(k_low)
                seen_targets.add(sig)
                for h in hits:
                    h_start, h_end = h.start(), h.end()
                    covered_mask[h_start:h_end] = b"\x01" * (h_end - h_start)
                locs = []
                for loc, txt in units:
                    if pat_re.search(txt) and (key != "AL" or not _AL_CONDUCTOR_RE.search(txt)):
                        locs.append(loc)
                        if len(locs) == 3:
                            break
                basis = e["basis"]
                if e["gb_missing"] and "GB/T 14048.2—2020 暂未收录" not in basis:
                    basis = f"GB/T 14048.2—2020 暂未收录; {basis}".strip("; ")
                matched.append({
                    "matched_source": hits[0].group(0),
                    "target": e["zh"],
                    "canonical_en": e["en"],
                    "gb_missing": e["gb_missing"],
                    "basis": basis,
                    "source_file": e["source_file"],
                    "locations": locs,
                })

    return {"direction": direction, "match_count": len(matched), "matches": matched}


def run_self_test() -> int:
    import tempfile

    acb_entries = build_glossary("acb", None)
    assert all(len(e["code"]) <= 28 or "/" in e["code"] for e in acb_entries), [e for e in acb_entries if len(e["code"]) > 28]
    ax_entry = next(e for e in acb_entries if e["code"] == "AX")
    assert "O/I" in ax_entry["basis"], ax_entry
    assert lookup_terms([("P0:L1", "Series fuse per line pole.")], acb_entries, "en2zh")["match_count"] == 0

    zh_sample = [("P1:L1", "分励脱扣器、闭合电磁铁、抽屉式断路器、开孔器与合闸准备就绪触点，机械操作 2万次，电寿命 1万~2万次，另测 5000~1万次 与 1~2万次。"), ("P1:L2", "另测 2 万次。")]
    r_zh = lookup_terms(zh_sample, acb_entries, "zh2en")
    targets_zh = " | ".join(m["target"] for m in r_zh["matches"])
    sources_zh = [m["matched_source"] for m in r_zh["matches"]]
    assert "Shunt release (SHT)" in targets_zh, targets_zh
    assert "Closing release (CEM)" in targets_zh, targets_zh
    assert "panel hole saw" in targets_zh, targets_zh
    assert "withdrawable air circuit-breaker" in targets_zh.lower(), targets_zh
    assert "断路器" not in sources_zh, sources_zh
    assert "Ready-to-close contact (SPC)" in targets_zh, targets_zh
    assert "20,000 operating cycles" in targets_zh, targets_zh
    assert "10,000 to 20,000 operating cycles" in targets_zh, targets_zh
    assert "5,000 to 10,000 operating cycles" in targets_zh, targets_zh
    assert "50,000,000" not in targets_zh, targets_zh

    # P1-11 & P1-12 regressions: clean targets & AL conductor context guard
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
    assert len(shunt_matches) == 1 and shunt_matches[0]["target"] == "Shunt release (SHT)", shunt_matches

    assert "≥ ± 10 K" == clean_md(r"$\ge \pm 10\text{ K}$"), clean_md(r"$\ge \pm 10\text{ K}$")

    mccb_entries = build_glossary("mccb", None)
    en_sample = [("P2:L1", "Moulded-case circuit-breaker (MCCB) Icu1 18 kA; ultimate short-circuit breaking capacity; power loss 42 W.")]
    r_en = lookup_terms(en_sample, mccb_entries, "en2zh")
    targets_en = " | ".join(f"{m['target']} [{m['basis']}]" for m in r_en["matches"])
    assert "塑料外壳式断路器" in targets_en, targets_en
    assert "功耗" in targets_en, targets_en
    # GB-gap descriptive entries are deliberately removed from the term bank;
    # only statutory low-voltage apparatus term nouns remain.
    assert not any("单极极限" in m["target"] for m in r_en["matches"]), r_en
    assert not any("暂未收录" in m["basis"] for m in r_en["matches"]), r_en
    ult_hit = next(m for m in r_en["matches"] if m["target"] == "短路分断（或接通）能力")
    assert ult_hit["gb_missing"] is False, ult_hit

    cbi_hit = lookup_terms([("P2:L2", "CBI and Circuit-breakers not fulfilling the requirements for overcurrent protection (CBIs)")], mccb_entries, "en2zh")
    assert cbi_hit["match_count"] == 1 and cbi_hit["matches"][0]["gb_missing"] is False, cbi_hit
    annex_abbr = lookup_terms([("P2:L4", "CBR, CBI, MRCD, ICB, CBAR and PLC")], mccb_entries, "en2zh")
    assert {m["matched_source"].upper() for m in annex_abbr["matches"]} == {"CBR", "CBI", "MRCD", "ICB", "CBAR", "PLC"}, annex_abbr

    ext_hit = lookup_terms([("P2:L3", "Basic distribution trip unit and Thermal memory")], acb_entries, "en2zh")
    ext_map = {m["matched_source"]: m for m in ext_hit["matches"]}
    assert ext_map["Basic distribution trip unit"]["target"] == "基本配电型脱扣器" and ext_map["Basic distribution trip unit"]["gb_missing"] is False, ext_map
    assert "CHINT" in ext_map["Basic distribution trip unit"]["basis"], ext_map["Basic distribution trip unit"]
    assert ext_map["Thermal memory"]["target"] == "热记忆" and ext_map["Thermal memory"]["gb_missing"] is False, ext_map
    assert "Industry" in ext_map["Thermal memory"]["basis"], ext_map["Thermal memory"]

    r_codes = lookup_terms([("P3:L1", "UVT, PSU, ETU, MCR, ZSI and ACB")], acb_entries, "en2zh")
    code_map = {m["matched_source"].upper(): m["target"] for m in r_codes["matches"]}
    assert code_map.get("UVT") == "欠电压脱扣器", r_codes
    assert code_map.get("PSU") == "电源模块", r_codes
    assert code_map.get("ETU") == "电子脱扣器", r_codes
    assert code_map.get("MCR") == "接通电流脱扣器", r_codes
    assert code_map.get("ZSI") == "区域选择性联锁", r_codes
    assert code_map.get("ACB") == "空气断路器（分类：万能式）", r_codes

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
    assert len(aliases["acb"]) == 10 and len(aliases["mccb"]) == 5 and len(aliases["common"]) == 20, {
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
        assert any("Shunt release (SHT)" in m["target"] for m in r_pipe["matches"]), r_pipe
    finally:
        tpath.unlink(missing_ok=True)

    bulk_zh = [(f"B{i}:L1", "抽屉式断路器配分励脱扣器、闭合电磁铁、欠电压脱扣器与报警开关。") for i in range(1, 1001)]
    r_bulk_zh = lookup_terms(bulk_zh, acb_entries, "zh2en")
    bulk_zh_targets = {m["target"] for m in r_bulk_zh["matches"]}
    assert "Shunt release (SHT)" in bulk_zh_targets and "断路器" not in [m["matched_source"] for m in r_bulk_zh["matches"]], r_bulk_zh
    bulk_en = [(f"B{i}:L1", "Withdrawable air circuit-breaker with Shunt release (SHT) and Closing release (CEM).") for i in range(1, 1001)]
    r_bulk_en = lookup_terms(bulk_en, acb_entries, "en2zh")
    assert any(m["target"] == "分励脱扣器" for m in r_bulk_en["matches"]), r_bulk_en

    print("SELF-TEST PASS: glossary_lookup.py verified (clean table cols, span dedup, range 万次, alias SSOT, missing --region error, 1000-line mask).")
    return 0


def _maybe_auto_sync_terms() -> None:
    _common.maybe_auto_sync_terms(SKILL_ROOT)


def main() -> int:
    _ensure_utf8_stdio()
    parser = argparse.ArgumentParser(description="SSOT Markdown glossary lookup for chint-translation")
    parser.add_argument("source", nargs="?", help="Text file, chint-office-extract/v1 JSON, or '-'")
    parser.add_argument("--dir", choices=["zh2en", "en2zh"], default="zh2en")
    parser.add_argument("--dept", choices=["acb", "mccb", "all"], default="all")
    parser.add_argument("--region", help="Optional isolated region override Markdown path")
    parser.add_argument("--json", action="store_true", help="Emit JSON output")
    parser.add_argument("--self-test", action="store_true", help="Run built-in verification suite")
    args = parser.parse_args()

    try:
        if args.self_test:
            return run_self_test()
        if not args.source:
            parser.error("source is required unless --self-test is set")

        _maybe_auto_sync_terms()
        src_name, units = load_text_units(args.source)
        entries = build_glossary(args.dept, args.region)
        res = lookup_terms(units, entries, args.dir)
        res["source"] = src_name
        res["dept"] = args.dept

        if args.json:
            print(json.dumps(res, ensure_ascii=False, indent=2))
        else:
            print("| Source Match | Canonical Target | Clause / Standard Basis | Origin | Locations |")
            print("| :--- | :--- | :--- | :--- | :--- |")
            for m in res["matches"]:
                locs = ", ".join(m["locations"])
                print(f"| `{m['matched_source']}` | **{m['target']}** | {m['basis']} | `{m['source_file']}` | `{locs}` |")
        return 0
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())