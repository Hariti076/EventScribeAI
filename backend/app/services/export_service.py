import html as html_lib
import io
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import zipfile
from typing import Any

from docx import Document as DocxDocument
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor
from PIL import Image as PILImage
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.pdfgen import canvas
from reportlab.platypus import Image as RLImage, KeepTogether, PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from ..config import settings
from ..db import db_session, parse_json_col, row_to_dict
from ..models import ReportDocumentModel
from .html_renderer import render_report_html
from .report_formatter import (
    build_source_reference_index,
    clean_report_text,
    parse_markdown_blocks,
    sanitize_missing_placeholders,
    tokenize_inline_markdown,
)


def _hex_to_rgb(hex_color: str) -> tuple[int, int, int]:
    h = hex_color.lstrip("#")
    if len(h) != 6:
        return (30, 58, 95)
    return tuple(int(h[i : i + 2], 16) for i in (0, 2, 4))  # type: ignore[return-value]


def _resolve_asset_path(rel_path: str | None) -> Path | None:
    if not rel_path:
        return None
    candidate = settings.data_path / rel_path
    return candidate if candidate.exists() else None


def _set_cell_shading(cell, hex_color: str) -> None:
    shading = OxmlElement("w:shd")
    shading.set(qn("w:val"), "clear")
    shading.set(qn("w:color"), "auto")
    shading.set(qn("w:fill"), hex_color.lstrip("#"))
    cell._tc.get_or_add_tcPr().append(shading)


def _add_formatted_runs(paragraph, text: str) -> None:
    for kind, segment in tokenize_inline_markdown(text):
        run = paragraph.add_run(segment)
        if kind == "bold":
            run.bold = True
        elif kind == "italic":
            run.italic = True
        elif kind == "code":
            run.font.name = "Consolas"


def _scaled_rl_image(img_path: Path, max_w_inch: float = 5.8, max_h_inch: float = 3.2) -> RLImage:
    with PILImage.open(img_path) as im:
        w, h = im.size
    ratio = w / max(1, h)
    target_w = max_w_inch
    target_h = target_w / ratio
    if target_h > max_h_inch:
        target_h = max_h_inch
        target_w = target_h * ratio
    return RLImage(str(img_path), width=target_w * inch, height=target_h * inch)


def _inline_md_to_rl_xml(text: str) -> str:
    esc = html_lib.escape(text)
    esc = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", esc)
    esc = re.sub(r"(?<!\*)\*(?!\*)(.+?)(?<!\*)\*(?!\*)", r"<i>\1</i>", esc)
    return esc


