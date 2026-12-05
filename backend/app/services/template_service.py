import json
import uuid
from typing import Any

from ..db import db_session, parse_json_col, row_to_dict, utcnow_iso


BUILTIN_TEMPLATES = [
    {
        "name": "Institutional Academic Standard",
        "slug": "institutional-academic",
        "description": "Comprehensive NAAC/NBA-aligned documentation format with formal objectives, speaker profile, schedule, attendance analytics, feedback sentiment, and photographic appendix.",
        "categories": ["workshop", "seminar", "institutional_event"],
        "writing_style": "academic",
        "default_length": "standard",
        "sections": [
            {"id": "overview", "title": "1. Executive Summary & Event Overview", "query": "event overview date venue coordinator objective institution"},
            {"id": "objectives", "title": "2. Event Objectives & Scope", "query": "objectives learning outcomes aim target audience"},
            {"id": "speakers", "title": "3. Speaker & Resource Person Profile", "query": "speaker resource person trainer chief guest biography keynote"},
            {"id": "schedule", "title": "4. Event Schedule & Session-wise Activities", "query": "schedule agenda timeline session activities inauguration"},
            {"id": "attendance", "title": "5. Participant Statistics & Attendance Analysis", "query": "attendance participants registered attended absent rate"},
            {"id": "feedback", "title": "6. Participant Feedback & Sentiment Evaluation", "query": "feedback survey rating satisfaction comments sentiment themes"},
            {"id": "outcomes", "title": "7. Learning Outcomes", "query": "learning outcomes skills practiced deliverables"},
            {"id": "conclusion", "title": "8. Conclusion & Institutional Recommendations", "query": "conclusion outcome recommendations follow up"},
        ],
        "branding_defaults": {"primary_color": "#1E3A5F", "accent_color": "#2B6CB0", "font_family": "Georgia"},
    },
    {
        "name": "Technical Workshop & Lab Dossier",
        "slug": "technical-workshop",
        "description": "Hands-on technical report highlighting curriculum modules, lab prerequisites, tool stack, completion metrics, and participant feedback.",
        "categories": ["workshop", "project"],
        "writing_style": "technical",
        "default_length": "standard",
        "sections": [
            {"id": "overview", "title": "1. Technical Workshop Summary", "query": "workshop overview venue date lab coordinator"},
            {"id": "objectives", "title": "2. Technical Scope & Skill Objectives", "query": "objectives technical stack prerequisites tools"},
            {"id": "speakers", "title": "3. Trainers & Technical Mentors", "query": "trainer instructor speaker resource person profile"},
            {"id": "schedule", "title": "4. Hands-on Modules & Session Activities", "query": "session lab module timeline schedule exercises"},
            {"id": "attendance", "title": "5. Cohort Participation & Completion Metrics", "query": "attendance participants registered attended rate"},
            {"id": "feedback", "title": "6. Lab Feedback & Sentiment Outcomes", "query": "feedback rating comments suggestions themes"},
            {"id": "outcomes", "title": "7. Practical Learning Outcomes", "query": "outcome practiced chatbot deliverables"},
            {"id": "conclusion", "title": "8. Key Takeaways & Next Steps", "query": "conclusion deliverables follow up"},
        ],
        "branding_defaults": {"primary_color": "#0F4C5C", "accent_color": "#2A9D8F", "font_family": "Calibri"},
    },
    {
        "name": "Internship & Capstone Project Report",
        "slug": "internship-capstone",
        "description": "Structured dossier tailored for industrial internships, academic capstone reviews, and student project evaluations.",
        "categories": ["internship", "project"],
        "writing_style": "technical",
        "default_length": "detailed",
        "sections": [
            {"id": "overview", "title": "1. Project / Internship Identification & Context", "query": "internship project organization duration mentor"},
            {"id": "objectives", "title": "2. Problem Statement & Deliverables", "query": "objectives problem statement scope deliverables"},
            {"id": "speakers", "title": "3. Mentorship & Evaluation Panel", "query": "mentor guide supervisor evaluator"},
            {"id": "schedule", "title": "4. Milestone Timeline & Work Executed", "query": "milestones schedule tasks implementation phases"},
            {"id": "feedback", "title": "5. Evaluation Observations & Outcomes", "query": "evaluation outcomes performance feedback"},
            {"id": "conclusion", "title": "6. Summary & Future Enhancement Scope", "query": "conclusion future work summary"},
        ],
        "branding_defaults": {"primary_color": "#2D3748", "accent_color": "#4A5568", "font_family": "Times New Roman"},
    },
    {
        "name": "Executive Impact Brief",
        "slug": "executive-brief",
        "description": "Concise, high-clarity summary crafted for management, accreditation boards, newsletters, and leadership sign-off.",
        "categories": ["seminar", "institutional_event", "workshop", "internship", "project"],
        "writing_style": "executive",
        "default_length": "concise",
        "sections": [
            {"id": "overview", "title": "1. Executive Summary", "query": "overview date venue organizer objective highlights"},
            {"id": "attendance", "title": "2. Key Participation & Engagement Metrics", "query": "attendance participants count turnout"},
            {"id": "feedback", "title": "3. Outcomes & Stakeholder Sentiment", "query": "feedback rating sentiment outcomes"},
            {"id": "conclusion", "title": "4. Strategic Takeaways", "query": "conclusion recommendations impact"},
        ],
        "branding_defaults": {"primary_color": "#1A365D", "accent_color": "#3182CE", "font_family": "Helvetica"},
    },
]


