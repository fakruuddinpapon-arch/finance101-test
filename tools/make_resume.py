#!/usr/bin/env python3
"""Build the one-page downloadable PDF resume from the supplied portfolio facts only."""
from __future__ import annotations

from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import (
    HRFlowable, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle,
)

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "assets" / "Fakru_Uddin_Papon_Resume.pdf"

# Python & Russell's Viper palette (same family as the website)
FOREST = colors.HexColor("#27567f")
FOREST_DARK = colors.HexColor("#1b3d5c")
GOLD = colors.HexColor("#8a5e06")
INK = colors.HexColor("#1b140e")
SOFT = colors.HexColor("#5b4b3c")
LINE = colors.HexColor("#e6dac6")

NAME = "Fakru Uddin Papon"
TITLE = (
    "B.Com (Hons.) Student at Banaras Hindu University | Accounting, Finance & Business Management | "
    "AI in Accounting Coursework (IIMB · SWAYAM Completed) | Python, Excel & Power BI | "
    "Data Analytics & AI Automation | Graphic Designer | Photo & Video Ads"
)
EMAIL = "fakruuddinpapon@gmail.com"
LINKEDIN = "linkedin.com/in/fakru-uddin-papon-635884412"
GITHUB = "github.com/fakruuddinpapon-arch"
SOCIALS = "Papon From BD — instagram.com/paponfrombd · facebook.com/paponfrombd · youtube.com/@paponfrombd"

BHU_SEMESTERS = [
    ("Semester 1 · July 2024 (20 credits)",
     "Financial Accounting (COMMJ11); Business Economics (COMMN11); Business Entrepreneurship (COMSE11); "
     "Environmental Sciences (ENVVA11); Ayurveda: Traditional Health Care &amp; Management Principles (AYUVA11); "
     "Writing Skills (ENGAE11); Sanskrit Teaching (VYAMD11)."),
    ("Semester 2 · January 2025 (20 credits)",
     "Business Finance (COMMJ21); Business Management (COMMN21); Monetary Theory (COMSE21); "
     "Listening and Speaking Skills (ENGAE21); Elements of Science (DHAMD21); Ayurveda (AYUVA21); "
     "Yoga Value-Based Course (YOGVA21)."),
    ("Semester 3 · July 2025 (20 credits)",
     "Fundamentals of Marketing (COMMJ31); Human Resource Management (COMMJ32); Specialised Accounting (COMMV31); "
     "Public Finance (COMSE31); Reading Skills (ENGAE31); Cinema and Society (SOCMD31)."),
    ("Semester 4 · January 2026 (20 credits)",
     "Advanced Accountancy (COMMJ41); Financial Management (COMMJ42); Marketing Strategy (COMMJ43); "
     "Industrial Relations (COMMJ44); Business Statistics (COMMN41); Academic Writing (ENGAE41)."),
    ("Semester 5 · July 2026 (20 credits)",
     "Advanced Company Accounts (COMMJ51); Business Environment (COMMJ52); Business Law (COMMJ53); "
     "Financial Markets &amp; Institutions (COMMJ55); Income Tax Law &amp; Practices (COMMV51); Internship (COMIN51)."),
]

IIMB_WEEKS = [
    ("Week 1 — Introduction to Accounting:",
     "debits and credits, financial statements, accrual accounting and adjusting entries."),
    ("Week 2 — AI in Bookkeeping and Tax:",
     "AI in tax preparation; role and potential of AI in accounting; automating bookkeeping and tax preparation."),
    ("Week 3 — AI Applications in Accounting, RPA and AI:",
     "using AI tools — Fathom, Digits, Canopy, Karbon, AI and Keeper — in accounting tasks."),
    ("Week 4 — AI Models for Accounting:",
     "understanding an AI model for a specific accounting issue; using GPT and API to create accounting models."),
    ("Week 5 — Implementing and Managing AI Systems:",
     "implementing a simple cloud-based AI accounting system; managing data for analytics outcomes."),
    ("Week 6 — AI in Financial Analysis and Strategic Planning:",
     "AI for financial forecasting, risk management and compliance, and strategic planning insights."),
    ("Week 7 — Integrating AI Tools into Existing Systems:",
     "applying AI tools to existing workflows; project plan for AI integration; accounting-firm case study."),
    ("Week 8 — Ethical and Practical Considerations in AI for Accounting:",
     "ethical implications of AI in accounting; proposing a solution to a real-world accounting problem with AI."),
]