def export_report_docx(report_id: str, include_audit_appendix: bool = False) -> Path:
    with db_session() as conn:
        rep = row_to_dict(conn.execute("SELECT * FROM reports WHERE id = ?", (report_id,)).fetchone())
    if not rep:
        raise ValueError("Report not found")

    model = ReportDocumentModel(**parse_json_col(rep["document_model_json"], {}))
    report_status = rep.get("status", "draft")
    is_final = report_status == "final"
    ref_index, name_to_num = build_source_reference_index(model)

    doc = DocxDocument()
    primary_hex = (model.branding.primary_color or "#1E3A5F").lstrip("#")
    r, g, b = _hex_to_rgb(primary_hex)
    primary_rgb = RGBColor(r, g, b)

    section = doc.sections[0]
    section.page_width = Inches(8.27)
    section.page_height = Inches(11.69)
    section.top_margin = Inches(0.85)
    section.bottom_margin = Inches(0.85)
    section.left_margin = Inches(0.75)
    section.right_margin = Inches(0.75)

    header_p = section.header.paragraphs[0]
    header_p.text = f"{model.branding.institution_name}  |  {model.branding.header_text}"
    header_p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    if header_p.runs:
        header_p.runs[0].font.size = Pt(8.5)
        header_p.runs[0].font.color.rgb = RGBColor(100, 116, 139)

    footer_p = section.footer.paragraphs[0]
    footer_p.text = model.branding.footer_text
    footer_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    if footer_p.runs:
        footer_p.runs[0].font.size = Pt(8.5)
        footer_p.runs[0].font.color.rgb = RGBColor(100, 116, 139)

    # Cover Page
    inst_p = doc.add_paragraph()
    inst_run = inst_p.add_run(model.branding.institution_name.upper())
    inst_run.bold = True
    inst_run.font.size = Pt(11)
    inst_run.font.color.rgb = primary_rgb

    if model.mock_banner:
        warn = doc.add_paragraph()
        run = warn.add_run(f"NOTICE: {model.mock_banner}")
        run.bold = True
        run.font.color.rgb = RGBColor(180, 83, 9)
        run.font.size = Pt(9.5)
    elif not is_final:
        dr = doc.add_paragraph()
        run = dr.add_run("DRAFT REPORT — Pending final coordinator approval.")
        run.bold = True
        run.font.color.rgb = RGBColor(71, 85, 105)
        run.font.size = Pt(9)

    title_p = doc.add_paragraph()
    title_run = title_p.add_run(model.title)
    title_run.bold = True
    title_run.font.size = Pt(22)
    title_run.font.color.rgb = primary_rgb

    sub_p = doc.add_paragraph(model.subtitle)
    sub_p.runs[0].font.size = Pt(11)
    sub_p.runs[0].font.color.rgb = RGBColor(74, 85, 104)

    clean_meta = [
        item for item in model.metadata_table
        if "[not provided" not in str(item.get("value", "")).lower()
    ]
    if clean_meta:
        h_meta = doc.add_heading("Verified Event Metadata", level=2)
        if h_meta.runs:
            h_meta.runs[0].font.color.rgb = primary_rgb
        tbl = doc.add_table(rows=1, cols=2)
        tbl.style = "Table Grid"
        hdr = tbl.rows[0].cells
        hdr[0].text = "Metadata Field"
        hdr[1].text = "Verified Value"
        for cell in hdr:
            _set_cell_shading(cell, primary_hex)
            for run in cell.paragraphs[0].runs:
                run.bold = True
                run.font.color.rgb = RGBColor(255, 255, 255)
        for item in clean_meta:
            row = tbl.add_row().cells
            row[0].text = item.get("field", "")
            row[1].text = sanitize_missing_placeholders(item.get("value", ""), is_final=True)

    doc.add_page_break()

    # Body Sections with clean Markdown rendering & numbered citations
    for sec in model.sections:
        h = doc.add_heading(sec.title, level=2)
        if h.runs:
            h.runs[0].font.color.rgb = primary_rgb

        cleaned = clean_report_text(sec.content, name_to_num, is_final=is_final)
        for blk in parse_markdown_blocks(cleaned):
            btype = blk["type"]
            if btype == "heading":
                sub_h = doc.add_heading(blk["text"], level=3)
                if sub_h.runs:
                    sub_h.runs[0].font.color.rgb = primary_rgb
            elif btype == "ul":
                for item in blk["items"]:
                    lp = doc.add_paragraph(style="List Bullet")
                    _add_formatted_runs(lp, item)
            elif btype == "ol":
                for item in blk["items"]:
                    lp = doc.add_paragraph(style="List Number")
                    _add_formatted_runs(lp, item)
            elif btype == "table":
                t = doc.add_table(rows=1, cols=len(blk["headers"]))
                t.style = "Table Grid"
                for i, col_name in enumerate(blk["headers"]):
                    c = t.rows[0].cells[i]
                    c.text = str(col_name)
                    _set_cell_shading(c, primary_hex)
                    for run in c.paragraphs[0].runs:
                        run.bold = True
                        run.font.color.rgb = RGBColor(255, 255, 255)
                for row_vals in blk["rows"]:
                    rc = t.add_row().cells
                    for i, val in enumerate(row_vals[: len(blk["headers"])]):
                        rc[i].text = str(val)
                doc.add_paragraph()
            else:
                p = doc.add_paragraph()
                p.paragraph_format.space_after = Pt(6)
                p.paragraph_format.line_spacing = 1.25
                _add_formatted_runs(p, blk["text"])

        if sec.table_data and sec.table_data.get("headers"):
            headers = sec.table_data["headers"]
            rows = sec.table_data.get("rows", [])
            t = doc.add_table(rows=1, cols=len(headers))
            t.style = "Table Grid"
            for i, col_name in enumerate(headers):
                c = t.rows[0].cells[i]
                c.text = str(col_name)
                _set_cell_shading(c, primary_hex)
                for run in c.paragraphs[0].runs:
                    run.bold = True
                    run.font.color.rgb = RGBColor(255, 255, 255)
            for row_vals in rows:
                rc = t.add_row().cells
                for i, val in enumerate(row_vals[: len(headers)]):
                    rc[i].text = str(val)
            doc.add_paragraph()

        chart_file = _resolve_asset_path(sec.chart_path)
        if chart_file:
            doc.add_picture(str(chart_file), width=Inches(5.8))
            doc.add_paragraph()

        for img_rel in sec.image_paths:
            img_file = _resolve_asset_path(img_rel)
            if img_file:
                doc.add_picture(str(img_file), width=Inches(4.2))
                cap = doc.add_paragraph(f"Photo Evidence: {img_file.name}")
                cap.runs[0].italic = True
                cap.runs[0].font.size = Pt(9)

    if ref_index:
        hs = doc.add_heading("Source References", level=2)
        if hs.runs:
            hs.runs[0].font.color.rgb = primary_rgb
        stbl = doc.add_table(rows=1, cols=4)
        stbl.style = "Table Grid"
        for i, title in enumerate(["Ref", "Source Document", "Document Type", "Pages / Row Ranges"]):
            c = stbl.rows[0].cells[i]
            c.text = title
            _set_cell_shading(c, primary_hex)
            for run in c.paragraphs[0].runs:
                run.bold = True
                run.font.color.rgb = RGBColor(255, 255, 255)
        for s in ref_index:
            rc = stbl.add_row().cells
            rc[0].text = f"[{s['num']}]"
            rc[1].text = s["filename"]
            rc[2].text = s["category"].title()
            rc[3].text = s["locators"]

    if include_audit_appendix:
        doc.add_page_break()
        ha = doc.add_heading("Institutional Audit Appendix — Retrieved Evidence Passages", level=2)
        if ha.runs:
            ha.runs[0].font.color.rgb = primary_rgb
        for sec in model.sections:
            for ev in sec.evidence_refs or []:
                ref_n = name_to_num.get(ev.filename, "-")
                ap = doc.add_paragraph(f"[{ref_n}] {ev.filename} ({ev.page_or_row or 'Excerpt'}): {ev.excerpt[:240]}")
                ap.runs[0].font.size = Pt(9)

    doc.add_paragraph()
    sig_tbl = doc.add_table(rows=2, cols=2)
    sig_tbl.rows[0].cells[0].text = "___________________________"
    sig_tbl.rows[0].cells[1].text = "___________________________"
    sig_tbl.rows[1].cells[0].text = f"{model.branding.signature_left_label}\n{model.branding.signature_left_name}".strip()
    sig_tbl.rows[1].cells[1].text = f"{model.branding.signature_right_label}\n{model.branding.signature_right_name}".strip()

    out_path = settings.exports_dir / f"report_{report_id}.docx"
    doc.save(str(out_path))
    return out_path


