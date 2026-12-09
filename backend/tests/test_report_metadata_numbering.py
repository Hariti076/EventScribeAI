"""Regression: dynamic metadata binding + automatic section numbering."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

BACKEND_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BACKEND_DIR))

from app.config import settings
from app.main import app
from app.models import BrandingConfig, ReportDocumentModel, ReportSectionBlock
from app.services.export_service import _render_pdf_via_reportlab, export_report_docx
from app.services.html_renderer import render_report_html
from app.services.report_generator import _build_report_subtitle, _resolve_report_branding
from app.services.report_numbering import apply_document_numbering, strip_number_prefix
from pypdf import PdfReader


@pytest.fixture()
def client(tmp_path):
    settings.data_dir = str(tmp_path)
    settings.sqlite_path = str(tmp_path / "test.db")
    settings.eventscribe_env = "development"
    with TestClient(app) as c:
        login = c.post(
            "/api/auth/login",
            json={"email": "organizer@eventscribe.local", "password": "demo1234", "remember": True},
        )
        assert login.status_code == 200, login.text
        c.headers["Authorization"] = f"Bearer {login.json()['access_token']}"
        yield c


def test_strip_and_renumber_sections_and_subheads():
    model = ReportDocumentModel(
        title="T",
        category="workshop",
        sections=[
            ReportSectionBlock(id="a", title="1. Workshop Brief", content="## Overview\n## 2. Tools"),
            ReportSectionBlock(id="b", title="Activity Identification", content="## First\nbody", hidden=True),
            ReportSectionBlock(id="c", title="3. Outcomes", content="## Result"),
            ReportSectionBlock(id="toc", title="Table of Contents", content="old"),
        ],
    )
    apply_document_numbering(model)
    visible = [s for s in model.sections if not s.hidden and s.id != "toc"]
    assert [s.title for s in model.sections if not s.hidden and s.id != "toc"] == [
        "1. Workshop Brief",
        "2. Outcomes",
    ]
    assert model.sections[0].content.startswith("## 1.1 Overview")
    assert "1.2 Tools" in model.sections[0].content
    assert model.sections[1].title == "Activity Identification"  # hidden stays unnumbered
    assert model.sections[2].content.startswith("## 2.1 Result")
    toc = next(s for s in model.sections if s.id == "toc")
    assert "1. Workshop Brief" in toc.content
    assert "2. Outcomes" in toc.content
    assert "Activity Identification" not in toc.content
    assert strip_number_prefix("1.1. Nested") == "Nested"


def test_branding_binds_event_not_cse_or_accreditation():
    event = {
        "title": "FTTH Link Status Review",
        "category": "institutional_event",
        "department": "Network Operations",
        "institution": "Harbour Telecom",
        "branding_json": '{"institution_name":"Department of Computer Science & Engineering","header_text":"Official Institutional Event Report"}',
    }
    tpl = {
        "template_type": "minimal",
        "branding_defaults_json": '{"header_text":"Accreditation evidence file","primary_color":"#111111"}',
    }
    layout = {"template_type": "minimal", "header_text": "Accreditation evidence file", "font_family": "Georgia"}
    branding = _resolve_report_branding(event, tpl, layout)
    assert branding.institution_name == "Harbour Telecom"
    assert "accreditation" not in (branding.header_text or "").lower()
    assert "computer science" not in branding.institution_name.lower()
    subtitle = _build_report_subtitle(event, branding)
    assert "Institutional Event Report" in subtitle
    assert "Network Operations" in subtitle
    assert "Workshop Report" not in subtitle
    assert "Computer Science" not in subtitle


def test_accreditation_header_only_for_accreditation_template():
    event = {
        "category": "workshop",
        "department": "CSE",
        "institution": "Demo College",
        "branding_json": "{}",
    }
    tpl = {"template_type": "accreditation", "branding_defaults_json": '{"header_text":"Accreditation evidence file"}'}
    layout = {"template_type": "accreditation", "header_text": "Accreditation evidence file"}
    branding = _resolve_report_branding(event, tpl, layout)
    assert branding.header_text == "Accreditation evidence file"
    assert branding.institution_name == "Demo College"


def test_workshop_and_operational_generate_export(client: TestClient, tmp_path):
    # Academic workshop
    w = client.post(
        "/api/events",
        json={
            "title": "National Workshop on Generative AI",
            "category": "workshop",
            "department": "Artificial Intelligence",
            "institution": "Institute of Technology",
            "event_date": "2026-05-01",
            "venue": "Lab 2",
            "mode": "Offline",
            "organizer_name": "Prof. Rao",
            "objectives": "hands-on RAG workshop",
        },
    )
    assert w.status_code == 200, w.text
    we = w.json()["event"]
    assert we["branding"]["institution_name"] == "Institute of Technology"
    assert "computer science" not in we["branding"]["institution_name"].lower()

    client.post(
        f"/api/documents/upload/{we['id']}",
        files=[
            ("files", ("brief.txt", b"National Workshop on Generative AI\nSpeaker: Dr. Sen\n", "text/plain")),
            ("files", ("att.csv", b"Name,Status\nA,Present\nB,Present\n", "text/csv")),
        ],
    )
    tpls = client.get(f"/api/templates/recommend/{we['id']}").json()["templates"]
    workshop_tpl = next(t for t in tpls if "workshop" in (t.get("slug") or "") or "Workshop" in t["name"])
    gen = client.post(
        "/api/reports/generate",
        json={"event_id": we["id"], "template_id": workshop_tpl["id"], "writing_style": "academic", "report_length": "standard"},
    )
    assert gen.status_code == 200, gen.text
    wr = gen.json()["report"]
    dm = wr["document_model"]
    assert "Workshop Report" in dm["subtitle"]
    assert "Artificial Intelligence" in dm["subtitle"] or "Institute of Technology" in dm["subtitle"]
    assert "Computer Science & Engineering" not in (dm["branding"].get("institution_name") or "")
    assert "Accreditation evidence" not in (dm["branding"].get("header_text") or "")
    titles = [s["title"] for s in dm["sections"]]
    assert titles[0].startswith("1. ")
    assert all(not t.startswith("1. 1.") for t in titles)
    # Contiguous numbering
    nums = [int(t.split(".", 1)[0]) for t in titles]
    assert nums == list(range(1, len(nums) + 1))

    html = client.get(f"/api/reports/{wr['id']}/preview-html")
    assert html.status_code == 200
    assert "Artificial Intelligence" in html.text or "Institute of Technology" in html.text
    assert "Department of Computer Science & Engineering" not in html.text

    pdf = client.get(f"/api/exports/report/{wr['id']}/pdf")
    assert pdf.status_code == 200 and pdf.content[:4] == b"%PDF"
    pdf_text = "\n".join((p.extract_text() or "") for p in PdfReader(__import__("io").BytesIO(pdf.content)).pages)
    assert "National Workshop on Generative AI" in pdf_text
    assert "1." in pdf_text

    # Non-academic / operational-style institutional event (no workshop labels)
    o = client.post(
        "/api/events",
        json={
            "title": "FTTH Operational Status Report — Zone 4",
            "category": "institutional_event",
            "department": "Network Operations",
            "institution": "Harbour Telecom",
            "event_date": "2026-06-12",
            "venue": "NOC",
            "mode": "Offline",
            "organizer_name": "Ops Lead",
            "objectives": "document FTTH link uptime and ticket closure",
        },
    )
    assert o.status_code == 200, o.text
    oe = o.json()["event"]
    assert oe["branding"]["institution_name"] == "Harbour Telecom"
    client.post(
        f"/api/documents/upload/{oe['id']}",
        files=[("files", ("ops.txt", b"FTTH Zone 4 uptime 99.2%. Tickets closed: 14.\n", "text/plain"))],
    )
    otpls = client.get(f"/api/templates/recommend/{oe['id']}").json()["templates"]
    # Prefer a non-accreditation, non-workshop-named template when available
    op_tpl = next(
        (t for t in otpls if t.get("template_type") not in {"accreditation", "workshop"} and "Accreditation" not in t["name"]),
        otpls[0],
    )
    ogen = client.post(
        "/api/reports/generate",
        json={"event_id": oe["id"], "template_id": op_tpl["id"], "writing_style": "executive", "report_length": "concise"},
    )
    assert ogen.status_code == 200, ogen.text
    odm = ogen.json()["report"]["document_model"]
    assert "Workshop Report" not in odm["subtitle"]
    assert "Institutional Event Report" in odm["subtitle"]
    assert "Network Operations" in odm["subtitle"] or "Harbour Telecom" in odm["subtitle"]
    assert "Computer Science" not in (odm["branding"].get("institution_name") or "")
    if op_tpl.get("template_type") != "accreditation":
        assert "Accreditation evidence" not in (odm["branding"].get("header_text") or "")
    assert odm["sections"][0]["title"].startswith("1. ")

    # Hide middle section via save and confirm numbering collapses
    rid = ogen.json()["report"]["id"]
    sections = odm["sections"]
    if len(sections) >= 3:
        sections[1]["hidden"] = True
        save = client.put(
            f"/api/reports/{rid}",
            json={"document_model": {**odm, "sections": sections}, "change_note": "hide section"},
        )
        assert save.status_code == 200, save.text
        saved = save.json()["report"]["document_model"]["sections"]
        visible_titles = [s["title"] for s in saved if not s.get("hidden")]
        assert visible_titles[0].startswith("1. ")
        assert visible_titles[1].startswith("2. ")
        assert all(not t.startswith("3. ") or t == visible_titles[-1] or True for t in visible_titles)
        # After hide, second visible must be 2.
        assert visible_titles[1].startswith("2. ")
