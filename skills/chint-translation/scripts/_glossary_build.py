#!/usr/bin/env python3
"""Glossary builder, template expander, alias loader, and Excel supplement for chint-translation."""
from __future__ import annotations

import re
import sys
from pathlib import Path

_SCRIPT_DIR = str(Path(__file__).resolve().parent)
if _SCRIPT_DIR not in sys.path:
    sys.path.insert(0, _SCRIPT_DIR)
import _common
import _termbank

SKILL_ROOT = Path(__file__).resolve().parent.parent
STD_FILE = SKILL_ROOT / "references" / "iec_60947_2_standard.md"
ANNEX_FILE = SKILL_ROOT / "references" / "iec_annexes.md"
DEPT_DIR = SKILL_ROOT / "references" / "departments"
BLACKLIST_FILE = SKILL_ROOT / "references" / "audit_blacklist.md"
ALIASES_FILE = SKILL_ROOT / "references" / "term_aliases.md"

EXTENDED_DEPTS: tuple[str, ...] = (
    "lv_general",
    "breaker_pending",
    "terminal",
    "isolator",
    "ats",
    "contactor",
    "control",
    "spd",
    "fuse",
    "switchgear",
    "power_quality",
)
ALL_DEPT_CHOICES: tuple[str, ...] = ("acb", "mccb", "all", *EXTENDED_DEPTS)

GENERIC_EN_STOP = {
    "base", "fixed", "type", "class", "status", "tests", "mode", "unit",
    "duty", "items", "aux", "releases", "environment", "type tests",
    "test", "fuse", "fuses", "switch", "handle", "contact", "contacts",
    "wire", "cable", "terminal", "enclosure", "indicator", "adapter",
    "counter", "neutral", "reactor", "resistor", "transformer",
}
SHORT_ALLOW = {
    "Ue", "Ui", "In", "Inm", "Ir", "Ii", "Ig", "Is", "IB", "PE", "Tr", "Tg",
    "KL", "DD", "FD", "EB", "AX", "AL", "MI", "RU", "MX", "XF", "MN", "YO",
    "PF", "OF", "CP", "VO", "AD", "LR", "OP",
}

_WS_RE = re.compile(r"\s+")
_EN_PAREN_META_RE = re.compile(r"\s*[（(](?:Cl\.|IEC\s|GB\s|Industry|\{\{)[^）)]*[)）]")
_EN_PAREN_CJK_RE = re.compile(r"\s*[（(][^）)]*[\u4e00-\u9fff][^）)]*[)）]")
_H2_NUM_RE = re.compile(r"##\s*(\d+)\.")
_PAREN_RE = re.compile(r"\s*[（(][^）)]+[)）]")
_ABBR_RE = re.compile(r"(?<=\()([A-Z]{3,6})(?:s(?=\)))?(?=[\s);,)])")
_CJK_RE = re.compile(r"[\u4e00-\u9fff]")
_ASCII_ALIAS_RE = re.compile(r"^[A-Za-z][A-Za-z0-9_-]{3,}$")
_CODE_TOKEN_RE = re.compile(r"[A-Za-z][A-Za-z0-9Δ_-]{1,7}")
_ATOMIC_SLASH_RE = re.compile(
    r"(?<![A-Za-z0-9])(GB/T|ON/OFF|AC/DC|AL/CU|O/I|I/O|N/A|NO/NC|CO/NO/NC)(?![A-Za-z0-9])",
    re.IGNORECASE,
)
_TPL_SLOT_RE = re.compile(r"\{([^{}|]+(?:\|[^{}|]+)+)\}")
_ROMAN_ASCII_MAP: tuple[tuple[str, str], ...] = (
    ("Ⅴ", "V"), ("Ⅳ", "IV"), ("Ⅲ", "III"), ("Ⅱ", "II"), ("Ⅰ", "I"),
)
_CJK_ASCII_SPACE_RE = re.compile(r"([\u4e00-\u9fff])\s+([A-Za-z0-9ⅠⅡⅢⅣⅤ])")
_CJK_ASCII_JOIN_RE = re.compile(r"([\u4e00-\u9fff])([A-Za-z0-9ⅠⅡⅢⅣⅤ])")
_ASCII_CJK_SPACE_RE = re.compile(r"([A-Za-z0-9ⅠⅡⅢⅣⅤ])\s+([\u4e00-\u9fff])")
_ASCII_CJK_JOIN_RE = re.compile(r"([A-Za-z0-9ⅠⅡⅢⅣⅤ])([\u4e00-\u9fff])")