def _find_chromium_binary() -> str | None:
    candidates = [
        r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        shutil.which("chromium") or "",
        shutil.which("google-chrome") or "",
        shutil.which("msedge") or "",
    ]
    for path in candidates:
        if path and Path(path).exists():
            return path
    return None


def _render_pdf_via_playwright(html_content: str, out_path: Path) -> bool:
    try:
        from playwright.sync_api import sync_playwright

        with sync_playwright() as p:
            browser = p.chromium.launch()
            page = browser.new_page()
            page.set_content(html_content, wait_until="networkidle")
            page.pdf(path=str(out_path), format="A4", print_background=True)
            browser.close()
        return out_path.exists() and out_path.stat().st_size > 1000
    except Exception:
        return False


def _render_pdf_via_chromium_cli(html_content: str, out_path: Path) -> bool:
    exe = _find_chromium_binary()
    if not exe:
        return False
    with tempfile.TemporaryDirectory() as tmpdir:
        tmp = Path(tmpdir)
        html_file = tmp / "report.html"
        profile_dir = tmp / "profile"
        html_file.write_text(html_content, encoding="utf-8")
        try:
            subprocess.run(
                [
                    exe,
                    "--headless=new",
                    "--no-sandbox",
                    "--disable-gpu",
                    f"--user-data-dir={profile_dir}",
                    "--no-pdf-header-footer",
                    f"--print-to-pdf={out_path}",
                    html_file.as_uri(),
                ],
                capture_output=True,
                timeout=30,
                check=False,
            )
            return out_path.exists() and out_path.stat().st_size > 1000
        except Exception:
            return False


