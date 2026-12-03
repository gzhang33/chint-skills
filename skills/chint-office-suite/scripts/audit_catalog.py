#!/usr/bin/env python3
"""Unified CHINT office document audit, proofreading & PDF annotation engine.

Delegates `.pdf`/`.docx`/`.xlsx`/`.xlsm` extraction and 3-tier PDF annotation to
sibling scripts (`extract_doc.py` and `annotate_pdf.py`) inside `chint-office-suite`,
handles `.doc`/`.xls` via on-demand LibreOffice temporary conversion, and includes
built-in stdlib extractors for `.pptx`, `.md`, `.txt` using standalone SSOT rules.
"""
from __future__ import annotations

import argparse
import json
import platform
import re
import shutil
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

_SCRIPTS_DIR = str(Path(__file__).resolve().parent)
if _SCRIPTS_DIR not in sys.path:
    sys.path.insert(0, _SCRIPTS_DIR)

import annotate_pdf
import extract_doc
from extract_doc import (
    _check_not_lfs_pointer,
    _ensure_utf8_stdio,
    _import_fitz,
    _probe_module,
    parse_page_spec,
)

LOW_TEXT_THRESHOLD = 50


def check_env() -> dict[str, object]:
    deps = {
        "pymupdf": _probe_module("fitz", "pymupdf"),
        "openpyxl": _probe_module("openpyxl", "openpyxl"),
    }
    try:
        import spellcheck_layer as sc_mod
        opt_spellcheck = sc_mod.probe_spellcheck_backends()
    except ImportError:
        opt_spellcheck = {
            "zh": {"available": False, "backend": None},
            "en": {"available": False, "backend": None},
        }
    soffice_path = _find_soffice()
    ready_by_fmt = {
        "pdf": bool(deps["pymupdf"]["available"]),
        "xlsx": bool(deps["openpyxl"]["available"]),
        "xlsm": bool(deps["openpyxl"]["available"]),
        "docx": True,
        "pptx": True,
        "md": True,
        "txt": True,
        "doc": bool(soffice_path),
        "xls": bool(soffice_path and deps["openpyxl"]["available"]),
    }
    return {
        "python_version": platform.python_version(),
        "python_executable": sys.executable,
        "platform": sys.platform,
        "standalone_ready_for_stdlib": True,
        "standalone_ready_for_text_and_docx": True,
        "standalone_ready_for_pdf_and_xlsx": all(bool(v["available"]) for v in deps.values()),
        "ready_by_format": ready_by_fmt,
        "dependencies": deps,
        "libreoffice": {"available": bool(soffice_path), "path": soffice_path},
        "optional_spellcheck": opt_spellcheck,
        "siblings": {
            "chint-office-suite": str(Path(__file__).resolve().parent.parent),
        },
        "ready": all(bool(v["available"]) for v in deps.values()),
    }


# ---------------------------------------------------------------------------
# Built-in SSOT Fallback (parity-checked against chint-translation in --self-test)
# ---------------------------------------------------------------------------

BUILTIN_SSOT_FALLBACK: dict[str, object] = {
    "BLACKLIST_COMMON": [
        (r"\bshunting release\b", "Shunt release"),
        (r"\bexcitation release\b", "Shunt release"),
        (r"\black voltage\b", "Undervoltage release"),
        (r"\bten thousand times\b", "Plain integer operating cycles (mechanical endurance / electrical endurance)"),
        (r"\berror work\b", "unwanted tripping (B.7.2.8) / unintentional tripping (F.3.2) (industry: false tripping)"),
        (r"\bdrawer box\b", "Withdrawable cradle (draw-out cradle per Fig. J.1 Note)"),
        (r"\bdrawer seat\b", "Withdrawable cradle (draw-out cradle per Fig. J.1 Note)"),
        (r"\bdrawer cradle\b", "Withdrawable cradle (draw-out cradle per Fig. J.1 Note)"),
        (r"\bdrawer base\b", "Withdrawable cradle (draw-out cradle per Fig. J.1 Note)"),
        (r"\bclosed capacity\b", "Rated short-circuit making capacity (Icm)"),
        (r"\brated heating current\b", "Conventional free air thermal current (Ith)"),
    ],
    "BLACKLIST_ACB": [
        (r"\bearch current transformer\b", "Earth current transformer"),
        (r"\bphase space plate\b", "Withdrawable / Fixed interphase barrier"),
        (r"\bunder voltage delay release-zero\b", "Loss-of-voltage time-delay release"),
        (r"\bface mask\b", "Door escutcheon"),
        (r"\buniversal circuit-breaker\b", "Air circuit-breaker (ACB)"),
        (r"\buniversal circuit breaker\b", "Air circuit-breaker (ACB)"),
        (r"\bstatu door interlock\b", "Status door interlock"),
    ],
    "BLACKLIST_MCCB": [
        (r"\bplastic shell breaker\b", "Moulded-case circuit-breaker (MCCB)"),
        (r"\bplastic case breaker\b", "Moulded-case circuit-breaker (MCCB)"),
        (r"\bleakage plastic shell\b", "Circuit-breaker incorporating residual current protection (CBR) (Annex B)"),
        (r"\brotate handle\b", "Rotary handle"),
        (r"\bwire cover\b", "Terminal shield"),
        (r"\bmotor hand\b", "Motor-operator"),
    ],
    "COMPETITOR_RULES_COMMON": [],
    "COMPETITOR_RULES_ACB": [],
    "STD_CONCEPT_ZH": [
        (r"相间对中性线", "相-中性线 (IEC 60947-2:2024 Cl. 5.3.6.2.3)"),
        (r"隔离开关断路器", "隔离开关 (IEC 60947-3 / GB/T 14048.3)"),
        (r"合闸涌流脱扣器", "接通电流脱扣器 (GB/T 14048.2—2020 Cl. 2.10)"),
    ],
    "STD_STATUTORY_ZH": [],
    "ED5_CLAUSE_RE": re.compile(
        r"(?:Cl\.|Clause)\s*(?:2\.(?:[1-9]|1\d|2[0-3])(?:\.\d+)?|4\.3\.[1-6](?:\.\d+)?|4\.[6-8](?:\.\d+)?|7\.[12](?:\.\d+)?|8\.3\.[1-9](?:\.\d+)?|8\.[45](?:\.\d+)?)\b",
        re.IGNORECASE,
    ),
    "ED5_GUARD_TAGS": ("60947-1", "60947-3", "14048.2", "GB/T", "GB "),
}


def load_translation_ssot() -> tuple[dict, str, str | None]:
    """Return standalone catalogue-audit SSOT."""
    return dict(BUILTIN_SSOT_FALLBACK), "builtin-standalone", None


# ---------------------------------------------------------------------------
# Legacy OLE2 (.doc / .xls) via headless LibreOffice temp conversion
# ---------------------------------------------------------------------------

_OLE2_MAGIC = b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1"


def _find_soffice() -> str | None:
    """Locate LibreOffice binary across PATH and standard macOS bundle."""
    for candidate in (
        shutil.which("soffice"),
        shutil.which("libreoffice"),
        "/Applications/LibreOffice.app/Contents/MacOS/soffice",
    ):
        if candidate and Path(candidate).is_file():
            return candidate
    return None


def _extract_legacy_via_soffice(p: Path) -> dict:
    """Validate OLE2 magic, convert .doc/.xls via headless LibreOffice, extract units."""
    ext = p.suffix.lower()
    target = "docx" if ext == ".doc" else "xlsx"
    with p.open("rb") as fh:
        head = fh.read(8)
    if p.stat().st_size < 512 or head != _OLE2_MAGIC:
        raise ValueError(
            f"无法解析 {ext}（文件头非有效 OLE2 复合文档或文件已损坏），建议用 Office 另存为 .{target} 后重试"
        )
    soffice = _find_soffice()
    if soffice is None:
        raise ValueError(
            f"无法解析 {ext}（未检测到 LibreOffice，无法自动转码），建议用 Office 另存为 .{target} 后重试"
        )
    with tempfile.TemporaryDirectory(prefix="chint_legacy_") as tmp_dir:
        tmp_path = Path(tmp_dir)
        profile_dir = tmp_path / "lo_profile"
        out_dir = tmp_path / "out"
        profile_dir.mkdir(parents=True, exist_ok=True)
        out_dir.mkdir(parents=True, exist_ok=True)
        res = subprocess.run(
            [
                soffice,
                f"-env:UserInstallation={profile_dir.as_uri()}",
                "--headless",
                "--norestore",
                "--convert-to",
                target,
                "--outdir",
                str(out_dir),
                str(p),
            ],
            capture_output=True,
            text=True,
            timeout=60,
        )
        converted = out_dir / f"{p.stem}.{target}"
        if not converted.is_file():
            converted = next(out_dir.glob(f"*.{target}"), None)
        if res.returncode != 0 or converted is None or not converted.is_file():
            raise ValueError(f"无法解析 {ext}（LibreOffice 转码失败），建议用 Office 另存为 .{target} 后重试")
        try:
            obj = extract_doc.extract_document(str(converted))
        except Exception as exc:
            raise ValueError(f"无法解析 {ext}（转码后解析失败：{exc}），建议用 Office 另存为 .{target} 后重试") from exc
    units = obj.get("units", [])
    if not units:
        raise ValueError(f"无法解析 {ext}（转码后未提取到文本，文件可能为空或已加密），建议用 Office 另存为 .{target} 后重试")
    return {
        "schema": "chint-office-extract/v1",
        "source": str(p),
        "format": ext.lstrip("."),
        "total_units": obj.get("total_units", len(units)),
        "scanned_units": obj.get("scanned_units", len(units)),
        "low_text_pages": [],
        "uncached_formula_cells": obj.get("uncached_formula_cells", []),
        "units": units,
        "doc_type": "legacy-binary",
        "subject": classify_subject([(str(u["location"]), str(u["text"])) for u in units]),
    }


# ---------------------------------------------------------------------------
# Modern OOXML (.pptx) and Markdown — pure stdlib
# ---------------------------------------------------------------------------

_A_NS = "http://schemas.openxmlformats.org/drawingml/2006/main"
_P_NS = "http://schemas.openxmlformats.org/presentationml/2006/main"


def _pptx_para_text(para: ET.Element) -> str:
    """Paragraph text: `a:t` runs concatenated, `a:br` as a newline, `a:tab` as a tab.

    ElementTree already unescapes XML entities; a manual `&amp;` replace would double-decode.
    """
    parts: list[str] = []
    for node in para.iter():
        if node.tag == f"{{{_A_NS}}}t":
            if node.text:
                parts.append(node.text)
        elif node.tag == f"{{{_A_NS}}}br":
            parts.append("\n")
        elif node.tag == f"{{{_A_NS}}}tab":
            parts.append("\t")
    return "".join(parts)


def _pptx_shapes(node: ET.Element):
    """Text-bearing shapes (`p:sp`, `p:graphicFrame`) in document order.

    Walks every element rather than only direct children, so text inside `<p:grpSp>`
    group shapes is reached without a hand-written recursion that can miscount.
    """
    for child in node.iter():
        if child.tag in (f"{{{_P_NS}}}sp", f"{{{_P_NS}}}graphicFrame"):
            yield child


def _extract_pptx_units(p: Path) -> tuple[list[dict], list[int], int]:
    """Slides in numeric order (slide2 before slide10), one unit per non-empty paragraph.

    Location `S<slide>:T<shape>:P<para>`. `_PAGE_LOC_RE` matches only `P<n>:`, so these
    stay document-scoped: cross-line detectors group the whole deck into one `__all__`
    block exactly as they do for docx paragraphs. Slides yielding no text are returned
    separately so the blind-pass guard can fire on an image-only deck.
    """
    try:
        zf = zipfile.ZipFile(str(p))
    except zipfile.BadZipFile as exc:
        raise ValueError(f"无法解析 .pptx（不是有效的 OOXML 压缩包：{exc}），建议用 PowerPoint 另存后重试") from exc
    units: list[dict] = []
    low_slides: list[int] = []
    with zf:
        slides = []
        for name in zf.namelist():
            m = re.fullmatch(r"ppt/slides/slide(\d+)\.xml", name)
            if m:
                slides.append((int(m.group(1)), name))
        if not slides:
            raise ValueError("无法解析 .pptx（压缩包内没有 ppt/slides/slideN.xml）")
        slides.sort(key=lambda x: x[0])
        for snum, name in slides:
            try:
                root = ET.fromstring(zf.read(name))
            except ET.ParseError as exc:
                raise ValueError(f"无法解析幻灯片 {snum}（XML 损坏：{exc}）") from exc
            produced = 0
            for t_idx, shape in enumerate(_pptx_shapes(root), 1):
                for p_idx, para in enumerate(shape.iter(f"{{{_A_NS}}}p"), 1):
                    txt = _pptx_para_text(para).strip()
                    if txt:
                        units.append({"location": f"S{snum}:T{t_idx}:P{p_idx}", "text": txt})
                        produced += 1
            if produced == 0:
                low_slides.append(snum)
    return units, low_slides, len(slides)


