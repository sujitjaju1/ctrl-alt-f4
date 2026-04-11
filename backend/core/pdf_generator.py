"""
ClauseWise PDF Generator
Generates a formal Ombudsman petition PDF using ReportLab.
"""

import io
from datetime import date
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import cm
from reportlab.lib import colors
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, HRFlowable, Table, TableStyle
)


_PAGE_W, _PAGE_H = A4
_MARGIN = 2.5 * cm

_PRIMARY = colors.HexColor("#10B981")   # ClauseWise emerald
_DARK    = colors.HexColor("#111827")
_GREY    = colors.HexColor("#6B7280")


def _styles() -> dict:
    base = getSampleStyleSheet()
    return {
        "title": ParagraphStyle(
            "CW_Title",
            parent=base["Title"],
            fontSize=16,
            textColor=_DARK,
            spaceAfter=4,
        ),
        "subtitle": ParagraphStyle(
            "CW_Subtitle",
            parent=base["Normal"],
            fontSize=10,
            textColor=_GREY,
            spaceAfter=12,
        ),
        "section_heading": ParagraphStyle(
            "CW_Section",
            parent=base["Heading2"],
            fontSize=11,
            textColor=_PRIMARY,
            spaceBefore=14,
            spaceAfter=4,
            borderPad=0,
        ),
        "body": ParagraphStyle(
            "CW_Body",
            parent=base["Normal"],
            fontSize=10,
            leading=15,
            textColor=_DARK,
            spaceAfter=6,
        ),
        "footer": ParagraphStyle(
            "CW_Footer",
            parent=base["Normal"],
            fontSize=8,
            textColor=_GREY,
            alignment=1,  # center
        ),
    }