class _NumberedCanvas(canvas.Canvas):
    def __init__(self, *args, institution_name="", header_text="", footer_text="", **kwargs):
        super().__init__(*args, **kwargs)
        self._saved_page_states = []
        self._inst = institution_name
        self._hdr = header_text
        self._ftr = footer_text

    def showPage(self):
        self._saved_page_states.append(dict(self.__dict__))
        self._startPage()

    def save(self):
        total = len(self._saved_page_states)
        for state in self._saved_page_states:
            self.__dict__.update(state)
            self._draw_chrome(total)
            super().showPage()
        super().save()

    def _draw_chrome(self, total_pages: int):
        page_num = self._pageNumber
        width, height = A4
        self.saveState()
        self.setFont("Helvetica", 8)
        self.setFillColor(colors.HexColor("#64748B"))
        if page_num > 1:
            self.drawString(0.75 * inch, height - 0.5 * inch, self._inst[:60])
            self.drawRightString(width - 0.75 * inch, height - 0.5 * inch, self._hdr[:50])
            self.setStrokeColor(colors.HexColor("#E2E8F0"))
            self.line(0.75 * inch, height - 0.56 * inch, width - 0.75 * inch, height - 0.56 * inch)
        self.setStrokeColor(colors.HexColor("#E2E8F0"))
        self.line(0.75 * inch, 0.58 * inch, width - 0.75 * inch, 0.58 * inch)
        self.drawString(0.75 * inch, 0.42 * inch, self._ftr[:70])
        self.drawRightString(width - 0.75 * inch, 0.42 * inch, f"Page {page_num} of {total_pages}")
        self.restoreState()