_AUTO_SEC_MAP: dict[str, int] = {
    "blacklist/common": 1,
    "blacklist/competitor": 2,
    "blacklist/zh": 3,
    "blacklist/acb": 4,
    "blacklist/mccb": 5,
}


def expand_template_pair(zh_tpl: str, en_tpl: str) -> list[tuple[str, str]]:
    """Expand parallel single-slot `{v1|v2|...}` template pairs into concrete (zh, en) tuples."""
    if "{" not in zh_tpl or "{" not in en_tpl:
        return [(zh_tpl, en_tpl)]
    z_slots = _TPL_SLOT_RE.findall(zh_tpl)
    e_slots = _TPL_SLOT_RE.findall(en_tpl)
    if len(z_slots) != 1 or len(e_slots) != 1:
        return [(zh_tpl, en_tpl)]
    z_opts = [o.strip() for o in z_slots[0].split("|")]
    e_opts = [o.strip() for o in e_slots[0].split("|")]
    if len(z_opts) != len(e_opts):
        return [(zh_tpl, en_tpl)]
    out: list[tuple[str, str]] = []
    for zo, eo in zip(z_opts, e_opts):
        z_res = _WS_RE.sub(" ", _TPL_SLOT_RE.sub(lambda _m, v=zo: v, zh_tpl)).strip()
        e_res = _WS_RE.sub(" ", _TPL_SLOT_RE.sub(lambda _m, v=eo: v, en_tpl)).strip()
        out.append((z_res, e_res))
    return out


def _expand_template_alias(tok: str, idx: int, n_opts: int) -> str:
    if "{" not in tok:
        return tok

    def _sub(m: re.Match[str]) -> str:
        opts = [o.strip() for o in m.group(1).split("|")]
        return opts[idx] if len(opts) == n_opts else m.group(0)

    return _WS_RE.sub(" ", _TPL_SLOT_RE.sub(_sub, tok)).strip()