SKILLS = [
    ("Accounting, Finance & Commerce",
     "Financial Accounting &amp; Advanced Accountancy; Specialized Accounting &amp; Advanced Company Accounts; "
     "Business Finance &amp; Financial Management; Public Finance &amp; Monetary Theory; Financial Markets &amp; "
     "Institutions; Business Economics &amp; Business Management; Income Tax Law &amp; Practices; Business Law &amp; "
     "Business Environment; Business Statistics &amp; Industrial Relations; Business Entrepreneurship; Fundamentals "
     "of Marketing; Human Resource Management; Marketing Strategy"),
    ("AI, Technology & Data Analytics",
     "Python, Microsoft Excel, Google Sheets, Power BI &amp; Data Analytics, NumPy, Pandas, Matplotlib, "
     "Machine Learning Fundamentals, NLP, Revenue Forecasting Concepts, RPA, AI-driven Accounting Software, "
     "Automated Bookkeeping &amp; Financial Reporting, AI Automation &amp; Financial Technology"),
    ("AI in Accounting — IIMB SWAYAM (Completed)",
     "Accounting foundations; AI in bookkeeping &amp; tax; RPA &amp; AI; AI tools (Fathom, Digits, Canopy, Karbon, "
     "AI and Keeper); GPT &amp; API accounting models; cloud-based AI systems; AI forecasting; risk, compliance "
     "&amp; strategic planning; AI integration; AI ethics"),
    ("Creative & Media",
     "Graphic Design &amp; Brand Identity, Professional Posters &amp; University Event Designs, Book Cover Design, "
     "Photography &amp; Visual Storytelling, Photo Editing &amp; Color Grading, Video Editing &amp; Ads, Promotional "
     "Videos &amp; Digital Advertising, Social Media Content Creation, Canva"),
]

PROJECTS = [
    ("PAPON LedgerWorks", "Final Accounts Automation, Audit &amp; Reconciliation."),
    ("STAR GREEN HEAVEN", "Business Accounting and Sales Management System."),
    ("AI in Accounting", "Python and Google Sheets accounting automation, connected to IIM Bangalore AI in Accounting coursework."),
    ("Financial Data Analytics", "Python, NumPy, Pandas, Matplotlib and Pyplot financial data analysis and visualization."),
    ("Creative Design Portfolio", "Graphic design, brand identity, posters, university event designs and book covers."),
    ("Photography &amp; Video Editing", "Photography, photo editing, color grading, video editing, photo &amp; video ads and social content."),
]


def styles():
    base = getSampleStyleSheet()
    return {
        "name": ParagraphStyle("Name", parent=base["Title"], fontName="Helvetica-Bold",
                               fontSize=23, leading=26, textColor=FOREST_DARK, alignment=TA_LEFT,
                               spaceAfter=3),
        "title": ParagraphStyle("Title", parent=base["Normal"], fontName="Helvetica",
                                fontSize=7.7, leading=10.7, textColor=GOLD, spaceAfter=5),
        "contact": ParagraphStyle("Contact", parent=base["Normal"], fontName="Helvetica",
                                  fontSize=7.9, leading=11, textColor=SOFT),
        "h2": ParagraphStyle("H2", parent=base["Normal"], fontName="Helvetica-Bold",
                             fontSize=8.8, leading=11.0, textColor=FOREST, spaceBefore=4.5, spaceAfter=2.5,
                             tracking=0.6),
        "body": ParagraphStyle("Body", parent=base["Normal"], fontName="Helvetica",
                               fontSize=8.0, leading=10.9, textColor=INK, spaceAfter=1.5),
        "small": ParagraphStyle("Small", parent=base["Normal"], fontName="Helvetica",
                                fontSize=7.1, leading=9.8, textColor=SOFT, spaceAfter=1.5),
        "sem": ParagraphStyle("Sem", parent=base["Normal"], fontName="Helvetica",
                              fontSize=6.95, leading=9.45, textColor=SOFT, spaceAfter=1.2,
                              leftIndent=6, firstLineIndent=-6),
        "item": ParagraphStyle("Item", parent=base["Normal"], fontName="Helvetica-Bold",
                               fontSize=8.3, leading=10.6, textColor=INK, spaceAfter=1),
        "project": ParagraphStyle("Project", parent=base["Normal"], fontName="Helvetica",
                                  fontSize=7.5, leading=9.9, textColor=SOFT, spaceAfter=1.2),
    }


def section(title: str, s: dict):
    return [
        Paragraph(title.upper(), s["h2"]),
        HRFlowable(width="100%", thickness=0.8, color=LINE, spaceBefore=0, spaceAfter=4),
    ]