def _render_pdf_via_reportlab(
    model: ReportDocumentModel,
    out_path: Path,
    report_status: str = "draft",
) -> None:
    is_final = report_status == "final"
    ref_index, name_to_num = build_source_reference_index(model)

    styles = getSampleStyleSheet()
    primary_hex = model.branding.primary_color or "#1E3A5F"
    primary_col = colors.HexColor(primary_hex)
    use_serif = "georgia" in (model.branding.font_family or "").lower() or "times" in (model.branding.font_family or "").lower()
    body_font = "Times-Roman" if use_serif else "Helvetica"
    bold_font = "Times-Bold" if use_serif else "Helvetica-Bold"

    title_style = ParagraphStyle("ESTitle", parent=styles["Title"], fontName=bold_font, fontSize=20, leading=24, textColor=primary_col, alignment=0, spaceAfter=6)
    subtitle_style = ParagraphStyle("ESSub", parent=styles["Normal"], fontName="Helvetica", fontSize=10.5, textColor=colors.HexColor("#4A5568"), spaceAfter=14)
    h2_style = ParagraphStyle("ESH2", parent=styles["Heading2"], fontName=bold_font, fontSize=13, leading=16, textColor=primary_col, spaceBefore=12, spaceAfter=6, keepWithNext=True)
    h3_style = ParagraphStyle("ESH3", parent=styles["Heading3"], fontName="Helvetica-Bold", fontSize=10.5, leading=14, textColor=primary_col, spaceBefore=8, spaceAfter=4, keepWithNext=True)
    body_style = ParagraphStyle("ESBody", parent=styles["Normal"], fontName=body_font, fontSize=10.5, leading=15.5, spaceAfter=7)
    list_style = ParagraphStyle("ESList", parent=body_style, leftIndent=16, spaceAfter=4)
    cell_style = ParagraphStyle("ESCell", parent=styles["Normal"], fontName="Helvetica", fontSize=9, leading=12)
    cite_style = ParagraphStyle("ESCite", parent=styles["Normal"], fontName="Helvetica", fontSize=8.5, textColor=colors.HexColor("#475569"), spaceAfter=10)
    warn_style = ParagraphStyle("ESWarn", parent=styles["Normal"], fontName="Helvetica", fontSize=9.5, textColor=colors.HexColor("#92400E"), backColor=colors.HexColor("#FEF3C7"), borderPadding=6, spaceAfter=12)

    story: list[Any] = []
    story.append(Paragraph(f"<b>{html_lib.escape(model.branding.institution_name.upper())}</b>", ParagraphStyle("ESInst", fontName="Helvetica-Bold", fontSize=10, textColor=primary_col, spaceAfter=4)))
    story.append(Paragraph(html_lib.escape(model.branding.header_text), cite_style))
    if model.mock_banner:
        story.append(Paragraph(f"<b>NOTICE: {html_lib.escape(model.mock_banner)}</b>", warn_style))
    elif not is_final:
        story.append(Paragraph("<b>DRAFT REPORT</b> — Pending final coordinator approval.", cite_style))

    story.append(Paragraph(html_lib.escape(model.title), title_style))
    story.append(Paragraph(html_lib.escape(model.subtitle), subtitle_style))

    clean_meta = [r for r in model.metadata_table if "[not provided" not in str(r.get("value", "")).lower()]
    if clean_meta:
        story.append(Paragraph("Verified Event Metadata", h2_style))
        data = [["Metadata Field", "Verified Value"]] + [
            [Paragraph(html_lib.escape(r.get("field", "")), cell_style), Paragraph(html_lib.escape(sanitize_missing_placeholders(r.get("value", ""), is_final=True)), cell_style)]
            for r in clean_meta
        ]
        t = Table(data, colWidths=[2.0 * inch, 4.7 * inch], repeatRows=1)
        t.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), primary_col),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                    ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                    ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1")),
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                    ("PADDING", (0, 0), (-1, -1), 6),
                ]
            )
        )
        story.append(t)

    story.append(PageBreak())

    for sec in model.sections:
        sec_flow: list[Any] = [Paragraph(html_lib.escape(sec.title), h2_style)]
        cleaned = clean_report_text(sec.content, name_to_num, is_final=is_final)
        for blk in parse_markdown_blocks(cleaned):
            btype = blk["type"]
            if btype == "heading":
                sec_flow.append(Paragraph(_inline_md_to_rl_xml(blk["text"]), h3_style))
            elif btype == "ul":
                for item in blk["items"]:
                    sec_flow.append(Paragraph(f"• {_inline_md_to_rl_xml(item)}", list_style))
            elif btype == "ol":
                for idx, item in enumerate(blk["items"], start=1):
                    sec_flow.append(Paragraph(f"{idx}. {_inline_md_to_rl_xml(item)}", list_style))
            else:
                sec_flow.append(Paragraph(_inline_md_to_rl_xml(blk["text"]), body_style))

        if sec.table_data and sec.table_data.get("headers"):
            headers = sec.table_data["headers"]
            rows = sec.table_data.get("rows", [])
            tdata = [headers] + [[Paragraph(html_lib.escape(str(c)), cell_style) for c in r] for r in rows]
            col_w = (6.7 * inch) / max(1, len(headers))
            tbl = Table(tdata, colWidths=[col_w] * len(headers), repeatRows=1)
            tbl.setStyle(
                TableStyle(
                    [
                        ("BACKGROUND", (0, 0), (-1, 0), primary_col),
                        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                        ("FONTSIZE", (0, 0), (-1, 0), 9),
                        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F8FAFC")]),
                        ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#CBD5E1")),
                        ("VALIGN", (0, 0), (-1, -1), "TOP"),
                        ("PADDING", (0, 0), (-1, -1), 5),
                    ]
                )
            )
            sec_flow.append(Spacer(1, 4))
            sec_flow.append(tbl)
            sec_flow.append(Spacer(1, 8))

        chart_file = _resolve_asset_path(sec.chart_path)
        if chart_file:
            sec_flow.append(KeepTogether([_scaled_rl_image(chart_file, 5.8, 3.0), Spacer(1, 8)]))

        for img_rel in sec.image_paths:
            img_file = _resolve_asset_path(img_rel)
            if img_file:
                sec_flow.append(KeepTogether([_scaled_rl_image(img_file, 4.2, 2.6), Paragraph(f"Photo Evidence: {html_lib.escape(img_file.name)}", cite_style)]))

        story.extend(sec_flow)

    if ref_index:
        story.append(Paragraph("Source References", h2_style))
        sdata = [["Ref", "Source Document", "Type", "Pages / Rows"]] + [
            [f"[{s['num']}]", Paragraph(html_lib.escape(s["filename"]), cell_style), s["category"].title(), Paragraph(html_lib.escape(s["locators"]), cell_style)]
            for s in ref_index
        ]
        stbl = Table(sdata, colWidths=[0.5 * inch, 2.4 * inch, 1.3 * inch, 2.5 * inch], repeatRows=1)
        stbl.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), primary_col),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                    ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                    ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#CBD5E1")),
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                    ("PADDING", (0, 0), (-1, -1), 5),
                ]
            )
        )
        story.append(stbl)

    story.append(Spacer(1, 18))
    sig_data = [
        ["___________________________", "___________________________"],
        [
            f"{model.branding.signature_left_label}\n{model.branding.signature_left_name}".strip(),
            f"{model.branding.signature_right_label}\n{model.branding.signature_right_name}".strip(),
        ],
    ]
    sig_tbl = Table(sig_data, colWidths=[3.35 * inch, 3.35 * inch])
    sig_tbl.setStyle(TableStyle([("FONTSIZE", (0, 0), (-1, -1), 9), ("TOPPADDING", (0, 0), (-1, -1), 4)]))
    story.append(KeepTogether([sig_tbl]))

    pdf = SimpleDocTemplate(
        str(out_path),
        pagesize=A4,
        leftMargin=0.75 * inch,
        rightMargin=0.75 * inch,
        topMargin=0.75 * inch,
        bottomMargin=0.75 * inch,
    )
    pdf.build(
        story,
        canvasmaker=lambda *args, **kwargs: _NumberedCanvas(
            *args,
            institution_name=model.branding.institution_name,
            header_text=model.branding.header_text,
            footer_text=model.branding.footer_text,
            **kwargs,
        ),
    )