_MD_FENCE_RE = re.compile(r"^\s{0,3}(?:```+|~~~+)")
_MD_INLINE_CODE_RE = re.compile(r"`+[^`]*`+")


def _extract_md_units(text: str) -> list[dict]:
    """Markdown prose only: fenced blocks and inline-code spans are not audited as prose.

    Locator is `M<line>` (1-based source line; `.txt` keeps `Line <n>`). Headings are
    not parsed — locators stay traceable to the raw file. A file that is entirely
    fenced yields zero units, which is a legitimate empty result, not a blind pass.
    """
    units: list[dict] = []
    in_fence = False
    for lno, line in enumerate(text.splitlines(), 1):
        if _MD_FENCE_RE.match(line):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        prose = _MD_INLINE_CODE_RE.sub(" ", line)
        if prose.strip():
            units.append({"location": f"M{lno}", "text": prose})
    return units


_ELECTRICAL_SIGNAL_RE = re.compile(
    r"\b(?:Icu|Ics|Inm|Icw|Ue|Ui|Uimp|Isd|ACB|MCCB|RCCB|RCBO|ETU|UVT|SHT|CEM)\b"
    r"|IEC\s*60947|GB/?T?\s*14048|selectivity\s+category|circuit[- ]?breaker"
    r"|electromagnet|shunt\s+(?:trip|release|opening)|withdrawable"
    r"|额定|壳架|分断|断路器|脱扣器|抽屉式|选择性类别|闭合电磁铁|欠电压",
    re.IGNORECASE,
)


def classify_subject(units: list[tuple[str, str]]) -> str:
    """`electrical` | `generic`, decided purely by content regardless of file format."""
    blob = " ".join(t for _, t in units[:400])
    signals = {m.group(0).lower() for m in _ELECTRICAL_SIGNAL_RE.finditer(blob)}
    return "electrical" if len(signals) >= 2 else "generic"


def classify_doc_type(units: list[tuple[str, str]], ext: str) -> str:
    """`catalogue` | `office-generic` | `markdown` | `legacy-binary` | `text`.

    Catalogue vs generic is decided by content, not filename: at least two distinct
    electrical signals in the first 400 units. A generic deck that merely says
    "断路器" once stays `office-generic`, so its report is read with the right noise
    expectation.
    """
    if ext in {".doc", ".xls"}:
        return "legacy-binary"
    if ext == ".md":
        return "markdown"
    if ext in {".txt", ""}:
        return "text"
    return "catalogue" if classify_subject(units) == "electrical" else "office-generic"


def _extract_office_builtin(source: str, pages_filter: set[int] | None = None) -> dict:
    p = Path(source)
    if not p.exists():
        raise FileNotFoundError(f"Input not found: {source}")
    _check_not_lfs_pointer(p)
    ext = p.suffix.lower()
    if ext in {".pdf", ".docx", ".xlsx", ".xlsm"}:
        raise ValueError(f"Format '{ext}' is handled by extract_doc.py via load_units(), not _extract_office_builtin().")
    if ext in {".doc", ".xls"}:
        return _extract_legacy_via_soffice(p)

    if ext == ".pptx":
        units, low_slides, slide_count = _extract_pptx_units(p)
        unit_pairs = [(u["location"], u["text"]) for u in units]
        return {
            "schema": "chint-office-extract/v1",
            "source": str(p),
            "format": "pptx",
            "total_units": slide_count,
            "scanned_units": slide_count,
            "low_text_pages": low_slides,
            "uncached_formula_cells": [],
            "units": units,
            "doc_type": classify_doc_type(unit_pairs, ext),
            "subject": classify_subject(unit_pairs),
        }

    if ext == ".md":
        units = _extract_md_units(_read_text_any(p))
        return {
            "schema": "chint-office-extract/v1",
            "source": str(p),
            "format": "md",
            "total_units": len(units),
            "scanned_units": len(units),
            "low_text_pages": [],
            "uncached_formula_cells": [],
            "units": units,
            "doc_type": "markdown",
            "subject": classify_subject([(u["location"], u["text"]) for u in units]),
        }

    lines = _read_text_any(p).splitlines()
    units = [{"location": f"Line {i}", "text": l} for i, l in enumerate(lines, 1) if l.strip()]
    return {"schema": "chint-office-extract/v1", "source": str(p), "format": ext.lstrip(".") or "text", "total_units": len(lines), "scanned_units": len(lines), "low_text_pages": [], "uncached_formula_cells": [], "units": units, "doc_type": "text", "subject": classify_subject([(u["location"], u["text"]) for u in units])}


def _read_text_any(p: Path) -> str:
    """Decode text files without silently destroying Chinese content.

    Detection order is BOM first (UTF-8 / UTF-16LE / UTF-16BE), then strict UTF-8, then
    GB18030 (superset of GBK/GB2312). Never use errors="replace": a GBK catalogue decoded
    as UTF-8 with replacement turns every Chinese character into U+FFFD, flips mode to `en`,
    and reports zero findings — the worst possible failure. Never try bare `utf-16`, which
    "succeeds" on any even-length byte blob and produces mojibake.
    """
    data = p.read_bytes()
    if data.startswith(b"\xef\xbb\xbf"):
        return data.decode("utf-8-sig")
    if data.startswith((b"\xff\xfe", b"\xfe\xff")):
        return data.decode("utf-16")
    for enc in ("utf-8", "gb18030"):
        try:
            return data.decode(enc)
        except UnicodeDecodeError:
            continue
    raise ValueError(f"Cannot decode {p}: tried UTF-8 and GB18030. Convert to UTF-8 and retry.")


TABLE_KW_RE = re.compile(r"\b(?:Icu|Ics|Inm|Icw|Ue|Ui|Uimp)\b|额定|壳架|分断", re.IGNORECASE)


def _pdf_tables(source: str, pages_filter: set[int] | None = None) -> list[dict]:
    """Keyword-gated table extraction delegating to extract_doc.extract_pdf_tables."""
    fitz = _import_fitz()
    candidate_pages: set[int] = set()
    try:
        doc = fitz.open(source)
    except Exception:
        return []
    try:
        for idx, page in enumerate(doc, 1):
            if pages_filter is not None and idx not in pages_filter:
                continue
            try:
                if TABLE_KW_RE.search(page.get_text("text")):
                    candidate_pages.add(idx)
            except Exception:
                continue
    finally:
        doc.close()
    if not candidate_pages:
        return []
    tables = extract_doc.extract_pdf_tables(source, candidate_pages)
    return [t for t in tables if len(t.get("rows", [])) >= 2 and max((len(r) for r in t["rows"]), default=0) >= 2]


def load_units(source: str, pages_spec: str | None = None) -> dict:
    pages_filter = parse_page_spec(pages_spec)
    if source != "-":
        p = Path(source)
        if not p.exists():
            raise FileNotFoundError(f"Input not found: {source}")
        _check_not_lfs_pointer(p)
        ext = p.suffix.lower()
        # .doc/.xls convert via LibreOffice in _extract_office_builtin; .pptx/.md use built-in stdlib extractors.
        if ext in {".pdf", ".docx", ".xlsx", ".xlsm"}:
            obj = extract_doc.extract_document(str(p), pages_filter)
            units = [(str(u["location"]), str(u["text"])) for u in obj.get("units", [])]
            tables = obj.get("tables") or []
            if not tables and ext == ".pdf":
                tables = _pdf_tables(str(p), pages_filter)
            return {
                "source": obj.get("source", source),
                "format": obj.get("format", ext.lstrip(".")),
                "office_engine": "local:chint-office-suite",
                "total": obj.get("total_units", len(units)),
                "scanned": obj.get("scanned_units", len(units)),
                "low_text_pages": obj.get("low_text_pages", []),
                "uncached_formula_cells": obj.get("uncached_formula_cells", []),
                "units": units,
                "tables": tables,
                "doc_type": obj.get("doc_type") or classify_doc_type(units, ext),
                "subject": obj.get("subject") or classify_subject(units),
            }
        if ext in {".doc", ".xls", ".pptx", ".md"}:
            obj = _extract_office_builtin(str(p), pages_filter)
            units = [(str(u["location"]), str(u["text"])) for u in obj.get("units", [])]
            return {
                "source": obj.get("source", source),
                "format": obj.get("format", ext.lstrip(".")),
                "office_engine": "builtin-standalone",
                "total": obj.get("total_units", len(units)),
                "scanned": obj.get("scanned_units", len(units)),
                "low_text_pages": obj.get("low_text_pages", []),
                "uncached_formula_cells": obj.get("uncached_formula_cells", []),
                "units": units,
                "tables": obj.get("tables", []),
                "doc_type": obj.get("doc_type") or classify_doc_type(units, ext),
                "subject": obj.get("subject") or classify_subject(units),
            }

    raw = sys.stdin.read() if source == "-" else _read_text_any(Path(source))
    stripped = raw.lstrip()
    if stripped.startswith("{"):
        try:
            obj = json.loads(raw)
            if isinstance(obj, dict) and obj.get("schema") == "chint-office-extract/v1":
                units = [(str(u["location"]), str(u["text"])) for u in obj.get("units", [])]
                fmt_ext = f".{str(obj.get('format', '')).lstrip('.').lower()}" if obj.get("format") else Path(str(obj.get("source", ""))).suffix.lower()
                return {
                    "source": obj.get("source", source),
                    "format": obj.get("format", "extract-json"),
                    "office_engine": "pre-extracted-json",
                    "total": obj.get("total_units", len(units)),
                    "scanned": obj.get("scanned_units", len(units)),
                    "low_text_pages": obj.get("low_text_pages", []),
                    "uncached_formula_cells": obj.get("uncached_formula_cells", []),
                    "units": units,
                    "tables": obj.get("tables", []),
                    "doc_type": obj.get("doc_type") or classify_doc_type(units, fmt_ext or ".json"),
                    "subject": obj.get("subject") or classify_subject(units),
                }
        except json.JSONDecodeError:
            pass
    lines = raw.splitlines()
    units = [(f"Line {i}", l) for i, l in enumerate(lines, 1) if l.strip()]
    return {
        "source": source,
        "format": "text",
        "office_engine": "builtin-standalone",
        "total": len(lines),
        "scanned": len(lines),
        "low_text_pages": [],
        "uncached_formula_cells": [],
        "units": units,
        "tables": [],
        "doc_type": "text",
        "subject": classify_subject(units),
    }


def write_annotated_pdf(
    input_pdf: Path,
    items: list[dict],
    output_pdf: Path,
    default_author: str = "CHINT Catalog Edit",
) -> dict:
    res = annotate_pdf.annotate_pdf(input_pdf, items, output_pdf, default_author=default_author)
    res["office_engine"] = "local:chint-office-suite"
    return res


