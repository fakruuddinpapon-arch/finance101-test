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

FOREST = colors.HexColor("#0c4e39")
FOREST_DARK = colors.HexColor("#052e23")
GOLD = colors.HexColor("#c07814")
INK = colors.HexColor("#12251d")
SOFT = colors.HexColor("#55675c")
LINE = colors.HexColor("#d8c8ab")

NAME = "Fakru Uddin Papon"
TITLE = (
    "B.Com (Hons.) Student at Banaras Hindu University | Accounting, Finance & Business Management | "
    "AI in Accounting Coursework | Python, Excel & Power BI | Data Analytics & AI Automation | "
    "Graphic Designer | Photo & Video Ads"
)
EMAIL = "fakruuddinpapon@gmail.com"
LINKEDIN = "linkedin.com/in/fakru-uddin-papon-635884412"
GITHUB = "github.com/fakruuddinpapon-arch"
SOCIALS = "Papon From BD — instagram.com/paponfrombd · facebook.com/paponfrombd · youtube.com/@paponfrombd"

COURSEWORK = (
    "Financial Accounting & Advanced Accountancy; Specialized Accounting & Advanced Company Accounts; "
    "Business Finance & Financial Management; Public Finance & Monetary Theory; Financial Markets & "
    "Institutions; Business Economics & Business Management; Income Tax Law & Practices; Business Law & "
    "Business Environment; Business Statistics & Industrial Relations"
)

SKILLS = [
    ("Commerce & Finance", COURSEWORK),
    ("AI, Tech & Data", "Python, Microsoft Excel, Google Sheets, Power BI & Data Analytics, NumPy, Pandas, "
                        "Matplotlib, Machine Learning Fundamentals, NLP, Revenue Forecasting Concepts, "
                        "AI-driven Accounting Software, RPA, Automated Bookkeeping & Financial Reporting, "
                        "AI Automation & Financial Technology"),
    ("AI in Accounting", "AI in Accounting coursework (IIM Bangalore); AI-powered financial workflows; "
                         "Python-based accounting solutions; AI automation & financial technology"),
    ("Creative & Media", "Graphic Design & Brand Identity, Professional Posters & University Event Designs, "
                         "Book Cover Design, Photography & Visual Storytelling, Photo Editing & Color Grading, "
                         "Video Editing & Ads, Promotional Videos & Digital Advertising, Social Media Content "
                         "Creation, Canva"),
]

EDUCATION = [
    ("B.Com (Hons.) — Banaras Hindu University (BHU), India",
     "Currently pursuing · Bangladeshi international student<br/>"
     "Coursework: Financial Accounting &amp; Advanced Accountancy; Specialized Accounting &amp; Advanced "
     "Company Accounts; Business Finance &amp; Financial Management; Public Finance &amp; Monetary Theory; "
     "Financial Markets &amp; Institutions; Business Economics &amp; Business Management; Income Tax Law &amp; "
     "Practices; Business Law &amp; Business Environment; Business Statistics &amp; Industrial Relations."),
    ("AI in Accounting — Coursework, Indian Institute of Management Bangalore (IIMB)",
     "Coursework completed · Applications of AI in modern financial operations, accounting automation, "
     "AI-driven accounting software and financial technology."),
]

PROJECTS = [
    ("PAPON LedgerWorks", "Final Accounts Automation, Audit &amp; Reconciliation."),
    ("STAR GREEN HEAVEN", "Business Accounting and Sales Management System."),
    ("AI in Accounting", "Python and Google Sheets-based accounting automation, connected to IIM Bangalore coursework."),
    ("Financial Data Analytics", "Python, NumPy, Pandas, Matplotlib and Pyplot-based financial data analysis and visualization."),
    ("Creative Design Portfolio", "Graphic design, brand identity, posters, university event designs and book covers."),
    ("Photography & Video Editing", "Photography, photo editing, color grading, video editing, photo &amp; video ads and social content."),
]