def export_report_pdf(report_id: str, include_audit_appendix: bool = False) -> Path:
    with db_session() as conn:
        rep = row_to_dict(conn.execute("SELECT * FROM reports WHERE id = ?", (report_id,)).fetchone())
    if not rep:
        raise ValueError("Report not found")

    model = ReportDocumentModel(**parse_json_col(rep["document_model_json"], {}))
    out_path = settings.exports_dir / f"report_{report_id}.pdf"
    report_status = rep.get("status", "draft")

    html_content = render_report_html(
        model,
        embed_base64=True,
        report_status=report_status,
        include_audit_appendix=include_audit_appendix,
    )
    if _render_pdf_via_playwright(html_content, out_path):
        return out_path
    if _render_pdf_via_chromium_cli(html_content, out_path):
        return out_path
    _render_pdf_via_reportlab(model, out_path, report_status=report_status)
    return out_path


def export_complete_documentation_zip(event_id: str, report_id: str | None = None) -> Path:
    """Packages source documents, analytics JSON, charts, and DOCX + PDF reports into a single ZIP."""
    with db_session() as conn:
        event = row_to_dict(conn.execute("SELECT * FROM events WHERE id = ?", (event_id,)).fetchone())
        if not event:
            raise ValueError("Event not found")
        docs = [dict(r) for r in conn.execute("SELECT * FROM documents WHERE event_id = ?", (event_id,)).fetchall()]
        if not report_id:
            rep = row_to_dict(
                conn.execute("SELECT id FROM reports WHERE event_id = ? ORDER BY updated_at DESC LIMIT 1", (event_id,)).fetchone()
            )
            report_id = rep["id"] if rep else None

    zip_path = settings.exports_dir / f"complete_documentation_{event_id}.zip"
    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as zf:
        if report_id:
            docx_path = export_report_docx(report_id, include_audit_appendix=True)
            pdf_path = export_report_pdf(report_id, include_audit_appendix=True)
            zf.write(docx_path, arcname=f"reports/{docx_path.name}")
            zf.write(pdf_path, arcname=f"reports/{pdf_path.name}")

        for d in docs:
            p = Path(d["stored_path"])
            if p.exists():
                zf.write(p, arcname=f"source_documents/{d['filename']}")

        analytics = parse_json_col(event.get("analytics_json"), {})
        for ch in analytics.get("charts") or []:
            cp = _resolve_asset_path(ch.get("path"))
            if cp and cp.exists():
                zf.write(cp, arcname=f"charts/{cp.name}")

        zf.writestr("analytics_summary.json", event.get("analytics_json") or "{}")

    return zip_path