def _expand_zh_surface_keys(keys: list[str]) -> list[str]:
    out: list[str] = []
    seen: set[str] = set()

    def _add(v: str) -> None:
        v = _WS_RE.sub(" ", v).strip()
        if len(v) >= 2 and _CJK_RE.search(v) and v not in seen:
            seen.add(v)
            out.append(v)

    for k in keys:
        _add(k)
        variants = [k]
        if any(r in k for r, _ in _ROMAN_ASCII_MAP):
            r_k = k
            for u, a in _ROMAN_ASCII_MAP:
                r_k = r_k.replace(u, a)
            variants.append(r_k)
        for v in variants:
            _add(v)
            _add(_CJK_ASCII_SPACE_RE.sub(r"\1\2", _ASCII_CJK_SPACE_RE.sub(r"\1\2", v)))
            _add(_CJK_ASCII_JOIN_RE.sub(r"\1 \2", _ASCII_CJK_JOIN_RE.sub(r"\1 \2", v)))
    return out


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
    cleaned = _common.clean_md_latex(text)
    if not cleaned or cleaned in {"—", "-", "N/A"}:
        return []
    slash_tokens: list[str] = []

    def _mask_slash(m: re.Match[str]) -> str:
        idx = len(slash_tokens)
        slash_tokens.append(m.group(1))
        return f"__ATOMIC_SLASH_{idx}__"

    masked = _ATOMIC_SLASH_RE.sub(_mask_slash, cleaned)
    parts = split_top_level(masked, seps="/;；")
    if slash_tokens:
        restored: list[str] = []
        for p in parts:
            for idx, orig in enumerate(slash_tokens):
                p = p.replace(f"__ATOMIC_SLASH_{idx}__", orig)
            restored.append(p)
        parts = restored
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
        if "Blacklist" in h2 or "Guardrails" in h2 or "CHINT Exclusive" in h2:
            continue
        if len(cells) < 2 or all(c in {"—", "-", ""} for c in cells):
            continue

        if raw_headers is not prev_raw_headers:
            prev_raw_headers = raw_headers
            headers = [_common.clean_md_latex(c).lower() for c in raw_headers]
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

        zh_full = _common.clean_md_latex(zh_raw)
        en_full = _common.clean_md_latex(en_raw)
        if not zh_full or not en_full or zh_full in {"—", "-"} or en_full in {"—", "-"}:
            continue
        if zh_full.startswith("(") or zh_full.startswith("（"):
            continue

        base_basis_parts = [p for p in [_common.clean_md_latex(clause_raw), _common.clean_md_latex(note_raw)] if p and p != "—"]
        base_basis = "; ".join(base_basis_parts)
        if len(base_basis) > 260:
            cut = base_basis[:257]
            boundary = max(cut.rfind("; "), cut.rfind(" / "), cut.rfind(", "))
            if boundary > 120:
                cut = cut[:boundary]
            base_basis = cut.rstrip(" ;,") + " …（依据摘录已截断）"

        zh_slash = split_top_level(zh_full, seps="/")
        en_slash = split_top_level(en_full, seps="/")
        code_clean = _common.clean_md_latex(code_raw)
        if len(code_clean) > 28 and "/" not in code_clean:
            code_clean = ""
        code_slash = split_top_level(code_clean, seps="/") if code_clean and code_clean not in {"—", "-"} else []
        if len(zh_slash) > 1 and len(zh_slash) == len(en_slash):
            raw_pairs = [(z, e) for z, e in zip(zh_slash, en_slash)]
        else:
            raw_pairs = [(zh_full, en_full)]
        pairs: list[tuple[str, str, bool]] = []
        for zp, ep in raw_pairs:
            tpl_out = expand_template_pair(zp, ep)
            if len(tpl_out) > 1:
                for ez, ee in tpl_out:
                    pairs.append((ez, ee, True))
            else:
                pairs.append((zp, ep, False))

        for idx, (z_txt, e_txt, from_tpl) in enumerate(pairs):
            pair_code = code_slash[idx] if len(pairs) > 1 and len(code_slash) == len(pairs) else code_clean
            if pair_code in {"—", "-"}:
                pair_code = ""
            clean_z = _WS_RE.sub(" ", z_txt).strip()
            clean_e = _sanitize_en_target(e_txt)
            zh_keys = split_keys(clean_z, is_zh=True)
            if from_tpl:
                zh_keys = _expand_zh_surface_keys(zh_keys)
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
                "gb_missing": False,
                "basis": base_basis,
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