def generate_petition_pdf(petition: dict) -> bytes:
    """
    Accepts a petition dict (same shape as /dispute response) and returns
    a PDF as raw bytes suitable for streaming as application/pdf.
    """
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        leftMargin=_MARGIN,
        rightMargin=_MARGIN,
        topMargin=_MARGIN,
        bottomMargin=_MARGIN,
    )

    S = _styles()
    story = []

    # ------------------------------------------------------------------
    # Header — To / From block
    # ------------------------------------------------------------------
    story.append(Paragraph("To,", S["body"]))
    story.append(Paragraph("<b>The Insurance Ombudsman</b>", S["body"]))
    story.append(Paragraph("(Office of the Insurance Ombudsman, India)", S["body"]))
    story.append(Spacer(1, 0.3 * cm))
    story.append(Paragraph(f"Date: {date.today().strftime('%d %B %Y')}", S["body"]))
    story.append(HRFlowable(width="100%", thickness=1, color=_PRIMARY, spaceAfter=10))

    # ------------------------------------------------------------------
    # Subject
    # ------------------------------------------------------------------
    subject = petition.get("subject", "Dispute against Wrongful Claim Rejection")
    story.append(Paragraph(f"<b>Subject:</b> {subject}", S["body"]))
    story.append(Spacer(1, 0.3 * cm))

    # ------------------------------------------------------------------
    # Introduction
    # ------------------------------------------------------------------
    story.append(Paragraph("Respected Sir / Madam,", S["body"]))
    intro = petition.get("introduction", "")
    if intro:
        story.append(Paragraph(intro, S["body"]))

    # ------------------------------------------------------------------
    # Legal Grounds
    # ------------------------------------------------------------------
    story.append(Paragraph("Grounds for Dispute", S["section_heading"]))

    grounds = [
        ("Ground 1", petition.get("ground_1", "")),
        ("Ground 2", petition.get("ground_2", "")),
        ("Ground 3", petition.get("ground_3", "")),
    ]
    for label, text in grounds:
        if text:
            story.append(Paragraph(f"<b>{label}:</b> {text}", S["body"]))

    # ------------------------------------------------------------------
    # Legal Precedents in Your Favour
    # ------------------------------------------------------------------
    legal_precedents = petition.get("legal_precedents", [])
    if legal_precedents:
        story.append(Paragraph("Legal Precedents in Your Favour", S["section_heading"]))
        story.append(Paragraph(
            "The following judicial precedents support the policyholder's position:",
            S["body"],
        ))
        for i, prec in enumerate(legal_precedents, 1):
            if not isinstance(prec, dict):
                continue
            court       = prec.get("court", "")
            case_name   = prec.get("case_name", "")
            year        = prec.get("year", "")
            what_happened  = prec.get("what_happened", "")
            why_it_applies = prec.get("why_it_applies", "")
            citation    = prec.get("citation", "")

            # Case header line
            header_parts = [p for p in [case_name, court, year] if p]
            header = " | ".join(header_parts) if header_parts else f"Case {i}"
            story.append(Paragraph(f"<b>Case {i}: {header}</b>", S["body"]))
            if what_happened:
                story.append(Paragraph(
                    f"<i>What Happened:</i> {what_happened}", S["body"]
                ))
            if why_it_applies:
                story.append(Paragraph(
                    f"<i>Why This Applies to Your Case:</i> {why_it_applies}", S["body"]
                ))
            if citation:
                story.append(Paragraph(
                    f"<i>Citation:</i> {citation}", S["body"]
                ))
            if i < len(legal_precedents):
                story.append(Spacer(1, 0.15 * cm))

    # ------------------------------------------------------------------
    # Relief Sought
    # ------------------------------------------------------------------
    story.append(Paragraph("Relief Sought", S["section_heading"]))
    relief = petition.get("relief_sought", "Full settlement of the claim amount with 9% annual interest.")
    story.append(Paragraph(relief, S["body"]))

    # ------------------------------------------------------------------
    # DSS Score badge (if provided)
    # ------------------------------------------------------------------
    dss_score = petition.get("dss_score")
    if dss_score is not None:
        story.append(Spacer(1, 0.3 * cm))
        badge_data = [[f"ClauseWise Case Strength Score: {int(round(dss_score))} / 100"]]
        badge_table = Table(badge_data, colWidths=[10 * cm])
        badge_table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, -1), _PRIMARY),
            ("TEXTCOLOR", (0, 0), (-1, -1), colors.white),
            ("FONTSIZE", (0, 0), (-1, -1), 10),
            ("FONTNAME", (0, 0), (-1, -1), "Helvetica-Bold"),
            ("ALIGN", (0, 0), (-1, -1), "CENTER"),
            ("TOPPADDING", (0, 0), (-1, -1), 6),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
            ("ROUNDEDCORNERS", [4, 4, 4, 4]),
        ]))
        story.append(badge_table)

    # ------------------------------------------------------------------
    # Closing + signature
    # ------------------------------------------------------------------
    story.append(Spacer(1, 0.4 * cm))
    closing = petition.get("closing", "")
    if closing:
        story.append(Paragraph(closing, S["body"]))

    story.append(Spacer(1, 1.5 * cm))
    story.append(Paragraph("Yours faithfully,", S["body"]))
    story.append(Spacer(1, 1.0 * cm))
    story.append(Paragraph("[Policyholder Name]", S["body"]))
    story.append(Paragraph("[Policy Number]", S["body"]))
    story.append(Paragraph("[Contact Details]", S["body"]))

    # ------------------------------------------------------------------
    # Footer
    # ------------------------------------------------------------------
    story.append(HRFlowable(width="100%", thickness=0.5, color=_GREY, spaceBefore=20))
    story.append(Paragraph(
        "Generated by <b>ClauseWise</b> — India's Consumer-First Policy Intelligence Engine | clausewise.in",
        S["footer"],
    ))

    doc.build(story)
    return buffer.getvalue()