def create_workspace_backup_zip() -> Path:
    """Exports SQLite DB + uploads + exports + charts for ephemeral Render persistence restore."""
    backup_path = settings.exports_dir / "eventscribe_workspace_backup.zip"
    with zipfile.ZipFile(backup_path, "w", zipfile.ZIP_DEFLATED) as zf:
        if settings.db_file.exists():
            zf.write(settings.db_file, arcname="eventscribe.db")
        for _, folder in [("uploads", settings.uploads_dir), ("charts", settings.charts_dir), ("exports", settings.exports_dir)]:
            for root, _, files in os.walk(folder):
                for fname in files:
                    fpath = Path(root) / fname
                    if fpath == backup_path:
                        continue
                    rel = fpath.relative_to(settings.data_path)
                    zf.write(fpath, arcname=str(rel))
    return backup_path


def restore_workspace_backup_zip(zip_bytes: bytes) -> dict[str, Any]:
    buf = io.BytesIO(zip_bytes)
    restored_files = 0
    with zipfile.ZipFile(buf, "r") as zf:
        for member in zf.infolist():
            if member.is_dir():
                continue
            target_name = member.filename.replace("\\", "/")
            if ".." in target_name or target_name.startswith("/"):
                continue
            if target_name == "eventscribe.db":
                dest = settings.db_file
            else:
                dest = settings.data_path / target_name
            dest.parent.mkdir(parents=True, exist_ok=True)
            with zf.open(member) as src, open(dest, "wb") as dst:
                shutil.copyfileobj(src, dst)
            restored_files += 1
    return {"restored_files": restored_files}
