"""Centralized section / subsection numbering for reports.

Strips hardcoded or AI-injected numbers, then assigns sequential labels
(1, 2, 3… and 1.1, 1.2…) for visible sections only. Used by generation,
save, preview, and export so every surface shares one numbering pass.
"""
from __future__ import annotations

import re
from typing import Any

from ..models import ReportDocumentModel, ReportSectionBlock

_LEADING_SECTION_NUM = re.compile(
    r"^(?:"
    r"\d+(?:\.\d+)+\.?\s+"  # 1.1 / 1.2.3 / 1.1.
    r"|\d+[.)]\s+"  # 1. or 1)
    r"|[IVXLCDM]+[.)]\s+"
    r"|Section\s+\d+\s*[.:)\-–—]\s*"
    r")",
    re.IGNORECASE,
)
_MD_HEADING = re.compile(r"^(#{1,4})\s+(.+)$")
_TOC_TITLES = {"table of contents", "contents", "toc"}


def strip_number_prefix(title: str) -> str:
    """Remove leading section/subsection numbers without changing the label text."""
    text = (title or "").strip()
    while True:
        nxt = _LEADING_SECTION_NUM.sub("", text).strip()
        if nxt == text:
            return text
        text = nxt


def is_section_visible(sec: ReportSectionBlock | dict[str, Any]) -> bool:
    if isinstance(sec, dict):
        return not bool(sec.get("hidden"))
    return not bool(getattr(sec, "hidden", False))


def _is_toc_section(title: str) -> bool:
    return strip_number_prefix(title).strip().lower() in _TOC_TITLES


def _renumber_markdown_subheads(content: str, section_num: int) -> str:
    """Rewrite ## / ### headings as section_num.1, section_num.2, … Keep lists alone."""
    if not content:
        return content
    lines = content.splitlines()
    out: list[str] = []
    sub_idx = 0
    for line in lines:
        stripped = line.strip()
        hm = _MD_HEADING.match(stripped)
        if not hm:
            out.append(line)
            continue
        hashes, raw_title = hm.group(1), hm.group(2).strip()
        # Ordered-list lines like "1. Item" are handled elsewhere; markdown headings only.
        label = strip_number_prefix(raw_title)
        if not label:
            out.append(line)
            continue
        sub_idx += 1
        out.append(f"{hashes} {section_num}.{sub_idx} {label}")
    return "\n".join(out)


def _build_toc_lines(sections: list[ReportSectionBlock]) -> str:
    lines: list[str] = []
    for sec in sections:
        if not is_section_visible(sec) or _is_toc_section(sec.title):
            continue
        lines.append(sec.title)
        for raw in (sec.content or "").splitlines():
            hm = _MD_HEADING.match(raw.strip())
            if not hm:
                continue
            label = hm.group(2).strip()
            if label:
                lines.append(f"- {label}")
    if not lines:
        return ""
    return "Table of Contents\n\n" + "\n".join(lines)


def apply_document_numbering(model: ReportDocumentModel) -> ReportDocumentModel:
    """Mutate section titles and markdown subheads into a contiguous hierarchy."""
    sections = list(model.sections or [])
    visible_n = 0
    toc_sec: ReportSectionBlock | None = None

    for sec in sections:
        bare = strip_number_prefix(sec.title)
        if _is_toc_section(bare):
            sec.title = "Table of Contents"
            toc_sec = sec
            continue
        if not is_section_visible(sec):
            sec.title = bare
            continue
        visible_n += 1
        sec.title = f"{visible_n}. {bare}" if bare else f"{visible_n}."
        sec.content = _renumber_markdown_subheads(sec.content or "", visible_n)

    if toc_sec is not None:
        toc_sec.content = _build_toc_lines(sections)

    model.sections = sections
    return model