def generate_email_pdf(email_data: dict) -> bytes:
    """
    Generates a printable GRO complaint email PDF.
    email_data keys: insurer, subject, policy_number, claim_number,
                     rejection_date, claim_amount, body_paragraphs (list of str)
    """
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer, pagesize=A4,
        leftMargin=_MARGIN, rightMargin=_MARGIN,
        topMargin=_MARGIN, bottomMargin=_MARGIN,
    )
    S = _styles()
    story = []

    # Header
    insurer = email_data.get("insurer", "The Insurance Company")
    story.append(Paragraph("To,", S["body"]))
    story.append(Paragraph(f"<b>The Grievance Redressal Officer</b>", S["body"]))
    story.append(Paragraph(f"{insurer}", S["body"]))
    story.append(Spacer(1, 0.3 * cm))
    story.append(Paragraph(f"Date: {date.today().strftime('%d %B %Y')}", S["body"]))
    story.append(HRFlowable(width="100%", thickness=1, color=_PRIMARY, spaceAfter=10))

    # Subject
    subject = email_data.get("subject", "Complaint Against Wrongful Claim Rejection")
    story.append(Paragraph(f"<b>Subject:</b> {subject}", S["body"]))
    story.append(Spacer(1, 0.3 * cm))

    # Body
    story.append(Paragraph("Respected Sir / Madam,", S["body"]))
    for para in email_data.get("body_paragraphs", []):
        if para:
            story.append(Paragraph(para, S["body"]))

    # Closing
    story.append(Spacer(1, 0.6 * cm))
    story.append(Paragraph("Yours sincerely,", S["body"]))
    story.append(Spacer(1, 1.0 * cm))
    story.append(Paragraph("[Policyholder Name]", S["body"]))
    story.append(Paragraph("[Contact Details]", S["body"]))

    # Reference table
    story.append(Paragraph("Policy &amp; Claim Reference", S["section_heading"]))
    ref_rows = [
        ["Policy Number",   email_data.get("policy_number", "[POLICY NUMBER]")],
        ["Claim Number",    email_data.get("claim_number", "[CLAIM NUMBER]")],
        ["Date of Rejection", email_data.get("rejection_date", "[REJECTION DATE]")],
        ["Claim Amount",    email_data.get("claim_amount", "[CLAIM AMOUNT]")],
    ]
    ref_table = Table(ref_rows, colWidths=[5 * cm, 11 * cm])
    ref_table.setStyle(TableStyle([
        ("FONTNAME",    (0, 0), (0, -1), "Helvetica-Bold"),
        ("FONTSIZE",    (0, 0), (-1, -1), 9),
        ("TEXTCOLOR",   (0, 0), (-1, -1), _DARK),
        ("ROWBACKGROUNDS", (0, 0), (-1, -1), [colors.HexColor("#F9FAFB"), colors.white]),
        ("GRID",        (0, 0), (-1, -1), 0.5, _GREY),
        ("TOPPADDING",  (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
        ("LEFTPADDING", (0, 0), (-1, -1), 6),
    ]))
    story.append(ref_table)

    # Footer
    story.append(HRFlowable(width="100%", thickness=0.5, color=_GREY, spaceBefore=20))
    story.append(Paragraph(
        "Generated by <b>ClauseWise</b> — India's Consumer-First Policy Intelligence Engine | clausewise.in",
        S["footer"],
    ))

    doc.build(story)
    return buffer.getvalue()


def generate_igms_complaint_pdf(complaint_data: dict) -> bytes:
    """
    Generates an IRDAI IGMS portal complaint document PDF.
    complaint_data keys: insurer, policy_type, policy_number, claim_amount,
                         complaint_type, complaint_description, facts (list), relief_sought
    """
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer, pagesize=A4,
        leftMargin=_MARGIN, rightMargin=_MARGIN,
        topMargin=_MARGIN, bottomMargin=_MARGIN,
    )
    S = _styles()
    story = []

    # Title
    story.append(Paragraph("Complaint to IRDAI — IGMS Portal", S["title"]))
    story.append(Paragraph("Insurance Regulatory and Development Authority of India", S["subtitle"]))
    story.append(Paragraph(f"Date: {date.today().strftime('%d %B %Y')}", S["body"]))
    story.append(HRFlowable(width="100%", thickness=1, color=_PRIMARY, spaceAfter=10))

    # Complainant Details
    story.append(Paragraph("Complainant Details", S["section_heading"]))
    complainant_rows = [
        ["Policyholder Name", "[Your Full Name]"],
        ["Policy Number",     complaint_data.get("policy_number", "[POLICY NUMBER]")],
        ["Contact / Email",   "[Your Contact Details]"],
    ]
    complainant_table = Table(complainant_rows, colWidths=[5 * cm, 11 * cm])
    complainant_table.setStyle(TableStyle([
        ("FONTNAME",    (0, 0), (0, -1), "Helvetica-Bold"),
        ("FONTSIZE",    (0, 0), (-1, -1), 9),
        ("TEXTCOLOR",   (0, 0), (-1, -1), _DARK),
        ("ROWBACKGROUNDS", (0, 0), (-1, -1), [colors.HexColor("#F9FAFB"), colors.white]),
        ("GRID",        (0, 0), (-1, -1), 0.5, _GREY),
        ("TOPPADDING",  (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
        ("LEFTPADDING", (0, 0), (-1, -1), 6),
    ]))
    story.append(complainant_table)

    # Insurer Details
    story.append(Paragraph("Insurer Details", S["section_heading"]))
    insurer_rows = [
        ["Name of Insurer", complaint_data.get("insurer", "Unknown Insurer")],
        ["Policy Type",     complaint_data.get("policy_type", "Health Insurance")],
        ["Claim Amount",    complaint_data.get("claim_amount", "[CLAIM AMOUNT]")],
    ]
    insurer_table = Table(insurer_rows, colWidths=[5 * cm, 11 * cm])
    insurer_table.setStyle(TableStyle([
        ("FONTNAME",    (0, 0), (0, -1), "Helvetica-Bold"),
        ("FONTSIZE",    (0, 0), (-1, -1), 9),
        ("TEXTCOLOR",   (0, 0), (-1, -1), _DARK),
        ("ROWBACKGROUNDS", (0, 0), (-1, -1), [colors.HexColor("#F9FAFB"), colors.white]),
        ("GRID",        (0, 0), (-1, -1), 0.5, _GREY),
        ("TOPPADDING",  (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
        ("LEFTPADDING", (0, 0), (-1, -1), 6),
    ]))
    story.append(insurer_table)

    # Nature of Complaint
    story.append(Paragraph("Nature of Complaint", S["section_heading"]))
    complaint_type = complaint_data.get("complaint_type", "")
    if complaint_type:
        story.append(Paragraph(f"<b>Type:</b> {complaint_type}", S["body"]))
    complaint_desc = complaint_data.get("complaint_description", "")
    if complaint_desc:
        story.append(Paragraph(complaint_desc, S["body"]))

    # Supporting Facts
    facts = complaint_data.get("facts", [])
    if facts:
        story.append(Paragraph("Supporting Facts", S["section_heading"]))
        for fact in facts:
            if fact:
                story.append(Paragraph(f"• {fact}", S["body"]))

    # Relief Sought
    story.append(Paragraph("Relief Sought", S["section_heading"]))
    story.append(Paragraph(complaint_data.get("relief_sought", "Full settlement of the claim amount."), S["body"]))

    # Declaration
    story.append(Spacer(1, 0.5 * cm))
    story.append(Paragraph(
        "I declare that the information provided above is true and correct to the best of my knowledge.",
        S["body"],
    ))
    story.append(Spacer(1, 1.0 * cm))
    story.append(Paragraph("[Policyholder Signature]", S["body"]))
    story.append(Paragraph("[Policy Number]", S["body"]))
    story.append(Paragraph(f"Date: {date.today().strftime('%d %B %Y')}", S["body"]))

    # Footer
    story.append(HRFlowable(width="100%", thickness=0.5, color=_GREY, spaceBefore=20))
    story.append(Paragraph(
        "Generated by <b>ClauseWise</b> — India's Consumer-First Policy Intelligence Engine | clausewise.in",
        S["footer"],
    ))

    doc.build(story)
    return buffer.getvalue()


def generate_consumer_complaint_pdf(complaint_data: dict) -> bytes:
    """
    Generates a Consumer Protection Act 2019 complaint document PDF.
    complaint_data keys: insurer, complainant_placeholder, claim_amount, subject,
                         facts_of_case (list), cause_of_action, grounds (list), relief (list)
    """
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer, pagesize=A4,
        leftMargin=_MARGIN, rightMargin=_MARGIN,
        topMargin=_MARGIN, bottomMargin=_MARGIN,
    )
    S = _styles()
    story = []

    # Header
    story.append(Paragraph(
        "<b>Before the District Consumer Disputes Redressal Commission</b>",
        S["title"],
    ))
    story.append(Paragraph(
        "(Under the Consumer Protection Act, 2019)",
        S["subtitle"],
    ))
    story.append(HRFlowable(width="100%", thickness=1, color=_PRIMARY, spaceAfter=10))

    # Parties block
    complainant = complaint_data.get("complainant_placeholder", "[Your Full Name]")
    insurer = complaint_data.get("insurer", "The Insurance Company")
    parties_rows = [
        ["Complainant:", complainant],
        ["Opposite Party:", insurer],
    ]
    parties_table = Table(parties_rows, colWidths=[5 * cm, 11 * cm])
    parties_table.setStyle(TableStyle([
        ("FONTNAME",    (0, 0), (0, -1), "Helvetica-Bold"),
        ("FONTSIZE",    (0, 0), (-1, -1), 10),
        ("TEXTCOLOR",   (0, 0), (-1, -1), _DARK),
        ("TOPPADDING",  (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ("LEFTPADDING", (0, 0), (0, -1), 0),
    ]))
    story.append(parties_table)
    story.append(HRFlowable(width="100%", thickness=0.5, color=_GREY, spaceBefore=8, spaceAfter=8))

    # Subject
    subject = complaint_data.get("subject", "Complaint Against Wrongful Claim Rejection")
    story.append(Paragraph(f"<b>Subject:</b> {subject}", S["body"]))

    # Facts of the Case
    facts = complaint_data.get("facts_of_case", [])
    if facts:
        story.append(Paragraph("Facts of the Case", S["section_heading"]))
        for i, fact in enumerate(facts, 1):
            if fact:
                story.append(Paragraph(f"{i}. {fact}", S["body"]))

    # Cause of Action
    cause = complaint_data.get("cause_of_action", "")
    if cause:
        story.append(Paragraph("Cause of Action", S["section_heading"]))
        story.append(Paragraph(cause, S["body"]))

    # Grounds
    grounds = complaint_data.get("grounds", [])
    if grounds:
        story.append(Paragraph("Grounds", S["section_heading"]))
        for i, ground in enumerate(grounds, 1):
            if ground:
                story.append(Paragraph(f"{i}. {ground}", S["body"]))

    # Relief Sought
    relief_items = complaint_data.get("relief", [])
    if relief_items:
        story.append(Paragraph("Prayer / Relief Sought", S["section_heading"]))
        for item in relief_items:
            if item:
                story.append(Paragraph(f"• {item}", S["body"]))

    # Declaration
    story.append(Spacer(1, 0.5 * cm))
    story.append(Paragraph(
        "I, the complainant, do hereby declare that the facts stated above are true and correct.",
        S["body"],
    ))
    story.append(Spacer(1, 1.0 * cm))
    story.append(Paragraph(f"Place: _____________          Date: {date.today().strftime('%d %B %Y')}", S["body"]))
    story.append(Spacer(1, 0.8 * cm))
    story.append(Paragraph("[Complainant Signature]", S["body"]))
    story.append(Paragraph(complainant, S["body"]))

    # Footer
    story.append(HRFlowable(width="100%", thickness=0.5, color=_GREY, spaceBefore=20))
    story.append(Paragraph(
        "Generated by <b>ClauseWise</b> — India's Consumer-First Policy Intelligence Engine | clausewise.in",
        S["footer"],
    ))

    doc.build(story)
    return buffer.getvalue()