def _load_and_validate_batch_annotations(spec: str, pdf_path: Path, default_author: str = "CHINT Catalog Edit") -> list[dict]:
    """Load and validate user-supplied `chint-office-annotate/v1` batch annotations for direct PDF writing."""
    if not pdf_path.exists():
        raise FileNotFoundError(f"Input PDF not found: {pdf_path}")
    if pdf_path.suffix.lower() != ".pdf":
        raise ValueError(f"--batch-annotate only supports .pdf inputs (got '{pdf_path.suffix or pdf_path.name}').")
    _check_not_lfs_pointer(pdf_path)

    fitz = _import_fitz()
    doc = fitz.open(str(pdf_path))
    try:
        if doc.is_encrypted:
            raise ValueError(f"PDF '{pdf_path}' is encrypted/password-protected; decrypt before annotating.")
        page_count = len(doc)
    finally:
        doc.close()

    raw = sys.stdin.read() if spec == "-" else _read_text_any(Path(spec))
    try:
        obj = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise ValueError(f"Invalid JSON for --batch-annotate: {exc}") from exc

    if isinstance(obj, dict):
        if "annotations" not in obj or not isinstance(obj["annotations"], list):
            raise ValueError("--batch-annotate JSON object must contain an 'annotations' list.")
        raw_items = obj["annotations"]
    elif isinstance(obj, list):
        raw_items = obj
    else:
        raise ValueError("--batch-annotate input must be a JSON object with 'annotations' or a JSON array.")

    if not raw_items:
        raise ValueError("--batch-annotate annotations list is empty; nothing to write.")

    normalized: list[dict] = []
    for idx, item in enumerate(raw_items, 1):
        if not isinstance(item, dict):
            raise ValueError(f"--batch-annotate item #{idx} must be a JSON object.")
        page = item.get("page")
        if not isinstance(page, int) or isinstance(page, bool) or not (1 <= page <= page_count):
            raise ValueError(f"--batch-annotate item #{idx} has invalid page {page!r} (valid range 1..{page_count}).")
        comment = str(item.get("comment") or "").strip()
        if not comment:
            raise ValueError(f"--batch-annotate item #{idx} is missing a non-empty 'comment'.")
        mode = str(item.get("match_mode") or "all")
        if mode not in {"all", "merged", "first"}:
            raise ValueError(f"--batch-annotate item #{idx} has invalid match_mode {mode!r} (expected all|merged|first).")
        rect_unit = str(item.get("rect_unit") or "auto").lower()
        if rect_unit not in {"auto", "ratio", "pt"}:
            raise ValueError(f"--batch-annotate item #{idx} has invalid rect_unit {rect_unit!r} (expected auto|ratio|pt).")
        raw_rects: list = []
        if item.get("rect") is not None:
            raw_rects.append(item["rect"])
        if item.get("rects") is not None:
            if not isinstance(item["rects"], (list, tuple)):
                raise ValueError(f"--batch-annotate item #{idx} 'rects' must be a list of [x0, y0, x1, y1].")
            raw_rects.extend(item["rects"])
        for r in raw_rects:
            if not isinstance(r, (list, tuple)) or len(r) != 4:
                raise ValueError(f"--batch-annotate item #{idx} has invalid rect {r!r} (expected [x0, y0, x1, y1]).")
            if any(isinstance(v, bool) or not isinstance(v, (int, float)) for v in r):
                raise ValueError(f"--batch-annotate item #{idx} rect {r!r} coordinates must be numbers.")
            rx0, ry0, rx1, ry1 = (float(v) for v in r)
            if rx0 < 0 or ry0 < 0 or rx0 >= rx1 or ry0 >= ry1:
                raise ValueError(f"--batch-annotate item #{idx} rect {r!r} must satisfy 0 <= x0 < x1 and 0 <= y0 < y1.")
            if rect_unit == "ratio" and (rx1 > 1.0 or ry1 > 1.0):
                raise ValueError(f"--batch-annotate item #{idx} ratio rect {r!r} exceeds 1.0 page bounds.")
        entry = dict(item)
        entry["page"] = page
        entry["comment"] = comment
        entry["match_mode"] = mode
        if raw_rects:
            entry["rect_unit"] = rect_unit
        entry["author"] = str(item.get("author") or default_author)
        normalized.append(entry)

    normalized.sort(key=lambda x: (int(x["page"]), 0 if str(x.get("match_mode", "all")) == "all" else 1))
    return normalized


# ---------------------------------------------------------------------------
# L1 / L2 Catalogue Rules
# ---------------------------------------------------------------------------

CATALOG_RULES_PATH = Path(__file__).resolve().parent.parent / "references" / "catalog_rules.json"
ZH_TYPO_RULES_PATH = Path(__file__).resolve().parent.parent / "references" / "zh_typo_rules.json"
_catalog_rules_cache: dict | None = None
_zh_typo_rules_cache: dict | None = None


def load_catalog_rules(path: Path | None = None) -> dict:
    """Load externalized rule data (typos, synonym groups, notation rules).

    Product-line vocabulary lives in catalog_rules.json, never in this script;
    add new entries there instead of patching single-catalogue cases here.
    """
    global _catalog_rules_cache
    if path is None and _catalog_rules_cache is not None:
        return _catalog_rules_cache
    rules_path = path or CATALOG_RULES_PATH
    try:
        data = json.loads(rules_path.read_text(encoding="utf-8"))
    except FileNotFoundError as exc:
        raise RuntimeError(f"Missing rule data file: {rules_path}") from exc
    required = ("zh_typos", "same_page_conflicts", "cross_page_synonyms", "case_notation")
    missing = [k for k in required if k not in data]
    if missing:
        raise RuntimeError(f"Rule data file {rules_path} missing keys: {missing}")
    if path is None:
        _catalog_rules_cache = data
    return data


def load_zh_typo_rules(path: Path | None = None) -> dict:
    """Load expanded Layer 1 Chinese typo bank, L2 context warnings, and Layer 2 whitelists."""
    global _zh_typo_rules_cache
    if path is None and _zh_typo_rules_cache is not None:
        return _zh_typo_rules_cache
    rules_path = path or ZH_TYPO_RULES_PATH
    if not rules_path.is_file():
        return {"zh_typos": [], "zh_context_warnings": [], "spellcheck_whitelist": {"zh": [], "en": []}}
    data = json.loads(rules_path.read_text(encoding="utf-8"))
    if path is None:
        _zh_typo_rules_cache = data
    return data


# Generic detectors: deliberately carry no catalogue-specific vocabulary so they
# generalize to any product line. Product vocabulary belongs in catalog_rules.json.
# Bounds may carry comma or space group separators (`12,500`, `12 500`) — GB/T 15835 5.1.1
# treats the space form as the standard's own typography, so grouping must not be split.
_NUM_GROUP = r"[+\-−]?\d{1,3}(?:(?:[,\u00a0 ]\d{3})+)(?:\.\d+)?|[+\-−]?\d+(?:\.\d+)?"
# Connectors: ～ ~ 至 plus hyphen/en-dash. `100-63A` is the single most common written
# inverted range, and it was invisible because only CJK connectors were accepted.
RANGE_RE = re.compile(r"(" + _NUM_GROUP + r")\s*[~～至\-–—]\s*(" + _NUM_GROUP + r")")
# Relative-multiple suffix after the second bound: `40 ～ 1.2In` / `0.4～1.0Un`.
# Internal sanity heuristic only — GB/T 15835 governs connector choice, not magnitude order.
# Only relative symbols are multipliers. A trailing plain unit (`100-63A`) is the same
# scale as the first bound, so the two numbers remain comparable.
RANGE_MULTIPLIER_RE = re.compile(r"^\s*(?:In|Ir|Iu|Icu|Ics|Isd|Icw|Un|Ue|Ui|Uimp)\b")
# A hyphen range must be followed by a unit to be a range rather than a model code.
HYPHEN_RANGE_UNIT_RE = re.compile(
    r"^\s*(?:k?VA|k?A|k?V|k?W|MVA|VA|kVAR|kvar|mm|cm|kg|℃|°C|%|％|kHz|MHz|Hz|ms|min|h|s)"
    r"(?![A-Za-z0-9])"
)
# Clock spans (`00:00~24:00`): the range regex sees only the seconds field.
CLOCK_RANGE_RE = re.compile(r"\d{1,2}:\d{2}\s*[~～至-]\s*\d{1,2}:\d{2}")
# Hexadecimal literals (`0x03~0x64`): the range regex stops at the `0` of `0x64` and
# reports `03~0` as a zero-bounded range. Modbus register and address spans are written
# this way constantly, so the hex form must be recognised before the numeric check.
HEX_RANGE_RE = re.compile(r"0[xX][0-9A-Fa-f]+\s*[~～至\-–—]\s*0[xX][0-9A-Fa-f]+")
DUP_WORD_ZH_RE = re.compile(r"([一-鿿]{2,6})\1")
DUP_WORD_EN_RE = re.compile(r"\b([A-Za-z]{3,})\s+\1(?![-\w])", re.IGNORECASE)
ICS_RE = re.compile(r"\bIcs\b\s*(?:=|:|：|≤|≥|>=|>)?\s*(\d+(?:\.\d+)?)(?!\s*[%％])\s*(kA|A)?", re.IGNORECASE)
ICU_RE = re.compile(r"\bIcu\b\s*(?:=|:|：|≤|≥|>=|>)?\s*(\d+(?:\.\d+)?)(?!\s*[%％])\s*(kA|A)?", re.IGNORECASE)
# Order-aware pair: catalogues write both `Icu/Ics 65/50` and `Ics/Icu 65/50`; the symbol
# order decides which number is the limiting rating. Hard-coding Icu/Ics first silently
# skipped the inversion check on the equally common reverse form.
ICU_ICS_PAIR_RE = re.compile(
    r"\b(Icu|Ics)\s*/\s*(Icu|Ics)\b\s*(?:=|:|：)?\s*(\d+(?:\.\d+)?)\s*(?:kA|A)?\s*/\s*(\d+(?:\.\d+)?)\s*(?:kA|A)?",
    re.IGNORECASE,
)
# Require an explicit value separator: `\bIn\b` alone matches the English preposition,
# which fabricated "In must not exceed Inm" hard errors on ordinary prose.
_IN_SEP = r"\s*(?:=|:|：|≤|≥|<=|>=)\s*"
IN_RE = re.compile(r"(?<![A-Za-z])In" + _IN_SEP + r"(\d+(?:\.\d+)?)\s*(kA|A)\b")
INM_RE = re.compile(r"(?<![A-Za-z])Inm\s*(?:=|:|：|≤|≥|<=|>=)?\s*(\d+(?:\.\d+)?)\s*(kA|A)\b")
UE_RE = re.compile(r"(?<![A-Za-z])Ue" + _IN_SEP + r"(\d+(?:\.\d+)?)\s*(kV|V)\b")
UI_RE = re.compile(r"(?<![A-Za-z])Ui" + _IN_SEP + r"(\d+(?:\.\d+)?)\s*(kV|V)\b")
PAGE_REF_ZH_RE = re.compile(r"(?:详见|参见|参阅)\s*P0*(\d+)\b|见第\s*0*(\d+)\s*页")
PAGE_REF_EN_RE = re.compile(r"\b(?:see|refer\s+to)\s+(?:page|p\.)\s*(\d+)\b", re.IGNORECASE)
# CJK 图/表 plus English Fig./Figure/Table. English catalogues previously had exactly
# zero captions parsed, so the duplicate/gap checks were dead on every EN document.
CAPTION_RE = re.compile(
    r"^(?:([图表])|(Fig(?:ure)?|Tab(?:le)?)\.?)\s*(\d+(?:[-–—.]\d+)*)(?![0-9A-Za-z])",
    re.IGNORECASE,
)
CAPTION_REF_TAIL_RE = re.compile(r"^(?:所示|中|为|和|与|及|的|见|可|所)")
# Enumerated list markers / numeric footnote refs: `1)` `a)` `(1)` `509)` `651)/702)`,
# including superscript footnote refs glued to a word by text extraction (`ETU15B1)`).
# A closer that ends one of these is typography, not an unmatched bracket.
LIST_MARKER_TAIL_RE = re.compile(
    r"(?:^|[\s（(,])(?:\d{1,4}[a-zA-Z]?|[a-zA-Z]\d{0,4})[)）](?:\s*[/、,]\s*\d{1,4}[)）])*\s*(?:\S|$)"
)
# Trailing superscript footnote marker: `ETU15B1)`, `✔2)`, `--1)`, `breakers3)`.
FOOTNOTE_TAIL_RE = re.compile(r"(?:[^\s(（][\dA-Za-z])[)）]\s*$")


def _num(text: str) -> float:
    return float(text.replace("−", "-").replace(",", "").replace("\u00a0", "").replace(" ", ""))


def _scaled_pair(m1, m2) -> tuple[float, float] | None:
    """Compare two same-dimension quantities (A/kA or V/kV); None if dimensions differ."""
    scale = {"a": 1.0, "ka": 1e3, "v": 1.0, "kv": 1e3}
    u1, u2 = m1.group(2).lower(), m2.group(2).lower()
    if (u1 in ("a", "ka")) != (u2 in ("a", "ka")):
        return None
    return _num(m1.group(1)) * scale[u1], _num(m2.group(1)) * scale[u2]


def _is_legit_reduplication(line: str, m) -> bool:
    """True when a doubled Chinese token is a legitimate compound, not a typo.

    `过载长延时延时时间` reads as 长延时 + 延时时间. Exceptions are data-driven in
    `catalog_rules.json` so a product line can add its own without touching Python.
    """
    before = line[max(0, m.start() - 6): m.start()]
    after = line[m.end(): m.end() + 6]
    for exc in load_catalog_rules().get("duplicate_word_exceptions", []):
        if exc.get("pattern") and exc["pattern"] not in m.group(0):
            continue
        pre = exc.get("unless_preceded_by")
        post = exc.get("unless_followed_by")
        if pre and not before.endswith(pre):
            continue
        if post and not after.startswith(post):
            continue
        return True
    return False


def _max_page(units: list[tuple[str, str]]) -> int:
    pages = [int(m.group(1)) for loc, _ in units if (m := re.match(r"^P(\d+):", loc))]
    return max(pages, default=0)