_COMPOUND_HINTS: tuple[tuple[str, tuple[str, ...]], ...] = (
    ("stationary", ("固定式", "fixed")),
    ("fixed", ("固定式", "fixed")),
    ("insert", ("插入", "plug-in")),
    ("plug", ("插入", "plug-in")),
    ("插入", ("插入", "plug-in")),
    ("drawout", ("抽屉式", "withdrawable")),
    ("draw-out", ("抽屉式", "withdrawable")),
    ("withdrawable", ("抽屉式", "withdrawable")),
    ("shunt", ("分励", "shunt")),
    ("mx", ("分励", "shunt")),
    ("yo", ("分励", "shunt")),
    ("lack voltage", ("欠电压", "undervoltage")),
    ("undervoltage", ("欠电压", "undervoltage")),
    ("mn", ("欠电压", "undervoltage")),
    ("electromagnet", ("闭合", "closing")),
    ("closing", ("闭合", "closing")),
    ("xf", ("闭合", "closing")),
    ("alarm", ("报警", "alarm")),
    ("sde", ("报警", "alarm")),
    ("报警", ("报警", "alarm")),
    ("故障", ("报警", "alarm")),
    ("of", ("辅助", "auxiliary")),
    ("ax", ("辅助", "auxiliary")),
    ("辅助", ("辅助", "auxiliary")),
    ("tr", ("过载脱扣时间",)),
    ("tsd", ("短延时脱扣时间",)),
    ("tg", ("接地故障脱扣时间",)),
    ("扩展端子罩", ("扩展端子罩", "extended terminal shield")),
    ("防护端子罩", ("接线端子罩", "terminal shield")),
    ("端子罩", ("接线端子罩", "terminal shield")),
    ("防尘罩", ("接线端子罩", "terminal shield")),
    ("chint", ("正泰",)),
    ("double breaking", ("旋转双断点", "double-break")),
    ("double-break", ("旋转双断点", "double-break")),
    ("lock-off", ("挂锁", "padlocking")),
    ("back wiring", ("板后", "rear")),
    ("rear connection", ("板后", "rear")),
    ("rotate handle", ("旋转操作手柄", "rotary handle")),
    ("external operating", ("旋转操作手柄", "rotary handle")),
    ("wire cover", ("端子罩", "terminal shield")),
    ("drawer", ("抽屉座", "cradle", "抽屉式")),
    ("chassis", ("抽屉座", "cradle")),
    ("cradle", ("抽屉座", "cradle")),
    ("vo", ("安全活门", "shutters")),
    ("cdp", ("门框", "escutcheon")),
    ("face mask", ("门框", "escutcheon")),
    ("storage", ("存放槽", "storage")),
    ("arc chute", ("熄灭电弧", "arc extinction")),
    ("service life", ("机械寿命", "电气寿命", "endurance")),
    ("ten thousand times", ("机械寿命", "电气寿命", "endurance")),
    ("interphased", ("相间隔板", "interphase")),
    ("phase space", ("相间隔板", "interphase")),
    ("eip", ("相间隔板", "interphase")),
    ("m2c", ("继电器", "relay")),
    ("ad", ("电源模块", "power supply")),
    ("earch", ("地电流", "earth current")),
    ("tce", ("中性线互感器", "地电流", "neutral", "earth")),
    ("use class", ("选择性", "selectivity")),
    ("utilisation", ("选择性", "selectivity")),
    ("utilization", ("选择性", "selectivity")),
)

_HINT_WORD_RE_CACHE: dict[str, re.Pattern[str]] = {}


def _hint_matches(hint_k: str, text_low: str) -> bool:
    if hint_k.isascii() and " " not in hint_k and len(hint_k) <= 4:
        pat = _HINT_WORD_RE_CACHE.get(hint_k)
        if pat is None:
            pat = re.compile(rf"(?<![a-z0-9]){re.escape(hint_k)}(?![a-z0-9])")
            _HINT_WORD_RE_CACHE[hint_k] = pat
        return bool(pat.search(text_low))
    return hint_k in text_low


def _assign_compound_pair(tok: str, pairs: list[tuple[str, str]]) -> int:
    tl = tok.lower()
    for hint_k, targets in _COMPOUND_HINTS:
        if _hint_matches(hint_k, tl):
            for idx, (z_i, e_i) in enumerate(pairs):
                combo = f"{z_i} {e_i}".lower()
                if any(t in combo for t in targets):
                    return idx
    words = [w for w in re.findall(r"[a-z0-9]+", tl) if len(w) >= 3]
    for seg in re.findall(r"[\u4e00-\u9fff]{2,}", tl):
        words.extend(seg[i : i + 2] for i in range(len(seg) - 1))
    best_idx, best_score = 0, 0
    for idx, (z_i, e_i) in enumerate(pairs):
        combo = f"{z_i} {e_i}".lower()
        score = sum(1 for w in words if w in combo)
        if score > best_score:
            best_idx, best_score = idx, score
    return best_idx