def build_resume(out_path: Path = OUT) -> Path:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    s = styles()
    doc = SimpleDocTemplate(
        str(out_path), pagesize=A4,
        leftMargin=13 * mm, rightMargin=13 * mm, topMargin=9 * mm, bottomMargin=8 * mm,
        title="Fakru Uddin Papon — Resume",
        author=NAME,
        subject="Resume: B.Com (Hons.) at Banaras Hindu University, IIM Bangalore SWAYAM AI in Accounting, Commerce, Finance, Data Analytics and Creativity",
    )
    story = []

    # Header band
    header = Table(
        [[Paragraph(NAME, s["name"])],
         [Paragraph(TITLE, s["title"])],
         [Paragraph(f"{EMAIL} &nbsp;·&nbsp; {LINKEDIN} &nbsp;·&nbsp; {GITHUB}", s["contact"])],
         [Paragraph(SOCIALS, s["contact"])]],
        colWidths=[doc.width],
    )
    header.setStyle(TableStyle([
        ("LEFTPADDING", (0, 0), (-1, -1), 0),
        ("RIGHTPADDING", (0, 0), (-1, -1), 0),
        ("TOPPADDING", (0, 0), (-1, -1), 0),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 1.5),
    ]))
    story.append(header)
    story.append(HRFlowable(width="100%", thickness=1.8, color=GOLD, spaceBefore=3, spaceAfter=6))

    # Profile
    story += section("Profile", s)
    story.append(Paragraph(
        "Bangladeshi international student pursuing B.Com (Hons.) at Banaras Hindu University (BHU), India, with "
        "BHU coursework through Semester 5 completed and the 8-week AI in Accounting course from the Indian Institute "
        "of Management Bangalore (IIMB · SWAYAM) completed. I connect Commerce, Finance, Business Management, AI, "
        "Technology, Creativity and International Business across accounting, Python, Excel, Power BI, data "
        "analytics, AI automation, graphic design and photo &amp; video ads.", s["body"]))

    # Education & coursework
    story += section("Education & Coursework", s)
    story.append(Paragraph("B.Com (Hons.) — Banaras Hindu University (BHU), India", s["item"]))
    story.append(Paragraph("Currently pursuing · Bangladeshi international student · "
                           "Completed coursework: Semesters 1–5 (32 papers, 100 credits)", s["small"]))
    for heading, detail in BHU_SEMESTERS:
        story.append(Paragraph(f"<b>{heading}:</b> {detail}", s["sem"]))
    story.append(Spacer(1, 2.5))
    story.append(Paragraph("AI in Accounting — SWAYAM Course, Indian Institute of Management Bangalore (IIMB)",
                           s["item"]))
    story.append(Paragraph(
        "Completed 8-week course exploring AI's transformative impact on accounting: fundamental accounting "
        "principles, AI-driven bookkeeping, financial analysis, strategic planning, hands-on AI tools, system "
        "implementation/management and ethical implications for productivity, accuracy and decision-making.", s["small"]))
    for heading, detail in IIMB_WEEKS:
        story.append(Paragraph(f"<b>{heading}</b> {detail}", s["sem"]))

    # Skills
    story += section("Skills & Expertise", s)
    skill_rows = [[Paragraph(f"<b>{area}</b>", s["small"]), Paragraph(items, s["small"])]
                  for area, items in SKILLS]
    skill_table = Table(skill_rows, colWidths=[33 * mm, doc.width - 33 * mm])
    skill_table.setStyle(TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 0),
        ("RIGHTPADDING", (0, 0), (-1, -1), 4),
        ("TOPPADDING", (0, 0), (-1, -1), 1.2),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 2),
    ]))
    story.append(skill_table)

    # Projects & practical work
    story += section("Projects & Practical Work", s)
    for name, desc in PROJECTS:
        story.append(Paragraph(f"<b>{name}</b> — {desc}", s["project"]))

    # Vision & open to
    story += section("Vision & Open To", s)
    story.append(Paragraph(
        "<b>THINK GLOBALLY, BUILD INTERNATIONALLY.</b> “Think Globally. Create Fearlessly. Innovate Continuously. "
        "Build Beyond Borders.” Open to International Business Networking, Accounting &amp; Finance Opportunities, "
        "Internships, Creative Freelance Projects, Collaborations and Global Connections. Let's connect, exchange "
        "ideas, and create opportunities together!", s["body"]))

    # Footer note
    story.append(Spacer(1, 3))
    story.append(Paragraph(
        "Resume content reflects the information supplied by Fakru Uddin Papon. Academic and personal projects only; "
        "AI in Accounting is a completed IIM Bangalore SWAYAM course, and BHU coursework is listed through Semester 5 "
        "as per the supplied programme record; no degree, certificate or professional experience beyond the supplied "
        "details is claimed.", s["small"]))

    doc.build(story)
    return out_path


if __name__ == "__main__":
    path = build_resume()
    print("Wrote", path)