def _caption_key(text: str) -> tuple[str, str] | None:
    """Return (kind, normalized number) for figure/table caption-like units only."""
    s = text.strip()
    m = CAPTION_RE.match(s)
    if not m or len(s) > 60:
        return None
    if CAPTION_REF_TAIL_RE.match(s[m.end():].strip()):
        return None
    num = re.sub(r"[\s–—.]", "-", m.group(3))
    kind = "图" if m.group(1) == "图" else ("表" if m.group(1) == "表" else m.group(2)[:3].lower())
    return kind, num


_PAGE_LOC_RE = re.compile(r"^P\d+:")

HIGH_CATS = {
    "TECH_HARD_ERROR",
    "TYPO_GRAMMAR_ZH",
    "CROSSREF_NUMBERING",
    "SAME_PAGE_INCONSISTENCY",
    "EN_SEVERE_ERROR",
    "COMPETITOR_CODE",
    "STD_CONCEPT_ERROR",
    "OBSOLETE_CLAUSE_ED5",
    "UNRESOLVED_SLOT",
    "DUPLICATE_WORD",
    "NUMERIC_RANGE",
    "BRACKET_UNBALANCED",
    "QUOTE_UNBALANCED",
}


def detect_mode(units: list[tuple[str, str]]) -> str:
    sample = " ".join(txt for _, txt in units[:200])
    cjk = len(re.findall(r"[\u4e00-\u9fff]", sample))
    lat = len(re.findall(r"[A-Za-z]", sample))
    if cjk == 0 and lat > 0:
        return "en"
    if cjk >= max(2, int(0.15 * (cjk + lat))):
        return "zh"
    return "en"


def _block_key(loc: str) -> str:
    """Scope block-level detectors by container (PDF page, PPTX slide, Excel sheet, DOCX XML part)."""
    if m := re.match(r"^(P\d+):", loc):
        return m.group(1)
    if m := re.match(r"^(S\d+):", loc):
        return m.group(1)
    if m := re.match(r"^([^!]+)![A-Z]+\d+$", loc):
        return f"SHEET:{m.group(1)}"
    if m := re.match(r"^(X[^:]+):R\d+$", loc):
        return m.group(1)
    if m := re.match(r"^([A-Za-z0-9_]+):P\d+$", loc):
        return f"DOCX:{m.group(1)}"
    return "__all__"


def _severity(cat: str) -> str:
    return "HIGH" if cat in HIGH_CATS else "MEDIUM"


# ---------------------------------------------------------------------------
# Table-level checks (find_tables, gated by keyword; see _extract_page_tables)
# ---------------------------------------------------------------------------

_ROW_SYMBOL_RE = re.compile(r"\b(Icu|Ics)\b", re.IGNORECASE)
_PLAIN_NUM_RE = re.compile(r"^\s*(\d+(?:\.\d+)?)\s*(?:kA)?\s*$")


def _numeric_cells(row: list[str]) -> dict[int, float]:
    """Column index -> value for cells that are a bare number (optionally with kA)."""
    out: dict[int, float] = {}
    for i, cell in enumerate(row):
        m = _PLAIN_NUM_RE.match(cell or "")
        if m:
            out[i] = float(m.group(1))
    return out


def _table_findings(tables: list[dict]) -> list[dict]:
    """Detect Ics > Icu when the two ratings sit on separate rows of the same table.

    The line-level detector needs both symbols on one line. In a ruled ratings table
    `Rated Ultimate ... (Icu)` and `Rated Service ... (Ics)` are different rows whose
    numeric cells share column positions, so they are paired by column index.

    Rows are accepted only when they literally carry `Icu` / `Ics`; a label-text
    heuristic previously matched `Service Life` and fabricated 15000 > 42.
    """
    out: list[dict] = []
    for t in tables:
        prev_icu: dict[int, float] | None = None
        for row in t["rows"]:
            blob = " ".join(c for c in row if c)
            sym = _ROW_SYMBOL_RE.search(blob)
            if not sym:
                prev_icu = None
                continue
            cells = _numeric_cells(row)
            if sym.group(1).lower() == "icu":
                prev_icu = cells
                continue
            # Pair only with the Icu row directly above. A page holds several independent
            # rating blocks (main / earthing switch / 1150 V); cross-pairing them fabricated
            # `Ics 65 > Icu 30` from unrelated sections.
            if prev_icu is not None:
                for col in sorted(set(cells) & set(prev_icu)):
                    a, b = cells[col], prev_icu[col]
                    if a > b:
                        out.append({
                            "location": f"P{t['page']}:Table",
                            "severity": "HIGH",
                            "category": "TECH_HARD_ERROR",
                            "match": "Icu / Ics",
                            "fix": f"表列 {col + 1}：Ics {a:g} 不得大于 Icu {b:g}（IEC 60947-2 / GB/T 14048.2）",
                            "excerpt": f"P{t['page']} 表列 {col + 1}",
                            "_full_line": "",
                            "_table_col": col + 1,
                        })
            prev_icu = None
    return out