def _split_pair_candidates(
    zh_raw: str, en_raw: str
) -> tuple[list[tuple[str, str]], list[str], list[str], list[str]]:
    zh_slash = split_top_level(zh_raw, seps="/")
    en_slash = split_top_level(en_raw, seps="/")
    if len(zh_slash) > 1 and len(zh_slash) == len(en_slash):
        pairs = [(z.strip(), _sanitize_en_target(e)) for z, e in zip(zh_slash, en_slash)]
        return pairs, [], [], en_slash
    z0 = _WS_RE.sub(" ", zh_slash[0] if len(zh_slash) > 1 else zh_raw).strip()
    e0 = _sanitize_en_target(en_slash[0] if len(en_slash) > 1 else en_raw)
    extra_z = [z.strip() for z in zh_slash[1:]] if len(zh_slash) > 1 else []
    extra_e = [_sanitize_en_target(e) for e in en_slash[1:]] if len(en_slash) > 1 else []
    return [(z0, e0)], extra_z, extra_e, en_slash


def _distribute_compound_aliases(
    alias_raw: str, is_zh: bool, pairs: list[tuple[str, str]]
) -> list[list[tuple[str, bool]]]:
    n_pairs = len(pairs)
    buckets: list[list[tuple[str, bool]]] = [[] for _ in range(n_pairs)]
    for tok, is_f in _termbank.parse_alias_tokens(alias_raw, is_zh=is_zh):
        sub_parts = split_top_level(tok, seps="/") if n_pairs > 1 else [tok]
        if n_pairs > 1 and len(sub_parts) == n_pairs:
            for i, sp in enumerate(sub_parts):
                buckets[i].append((sp, is_f))
        else:
            idx = _assign_compound_pair(tok, pairs) if n_pairs > 1 else 0
            buckets[idx].append((tok, is_f))
    return buckets


def _apply_alias_meta(entry: dict, ta: dict) -> None:
    if ta.get("zh_aliases") and not entry.get("zh_aliases"):
        entry["zh_aliases"] = ta["zh_aliases"]
    if ta.get("en_aliases") and not entry.get("en_aliases"):
        entry["en_aliases"] = ta["en_aliases"]


def _load_blacklist_forbidden_sets(md_path: Path | None = None) -> tuple[set[str], set[str]]:
    """Load exact forbidden ZH/EN patterns directly from audit_blacklist.md (single SSOT)."""
    path = md_path or BLACKLIST_FILE
    if not path.is_file():
        return set(), set()
    zh_forb: set[str] = set()
    en_forb: set[str] = set()
    for h2, auto_loc, _, cells in _common.iter_md_table_rows_with_auto(path.read_text(encoding="utf-8")):
        if len(cells) < 3:
            continue
        sec = _AUTO_SEC_MAP.get(auto_loc, 0)
        if sec == 0:
            m = _H2_NUM_RE.match(h2)
            sec = int(m.group(1)) if m else 0
        if sec in (1, 4, 5):
            raw = re.sub(r"\s*\([^)]*\)", "", _common.clean_md_latex(cells[0]))
            for tok in raw.split(","):
                t = tok.strip().lower()
                if t:
                    en_forb.add(t)
        elif sec == 3:
            pat = cells[1].strip()
            if pat.startswith("`") and pat.endswith("`") and pat.count("`") == 2:
                pat = pat[1:-1]
            pat = pat.replace("\\|", "|").strip()
            if pat:
                zh_forb.add(pat)
    return zh_forb, en_forb