def styles():
    base = getSampleStyleSheet()
    return {
        "name": ParagraphStyle("Name", parent=base["Title"], fontName="Helvetica-Bold",
                               fontSize=24, leading=27, textColor=FOREST_DARK, alignment=TA_LEFT,
                               spaceAfter=4),
        "title": ParagraphStyle("Title", parent=base["Normal"], fontName="Helvetica",
                                fontSize=8.2, leading=11.4, textColor=GOLD, spaceAfter=6),
        "contact": ParagraphStyle("Contact", parent=base["Normal"], fontName="Helvetica",
                                  fontSize=8.2, leading=11.5, textColor=SOFT),
        "h2": ParagraphStyle("H2", parent=base["Normal"], fontName="Helvetica-Bold",
                             fontSize=9.8, leading=12.5, textColor=FOREST, spaceBefore=8, spaceAfter=4,
                             tracking=0.6),
        "body": ParagraphStyle("Body", parent=base["Normal"], fontName="Helvetica",
                               fontSize=8.8, leading=12.6, textColor=INK, spaceAfter=3),
        "small": ParagraphStyle("Small", parent=base["Normal"], fontName="Helvetica",
                                fontSize=8.0, leading=11.4, textColor=SOFT),
        "item": ParagraphStyle("Item", parent=base["Normal"], fontName="Helvetica-Bold",
                               fontSize=9.0, leading=12.0, textColor=INK, spaceAfter=1),
        "project": ParagraphStyle("Project", parent=base["Normal"], fontName="Helvetica",
                                  fontSize=8.3, leading=11.5, textColor=SOFT),
    }


def section(title: str, s: dict):
    return [
        Paragraph(title.upper(), s["h2"]),
        HRFlowable(width="100%", thickness=0.8, color=LINE, spaceBefore=0, spaceAfter=5),
    ]


def build_resume(out_path: Path = OUT) -> Path:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    s = styles()
    doc = SimpleDocTemplate(
        str(out_path), pagesize=A4,
        leftMargin=16 * mm, rightMargin=16 * mm, topMargin=13 * mm, bottomMargin=12 * mm,
        title="Fakru Uddin Papon — Resume",
        author=NAME,
        subject="Resume: B.Com (Hons.) at Banaras Hindu University, Commerce, Finance, AI in Accounting, Data Analytics and Creativity",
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
        ("BOTTOMPADDING", (0, 0), (-1, -1), 2),
    ]))
    story.append(header)
    story.append(HRFlowable(width="100%", thickness=2, color=GOLD, spaceBefore=4, spaceAfter=8))

    # Profile
    story += section("Profile", s)
    story.append(Paragraph(
        "Bangladeshi international student currently pursuing B.Com (Hons.) at Banaras Hindu University (BHU), "
        "India, with AI in Accounting coursework completed from the Indian Institute of Management Bangalore "
        "(IIMB). I aspire to connect Commerce, Finance, Business Management, AI, Technology, Creativity and "
        "International Business — across financial accounting, Python, Excel, Power BI, data analytics, AI "
        "automation, graphic design and photo &amp; video ads.", s["body"]))

    # Education & coursework
    story += section("Education & Coursework", s)
    for title, detail in EDUCATION:
        story.append(Paragraph(title, s["item"]))
        story.append(Paragraph(detail, s["small"]))
        story.append(Spacer(1, 3))

    # Skills
    story += section("Skills & Expertise", s)
    skill_rows = [[Paragraph(f"<b>{area}</b>", s["small"]), Paragraph(items, s["small"])]
                  for area, items in SKILLS]
    skill_table = Table(skill_rows, colWidths=[35 * mm, doc.width - 35 * mm])
    skill_table.setStyle(TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 0),
        ("RIGHTPADDING", (0, 0), (-1, -1), 4),
        ("TOPPADDING", (0, 0), (-1, -1), 2),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
    ]))
    story.append(skill_table)
    story.append(Spacer(1, 1))

    # Projects & practical work
    story += section("Projects & Practical Work", s)
    for name, desc in PROJECTS:
        story.append(Paragraph(f"{name} — <font name='Helvetica' color='#55675c'>{desc}</font>", s["project"]))
        story.append(Spacer(1, 1.5))

    # Vision & open to
    story += section("Vision & Open To", s)
    story.append(Paragraph(
        "<b>THINK GLOBALLY, BUILD INTERNATIONALLY.</b> “Think Globally. Create Fearlessly. Innovate Continuously. "
        "Build Beyond Borders.” Open to International Business Networking, Accounting &amp; Finance Opportunities, "
        "Internships, Creative Freelance Projects, Collaborations and Global Connections. Let's connect, exchange "
        "ideas, and create opportunities together!", s["body"]))

    # Footer note
    story.append(Spacer(1, 5))
    story.append(Paragraph(
        "Resume content reflects the information supplied by Fakru Uddin Papon. Academic and personal projects only; "
        "AI in Accounting is completed coursework from IIM Bangalore, not a degree; no other credentials or "
        "professional experience are claimed.", s["small"]))

    doc.build(story)
    return out_path


if __name__ == "__main__":
    path = build_resume()
    print("Wrote", path)