def scan_units(
    units: list[tuple[str, str]],
    profile: str = "L1",
    mode: str = "auto",
    with_iec: bool = False,
    dept: str = "all",
    ssot: dict | None = None,
    total_pages: int | None = None,
    tables: list[dict] | None = None,
    external_reference: bool = False,
    subject: str = "auto",
) -> list[dict]:
    if mode == "auto":
        mode = detect_mode(units)
    if ssot is None:
        ssot, _, _ = load_translation_ssot()
    rules = load_catalog_rules()
    if total_pages is None:
        total_pages = _max_page(units)
    downgrade_terms = tuple(
        t.lower() for t in rules.get("severity_overrides", {}).get("downgrade_if_pattern_contains", [])
    )

    if subject in {"electrical", "generic"}:
        eff_subject = subject
    elif with_iec or profile == "L3" or dept in {"acb", "mccb"} or classify_subject(units) == "electrical":
        eff_subject = "electrical"
    else:
        eff_subject = "generic"
    is_electrical = eff_subject == "electrical"

    # Competitor codes (MX/XF/MN/SDE/MCH/KLC) are CHINT-internal reminders: their fix is a
    # CHINT code. Only suppress them when --external-reference is passed OR the document has
    # zero CHINT identifiers and multiple peer brand mentions (>=3 in the first 400 units),
    # so a CHINT catalogue mentioning a competitor once does not disable competitor checks.
    brands_re = re.compile(r"\b(?:ABB|Schneider|Siemens|LS|Legrand|Eaton|Hager|Mitsubishi|"
                           r"Moeller|Terasaki|Hyundai|Westinghouse|GE|Fuji|Toshiba)\b", re.IGNORECASE)
    chint_re = re.compile(r"(?:CHINT|正泰|\b(?:NX[AMFC]\d|NA\d|NM\d|NB\d|NC\d))", re.IGNORECASE)
    doc_blob = " ".join(txt for _, txt in units[:400])
    ssot = dict(ssot)
    ssot["external_document"] = bool(
        external_reference or (not chint_re.search(doc_blob) and len(brands_re.findall(doc_blob)) >= 3)
    )

    run_l2 = profile in {"L2", "L3"}
    run_iec_concept = is_electrical and (with_iec or profile == "L3")
    run_iec_statutory = is_electrical and (with_iec or profile == "L3")

    zh_extra = load_zh_typo_rules()
    raw_zh_typos: list[dict] = []
    seen_typo_keys: set[tuple[str, str]] = set()
    for r in list(rules["zh_typos"]) + list(zh_extra.get("zh_typos", [])):
        if r.get("enabled") is False:
            continue
        dom = r.get("domain", "electrical")
        pat = r.get("pattern", "")
        if not pat or (dom != "generic" and not is_electrical):
            continue
        k = (dom, pat)
        if k in seen_typo_keys:
            continue
        seen_typo_keys.add(k)
        raw_zh_typos.append(r)

    lit_typo_map: dict[str, str] = {}
    regex_zh_typos: list[tuple[re.Pattern[str], str]] = []
    for r in raw_zh_typos:
        pat, fix = r["pattern"], r["fix"]
        if re.fullmatch(r"[\u4e00-\u9fffA-Za-z0-9_]+", pat):
            lit_typo_map.setdefault(pat, fix)
        else:
            regex_zh_typos.append((re.compile(pat), fix))
    lit_typo_re = (
        re.compile("|".join(re.escape(p) for p in sorted(lit_typo_map, key=len, reverse=True)))
        if lit_typo_map
        else None
    )

    active_zh_context = (
        [
            (re.compile(r["pattern"]), r["fix"])
            for r in zh_extra.get("zh_context_warnings", [])
            if r.get("enabled", True) is not False and (r.get("domain", "generic") == "generic" or is_electrical)
        ]
        if run_l2
        else []
    )
    active_same_page = [
        (g["desc"], [(re.compile(v["pattern"]), v["label"]) for v in g["variants"]])
        for g in rules["same_page_conflicts"]
        if g.get("domain", "electrical") == "generic" or is_electrical
    ]
    active_cross_page = [
        (g["desc"], g["fix"], [(re.compile(v["pattern"]), v["label"]) for v in g["variants"]])
        for g in rules["cross_page_synonyms"]
        if g.get("domain", "electrical") == "generic" or is_electrical
    ]
    active_case_notation = (
        [
            (re.compile(r["pattern"]), r["fix"])
            for r in rules["case_notation"]
            if r.get("domain", "electrical") == "generic" or is_electrical
        ]
        if run_l2
        else []
    )

    bl_compiled: list[tuple[re.Pattern[str], str, str]] = []
    comp_compiled: list[tuple[re.Pattern[str], str]] = []
    if is_electrical and mode == "en":
        raw_bl = list(ssot.get("BLACKLIST_COMMON", []))
        if dept in {"acb", "all"}:
            raw_bl.extend(ssot.get("BLACKLIST_ACB", []))
        if dept in {"mccb", "all"}:
            raw_bl.extend(ssot.get("BLACKLIST_MCCB", []))
        seen_bl_pats: set[str] = set()
        for pat, fix in raw_bl:
            if pat not in seen_bl_pats:
                seen_bl_pats.add(pat)
                downgraded = any(t in pat.lower() for t in downgrade_terms)
                if downgraded and not run_l2:
                    continue
                cat = "EN_TERM_CONSISTENCY" if downgraded else "EN_SEVERE_ERROR"
                bl_compiled.append((re.compile(pat, re.IGNORECASE), cat, fix))
        comp_rules = [] if ssot.get("external_document") else list(ssot.get("COMPETITOR_RULES_COMMON", []))
        if dept in {"acb", "all"} and comp_rules:
            comp_rules.extend(ssot.get("COMPETITOR_RULES_ACB", []))
        comp_compiled = [(re.compile(c_pat), c_fix) for c_pat, c_fix in comp_rules]

    std_concept_compiled = (
        [(re.compile(pat), fix) for pat, fix in ssot.get("STD_CONCEPT_ZH", [])]
        if run_iec_concept and mode == "zh"
        else []
    )
    std_statutory_compiled = (
        [(re.compile(pat), fix) for pat, fix in ssot.get("STD_STATUTORY_ZH", [])]
        if run_iec_statutory and mode == "zh"
        else []
    )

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

    ed5_re = ssot.get("ED5_CLAUSE_RE")
    ed5_guards = ssot.get("ED5_GUARD_TAGS", ())
    pf_context_re = re.compile(r"(?i)power\s+factor|\bcos\s*[φϕ]?|功率因数")
    cat_a_re = re.compile(r"(?:Selectivity[ \t]+category[ \t]*[:：]?[ \t]*A\b|选择性类别[ \t]*[:：]?[ \t]*A\b)(?![ \t]*[/、,])", re.IGNORECASE)
    cat_b_re = re.compile(r"(?:Selectivity[ \t]+category[ \t]*[:：]?[ \t]*B\b|选择性类别[ \t]*[:：]?[ \t]*B\b|\bCategory[ \t]+B\b)", re.IGNORECASE)
    model_hdr_re = re.compile(r"^\s*(?:NX[AMF]\d|NM\d|NA\d|DW\d)")
    st_re = re.compile(r"\bIsd\b")
    icw_re = re.compile(r"\bIcw\b")
    type_fb_re = re.compile(r"\bType[ \t]+(?:F|B\+)\b", re.IGNORECASE)
    quote_left_dup_re = re.compile(r"“[^“”\n]{1,30}“")
    quote_right_dup_re = re.compile(r"”[^“”\n]{1,30}”")

    blocks: dict[str, list[tuple[str, str]]] = {}
    for loc, line in units:
        blocks.setdefault(_block_key(loc), []).append((loc, line))

    for loc, line in units:
        if lit_typo_re is not None:
            for m in lit_typo_re.finditer(line):
                matched = m.group(0)
                add(loc, "TYPO_GRAMMAR_ZH", matched, lit_typo_map[matched], line)
        for pat_re, fix in regex_zh_typos:
            for m in pat_re.finditer(line):
                add(loc, "TYPO_GRAMMAR_ZH", m.group(0), fix, line)
        if run_l2:
            for pat_re, fix in active_zh_context:
                for m in pat_re.finditer(line):
                    add(loc, "ZH_CONTEXT_WARN", m.group(0), fix, line)

        for m in quote_left_dup_re.finditer(line):
            add(loc, "QUOTE_UNBALANCED", m.group(0), "引号成对使用「“…”」（前后同为左引号）", line)
        for m in quote_right_dup_re.finditer(line):
            add(loc, "QUOTE_UNBALANCED", m.group(0), "引号成对使用「“…”」（前后同为右引号）", line)

        for m in DUP_WORD_ZH_RE.finditer(line):
            if _is_legit_reduplication(line, m):
                continue
            add(loc, "DUPLICATE_WORD", m.group(0), m.group(1), line)
        for m in DUP_WORD_EN_RE.finditer(line):
            add(loc, "DUPLICATE_WORD", m.group(0), m.group(1), line)

        for m in RANGE_RE.finditer(line):
            # Clock times (`00:00~24:00`) are not numeric parameter ranges; the range regex
            # captures only the seconds field, so inspect the surrounding span.
            span = line[max(0, m.start() - 3): m.end() + 3]
            if CLOCK_RANGE_RE.search(span):
                continue
            # Hex spans (`0x03~0x64`) look like `03~0` to the numeric regex, which then
            # reports a zero-bounded range. Widen the span past the trailing hex digits.
            if HEX_RANGE_RE.search(line[max(0, m.start() - 3): m.end() + 5]):
                continue
            connector = line[m.start(2) - 1: m.start(2)].strip() or "-"
            if connector in "-–—":
                # Hyphen ranges are only ranges when a unit follows (`100-63A`). Without one
                # they are model codes and standard numbers: `NXA16S-AC240-3P+N`, `IEC 60947-2`,
                # `3WL 9 111-0` catalogue order numbers.
                if not HYPHEN_RANGE_UNIT_RE.search(line[m.end():]):
                    continue
                # GB/T 15835 5.1.3 permits eliding the unit on the first bound, so
                # `100-63A` and `30-3V` share one shape. Descending order is reported for
                # both; the reviewer decides from page context.
                if m.start() > 0 and re.match(r"[/A-Za-z0-9]", line[m.start() - 1]):
                    continue
            lo, hi = _num(m.group(1)), _num(m.group(2))
            if hi == 0:
                # A zero bound is never a denominator; report it directly instead of
                # dividing (was: float division by zero crashed the whole run).
                add(loc, "NUMERIC_RANGE", m.group(0), "区间含 0 值界限，核实是否漏写单位或范围", line)
                continue
            # A relative-multiple suffix (`1.2In`) means the bounds are different scales.
            # The old magnitude ratio gate (`lo/hi >= 20`) swallowed the worst real
            # inversions (6300~250A); suffix presence is the actual signal.
            if RANGE_MULTIPLIER_RE.search(line[m.end():]):
                continue
            if lo > hi:
                add(loc, "NUMERIC_RANGE", m.group(0), "区间上下限倒挂，改为「下限~上限」", line)
            elif lo == hi and not re.search(r"[+\-−]", m.group(0)[1:]):
                add(loc, "NUMERIC_RANGE", m.group(0), "单值区间（上下限相同），核实是否漏写范围", line)

        if is_electrical:
            m_pair = ICU_ICS_PAIR_RE.search(line)
            m_ics, m_icu = ICS_RE.search(line), ICU_RE.search(line)
            if m_pair:
                sym_a, sym_b = m_pair.group(1).lower(), m_pair.group(2).lower()
                val = {sym_a: _num(m_pair.group(3)), sym_b: _num(m_pair.group(4))}
                if "ics" in val and "icu" in val and val["ics"] > val["icu"]:
                    add(loc, "TECH_HARD_ERROR", m_pair.group(0), "Ics 不得大于 Icu（IEC 60947-2 / GB/T 14048.2）", line)
            elif m_ics and m_icu and m_ics.group(2) == m_icu.group(2) and _num(m_ics.group(1)) > _num(m_icu.group(1)):
                add(loc, "TECH_HARD_ERROR", f"{m_ics.group(0)} + {m_icu.group(0)}", "Ics 不得大于 Icu（IEC 60947-2 / GB/T 14048.2）", line)

            for m_a, m_b, fix in (
                (IN_RE.search(line), INM_RE.search(line), "In 不得超过壳架等级额定电流（GB/T 14048.2—2020 Cl. 2.1.1 壳架等级；Inm 为行业惯用符号，标准未定义）"),
                (UE_RE.search(line), UI_RE.search(line), "Ue 不得超过额定绝缘电压 Ui（GB/T 14048.2—2020 / IEC 60947-2:2024）"),
            ):
                if m_a and m_b:
                    pair = _scaled_pair(m_a, m_b)
                    if pair and pair[0] > pair[1]:
                        add(loc, "TECH_HARD_ERROR", f"{m_a.group(0)} + {m_b.group(0)}", fix, line)

            for m in re.finditer(r"Ui\s*\(\s*kV\s*\)", line):
                add(loc, "TECH_HARD_ERROR", m.group(0), "Ui(V)（额定绝缘电压单位应为 V，与 Uimp(kV) 互倒）", line)
            for m in re.finditer(r"Uimp\s*\(\s*V\s*\)", line):
                add(loc, "TECH_HARD_ERROR", m.group(0), "Uimp(kV)（额定冲击耐受电压单位应为 kV，与 Ui(V) 互倒）", line)
            for m in re.finditer(r"直流\s*[（(][^）)]*AC\s*\d+\s*V[^）)]*[）)]", line):
                add(loc, "TECH_HARD_ERROR", m.group(0), "核改直流电压代号（直流括号内误写 AC 电压）", line)
            for m in re.finditer(r"交流\s*[（(][^）)]*DC\s*\d+\s*V[^）)]*[）)]", line):
                add(loc, "TECH_HARD_ERROR", m.group(0), "核改交流电压代号（交流括号内误写 DC 电压）", line)

        m_page = re.match(r"^P(\d+):", loc)
        cur_p = int(m_page.group(1)) if m_page else 0
        if cur_p:
            for m_ref in PAGE_REF_ZH_RE.finditer(line):
                ref = int(m_ref.group(1) or m_ref.group(2))
                if ref == cur_p:
                    add(loc, "CROSSREF_NUMBERING", m_ref.group(0), f"修正交叉引用页码（第 {cur_p} 页不应自引本页）", line)
                elif total_pages and ref > total_pages:
                    # Printed folio ≠ PDF page index (a 34-page file can print "P036"), so
                    # this is a "verify", not a proven error.
                    add(loc, "CROSSREF_NUMBERING", m_ref.group(0),
                        f"引用页码 {ref} 大于 PDF 页数 {total_pages}（印刷页码与 PDF 索引常不同），核对", line)
            for m_ref in PAGE_REF_EN_RE.finditer(line):
                ref = int(m_ref.group(1))
                if ref == cur_p:
                    add(loc, "CROSSREF_NUMBERING", m_ref.group(0), f"Page {cur_p} must not reference itself", line)
                elif total_pages and ref > total_pages:
                    add(loc, "CROSSREF_NUMBERING", m_ref.group(0), f"Page reference exceeds total {total_pages} pages", line)
        for m in re.finditer(r"\{\{[^}]+\}\}", line):
            add(loc, "UNRESOLVED_SLOT", m.group(0), "补填数据表核实值或改为定性描述", line)

        if is_electrical and mode == "en":
            for pat_re, cat, fix in bl_compiled:
                for m in pat_re.finditer(line):
                    add(loc, cat, m.group(0), fix, line)
            for c_re, c_fix in comp_compiled:
                for m in c_re.finditer(line):
                    if "(PF)" in m.group(0).upper() and pf_context_re.search(line):
                        continue
                    add(loc, "COMPETITOR_CODE", m.group(0), c_fix, line)

        if run_l2:
            for pat_re, fix in active_case_notation:
                for m in pat_re.finditer(line):
                    add(loc, "SYMBOL_CASE_NOTATION", m.group(0), fix, line)

        if run_iec_concept:
            for pat_re, fix in std_concept_compiled:
                for m in pat_re.finditer(line):
                    add(loc, "STD_CONCEPT_ERROR", m.group(0), fix, line)
            if mode == "en" and ed5_re is not None:
                for m in ed5_re.finditer(line):
                    window = line[max(0, m.start() - 80):min(len(line), m.end() + 40)]
                    if not any(tag in window for tag in ed5_guards):
                        add(loc, "OBSOLETE_CLAUSE_ED5", m.group(0), "按 IEC 60947-2:2024 第 6 版核改条款号", line)

        for pat_re, fix in std_statutory_compiled:
            for m in pat_re.finditer(line):
                add(loc, "STD_STATUTORY_ZH", m.group(0), fix, line)

    caption_hits: dict[tuple[str, str], list[str]] = {}
    for items in blocks.values():
        page_blob = "\n".join(txt for _, txt in items)

        # Generic bracket pairing: cumulative balance catches closers that precede any
        # opener, including full-width forms and closers stranded on a wrapped line.
        # Enumerated list markers (`1)` / `a)` / `(1)` sequences without an opener) are
        # legitimate typography, not unbalanced brackets -- skip them.
        balance = 0
        last_open_loc = None
        for loc, txt in items:
            for i, ch in enumerate(txt):
                if ch in "(（":
                    balance += 1
                    last_open_loc = (loc, i)
                elif ch in ")）":
                    balance -= 1
                    if balance < 0:
                        prefix = txt[: i + 1].rstrip()
                        if LIST_MARKER_TAIL_RE.search(prefix) or FOOTNOTE_TAIL_RE.search(prefix):
                            balance = 0
                            continue
                        add(loc, "BRACKET_UNBALANCED", txt[max(0, i - 10):i + 1], "括号不配对（多出右括号）", txt)
                        balance = 0
        # Openers left unclosed at container end. Previously only surplus closers were reported,
        # so a line like `(−45~40)℃` with a dropped `(` stayed invisible.
        if balance > 0 and last_open_loc is not None:
            o_loc, o_idx = last_open_loc
            o_txt = next(t for l, t in items if l == o_loc)
            add(o_loc, "BRACKET_UNBALANCED", o_txt[max(0, o_idx - 10): o_idx + 11], "括号不配对（左括号未闭合）", o_txt)

        for loc, txt in items:
            cap = _caption_key(txt)
            if cap:
                caption_hits.setdefault(cap, []).append(loc)

        if is_electrical:
            for idx in range(len(items) - 1):
                loc1, t1 = items[idx]
                _, t2 = items[idx + 1]
                pair_txt = t1 + " " + t2
                for kind, bad, good in (("直流", "AC", "DC"), ("交流", "DC", "AC")):
                    m_pair = re.search(rf"({kind}\s*[（(][^）)]*)\s+({bad}\s*\d+\s*V[^）)]*[）)])", pair_txt)
                    if re.search(rf"{kind}\s*[（(][^）)]*$", t1) and re.search(rf"^\s*{bad}\s*\d+\s*V[^）)]*[）)]", t2):
                        matched_frag = f"{m_pair.group(1)} {m_pair.group(2)}" if m_pair else f"{t1.strip()} {t2.strip()}"
                        add(loc1, "TECH_HARD_ERROR", matched_frag, f"{kind}电压括号内误写 {bad} 电压（应为 {good}）", pair_txt)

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
                            "TECH_HARD_ERROR",
                            f"{m_a.group(0)} + {m_st.group(0)}",
                            "选择性类别 A 配人为短延时（Isd）须声明经试验程序 IV 验证的 Icw（或改选选择性类别 B 并按 IEC 表 2 / GB 表 3 声明 Icw，IEC 5.4 / GB 4.4）",
                            txt,
                        )

                m_fb = type_fb_re.search(txt)
                if m_fb:
                    lo, hi = max(0, idx - 2), min(len(items), idx + 3)
                    local_blob = "\n".join(t for _, t in items[lo:hi])
                    if re.search(r"60947-2", local_blob) and not re.search(r"62423|\b(?:VDE\s*)?0664", local_blob):
                        add(loc, "TECH_HARD_ERROR", f"{m_fb.group(0)} + IEC 60947-2", "IEC 60947-2 附录 B 仅覆盖 AC/A/B 型；Type F/B+ 须引 IEC 62423", txt)

        for desc, variants in active_same_page:
            present: list[tuple[str, str]] = []
            for var_re, label in variants:
                for loc, txt in items:
                    if var_re.search(txt):
                        present.append((label, loc))
                        break
            if len(present) >= 2:
                labels = " / ".join(p[0] for p in present)
                add(present[1][1], "SAME_PAGE_INCONSISTENCY", labels, f"{desc}（同页出现 {labels}）", page_blob[:120])

    for (kind, num), locs in caption_hits.items():
        uniq = list(dict.fromkeys(locs))
        if len(uniq) >= 2:
            add(uniq[1], "CROSSREF_NUMBERING", f"{kind}{num}", f"{kind}号重复（{kind}{num} 出现 {len(uniq)} 次：{', '.join(uniq[:4])}），核对顺延编号", "")

    # Two sequence shapes: hyphenated `图3-2` (major-minor) and flat `图1..图5`.
    # The flat shape previously produced nothing because only len(parts)==2 was accepted.
    seq: dict[tuple[str, str], set[int]] = {}
    seq_loc: dict[tuple[str, str], str] = {}
    for (kind, num), locs in caption_hits.items():
        parts = num.split("-")
        if len(parts) == 2 and parts[0].isdigit() and parts[1].isdigit():
            axis = (kind, parts[0])
            seq.setdefault(axis, set()).add(int(parts[1]))
            seq_loc.setdefault(axis, locs[0])
        elif len(parts) == 1 and parts[0].isdigit():
            axis = (kind, "")
            seq.setdefault(axis, set()).add(int(parts[0]))
            seq_loc.setdefault(axis, locs[0])
    for (kind, major), minors in seq.items():
        if len(minors) >= 4:
            missing = [n for n in range(min(minors), max(minors) + 1) if n not in minors]
            if missing:
                sep = "-" if major else ""
                labels = "、".join(f"{kind}{major}{sep}{n}" for n in missing[:6])
                add(seq_loc[(kind, major)], "NUMBERING_GAP", f"{kind}{major}{sep}*", f"{kind}{major}{sep} 系列疑缺号：{labels}", "")

    if run_l2:
        for desc, fix, variants in active_cross_page:
            found_variants: list[tuple[str, list[str]]] = []
            for var_re, label in variants:
                locs_for_var: list[str] = []
                for loc, txt in units:
                    if var_re.search(txt):
                        locs_for_var.append(loc)
                if locs_for_var:
                    found_variants.append((label, locs_for_var))
            if len(found_variants) >= 2:
                summary_parts = [f"{lbl}({len(ls)}处)" for lbl, ls in found_variants]
                first_loc = found_variants[0][1][0]
                add(first_loc, "CROSS_PAGE_TERM_DRIFT", " vs ".join(summary_parts), f"{desc}：{fix}", " | ".join(summary_parts))

    if is_electrical and tables:
        findings.extend(_table_findings(tables))

    return findings