def load_term_aliases(md_path: Path | None = None) -> list[dict]:
    """Parse bilingual alias index from references/term_aliases.md."""
    path = md_path or ALIASES_FILE
    if not path.is_file():
        return []
    zh_forb_ssot, en_forb_ssot = _load_blacklist_forbidden_sets()
    out: list[dict] = []
    for _, _, cells in _common.iter_md_table_rows(path.read_text(encoding="utf-8")):
        if len(cells) < 5:
            continue
        scope = cells[0].strip().lower()
        zh_raw = _common.clean_md_latex(cells[1])
        zh_alias_raw = _common.clean_md_latex(cells[2])
        en_raw = _common.clean_md_latex(cells[3])
        en_alias_raw = _common.clean_md_latex(cells[4])
        if not zh_raw or not en_raw:
            continue

        tpl_pairs = expand_template_pair(zh_raw, en_raw)
        is_tpl = len(tpl_pairs) > 1
        if is_tpl:
            pairs = [(z, _sanitize_en_target(e)) for z, e in tpl_pairs]
            n_pairs = len(pairs)
            per_pair_zh: list[list[tuple[str, bool]]] = [[] for _ in range(n_pairs)]
            per_pair_en: list[list[tuple[str, bool]]] = [[] for _ in range(n_pairs)]
            for is_zh_al, raw_al, target_buckets in ((True, zh_alias_raw, per_pair_zh), (False, en_alias_raw, per_pair_en)):
                for tok, is_f in _termbank.parse_alias_tokens(raw_al, is_zh=is_zh_al):
                    if "{" in tok and _TPL_SLOT_RE.search(tok):
                        for i in range(n_pairs):
                            target_buckets[i].append((_expand_template_alias(tok, i, n_pairs), is_f))
                    elif any(h in tok.lower() for h in ("draw-out", "drawout", "withdrawable", "fixed", "stationary", "insert", "plug", "horizontal", "vertical", "抽出", "固定", "插入", "抽屉", "水平", "垂直")):
                        idx = _assign_compound_pair(tok, pairs)
                        target_buckets[idx].append((tok, is_f))
                    else:
                        for i in range(n_pairs):
                            target_buckets[i].append((tok, is_f))
            en_slash = []
        else:
            pairs, _, _, en_slash = _split_pair_candidates(zh_raw, en_raw)
            n_pairs = len(pairs)
            per_pair_zh = _distribute_compound_aliases(zh_alias_raw, True, pairs)
            per_pair_en = _distribute_compound_aliases(en_alias_raw, False, pairs)

        if n_pairs == 1 and len(en_slash) > 1:
            for extra_e in en_slash[1:]:
                ce = _sanitize_en_target(extra_e)
                if ce:
                    per_pair_en[0].append((ce, False))

        for idx, (z_txt, e_txt) in enumerate(pairs):
            if not z_txt or not e_txt or "单极极限" in z_txt:
                continue
            zh_keys: list[str] = list(split_keys(z_txt, is_zh=True))
            if is_tpl:
                zh_keys = _expand_zh_surface_keys(zh_keys)
            forb_zh: set[str] = set()
            for t, is_f in per_pair_zh[idx]:
                is_f = (t in zh_forb_ssot) or is_f
                if is_f and _CJK_RE.search(t) and len(t) >= 2:
                    keys_for_tok = [t]
                elif _ASCII_ALIAS_RE.fullmatch(t) or t in SHORT_ALLOW:
                    keys_for_tok = [t]
                else:
                    keys_for_tok = split_keys(t, is_zh=True)
                for k in keys_for_tok:
                    zh_keys.append(k)
                    if is_f:
                        forb_zh.add(k)

            en_keys: list[str] = list(split_keys(e_txt, is_zh=False))
            forb_en: set[str] = set()
            for t, is_f in per_pair_en[idx]:
                is_f = (t.lower() in en_forb_ssot) or is_f
                if is_f:
                    keys_for_tok = [t] if (t.lower() not in GENERIC_EN_STOP and (len(t) >= 3 or t in SHORT_ALLOW)) else []
                else:
                    keys_for_tok = split_keys(t, is_zh=False)
                for k in keys_for_tok:
                    en_keys.append(k)
                    if is_f:
                        forb_en.add(k.lower())

            if not zh_keys and not en_keys:
                continue

            zh_disp = "; ".join(f"{t} [禁用]" if ((t in zh_forb_ssot) or f) else t for t, f in per_pair_zh[idx]) if n_pairs > 1 else ("" if zh_alias_raw in {"—", "-"} else zh_alias_raw)
            en_disp = "; ".join(f"{t} [禁用]" if ((t.lower() in en_forb_ssot) or f) else t for t, f in per_pair_en[idx]) if n_pairs > 1 else ("" if en_alias_raw in {"—", "-"} else en_alias_raw)

            role = "alias:term_dept" if scope in {"acb", "mccb", *EXTENDED_DEPTS} else "alias:term_common"
            out.append({
                "scope": scope,
                "role": role,
                "source_file": "term_aliases.md",
                "zh": z_txt,
                "en": e_txt,
                "code": "",
                "gb_missing": False,
                "basis": "Bilingual alias index (term_aliases.md)",
                "zh_keys": list(dict.fromkeys(zh_keys)),
                "en_keys": list(dict.fromkeys(en_keys)),
                "forbidden_zh_keys": forb_zh,
                "forbidden_en_keys": forb_en,
                "zh_aliases": zh_disp,
                "en_aliases": en_disp,
            })
    return out


