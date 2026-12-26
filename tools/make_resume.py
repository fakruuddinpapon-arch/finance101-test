#!/usr/bin/env python3
"""Build the downloadable PDF resume from the supplied portfolio facts only."""
from __future__ import annotations

from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import (
    HRFlowable, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle, KeepTogether,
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
TITLE = "Aspiring Accounting & Finance Professional | Data Analysis | AI in Accounting | Automation"
EMAIL = "fakruuddinpapon@gmail.com"
LINKEDIN = "linkedin.com/in/fakru-uddin-papon-635884412"
GITHUB = "github.com/fakruuddinpapon-arch"
SOCIALS = "Papon From BD — instagram.com/paponfrombd · facebook.com/paponfrombd · youtube.com/@paponfrombd"

SKILLS = [
    ("Accounting & Finance", "Financial Accounting, Financial Reporting, Final Accounts Preparation, Trial Balance, "
                             "Balance Sheet, Profit & Loss Account, Bank Reconciliation, Audit & Financial Analysis"),
    ("Programming & Data Analysis", "Python, NumPy, Matplotlib, Matplotlib Pyplot (plt), Pandas, Google Sheets, "
                                    "Data Cleaning, Data Visualization, Financial Data Analysis"),
    ("AI & Automation", "AI in Accounting, Accounting Automation, AI-powered Financial Workflows, "
                        "Python-based Accounting Solutions"),
    ("Creative Skills", "Canva, Graphic Design, Poster Design, Logo Design, Photography, Video Editing"),
]

PROJECTS = [
    ("PAPON LedgerWorks", "Final Accounts Automation, Audit & Reconciliation."),
    ("STAR GREEN HEAVEN", "Business Accounting and Sales Management System."),
    ("AI in Accounting", "Python and Google Sheets-based accounting automation."),
    ("Financial Data Analytics", "Python, NumPy, Matplotlib and Pyplot-based financial data analysis and visualization."),
    ("Creative Design Portfolio", "Graphic design, posters and branding."),
    ("Photography & Video Editing", "Creative visual storytelling."),
]


def styles():
    base = getSampleStyleSheet()
    return {
        "name": ParagraphStyle("Name", parent=base["Title"], fontName="Helvetica-Bold",
                               fontSize=25, leading=28, textColor=FOREST_DARK, alignment=TA_LEFT,
                               spaceAfter=4),
        "title": ParagraphStyle("Title", parent=base["Normal"], fontName="Helvetica",
                                fontSize=9.4, leading=13, textColor=GOLD, spaceAfter=7),
        "contact": ParagraphStyle("Contact", parent=base["Normal"], fontName="Helvetica",
                                  fontSize=8.4, leading=12, textColor=SOFT),
        "h2": ParagraphStyle("H2", parent=base["Normal"], fontName="Helvetica-Bold",
                             fontSize=10.2, leading=13, textColor=FOREST, spaceBefore=9, spaceAfter=4,
                             tracking=0.6),
        "body": ParagraphStyle("Body", parent=base["Normal"], fontName="Helvetica",
                               fontSize=9.1, leading=13.4, textColor=INK, spaceAfter=4),
        "small": ParagraphStyle("Small", parent=base["Normal"], fontName="Helvetica",
                                fontSize=8.3, leading=12, textColor=SOFT),
        "item": ParagraphStyle("Item", parent=base["Normal"], fontName="Helvetica-Bold",
                               fontSize=9.4, leading=12.4, textColor=INK),
        "project": ParagraphStyle("Project", parent=base["Normal"], fontName="Helvetica",
                                  fontSize=8.9, leading=12.4, textColor=SOFT),
    }


def section(title: str, s: dict):
    return [
        Paragraph(title.upper(), s["h2"]),
        HRFlowable(width="100%", thickness=0.8, color=LINE, spaceBefore=0, spaceAfter=6),
    ]


def build_resume(out_path: Path = OUT) -> Path:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    s = styles()
    doc = SimpleDocTemplate(
        str(out_path), pagesize=A4,
        leftMargin=17 * mm, rightMargin=17 * mm, topMargin=15 * mm, bottomMargin=15 * mm,
        title="Fakru Uddin Papon — Resume",
        author=NAME,
        subject="Resume: Accounting & Finance, Data Analysis, AI in Accounting and Automation",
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
    story.append(HRFlowable(width="100%", thickness=2, color=GOLD, spaceBefore=5, spaceAfter=10))

    # Profile
    story += section("Profile", s)
    story.append(Paragraph(
        "Third-year Accounting & Finance student building practical skills across financial accounting, "
        "financial reporting, Python data analysis and AI-enabled accounting automation. Experience consists "
        "of academic projects only.", s["body"]))

    # Education
    story += section("Education", s)
    story.append(Paragraph("Bachelor's Degree — Accounting & Finance", s["item"]))
    story.append(Paragraph("Third Year Student", s["small"]))
    story.append(Spacer(1, 3))

    # Skills
    story += section("Technical Skills", s)
    skill_rows = [[Paragraph(f"<b>{area}</b>", s["small"]), Paragraph(items, s["small"])]
                  for area, items in SKILLS]
    skill_table = Table(skill_rows, colWidths=[43 * mm, doc.width - 43 * mm])
    skill_table.setStyle(TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 0),
        ("RIGHTPADDING", (0, 0), (-1, -1), 4),
        ("TOPPADDING", (0, 0), (-1, -1), 2.5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 2.5),
    ]))
    story.append(skill_table)
    story.append(Spacer(1, 2))

    # Experience note
    story += section("Experience", s)
    story.append(Paragraph("Academic Projects Only", s["body"]))

    # Projects
    story += section("Academic Projects", s)
    for name, desc in PROJECTS:
        story.append(Paragraph(name, s["item"]))
        story.append(Paragraph(desc, s["project"]))
        story.append(Spacer(1, 2.5))

    # Footer note
    story.append(Spacer(1, 6))
    story.append(Paragraph(
        "Resume content reflects the information supplied by Fakru Uddin Papon. Academic projects only; "
        "no professional experience, certificates or results are claimed beyond the details listed above.",
        s["small"]))

    doc.build(story)
    return out_path


if __name__ == "__main__":
    path = build_resume()
    print("Wrote", path)