def strip_internal_fields(findings: list[dict]) -> list[dict]:
    return [{k: v for k, v in f.items() if not k.startswith("_")} for f in findings]


def build_chunks(units: list[tuple[str, str]], chunk_size: int) -> list[list[tuple[str, str]]]:
    if chunk_size <= 0 or not units:
        return [units] if units else []
    return [units[i:i + chunk_size] for i in range(0, len(units), chunk_size)]


def build_container_chunks(units: list[tuple[str, str]], max_units: int = 60) -> list[list[tuple[str, str]]]:
    """Group units into chunks aligned on container boundaries (_block_key)."""
    if not units:
        return []
    if max_units <= 0:
        max_units = 60
    container_groups: list[list[tuple[str, str]]] = []
    cur_key: str | None = None
    for item in units:
        bk = _block_key(item[0])
        if bk != cur_key:
            container_groups.append([item])
            cur_key = bk
        else:
            container_groups[-1].append(item)

    chunks: list[list[tuple[str, str]]] = []
    buf: list[tuple[str, str]] = []
    for grp in container_groups:
        if len(grp) > max_units:
            if buf:
                chunks.append(buf)
                buf = []
            for i in range(0, len(grp), max_units):
                chunks.append(grp[i:i + max_units])
        elif buf and len(buf) + len(grp) > max_units:
            chunks.append(buf)
            buf = list(grp)
        else:
            buf.extend(grp)
    if buf:
        chunks.append(buf)
    return chunks


_STATED_COUNT_RE = re.compile(
    r"(?:共|以下|如下|包括|分为|提出|确定|聚焦|核心|关键)?\s*(?:[一二三四五六七八九十两]|\d{1,2})\s*"
    r"(?:项|条|个|类|大|步|种|点|方面|原则|措施|要求|目标|优势|特点|维度|阶段)"
)
_HEADING_CAND_RE = re.compile(
    r"^(?:#{1,4}\s+\S+|第[一二三四五六七八九十\d]+[章节部分]|(?:\d+\.)+\d*\s+\S+|[一二三四五六七八九十]+、\S+)"
)
_CLAIM_SYM_RE = re.compile(r"\b(Ui|Uimp|Icu|Ics|Icw|Inm)\s*[:：=＝]\s*(\d+(?:\.\d+)?\s*(?:k?[VvAa]))\b")
_CLAIM_LABEL_RE = re.compile(
    r"(额定绝缘电压|额定工作电压|额定冲击耐受电压|额定极限短路分断能力|总营收|同比增长|环比增长|"
    r"市场容量|预计投资|交付日期|上市日期|发布日期|计划完成|目标成本|目标售价)\s*"
    r"(?:调整为|变更为|预计为|定为|[:：为是约达])?\s*"
    r"(\d+(?:\.\d+)?\s*(?:k?[VvAaWw]|亿元|万元|元|%|％)|20\d{2}年\d{1,2}月(?:\d{1,2}日)?)"
)


MAX_SEMANTIC_CHUNKS = 40


def build_semantic_pack(
    units: list[tuple[str, str]],
    findings: list[dict],
    chunk_size: int = 60,
    doc_format: str = "",
) -> dict[str, object]:
    """Build deterministic Layer 3 semantic-verification anchors and container chunk manifest."""
    chunks = build_container_chunks(units, chunk_size)
    findings_by_loc: dict[str, list[dict]] = {}
    by_cat: dict[str, int] = {}
    for f in findings:
        findings_by_loc.setdefault(str(f.get("location", "")), []).append(f)
        cat = str(f.get("category", ""))
        by_cat[cat] = by_cat.get(cat, 0) + 1

    chunk_rows: list[dict[str, object]] = []
    for idx, ch in enumerate(chunks, 1):
        containers = list(dict.fromkeys(_block_key(loc) for loc, _ in ch))
        ch_locs = {loc for loc, _ in ch}
        cf = [f for loc in ch_locs for f in findings_by_loc.get(loc, [])]
        chunk_rows.append({
            "index": idx,
            "containers": containers,
            "start_location": ch[0][0],
            "end_location": ch[-1][0],
            "unit_count": len(ch),
            "layer12_high": sum(1 for f in cf if f.get("severity") == "HIGH"),
            "layer12_medium": sum(1 for f in cf if f.get("severity") != "HIGH"),
        })

    headings_outline: list[dict[str, str]] = []
    headings_per_container: dict[str, int] = {}
    first_line_seen: set[str] = set()
    stated_counts: list[dict[str, str]] = []
    claim_occurrences: list[dict[str, str]] = []

    for loc, txt in units:
        s = txt.strip()
        if not s:
            continue
        bk = _block_key(loc)
        cnt = headings_per_container.get(bk, 0)
        is_first = bk not in first_line_seen
        first_line_seen.add(bk)
        if cnt < 2 and (
            _HEADING_CAND_RE.match(s)
            or _caption_key(s) is not None
            or (is_first and len(s) <= 48 and not s.endswith(("。", ".", ";", "；")))
        ):
            headings_outline.append({"container": bk, "location": loc, "text": s[:80]})
            headings_per_container[bk] = cnt + 1

        if len(stated_counts) < 80 and _STATED_COUNT_RE.search(s):
            stated_counts.append({"container": bk, "location": loc, "text": s[:120]})

        for pat in (_CLAIM_SYM_RE, _CLAIM_LABEL_RE):
            for m in pat.finditer(s):
                key = m.group(1).strip()
                val = m.group(2).strip()
                norm = re.sub(r"\s+", "", val)
                claim_occurrences.append({
                    "key": key,
                    "value": val,
                    "normalized": norm,
                    "location": loc,
                    "container": bk,
                })

    by_key: dict[str, list[dict[str, str]]] = {}
    for occ in claim_occurrences:
        by_key.setdefault(occ["key"], []).append(occ)

    variants: list[dict[str, object]] = []
    for key, occs in by_key.items():
        distinct_vals = list(dict.fromkeys(o["normalized"] for o in occs))
        distinct_containers = list(dict.fromkeys(o["container"] for o in occs))
        if len(distinct_vals) >= 2 and len(distinct_containers) >= 2:
            variants.append({
                "key": key,
                "values": distinct_vals,
                "occurrences": [{"location": o["location"], "value": o["value"]} for o in occs[:12]],
            })

    is_large_table = (doc_format in {"xlsx", "xlsm", "xls"} and len(units) > 2000) or len(chunk_rows) > MAX_SEMANTIC_CHUNKS
    advisory = (
        f"检测到超大型表格或长文档（共 {len(units)} 个单元 / {len(chunk_rows)} 个分块，仅展示前 {MAX_SEMANTIC_CHUNKS} 块）："
        "建议优先核查汇总页、表头定义及未缓存公式，不对明细行逐行进行 AI 语义复核。"
        if is_large_table
        else ""
    )

    return {
        "chunk_mode": "container",
        "chunk_size": chunk_size if chunk_size > 0 else 60,
        "total_chunks": len(chunk_rows),
        "chunks_truncated": len(chunk_rows) > MAX_SEMANTIC_CHUNKS,
        "advisory": advisory,
        "chunks": chunk_rows[:MAX_SEMANTIC_CHUNKS],
        "headings_outline": headings_outline[:120],
        "stated_counts": stated_counts,
        "numeric_claims": {
            "total_extracted": len(claim_occurrences),
            "cross_container_variants": variants,
        },
        "layer12_summary": {
            "total": len(findings),
            "high": sum(1 for f in findings if f.get("severity") == "HIGH"),
            "medium": sum(1 for f in findings if f.get("severity") != "HIGH"),
            "by_category": by_cat,
        },
    }


def format_semantic_pack_md(pack: dict[str, object]) -> str:
    trunc_note = f", showing first {len(pack.get('chunks', []))} of {pack['total_chunks']}" if pack.get("chunks_truncated") else ""
    lines = [
        "",
        "### Layer 3 Semantic Verification Pack",
        f"- Container chunks: {pack['total_chunks']} (max_units={pack['chunk_size']}{trunc_note})",
    ]
    if pack.get("advisory"):
        lines.append(f"- Advisory: {pack['advisory']}")
    for c in pack.get("chunks", []):
        ctag = ",".join(str(x) for x in c["containers"][:4])
        if len(c["containers"]) > 4:
            ctag += ",…"
        lines.append(
            f"  - Chunk {c['index']}: `{c['start_location']}..{c['end_location']}` ({c['unit_count']} units, containers={ctag}) | L1/L2 HIGH={c['layer12_high']} MEDIUM={c['layer12_medium']}"
        )
    variants = pack.get("numeric_claims", {}).get("cross_container_variants", [])
    if variants:
        lines.append("- Cross-container numeric/date variants (verify consistency):")
        for v in variants[:20]:
            locs = ", ".join(f"{o['location']}={o['value']}" for o in v["occurrences"][:6])
            lines.append(f"  - `{v['key']}`: {locs}")
    sc = pack.get("stated_counts", [])
    if sc:
        lines.append(f"- Stated-count anchors ({len(sc)}):")
        for row in sc[:20]:
            lines.append(f"  - `{row['location']}`: {row['text']}")
    return "\n".join(lines)


def build_summary(loaded: dict, batch_size: int = 20) -> dict:
    batches: list[str] = []
    if loaded.get("format") == "pdf" and loaded.get("total", 0) > 0:
        total_p = int(loaded["total"])
        for start in range(1, total_p + 1, batch_size):
            batches.append(f"{start}-{min(start + batch_size - 1, total_p)}")
    return {
        "source": loaded.get("source", ""),
        "format": loaded.get("format", ""),
        "doc_type": loaded.get("doc_type", ""),
        "subject": loaded.get("subject", ""),
        "office_engine": loaded.get("office_engine", ""),
        "total_units": loaded.get("total", 0),
        "scanned_units": loaded.get("scanned", 0),
        # `total`/`scanned` count containers (PDF pages, pptx slides, xlsx sheets), not
        # audited paragraphs/cells. Report both so a 23-slide deck is not mistaken for a
        # 23-line audit — silent under-coverage was the failure mode here.
        "text_unit_count": len(loaded.get("units", [])),
        "low_text_pages": loaded.get("low_text_pages", []),
        "uncached_formula_cells": loaded.get("uncached_formula_cells", []),
        "recommended_page_batches": batches,
    }