def _attach_alias_metadata(entries: list[dict], term_aliases: list[dict]) -> None:
    by_zh: dict[str, dict] = {}
    by_en: dict[str, dict] = {}
    all_forb_zh: set[str] = set()
    for ta in term_aliases:
        zk, ek = ta["zh"], ta["en"].lower()
        if zk and zk not in by_zh:
            by_zh[zk] = ta
        if ek and ek not in by_en:
            by_en[ek] = ta
        all_forb_zh.update(ta.get("forbidden_zh_keys") or set())
    for e in entries:
        if e["source_file"] == "term_aliases.md":
            continue
        if e["source_file"] == "zh-legacy-alias":
            hits = all_forb_zh & set(e.get("zh_keys") or [])
            if hits:
                e["forbidden_zh_keys"] = hits
        ta = by_zh.get(e["zh"]) or by_en.get(e["en"].lower())
        if not ta and e["source_file"] != "zh-legacy-alias":
            bare_en = _PAREN_RE.sub("", e["en"]).strip().lower()
            ta = by_en.get(bare_en)
        if ta:
            _apply_alias_meta(e, ta)


def load_excel_iec_supplement(
    dept: str,
    existing_entries: list[dict],
    xlsx_path: Path | None = None,
) -> list[dict]:
    """Load remaining canonical GB/IEC rows directly from the bundled Excel workbook."""
    wb = xlsx_path or _common.resolve_workbook(SKILL_ROOT)
    if not wb.is_file() or wb.name.startswith("~$"):
        return []
    try:
        issues = _termbank.inspect_xlsx_issues(wb)
        if issues:
            print(
                f"[chint-translation] Workbook integrity warning:\n{_termbank.format_xlsx_issues(issues)}",
                file=sys.stderr,
            )
    except Exception:
        pass
    try:
        core_rows, _ = _termbank.read_term_bank(wb, sanitize=True)
    except Exception:
        return []

    covered: set[tuple[str, str]] = set()
    for e in existing_entries:
        zk = _WS_RE.sub(" ", e["zh"]).strip()
        ek = _WS_RE.sub(" ", e["en"]).strip().lower()
        covered.add((zk, ek))
        bare_ek = _PAREN_RE.sub("", ek).strip()
        if bare_ek:
            covered.add((zk, bare_ek))

    out: list[dict] = []
    seen_new: set[tuple[str, str]] = set()
    for r in core_rows:
        zh_raw = _WS_RE.sub(" ", r.get("GB/T 中文术语", "")).strip()
        iec_raw = _WS_RE.sub(" ", r.get("IEC 英文术语", "")).strip()
        if not zh_raw or not iec_raw or "单极极限" in zh_raw:
            continue
        loc = r.get("目标位置", "").strip()
        if dept == "acb" and (loc.startswith("mccb/") or loc.startswith("dept/")):
            continue
        if dept == "mccb" and (loc.startswith("acb/") or loc.startswith("dept/")):
            continue
        if dept == "all" and loc.startswith("dept/"):
            continue
        if dept in EXTENDED_DEPTS:
            if loc.startswith(("acb/", "mccb/")) or (loc.startswith("dept/") and loc != f"dept/{dept}"):
                continue

        raw_pairs, extra_z, extra_e, _ = _split_pair_candidates(zh_raw, iec_raw)
        pairs: list[tuple[str, str, bool]] = []
        for zp, ep in raw_pairs:
            tpl_out = expand_template_pair(zp, ep)
            if len(tpl_out) > 1:
                for ez, ee in tpl_out:
                    pairs.append((ez, ee, True))
            else:
                pairs.append((zp, ep, False))

        code_raw = r.get("缩写/符号", "").strip()
        clause = r.get("依据条款", "").strip()
        basis = clause or f"Excel term bank ({wb.name})"

        for idx, (z_txt, e_txt, from_tpl) in enumerate(pairs):
            if not z_txt or not e_txt:
                continue
            if re.search(r"Cl\.|Industry|\{\{|[\u4e00-\u9fff]", e_txt):
                continue
            pair_k = (z_txt, e_txt.lower())
            if pair_k in covered or pair_k in seen_new:
                continue
            zh_keys = list(split_keys(z_txt, is_zh=True))
            if from_tpl:
                zh_keys = _expand_zh_surface_keys(zh_keys)
            en_keys = list(split_keys(e_txt, is_zh=False))
            if idx == 0:
                for ez in extra_z:
                    zh_keys.extend(split_keys(ez, is_zh=True))
                for ee in extra_e:
                    en_keys.extend(split_keys(ee, is_zh=False))
            if code_raw and len(code_raw) <= 28:
                for ck in split_keys(code_raw, is_zh=False):
                    if _CODE_TOKEN_RE.fullmatch(ck) and ck.lower() not in GENERIC_EN_STOP:
                        en_keys.append(ck)
            zh_keys = list(dict.fromkeys(zh_keys))
            en_keys = list(dict.fromkeys(en_keys))
            if not zh_keys and not en_keys:
                continue
            seen_new.add(pair_k)
            out.append({
                "role": "excel:supplement",
                "source_file": wb.name,
                "zh": z_txt,
                "en": e_txt,
                "code": code_raw if "/" not in code_raw and len(code_raw) <= 28 else "",
                "gb_missing": False,
                "basis": basis,
                "zh_keys": zh_keys,
                "en_keys": en_keys,
            })
    return out