def seed_builtin_templates() -> None:
    now = utcnow_iso()
    with db_session() as conn:
        for tpl in BUILTIN_TEMPLATES:
            existing = conn.execute("SELECT id FROM templates WHERE slug = ?", (tpl["slug"],)).fetchone()
            if not existing:
                conn.execute(
                    """
                    INSERT INTO templates (id, name, slug, description, categories_json, writing_style, default_length, sections_json, branding_defaults_json, is_builtin, created_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 1, ?)
                    """,
                    (
                        str(uuid.uuid4()),
                        tpl["name"],
                        tpl["slug"],
                        tpl["description"],
                        json.dumps(tpl["categories"]),
                        tpl["writing_style"],
                        tpl["default_length"],
                        json.dumps(tpl["sections"]),
                        json.dumps(tpl["branding_defaults"]),
                        now,
                    ),
                )
            else:
                conn.execute(
                    "UPDATE templates SET description = ?, sections_json = ?, branding_defaults_json = ? WHERE slug = ? AND is_builtin = 1",
                    (tpl["description"], json.dumps(tpl["sections"]), json.dumps(tpl["branding_defaults"]), tpl["slug"]),
                )


def list_templates() -> list[dict[str, Any]]:
    with db_session() as conn:
        rows = conn.execute("SELECT * FROM templates ORDER BY is_builtin DESC, created_at ASC").fetchall()
    result = []
    for r in rows:
        d = dict(r)
        d["categories"] = parse_json_col(d.pop("categories_json"), [])
        d["sections"] = parse_json_col(d.pop("sections_json"), [])
        d["branding_defaults"] = parse_json_col(d.pop("branding_defaults_json"), {})
        result.append(d)
    return result


def recommend_templates_for_event(event_id: str) -> list[dict[str, Any]]:
    """Smart Template Studio scoring algorithm based on category, uploaded doc types, and analytics availability."""
    templates = list_templates()
    with db_session() as conn:
        event = row_to_dict(conn.execute("SELECT * FROM events WHERE id = ?", (event_id,)).fetchone())
        docs = [
            dict(r)
            for r in conn.execute("SELECT doc_category FROM documents WHERE event_id = ? AND is_duplicate = 0", (event_id,)).fetchall()
        ]

    if not event:
        return templates

    category = event.get("category", "workshop")
    analytics = parse_json_col(event.get("analytics_json"), {})
    doc_cats = {d["doc_category"] for d in docs}
    has_data = bool(analytics.get("attendance") or analytics.get("feedback"))

    scored: list[dict[str, Any]] = []
    for tpl in templates:
        score = 30
        reasons: list[str] = []

        if category in tpl["categories"]:
            idx = tpl["categories"].index(category)
            bonus = 40 if idx == 0 else 28
            score += bonus
            reasons.append(f"Designed for {category.replace('_', ' ')} reporting")

        sec_ids = {s["id"] for s in tpl["sections"]}
        matched_evidence: list[str] = []
        if analytics.get("attendance") and "attendance" in sec_ids:
            score += 10
            matched_evidence.append("Attendance Analytics")
        if analytics.get("feedback") and "feedback" in sec_ids:
            score += 10
            matched_evidence.append("Feedback Sentiment")
        if (analytics.get("timeline") or "schedule" in doc_cats) and "schedule" in sec_ids:
            score += 8
            matched_evidence.append("Schedule Timeline")
        if "brochure_brief" in doc_cats:
            score += 4
            matched_evidence.append("Event Brief")

        if matched_evidence:
            reasons.append("Covers available evidence: " + ", ".join(matched_evidence))

        if len(docs) <= 2 and tpl["default_length"] == "concise":
            score += 10
            reasons.append("Concise format fits lightweight source evidence")

        tpl_copy = dict(tpl)
        tpl_copy["recommendation_score"] = min(99, score)
        tpl_copy["recommendation_reasons"] = reasons or ["General-purpose institutional structure"]
        tpl_copy["matched_evidence"] = matched_evidence
        scored.append(tpl_copy)

    scored.sort(key=lambda x: x["recommendation_score"], reverse=True)
    return scored
