#!/usr/bin/env python3
"""Optional Layer 2 offline spellcheck engine for chint-office-suite.

Provides optional open-vocabulary Chinese (pycorrector) and English
(pyspellchecker / codespell_lib) typo checking with strict CHINT/IEC token
protection and domain whitelists. Always degrades gracefully when optional
packages are absent. Python 3.9+ compatible.
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import re
import sys
from pathlib import Path
from typing import Callable, Optional

INSTALL_HINT = (
    "Install optional Layer 2 spellcheck engines via: "
    "python3 -m pip install --user -r requirements-spellcheck.txt "
    "-i https://pypi.tuna.tsinghua.edu.cn/simple"
)

PROTECTED_PATTERNS = (
    re.compile(r"https?://[^\s<>\"'，。；：！？（）()]+"),
    re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}"),
    re.compile(r"(?:[A-Za-z]:)?(?:[\\/][A-Za-z0-9._\-\u4e00-\u9fff]+)+/?"),
    re.compile(r"`[^`\n]+`"),
    re.compile(r"\{\{[^}]+\}\}"),
    re.compile(r"\b(?:NX[AMFC]\d|NM\d|NA\d|NB\d|NC\d)[A-Za-z0-9\-/+]*\b"),
    re.compile(r"\b(?:ETU\d+[A-Za-z0-9]*|AC\d+(?:/\d+)?V|DC\d+(?:/\d+)?V|IP\d{2})\b"),
    re.compile(r"(?:GB/T|GB|IEC|UL|ISO/IEC|JB/T)\s*[\d.\-:—]+", re.IGNORECASE),
    re.compile(r"\b(?:Icu|Ics|Icw|Inm|Ir|Isd|Ii|Ig|Ue|Ui|Uimp|cos\s*[φϕ])\b", re.IGNORECASE),
    re.compile(r"\b\d{6,}\b"),
)

_EN_WORD_RE = re.compile(r"\b[A-Za-z]{3,}(?:-[A-Za-z]{2,})*\b")
_ZH_SEG_RE = re.compile(r"[\u4e00-\u9fff]+")
_PUNCT_ONLY_RE = re.compile(r"^[\W_]+$")


def _ensure_utf8_stdio() -> None:
    for stream in (sys.stdin, sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            try:
                stream.reconfigure(encoding="utf-8")
            except (AttributeError, OSError, ValueError):
                pass


def probe_spellcheck_backends() -> dict[str, object]:
    """Probe availability of optional offline Layer 2 ZH/EN spellcheck packages."""
    has_pycorrector = importlib.util.find_spec("pycorrector") is not None
    has_pyspell = importlib.util.find_spec("spellchecker") is not None
    has_codespell = importlib.util.find_spec("codespell_lib") is not None
    en_backend = "pyspellchecker" if has_pyspell else ("codespell_lib" if has_codespell else None)
    return {
        "zh": {
            "available": bool(has_pycorrector),
            "backend": "pycorrector" if has_pycorrector else None,
            "install_hint": "python3 -m pip install --user pycorrector -i https://pypi.tuna.tsinghua.edu.cn/simple",
        },
        "en": {
            "available": en_backend is not None,
            "backend": en_backend,
            "install_hint": INSTALL_HINT,
        },
    }


def mask_protected_spans(text: str) -> tuple[str, list[tuple[int, int]]]:
    """Replace URLs, paths, model codes, standard numbers, and electrical symbols with spaces."""
    if not text:
        return "", []
    chars = list(text)
    spans: list[tuple[int, int]] = []
    for pat in PROTECTED_PATTERNS:
        for m in pat.finditer(text):
            s, e = m.span()
            spans.append((s, e))
            for i in range(s, e):
                if chars[i] not in "\r\n":
                    chars[i] = " "
    spans.sort()
    merged: list[tuple[int, int]] = []
    for s, e in spans:
        if merged and s <= merged[-1][1]:
            merged[-1] = (merged[-1][0], max(merged[-1][1], e))
        else:
            merged.append((s, e))
    return "".join(chars), merged


def _build_default_zh_checker() -> Optional[Callable[[str], list[tuple[str, str]]]]:
    if importlib.util.find_spec("pycorrector") is None:
        return None
    try:
        import pycorrector  # type: ignore

        if hasattr(pycorrector, "Corrector"):
            engine = pycorrector.Corrector()

            def _check(seg: str) -> list[tuple[str, str]]:
                res = engine.correct(seg)
                errors = res.get("errors", []) if isinstance(res, dict) else []
                return [(str(w), str(c)) for w, c, *_ in errors if w and c and w != c]

            return _check
        if hasattr(pycorrector, "correct"):
            def _check_legacy(seg: str) -> list[tuple[str, str]]:
                res = pycorrector.correct(seg)
                errors = res[1] if isinstance(res, tuple) and len(res) > 1 else []
                return [(str(w), str(c)) for w, c, *_ in errors if w and c and w != c]

            return _check_legacy
    except Exception:
        return None
    return None


def _build_default_en_checker() -> Optional[Callable[[str], Optional[str]]]:
    if importlib.util.find_spec("spellchecker") is not None:
        try:
            from spellchecker import SpellChecker  # type: ignore

            sc = SpellChecker()

            def _check_en(word: str) -> Optional[str]:
                low = word.lower()
                if low in sc:
                    return None
                cand = sc.correction(low)
                if cand and cand != low:
                    return cand
                return None

            return _check_en
        except Exception:
            pass
    if importlib.util.find_spec("codespell_lib") is not None:
        try:
            import codespell_lib  # type: ignore

            dict_dir = Path(codespell_lib.__file__).resolve().parent / "data"
            pairs: dict[str, str] = {}
            for name in ("dictionary.txt", "dictionary_rare.txt"):
                dp = dict_dir / name
                if dp.is_file():
                    for ln in dp.read_text(encoding="utf-8", errors="ignore").splitlines():
                        if "->" in ln:
                            wrong, right = ln.split("->", 1)
                            pairs[wrong.strip().lower()] = right.split(",", 1)[0].strip()

            def _check_cs(word: str) -> Optional[str]:
                return pairs.get(word.lower())

            return _check_cs
        except Exception:
            return None
    return None


def _overlaps_existing(loc: str, wrong: str, existing_by_loc: dict[str, set[str]]) -> bool:
    for prev in existing_by_loc.get(loc, set()):
        if wrong in prev or prev in wrong:
            return True
    return False


def _is_protected_en_token(word: str) -> bool:
    if word.isupper():
        return True
    if any(ch.isdigit() for ch in word):
        return True
    # Skip camelCase / PascalCase internal identifiers (e.g. DataFrame, loadUnits)
    if re.search(r"[a-z][A-Z]", word):
        return True
    return False


def run_spellcheck_layer(
    units: list[tuple[str, str]],
    mode: str = "auto",
    spellcheck_opt: str = "off",
    whitelist: Optional[dict[str, list[str]]] = None,
    existing_findings: Optional[list[dict]] = None,
    *,
    zh_checker: Optional[Callable[[str], list[tuple[str, str]]]] = None,
    en_checker: Optional[Callable[[str], Optional[str]]] = None,
) -> tuple[list[dict], dict[str, object]]:
    """Run optional Layer 2 spellcheck across document text units."""
    opt = (spellcheck_opt or "off").lower()
    if opt == "off":
        return [], {"requested": "off", "status": "off", "langs": [], "backends": {}, "missing": []}

    if opt == "auto":
        langs = ["zh"] if mode != "en" else ["en"]
    elif opt == "both":
        langs = ["zh", "en"]
    else:
        langs = [opt]

    backends_probe = probe_spellcheck_backends()
    zh_fn = zh_checker if zh_checker is not None else (_build_default_zh_checker() if "zh" in langs else None)
    en_fn = en_checker if en_checker is not None else (_build_default_en_checker() if "en" in langs else None)

    missing: list[str] = []
    used_backends: dict[str, str] = {}
    if "zh" in langs:
        if zh_fn is None:
            missing.append("zh")
        else:
            used_backends["zh"] = "injected" if zh_checker is not None else str(backends_probe["zh"]["backend"] or "pycorrector")
    if "en" in langs:
        if en_fn is None:
            missing.append("en")
        else:
            used_backends["en"] = "injected" if en_checker is not None else str(backends_probe["en"]["backend"] or "pyspellchecker")

    if len(missing) == len(langs):
        return [], {
            "requested": opt,
            "status": "unavailable",
            "langs": langs,
            "backends": used_backends,
            "missing": missing,
            "install_hint": INSTALL_HINT,
        }

    wl_zh = {str(w) for w in (whitelist or {}).get("zh", []) if w}
    wl_en = {str(w).lower() for w in (whitelist or {}).get("en", []) if w}
    existing_by_loc: dict[str, set[str]] = {}
    for f in existing_findings or []:
        existing_by_loc.setdefault(str(f.get("location", "")), set()).add(str(f.get("match", "")))

    findings: list[dict] = []
    seen_keys: set[tuple[str, str, str]] = set()

    for loc, raw_line in units:
        if not raw_line:
            continue
        masked, _ = mask_protected_spans(raw_line)

        if "zh" in langs and zh_fn is not None:
            for m_seg in _ZH_SEG_RE.finditer(masked):
                seg = m_seg.group(0)
                if len(seg) < 4:
                    continue
                for wrong, right in zh_fn(seg):
                    wrong_s, right_s = wrong.strip(), right.strip()
                    if not wrong_s or not right_s or wrong_s == right_s:
                        continue
                    if _PUNCT_ONLY_RE.match(wrong_s) or _PUNCT_ONLY_RE.match(right_s):
                        continue
                    if wrong_s in wl_zh or any(term in seg and wrong_s in term for term in wl_zh):
                        continue
                    if _overlaps_existing(loc, wrong_s, existing_by_loc):
                        continue
                    key = (loc, "SPELLCHECK_ZH", wrong_s)
                    if key in seen_keys:
                        continue
                    seen_keys.add(key)
                    findings.append({
                        "location": loc,
                        "severity": "MEDIUM",
                        "category": "SPELLCHECK_ZH",
                        "match": wrong_s,
                        "fix": f"{right_s}（离线纠错建议，请结合上下文确认）",
                        "excerpt": raw_line[:120],
                        "_full_line": raw_line,
                    })

        if "en" in langs and en_fn is not None:
            for m_w in _EN_WORD_RE.finditer(masked):
                word = m_w.group(0)
                if _is_protected_en_token(word) or word.lower() in wl_en:
                    continue
                if "-" in word and all(part.lower() in wl_en for part in word.split("-")):
                    continue
                if _overlaps_existing(loc, word, existing_by_loc):
                    continue
                cand = en_fn(word)
                if not cand or cand.lower() == word.lower():
                    continue
                key = (loc, "SPELLCHECK_EN", word)
                if key in seen_keys:
                    continue
                seen_keys.add(key)
                findings.append({
                    "location": loc,
                    "severity": "MEDIUM",
                    "category": "SPELLCHECK_EN",
                    "match": word,
                    "fix": f"{cand}（离线英文拼写建议）",
                    "excerpt": raw_line[:120],
                    "_full_line": raw_line,
                })

    status = "partial" if missing else "ok"
    return findings, {
        "requested": opt,
        "status": status,
        "langs": langs,
        "backends": used_backends,
        "missing": missing,
        "install_hint": INSTALL_HINT if missing else "",
    }


def run_self_test() -> int:
    probe = probe_spellcheck_backends()
    assert "zh" in probe and "en" in probe, probe

    masked, spans = mask_protected_spans(
        "型号 NXA16N16-MF3，料号 710316000090001，Icu=65kA，依据 GB/T 14048.2—2020，详见 https://chint.com/docs"
    )
    for token in ("NXA16N16-MF3", "710316000090001", "Icu", "GB/T 14048.2—2020", "https://chint.com/docs"):
        assert token not in masked, (token, masked)
    assert spans, "Expected protected spans"

    rules_path = Path(__file__).resolve().parent.parent / "references" / "zh_typo_rules.json"
    wl = json.loads(rules_path.read_text(encoding="utf-8"))["spellcheck_whitelist"]

    def _mock_zh(seg: str) -> list[tuple[str, str]]:
        out: list[tuple[str, str]] = []
        if "零飞弧" in seg:
            out.append(("零飞弧", "零飞狐"))  # must be suppressed by wl["zh"]
        if "今田" in seg:
            out.append(("今田", "今天"))
        if "海拨" in seg:
            out.append(("海拨", "海拔"))  # already caught by Layer 1, must be deduped
        return out

    def _mock_en(word: str) -> Optional[str]:
        return {"documnt": "document", "withdrawable": "withdraw", "escutcheon": "escutcheons"}.get(word.lower())

    units = [
        ("P1:L1", "正泰 NXA16N16-MF3 具备零飞弧特性，海拨高度正常，今田交付。"),
        ("P2:L1", "Check this documnt for withdrawable escutcheon ACB and URL https://example.com/typo."),
    ]
    existing = [{"location": "P1:L1", "match": "海拨"}]
    hits, meta = run_spellcheck_layer(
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

    # Verify graceful degradation when no checker exists and opt=off
    off_hits, off_meta = run_spellcheck_layer(units, mode="zh", spellcheck_opt="off")
    assert not off_hits and off_meta["status"] == "off", (off_hits, off_meta)

    print("SELF-TEST PASS: spellcheck_layer passed protected-span masking, CHINT whitelist suppression, Layer 1 dedup, and status reporting.")
    return 0


def main() -> int:
    _ensure_utf8_stdio()
    parser = argparse.ArgumentParser(description="Optional Layer 2 offline spellcheck engine for chint-office-suite")
    parser.add_argument("--check-env", action="store_true", help="Report optional ZH/EN spellcheck package availability")
    parser.add_argument("--self-test", action="store_true", help="Run built-in verification suite")
    args = parser.parse_args()
    if args.self_test:
        return run_self_test()
    if args.check_env:
        print(json.dumps(probe_spellcheck_backends(), ensure_ascii=False, indent=2))
        return 0
    parser.error("Use --self-test or --check-env; invoke via audit_catalog.py --spellcheck for document scanning.")
    return 2


if __name__ == "__main__":
    sys.exit(main())