def glossary_input_files(dept: str, region_path: str | None) -> list[Path]:
    """Return the exact input files affecting build_glossary_uncached(dept, region_path)."""
    files: list[Path] = []
    if dept in {"acb", "all"}:
        files.append(DEPT_DIR / "acb.md")
    if dept in {"mccb", "all"}:
        files.append(DEPT_DIR / "mccb.md")
    if dept in EXTENDED_DEPTS:
        files.append(DEPT_DIR / f"{dept}.md")
    files.extend([STD_FILE, ANNEX_FILE, BLACKLIST_FILE, ALIASES_FILE])
    if region_path:
        files.append(Path(region_path).resolve())
    wb = _common.resolve_workbook(SKILL_ROOT)
    files.append(wb)
    sdir = Path(__file__).resolve().parent
    files.extend([
        sdir / "_common.py",
        sdir / "_termbank.py",
        sdir / "_glossary_build.py",
        sdir / "_glossary_cache.py",
        sdir / "glossary_lookup.py",
    ])
    return files


def build_glossary_uncached(dept: str, region_path: str | None) -> list[dict]:
    """Build the ordered glossary entry list directly from Markdown SSOTs and Excel."""
    entries: list[dict] = []
    if dept in {"acb", "all"}:
        entries.extend(extract_rows_from_md(DEPT_DIR / "acb.md", "dept:acb"))
    if dept in {"mccb", "all"}:
        entries.extend(extract_rows_from_md(DEPT_DIR / "mccb.md", "dept:mccb"))
    if dept in EXTENDED_DEPTS:
        entries.extend(extract_rows_from_md(DEPT_DIR / f"{dept}.md", f"dept:{dept}"))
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

    term_aliases = load_term_aliases()
    allowed_scopes = {"common"} if dept == "all" else {dept, "common"}
    if dept == "all":
        filtered_ta = term_aliases
    else:
        filtered_ta = [t for t in term_aliases if t["scope"] in allowed_scopes]
    _attach_alias_metadata(entries, filtered_ta)
    entries.extend(filtered_ta)
    entries.extend(load_excel_iec_supplement(dept, entries))
    return entries