def format_report_md(loaded: dict, findings: list[dict], profile: str, with_iec: bool, ssot_source: str = "", subject: str | None = None) -> str:
    high = [f for f in findings if f["severity"] == "HIGH"]
    med = [f for f in findings if f["severity"] != "HIGH"]
    mode_tag = f"{profile}{'+IEC' if with_iec else ''}"
    scanned = loaded.get("scanned", loaded["total"])
    low_pages = loaded.get("low_text_pages", [])
    eff_sub = subject or loaded.get("subject") or "auto"
    summary_line = (
        f"[{mode_tag}] Scanned {scanned}/{loaded['total']} containers, "
        f"{len(loaded.get('units', []))} text units | doc_type={loaded.get('doc_type', '')} | "
        f"subject={eff_sub} | office={loaded.get('office_engine', '')} | ssot={ssot_source or 'n/a'} | "
        f"low_text_pages={low_pages} | findings={len(findings)} "
        f"(HIGH={len(high)}, MEDIUM={len(med)})"
    )
    lines = [
        summary_line,
        "",
        f"### Coverage Ledger (`{mode_tag}`)",
        "| Containers (pages/slides/sheets) | Text units audited | Visual Pages (<50 chars) | HIGH hits | MEDIUM hits |",
        "| :--- | :--- | :--- | :--- | :--- |",
        f"| {loaded['total']} | {len(loaded.get('units', []))} | {loaded['low_text_pages']} | {len(high)} | {len(med)} |",
        "",
        "### HIGH-Severity Findings (Verbatim, up to 60 rows)",
        "| Location | Category | Quoted Match | Suggested Fix |",
        "| :--- | :--- | :--- | :--- |",
    ]
    if high:
        for f in high[:60]:
            m_clean = f["match"].replace("|", "\\|")
            fix_clean = f["fix"].replace("|", "\\|")
            lines.append(f"| `{f['location']}` | `{f['category']}` | `{m_clean}` | {fix_clean} |")
        if len(high) > 60:
            lines.append(f"\n> Truncated HIGH rows: showing 60 of {len(high)} findings; inspect with `--chunk-size` / `--chunk-index`.")
    else:
        lines.append("| — | — | None | — |")

    lines.extend([
        "",
        "### MEDIUM-Severity Findings (Aggregated by Pattern)",
        "| Category | Match | Fix | Count | Sample Locations (max 5) |",
        "| :--- | :--- | :--- | :--- | :--- |",
    ])
    if med:
        grouped: dict[tuple[str, str, str], list[str]] = {}
        for f in med:
            grouped.setdefault((f["category"], f["match"], f["fix"]), []).append(f["location"])
        ordered = sorted(grouped.items(), key=lambda kv: (-len(kv[1]), kv[0][0], kv[0][1]))
        for (cat, match, fix), locs in ordered:
            sample = ", ".join(dict.fromkeys(locs[:5]))
            m_clean = match.replace("|", "\\|")
            fix_clean = fix.replace("|", "\\|")
            lines.append(f"| `{cat}` | `{m_clean}` | {fix_clean} | {len(locs)} | `{sample}` |")
    else:
        lines.append("| — | None | — | 0 | — |")
    return "\n".join(lines)


CLAUSE_PAREN_RE = re.compile(r"\s*\((?:IEC|GB/T|Cl\.|Annex|ISO/IEC)[^)]*\)\s*$", re.IGNORECASE)


def _strip_clause_notes(text: str) -> str:
    cur = text.strip()
    while True:
        nxt = CLAUSE_PAREN_RE.sub("", cur).strip()
        if nxt == cur:
            return cur
        cur = nxt


def clean_pdf_replacement(match: str, category: str, fix: str) -> str:
    if category == "UNRESOLVED_SLOT":
        return "补填数据表核实值"
    if category == "COMPETITOR_CODE":
        if "contact" in match.lower():
            m_code = re.match(r"([A-Z]{2,4})\b", fix)
            if m_code:
                return f"{m_code.group(1)} contact"
        m_code = re.match(r"\(?([A-Z]{2,4})\)?", fix)
        if m_code:
            code = m_code.group(1)
            return f"({code})" if match.startswith("(") and match.endswith(")") else code
        return fix
    if category == "EN_SEVERE_ERROR" and fix == "plain integer operating cycles":
        return "<整数> operating cycles"
    return _strip_clause_notes(fix)


def _coalesce_high_compounds(findings: list[dict]) -> list[dict]:
    by_loc: dict[str, list[int]] = {}
    for idx, f in enumerate(findings):
        if f["severity"] == "HIGH":
            by_loc.setdefault(f["location"], []).append(idx)

    absorbed: set[int] = set()
    overrides: dict[int, str] = {}
    for idxs in by_loc.values():
        bl_idxs = [i for i in idxs if findings[i]["category"] == "EN_SEVERE_ERROR"]
        comp_idxs = [i for i in idxs if findings[i]["category"] == "COMPETITOR_CODE"]
        if not bl_idxs or not comp_idxs:
            continue
        for bi in bl_idxs:
            bf = findings[bi]
            m_bl_code = re.search(r"\(([A-Z]{2,4})\)", bf["fix"])
            if not m_bl_code:
                continue
            bl_code = m_bl_code.group(1)
            full_line = bf.get("_full_line") or bf.get("excerpt", "")
            for ci in comp_idxs:
                if ci in absorbed:
                    continue
                cf = findings[ci]
                m_c_code = re.match(r"\(?([A-Z]{2,4})\)?", cf["fix"])
                if not m_c_code or m_c_code.group(1) != bl_code:
                    continue
                cm = cf["match"]
                pat = rf"{re.escape(bf['match'])}\s*{re.escape(cm)}" if (cm.startswith("(") and cm.endswith(")")) else rf"{re.escape(bf['match'])}\s*\(\s*{re.escape(cm)}\s*\)"
                m_compound = re.search(pat, full_line)
                if m_compound:
                    overrides[bi] = m_compound.group(0)
                    absorbed.add(ci)
                    break

    out: list[dict] = []
    for idx, f in enumerate(findings):
        if idx in absorbed:
            continue
        if idx in overrides:
            nf = dict(f)
            nf["match"] = overrides[idx]
            out.append(nf)
        else:
            out.append(f)
    return out


ADVISORY_CATS = {"NUMERIC_RANGE", "BRACKET_UNBALANCED", "NUMBERING_GAP", "QUOTE_UNBALANCED"}


def _replace_comment(rep: str, cat: str) -> str:
    if cat in ADVISORY_CATS or "不得" in rep or rep.startswith(("核", "修正", "删除", "补填")):
        return f"核实：{rep}"
    return f"替换为：{rep}"


def build_annotate_payload(findings: list[dict], author: str = "CHINT Catalog Edit", min_severity: str = "high") -> dict:
    findings = _coalesce_high_compounds(findings)
    high_seen: set[tuple[int, str, str]] = set()
    med_groups: dict[tuple[int, str, str], list[dict]] = {}
    items: list[dict] = []
    skipped_non_pdf = 0
    skipped_tables = 0

    for f in findings:
        if f["location"].endswith(":Table"):
            if f["severity"] == "HIGH" or min_severity == "all":
                skipped_tables += 1
            continue
        m = re.match(r"^P(\d+):", f["location"])
        if not m:
            if f["severity"] == "HIGH" or min_severity == "all":
                skipped_non_pdf += 1
            continue
        pno = int(m.group(1))
        if f["severity"] == "HIGH":
            search_str = f["match"].split(" + ")[0] if f["category"] == "TECH_HARD_ERROR" else f["match"]
            key = (pno, search_str.lower(), f["fix"])
            if key in high_seen:
                continue
            high_seen.add(key)
            rep = clean_pdf_replacement(search_str, f["category"], f["fix"])
            items.append({
                "page": pno,
                "search": search_str,
                "match_mode": "all",
                "comment": _replace_comment(rep, f["category"]),
                "author": author,
            })
        elif min_severity == "all":
            gkey = (pno, f["category"], f["fix"])
            med_groups.setdefault(gkey, []).append(f)

    if skipped_non_pdf:
        print(f"WARNING: skipped {skipped_non_pdf} non-PDF finding(s) lacking 'P{{n}}:' coordinates.", file=sys.stderr)
    if skipped_tables:
        print(f"WARNING: skipped {skipped_tables} P<n>:Table finding(s) (cannot be auto-highlighted; handle in manual layout edit).", file=sys.stderr)

    for (pno, cat, fix), grp in med_groups.items():
        unique_matches = list(dict.fromkeys(f["match"] for f in grp))
        count = len(grp)
        rep = clean_pdf_replacement(unique_matches[0], cat, fix)
        base = _replace_comment(rep, cat)
        comment = base if count == 1 else f"{base}（本页共 {count} 处）"
        entry: dict = {"page": pno, "match_mode": "merged", "comment": comment, "author": author}
        if len(unique_matches) == 1:
            entry["search"] = unique_matches[0]
        else:
            entry["searches"] = unique_matches
        items.append(entry)

    items.sort(key=lambda x: (x["page"], 0 if x["match_mode"] == "all" else 1))
    return {"schema": "chint-office-annotate/v1", "annotations": items}


def emit_annotate_payload(findings: list[dict], out_target: str | Path, author: str = "CHINT Catalog Edit", min_severity: str = "high", extra_items: list[dict] | None = None) -> int:
    payload = build_annotate_payload(findings, author=author, min_severity=min_severity)
    if extra_items:
        payload["annotations"].extend(extra_items)
        payload["annotations"].sort(key=lambda x: (int(x["page"]), 0 if str(x.get("match_mode", "all")) == "all" else 1))
    text = json.dumps(payload, ensure_ascii=False, indent=2)
    if str(out_target) == "-":
        sys.stdout.write(text + "\n")
        sys.stdout.flush()
    else:
        p = Path(out_target)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding="utf-8")
    return len(payload["annotations"])


def run_self_test() -> int:
    tests_dir = str(Path(__file__).resolve().parent.parent / "tests")
    if tests_dir not in sys.path:
        sys.path.insert(0, tests_dir)
    import test_office_suite
    return test_office_suite.run_named_self_test("audit_catalog")


