"""Generate a Unicode-heavy sample report PDF and verify glyphs and citations."""
from __future__ import annotations

import io
import sys
import tempfile
from pathlib import Path

from pypdf import PdfReader

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))

from app.config import settings
from app.models import BrandingConfig, DocumentFormat, ReportDocumentModel, ReportSectionBlock
from app.services.export_service import (
    _render_pdf_via_chromium_cli,
    _render_pdf_via_reportlab,
)
from app.services.html_renderer import render_report_html


SAMPLE = (
    "The hands-on two-day workshop used a team-based, document-based workflow "
    "with free-registration for faculty. Students practised edge inference "
    "and compared a tide gauge with the harbour log.\n\n"
    "Quotes: “smart quotes” and ‘apostrophes’; dashes: en–dash and em—dash.\n\n"
    "Citation check references the brief [1] and the attendance sheet [2].\n\n"
    "| Role | Count |\n| --- | --- |\n| Present | 21 |\n| Absent | 3 |\n"
)


def build_model() -> ReportDocumentModel:
    return ReportDocumentModel(
        title="Hands-on Seminar on Harbour Sensors",
        subtitle="Workshop Report · Department of Electronics",
        category="seminar",
        branding=BrandingConfig(
            institution_name="Harbour Institute of Technology",
            header_text="Department of Electronics · Official Institutional Event Report",
            footer_text="Confidential institutional record",
            primary_color="#1E3A5F",
            accent_color="#2B6CB0",
            font_family="Georgia",
            signature_left_label="Coordinator",
            signature_left_name="Dr. Meera Das",
            signature_right_label="HoD",
            signature_right_name="Prof. Anand Rao",
        ),
        document_format=DocumentFormat(
            page_size="A4",
            orientation="portrait",
            font_family="Georgia",
            font_size_pt=12,
            title_size_pt=20,
            heading1_size_pt=14,
            heading2_size_pt=12,
            line_spacing=1.35,
            space_after_pt=8,
            body_align="justify",
            title_align="center",
            text_color="#1e293b",
            accent_color="#1E3A5F",
            margin_top_in=0.9,
            margin_bottom_in=0.9,
            margin_left_in=1.0,
            margin_right_in=1.0,
            show_page_numbers=True,
        ),
        metadata_table=[
            {"field": "Date", "value": "18 April 2026"},
            {"field": "Venue", "value": "Harbour Hall"},
            {"field": "Mode", "value": "Offline"},
        ],
        sections=[
            ReportSectionBlock(
                id="overview",
                title="1. Executive Summary",
                content=SAMPLE,
                evidence_refs=[],
            ),
            ReportSectionBlock(
                id="result",
                title="2. Result",
                content=(
                    "Attendance was recorded as 21 of 24 present (87.5%). "
                    "Feedback remained positive for the hands-on demonstration [1]."
                ),
                table_data={"headers": ["Metric", "Value"], "rows": [["Present", "21"], ["Absent", "3"]]},
            ),
        ],
        sources_appendix=[
            {"filename": "harbour_brief.txt", "category": "brief", "pages": "1"},
            {"filename": "attendance.csv", "category": "attendance", "pages": "1"},
        ],
        mock_banner="MOCK OUTPUT – NOT AI GENERATED",
    )


def extract_text(path: Path) -> str:
    reader = PdfReader(str(path))
    return "\n".join((page.extract_text() or "") for page in reader.pages)


def _normalize_extracted(text: str) -> str:
    """Collapse soft line wraps at hyphens so compound words stay searchable."""
    return text.replace("-\n", "-").replace("\r\n", "\n")


def check_text(label: str, text: str) -> dict:
    text = _normalize_extracted(text)
    needles = [
        "hands-on",
        "two-day",
        "team-based",
        "document-based",
        "free-registration",
        "[1]",
        "[2]",
        "Harbour",
        "Present",
    ]
    found = {n: n in text for n in needles}
    # Replacement character / private-use boxes often show as � or empty gaps;
    # black squares in PDF usually become missing/odd glyphs when extracted.
    has_replacement = "\ufffd" in text or "□" in text or "■" in text
    return {
        "label": label,
        "chars": len(text),
        "pages_nonempty": bool(text.strip()),
        "found": found,
        "has_box_or_replacement": has_replacement,
        "all_needles": all(found.values()),
    }


def main() -> int:
    out = ROOT / "test-results" / "pdf-probe"
    out.mkdir(parents=True, exist_ok=True)
    settings.exports_dir.mkdir(parents=True, exist_ok=True)

    model = build_model()
    html = render_report_html(model, embed_base64=True, report_status="draft")
    (out / "preview.html").write_text(html, encoding="utf-8")
    print("html_bytes", len(html), "font_face", "@font-face" in html, "cite_ref", "cite-ref" in html)

    rl_path = out / "reportlab-unicode.pdf"
    _render_pdf_via_reportlab(model, rl_path, report_status="draft")
    rl_text = extract_text(rl_path)
    (out / "reportlab-unicode.txt").write_text(rl_text, encoding="utf-8")
    rl_check = check_text("reportlab", rl_text)
    print(rl_check)

    edge_path = out / "chromium-unicode.pdf"
    edge_ok = _render_pdf_via_chromium_cli(html, edge_path, model=model)
    edge_check = None
    if edge_ok:
        edge_text = extract_text(edge_path)
        (out / "chromium-unicode.txt").write_text(edge_text, encoding="utf-8")
        edge_check = check_text("chromium", edge_text)
        print(edge_check)
    else:
        print({"label": "chromium", "ok": False, "note": "Edge/Chromium PDF path unavailable"})

    ok = rl_check["all_needles"] and not rl_check["has_box_or_replacement"]
    if edge_check is not None:
        ok = ok and edge_check["all_needles"] and not edge_check["has_box_or_replacement"]
    print("PASS" if ok else "FAIL")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