def main() -> int:
    _ensure_utf8_stdio()
    parser = argparse.ArgumentParser(description="Unified CHINT document audit, proofreading & PDF annotation engine")
    parser.add_argument("source", nargs="?", help=".pdf/.docx/.xlsx/.xlsm/.pptx/.doc/.xls/.md/.txt, chint-office-extract/v1 JSON, or '-'")
    parser.add_argument("--profile", choices=["L1", "L2", "L3"], default="L1", help="Threshold profile (default: L1 strict errors only)")
    parser.add_argument("--with-iec", action="store_true", help="Overlay substantive GB/T 14048.2 & IEC 60947-2 checks onto L1/L2")
    parser.add_argument("--dept", choices=["acb", "mccb", "all"], default="all", help="Product department scope (default: all)")
    parser.add_argument("--subject", choices=["auto", "electrical", "generic"], default="auto", help="Subject domain override (default: auto)")
    parser.add_argument("--external-reference", action="store_true", help="Suppress CHINT-internal competitor accessory code checks when auditing a peer/external catalogue")
    parser.add_argument("--mode", choices=["auto", "zh", "en"], default="auto", help="Language mode (default: auto)")
    parser.add_argument("--pages", help="PDF page range, e.g. 1-20 or 1,3,5")
    parser.add_argument("--summary", action="store_true", help="Print compact document metadata & page batches without auditing")
    parser.add_argument("--check-env", action="store_true", help="Check Python, optional pymupdf/openpyxl, and spellcheck availability")
    parser.add_argument("--format", dest="check_format", help="Optional format (e.g. md, pptx, pdf, xlsx) for format-aware --check-env exit code")
    parser.add_argument("--json", action="store_true", help="Output structured JSON")
    parser.add_argument("--report-md", action="store_true", help="Output deduplicated Markdown report")
    parser.add_argument("--emit-annotate", help="Write chint-office-annotate/v1 JSON to '-' or file path")
    parser.add_argument("--write-pdf", nargs="?", const="__SOURCE__", default=None, help="Write non-destructive annotated copy of this PDF (defaults to source PDF; uses local annotate_pdf.py)")
    parser.add_argument("--batch-annotate", help="Directly write chint-office-annotate/v1 JSON (file path or '-') onto source .pdf without auditing")
    parser.add_argument("--output", help="Output PDF path for --write-pdf / --batch-annotate (default: <stem>_annotated.pdf)")
    parser.add_argument("--extra-annotations", help="Optional extra chint-office-annotate/v1 JSON file or '-' merged into --write-pdf / --emit-annotate")
    parser.add_argument("--annotate-severity", choices=["high", "all"], default="high", help="Minimum severity for PDF annotations (default: high)")
    parser.add_argument("--author", default="CHINT Catalog Edit", help="Annotation author")
    parser.add_argument("--chunk-size", type=int, default=0, help="Split units into chunks of N non-empty lines")
    parser.add_argument("--chunk-index", type=int, default=0, help="Inspect 1-based chunk K only")
    parser.add_argument("--chunk-by", choices=["lines", "container"], default="lines", help="Chunking strategy for --chunk-index (default: lines)")
    parser.add_argument("--spellcheck", choices=["off", "auto", "zh", "en", "both"], default="off", help="Optional Layer 2 offline ZH/EN spellcheck engine (default: off)")
    parser.add_argument("--semantic-pack", action="store_true", help="Emit Layer 3 container chunks and semantic consistency anchors")
    parser.add_argument("--exit-zero", action="store_true", help="Exit 0 even when findings exist")
    parser.add_argument("--self-test", action="store_true", help="Run built-in verification suite")
    args = parser.parse_args()

    try:
        if args.self_test:
            return run_self_test()
        if args.check_env:
            info = check_env()
            print(json.dumps(info, ensure_ascii=False, indent=2))
            if args.check_format:
                fmt_key = args.check_format.lstrip(".").lower()
                return 0 if info["ready_by_format"].get(fmt_key, True) else 1
            return 0 if info["ready"] else 1
        if not args.source:
            parser.error("source is required unless --self-test or --check-env is set")

        if args.batch_annotate:
            inp_pdf = Path(args.source)
            items = _load_and_validate_batch_annotations(args.batch_annotate, inp_pdf, default_author=args.author)
            out_pdf = Path(args.output) if args.output else inp_pdf.with_name(f"{inp_pdf.stem}_annotated.pdf")
            if out_pdf.resolve() == inp_pdf.resolve():
                raise ValueError("--output must not overwrite the source PDF.")
            summary = write_annotated_pdf(inp_pdf, items, out_pdf, default_author=args.author)
            print(json.dumps(summary, ensure_ascii=False, indent=2))
            return 0

        loaded = load_units(args.source, pages_spec=args.pages)
        if args.summary:
            summary = build_summary(loaded)
            print(json.dumps(summary, ensure_ascii=False, indent=2) if args.json else f"{summary['format']}/{summary['doc_type']} subject={summary['subject']} ({summary['office_engine']}) | total={summary['total_units']} | scanned={summary['scanned_units']} | low_text_pages={summary['low_text_pages']} | batches={summary['recommended_page_batches']}")
            return 0

        units = loaded["units"]
        eff_mode = detect_mode(units) if args.mode == "auto" else args.mode
        eff_with_iec = bool(args.with_iec or args.profile == "L3")
        if args.subject in {"electrical", "generic"}:
            eff_subject = args.subject
        elif eff_with_iec or args.dept in {"acb", "mccb"} or classify_subject(units) == "electrical":
            eff_subject = "electrical"
        else:
            eff_subject = "generic"
        ssot, ssot_source, ssot_path = load_translation_ssot()
        total_pages_arg = loaded["total"] if loaded["format"] in {"pdf", "extract-json"} else None

        active_units = units
        chunk_meta = None
        chunk_range: tuple[int, int] | None = None
        # A run that extracted no text (image-only PDF, empty Word/Excel, text-less deck) is
        # not a clean pass. PDF/pptx report emptiness through low_text_pages, but docx/xlsx
        # have no per-container signal, so an empty unit set has to be caught directly —
        # otherwise `findings=0` reads as a clean bill of health for a file never audited.
        _low = loaded.get("low_text_pages") or []
        audit_blind = (bool(_low) and len(_low) >= loaded.get("total", 0) and not units) or (
            not units and loaded.get("format") in {"docx", "xlsx", "xlsm"}
        )
        if args.chunk_index > 0:
            csize = args.chunk_size if args.chunk_size > 0 else (60 if args.chunk_by == "container" else 50)
            chunks = build_container_chunks(units, csize) if args.chunk_by == "container" else build_chunks(units, csize)
            if args.chunk_index > len(chunks):
                raise ValueError(f"--chunk-index {args.chunk_index} out of range 1..{len(chunks)}")
            start = sum(len(chunks[i]) for i in range(args.chunk_index - 1))
            chunk_len = len(chunks[args.chunk_index - 1])
            chunk_range = (start, start + chunk_len)
            active_units = units[chunk_range[0]:chunk_range[1]]
            chunk_meta = {"index": args.chunk_index, "total_chunks": len(chunks), "unit_count": chunk_len, "chunk_by": args.chunk_by}
            print(
                f"NOTE: chunk {args.chunk_index}/{len(chunks)} — the full document is scanned so "
                f"cross-page detectors stay correct; only findings inside this chunk are printed.",
                file=sys.stderr,
            )

        # Global detectors (cross-page term drift, caption duplicates, numbering gaps,
        # same-page conflicts, cumulative bracket balance) only work on the whole document.
        # Always scan the full unit set, then narrow the *output* to the requested chunk.
        findings = scan_units(
            units, profile=args.profile, mode=eff_mode, with_iec=eff_with_iec, dept=args.dept,
            ssot=ssot, total_pages=total_pages_arg, tables=loaded.get("tables"),
            external_reference=args.external_reference, subject=eff_subject,
        )
        spellcheck_meta: dict[str, object] | None = None
        if args.spellcheck != "off":
            try:
                import spellcheck_layer as sc_mod
            except ImportError:
                sc_mod = None
            if sc_mod is None:
                if args.spellcheck == "auto":
                    spellcheck_meta = {"requested": "auto", "status": "unavailable", "langs": [], "backends": {}, "missing": ["module"]}
                    print("NOTE: spellcheck_layer.py not found; continuing with Layer 1 results.", file=sys.stderr)
                else:
                    print("ERROR: spellcheck_layer.py module not found for Layer 2 spellcheck.", file=sys.stderr)
                    return 2
            else:
                sc_wl = load_zh_typo_rules().get("spellcheck_whitelist", {"zh": [], "en": []})
                sc_units = active_units if chunk_range is not None else units
                sc_findings, spellcheck_meta = sc_mod.run_spellcheck_layer(
                    sc_units, mode=eff_mode, spellcheck_opt=args.spellcheck, whitelist=sc_wl, existing_findings=findings,
                )
                if spellcheck_meta.get("status") == "unavailable":
                    hint = spellcheck_meta.get("install_hint", "")
                    if args.spellcheck == "auto":
                        print(f"NOTE: Layer 2 offline spellcheck unavailable ({spellcheck_meta.get('missing')}); continuing with Layer 1. {hint}", file=sys.stderr)
                    else:
                        print(f"ERROR: Requested Layer 2 spellcheck backend unavailable ({spellcheck_meta.get('missing')}). {hint}", file=sys.stderr)
                        return 2
                else:
                    findings.extend(sc_findings)

        full_clean_findings = strip_internal_fields(findings)
        if chunk_range is not None:
            lo_i, hi_i = chunk_range
            in_chunk = {loc for loc, _ in units[lo_i:hi_i]}
            findings = [f for f in findings if f["location"] in in_chunk]

        extra_items: list[dict] = []
        if args.extra_annotations:
            raw_extra = sys.stdin.read() if args.extra_annotations == "-" else Path(args.extra_annotations).read_text(encoding="utf-8")
            extra_obj = json.loads(raw_extra)
            extra_list = extra_obj["annotations"] if isinstance(extra_obj, dict) else extra_obj
            if not isinstance(extra_list, list):
                raise ValueError("--extra-annotations must be a JSON list or an object with 'annotations'.")
            extra_items = extra_list

        if args.write_pdf:
            inp_pdf = Path(args.source) if args.write_pdf == "__SOURCE__" else Path(args.write_pdf)
            if loaded.get("format") != "pdf" or inp_pdf.suffix.lower() != ".pdf":
                raise ValueError("--write-pdf only supports .pdf inputs.")
            out_pdf = Path(args.output) if args.output else inp_pdf.with_name(f"{inp_pdf.stem}_annotated.pdf")
            if out_pdf.resolve() == inp_pdf.resolve():
                raise ValueError("--output must not overwrite the source PDF.")
            payload = build_annotate_payload(findings, author=args.author, min_severity=args.annotate_severity)
            all_items = payload["annotations"] + extra_items
            all_items.sort(key=lambda x: (int(x["page"]), 0 if str(x.get("match_mode", "all")) == "all" else 1))
            summary = write_annotated_pdf(inp_pdf, all_items, out_pdf, default_author=args.author)
            print(json.dumps(summary, ensure_ascii=False, indent=2))
            return 0

        if args.emit_annotate:
            if loaded.get("format") != "pdf":
                raise ValueError("--emit-annotate only supports .pdf inputs.")
            emit_annotate_payload(findings, args.emit_annotate, author=args.author, min_severity=args.annotate_severity, extra_items=extra_items)
            if args.emit_annotate == "-":
                return 0

        clean_findings = strip_internal_fields(findings)
        report = {
            "source": loaded["source"],
            "format": loaded["format"],
            "doc_type": loaded.get("doc_type", ""),
            "subject": eff_subject,
            "office_engine": loaded["office_engine"],
            "profile": args.profile,
            "with_iec": eff_with_iec,
            "dept": args.dept,
            "mode": eff_mode,
            "ssot_source": ssot_source,
            "ssot_path": ssot_path,
            "rules_path": str(CATALOG_RULES_PATH),
            "total_units": loaded["total"],
            "scanned_units": loaded["scanned"],
            "low_text_pages": loaded["low_text_pages"],
            "finding_count": len(clean_findings),
            "high_count": sum(1 for f in clean_findings if f["severity"] == "HIGH"),
            "medium_count": sum(1 for f in clean_findings if f["severity"] != "HIGH"),
            "findings": clean_findings,
        }
        if chunk_meta:
            report["chunk"] = chunk_meta
            report["units"] = [{"location": loc, "text": txt} for loc, txt in active_units]
        if spellcheck_meta is not None:
            report["spellcheck"] = spellcheck_meta
        semantic_pack = (
            build_semantic_pack(
                units,
                full_clean_findings,
                chunk_size=args.chunk_size if args.chunk_size > 0 else 60,
                doc_format=str(loaded.get("format", "")),
            )
            if args.semantic_pack
            else None
        )
        if semantic_pack is not None:
            report["semantic_pack"] = semantic_pack

        if args.json:
            print(json.dumps(report, ensure_ascii=False, indent=2))
        elif args.report_md:
            print(format_report_md(loaded, clean_findings, args.profile, eff_with_iec, ssot_source=ssot_source, subject=eff_subject))
            if semantic_pack is not None:
                print(format_semantic_pack_md(semantic_pack))
        else:
            sc_tag = f" | spellcheck={spellcheck_meta['status']}" if spellcheck_meta is not None else ""
            print(f"[{args.profile}{'+IEC' if eff_with_iec else ''}] Scanned {report['scanned_units']}/{report['total_units']} containers, {len(units)} text units | doc_type={report['doc_type']} | subject={eff_subject} | office={report['office_engine']} | ssot={ssot_source} | low_text_pages={report['low_text_pages']} | findings={report['finding_count']} (HIGH={report['high_count']}, MEDIUM={report['medium_count']}){sc_tag}")
        if chunk_meta and not (args.json or args.report_md):
            print(f"--- Chunk {chunk_meta['index']}/{chunk_meta['total_chunks']} ({chunk_meta['unit_count']} units) ---")
            print("--- Findings ---")
        if not (args.json or args.report_md):
            for f in clean_findings:
                print(f"[{f['location']}] ({f['severity']}/{f['category']}) '{f['match']}' -> {f['fix']}")
            if semantic_pack is not None:
                print(format_semantic_pack_md(semantic_pack))
        if audit_blind:
            if _low:
                why = (
                    f"{len(_low)} of {loaded['total']} page(s) carry no extractable text "
                    f"(image-only or vector art); those pages were never audited"
                )
            else:
                why = (
                    f"the {loaded.get('format', 'file')} yielded no extractable text at all — "
                    f"the content is likely image-only, or the file is empty"
                )
            print(
                f"BLIND PASS: {why}. findings=0 does NOT mean clean — inspect the source. "
                f"Convert to a text-bearing format or review the pages visually before signing off.",
                file=sys.stderr,
            )
            return 2
        return 0 if args.exit_zero else (1 if clean_findings else 0)
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
