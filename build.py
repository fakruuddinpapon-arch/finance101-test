#!/usr/bin/env python3
"""Build the Fakru Uddin Papon portfolio + accounting lab from data/accounting_dataset.csv.

Usage:
    python build.py

Stdlib only. Reads the CSV dataset, recalculates every solution with
accounting_engine.calculate() to validate the published answers, then writes
the multi-page site into site/.
"""
from __future__ import annotations

import csv
import html
import json
import math
import shutil
from collections import Counter
from pathlib import Path

from accounting_engine import calculate, inr

ROOT = Path(__file__).resolve().parent
DATA_CSV = ROOT / "data" / "accounting_dataset.csv"
TEMPLATE_CSV = ROOT / "data" / "upload_trial_balance_template.csv"
CERT_CSV = ROOT / "data" / "certificates.csv"
SAMPLE_INVOICES_CSV = ROOT / "data" / "sample_invoices.csv"
INVOICE_COLUMNS = ("invoice_no", "date", "vendor", "amount", "tax", "total")
LARGE_INVOICE_THRESHOLD = 100000.0  # ₹1,00,000 or more total is flagged as unusually large in the demo.
CERT_COLUMNS = ("category", "title", "issuer", "date", "status", "file", "verify_link")
ASSETS = ROOT / "assets"
SITE = ROOT / "site"
LOGO_FILE = ASSETS / "logo.png"
VINE_FILE = ASSETS / "vine-border.png"

BRAND = "Fakru Uddin Papon"
SITE_TITLE = "Fakru Uddin Papon — Accounting, Finance & AI Portfolio"
ROLE = (
    "B.Com (Hons.) Student at Banaras Hindu University | Accounting, Finance & Business Management | "
    "AI in Accounting Coursework | Python, Excel & Power BI | Data Analytics & AI Automation | "
    "Graphic Designer | Photo & Video Ads"
)
EMAIL = "fakruuddinpapon@gmail.com"
LINKEDIN_URL = "https://linkedin.com/in/fakru-uddin-papon-635884412"
GITHUB_URL = "https://github.com/fakruuddinpapon-arch"
INSTAGRAM_URL = "https://www.instagram.com/paponfrombd/"
FACEBOOK_URL = "https://www.facebook.com/paponfrombd"
YOUTUBE_URL = "https://www.youtube.com/@paponfrombd"
SOCIAL_CHANNELS = [
    ("instagram", "Instagram", "Papon From BD", "@paponfrombd", INSTAGRAM_URL),
    ("facebook", "Facebook", "Papon From BD", "facebook.com/paponfrombd", FACEBOOK_URL),
    ("youtube", "YouTube", "Papon From BD", "@paponfrombd", YOUTUBE_URL),
]
SITE_URL = "https://fakruuddinpapon-arch.github.io/finance101-test/"
META_DESCRIPTION = (
    "Fakru Uddin Papon — B.Com (Hons.) student at BHU. Accounting lab, AI in Accounting, Python for "
    "finance, invoice processing and financial reporting."
)

# BHU Samarth programme curriculum shown in the supplied screenshots (Semesters 1–5).
BHU_SEMESTERS = [
    {
        "semester": "Semester 1",
        "term": "July 2024",
        "courses": [
            ("COMMJ11", "Financial Accounting", "Major", "4.0"),
            ("COMMN11", "Business Economics", "Minor", "4.0"),
            ("COMSE11", "Business Entrepreneurship", "SEC", "3.0"),
            ("ENVVA11", "Environmental Sciences", "VAC", "2.0"),
            ("AYUVA11", "Ayurveda: Traditional Health Care & Management Principles", "VAC", "2.0"),
            ("ENGAE11", "Writing Skills", "AECC", "2.0"),
            ("VYAMD11", "संस्कृतशिक्षणम्", "MDC", "3.0"),
        ],
    },
    {
        "semester": "Semester 2",
        "term": "January 2025",
        "courses": [
            ("COMMJ21", "Business Finance", "Major", "4.0"),
            ("COMMN21", "Business Management", "Minor", "4.0"),
            ("COMSE21", "Monetary Theory", "SEC", "3.0"),
            ("ENGAE21", "Listening and Speaking Skills", "AECC", "2.0"),
            ("DHAMD21", "तत्त्व विज्ञानम्", "MDC", "3.0"),
            ("AYUVA21", "Ayurveda: Traditional Health Care & Management Principles", "VAC", "2.0"),
            ("YOGVA21", "योग मूल्यपरक पाठ्यक्रम", "VAC", "2.0"),
        ],
    },
    {
        "semester": "Semester 3",
        "term": "July 2025",
        "courses": [
            ("COMMJ31", "Fundamentals of Marketing", "Major", "4.0"),
            ("COMMJ32", "Human Resource Management", "Major", "4.0"),
            ("COMMV31", "Specialised Accounting", "Minor", "4.0"),
            ("COMSE31", "Public Finance", "SEC", "3.0"),
            ("ENGAE31", "Reading Skills", "AECC", "2.0"),
            ("SOCMD31", "Cinema and Society", "MDC", "3.0"),
        ],
    },
    {
        "semester": "Semester 4",
        "term": "January 2026",
        "courses": [
            ("COMMJ41", "Advanced Accountancy", "Major", "4.0"),
            ("COMMJ42", "Financial Management", "Major", "4.0"),
            ("COMMJ43", "Marketing Strategy", "Major", "3.0"),
            ("COMMJ44", "Industrial Relations", "Major", "3.0"),
            ("COMMN41", "Business Statistics", "Minor", "4.0"),
            ("ENGAE41", "Academic Writing", "AECC", "2.0"),
        ],
    },
    {
        "semester": "Semester 5",
        "term": "July 2026",
        "courses": [
            ("COMMJ51", "Advanced Company Accounts", "Major", "4.0"),
            ("COMMJ52", "Business Environment", "Major", "4.0"),
            ("COMMJ53", "Business Law", "Major", "3.0"),
            ("COMMJ55", "Financial Markets & Institutions", "Major", "3.0"),
            ("COMMV51", "Income Tax Law & Practices", "Minor", "4.0"),
            ("COMIN51", "Internship", "SEC", "2.0"),
        ],
    },
]

# IIM Bangalore SWAYAM course completed by Fakru Uddin Papon (8-week outline supplied by the user).
IIMB_COURSE = {
    "title": "AI in Accounting",
    "provider": "Indian Institute of Management Bangalore (IIMB)",
    "platform": "SWAYAM",
    "status": "Completed",
    "description": (
        "This course explores the integration of Artificial Intelligence (AI) into the field of accounting, "
        "emphasising its transformative impact on traditional accounting practices. It covers fundamental "
        "accounting principles and progresses to advanced topics including AI-driven bookkeeping, financial "
        "analysis and strategic planning. Learners gain hands-on experience with AI tools, learn to implement "
        "and manage different systems through AI, and understand the ethical implications of AI in accounting."
    ),
    "weeks": [
        ("Week 1", "Introduction to Accounting",
         "Understanding debits and credits, financial statements, accrual accounting and adjusting entries."),
        ("Week 2", "AI in Bookkeeping and Tax",
         "AI in tax preparation; the role and potential of AI in accounting; how AI can automate bookkeeping and tax preparation."),
        ("Week 3", "AI Applications in Accounting, RPA and AI",
         "Using AI tools — Fathom, Digits, Canopy, Karbon, AI and Keeper — in accounting tasks."),
        ("Week 4", "AI Models for Accounting",
         "Understanding an AI model to address a specific issue in accounting; using GPT and API to create AI models for accounting."),
        ("Week 5", "Implementing and Managing AI Systems",
         "Implementing a simple cloud-based system for AI in accounting; managing data to derive and communicate analytics outcomes."),
        ("Week 6", "AI in Financial Analysis and Strategic Planning",
         "Using AI for financial forecasting; AI in risk management and compliance; strategic planning with AI insights."),
        ("Week 7", "Integrating AI Tools into Existing Systems",
         "Applying AI tools to existing workflows to maximise productivity and client satisfaction; creating a project plan for AI integration; case study on successful AI integration in accounting firms."),
        ("Week 8", "Ethical and Practical Considerations in AI for Accounting",
         "Analysing the ethical implications of AI in accounting; proposing a solution to a real-world accounting problem using AI tools."),
    ],
}

SKILL_GROUPS = [
    {
        "key": "accounting",
        "label": "Accounting, Finance & Commerce",
        "icon": "library",
        "tone": "",
        "blurb": "BHU Commerce coursework across Semesters 1–5 — financial and advanced accounting, business finance, marketing, management, taxation, law, economics and statistics.",
        "skills": [
            "Financial Accounting & Advanced Accountancy",
            "Specialized Accounting & Advanced Company Accounts",
            "Business Finance & Financial Management",
            "Public Finance & Monetary Theory",
            "Financial Markets & Institutions",
            "Business Economics & Business Management",
            "Income Tax Law & Practices",
            "Business Law & Business Environment",
            "Business Statistics & Industrial Relations",
            "Business Entrepreneurship",
            "Fundamentals of Marketing",
            "Human Resource Management",
            "Marketing Strategy",
            "Final Accounts Preparation",
            "Trial Balance",
            "Balance Sheet",
            "Profit & Loss Account",
            "Bank Reconciliation",
            "Audit & Financial Analysis",
        ],
    },
    {
        "key": "programming",
        "label": "AI, Technology & Data Analytics",
        "icon": "code",
        "tone": "amber",
        "blurb": "Python, spreadsheets, Power BI and analytics for financial data, reporting and forecasting.",
        "skills": [
            "Python",
            "Microsoft Excel",
            "Google Sheets",
            "Power BI & Data Analytics",
            "NumPy",
            "Pandas",
            "Matplotlib",
            "Matplotlib Pyplot (plt)",
            "Machine Learning Fundamentals",
            "Natural Language Processing (NLP)",
            "Data Cleaning & Visualization",
            "Financial Data Analysis",
            "Revenue Forecasting Concepts",
        ],
    },
    {
        "key": "ai",
        "label": "AI in Accounting & Automation",
        "icon": "spark",
        "tone": "blue",
        "blurb": "AI in Accounting course completed at IIM Bangalore (SWAYAM) — AI bookkeeping and tax, RPA, AI tools, GPT & API models, cloud systems, forecasting, risk, integration and ethics.",
        "skills": [
            "AI in Accounting — IIM Bangalore (SWAYAM)",
            "AI in Bookkeeping & Tax Preparation",
            "Robotic Process Automation (RPA)",
            "RPA & AI",
            "AI Tools: Fathom, Digits, Canopy, Karbon, AI and Keeper",
            "GPT & API for Accounting Models",
            "Cloud-based AI Accounting Systems",
            "AI in Financial Forecasting",
            "Risk Management & Compliance with AI",
            "Strategic Planning with AI Insights",
            "AI Integration & Change Management",
            "AI Ethics in Accounting",
            "AI-driven Accounting Software",
            "Automated Bookkeeping",
            "Automated Financial Reporting",
            "AI-powered Financial Workflows",
            "Python-based Accounting Solutions",
            "AI Automation & Financial Technology",
        ],
    },
    {
        "key": "creative",
        "label": "Creative & Digital Expertise",
        "icon": "palette",
        "tone": "amber",
        "blurb": "Graphic design, brand identity, photography, editing and digital advertising for brands, university events and social media.",
        "skills": [
            "Graphic Design & Brand Identity",
            "Professional Posters & University Event Designs",
            "Book Cover Design",
            "Photography & Visual Storytelling",
            "Photo Editing & Color Grading",
            "Video Editing & Ads",
            "Promotional Videos & Digital Advertising",
            "Social Media Content Creation",
            "Canva",
            "Logo Design",
        ],
    },
]

PROJECTS = [
    {
        "id": "papon-ledgerworks",
        "name": "PAPON LedgerWorks",
        "category": "Accounting & Finance",
        "icon": "calculator",
        "tone": "",
        "description": "Final Accounts Automation, Audit & Reconciliation.",
        "detail": (
            "An academic accounting automation project centred on final accounts preparation, "
            "audit checks and reconciliation. Explore the live lab below for 7 worked final-account "
            "problems, a browser auto-calculator and visual insights built on the same domain."
        ),
        "tags": ["Final Accounts", "Audit", "Reconciliation", "Automation"],
        "links": [("Explore the live lab", "#studio", "library"),
                  ("Problem library", "browse.html", "table"),
                  ("Auto-calculator", "calculator.html", "calculator"),
                  ("Visual insights", "insights.html", "chart")],
    },
    {
        "id": "star-green-heaven",
        "name": "STAR GREEN HEAVEN",
        "category": "Accounting & Finance",
        "icon": "briefcase",
        "tone": "amber",
        "description": "Business Accounting and Sales Management System.",
        "detail": (
            "An academic project focused on business accounting and sales management workflows."
        ),
        "tags": ["Business Accounting", "Sales Management", "Records"],
        "links": [],
    },
    {
        "id": "ai-in-accounting",
        "name": "AI in Accounting",
        "category": "AI & Automation",
        "icon": "spark",
        "tone": "blue",
        "description": "Python and Google Sheets-based accounting automation, connected to AI in Accounting coursework at IIM Bangalore.",
        "detail": (
            "An exploration of accounting automation using Python and Google Sheets, connected to "
            "AI in Accounting coursework from the Indian Institute of Management Bangalore (IIMB). "
            "The focus is on repeatable workflows that reduce manual handling of accounting data."
        ),
        "tags": ["Python", "Google Sheets", "AI in Accounting", "Accounting Automation"],
        "links": [("Explore AI in Accounting", "ai-in-accounting.html", "spark"),
                  ("Invoice processing demo", "invoice-processing.html", "file"),
                  ("Related: PAPON LedgerWorks", "#accounting-projects", "calculator")],
    },
    {
        "id": "financial-data-analytics",
        "name": "Financial Data Analytics",
        "category": "Python & Data Analytics",
        "icon": "chart",
        "tone": "",
        "description": "Python, NumPy, Matplotlib and Pyplot-based financial data analysis and visualization.",
        "detail": (
            "A data-analytics project using Python, NumPy, Pandas and Matplotlib.pyplot to compute "
            "financial measures and turn a sample dataset into readable charts and summary metrics."
        ),
        "tags": ["Python", "NumPy", "Matplotlib", "Pyplot (plt)", "Pandas"],
        "links": [("View analysis showcase", "#analytics", "chart"),
                  ("Download demo script", "assets/analytics_demo.py", "download")],
    },
    {
        "id": "creative-design-portfolio",
        "name": "Creative Design Portfolio",
        "category": "Creative",
        "icon": "palette",
        "tone": "amber",
        "description": "Graphic design, brand identity, posters, university event creatives and book covers.",
        "detail": (
            "Creative design work spanning graphic design and brand identity, professional posters "
            "and university event designs, book cover design and logo design using Canva."
        ),
        "tags": ["Canva", "Graphic Design", "Brand Identity", "Poster Design", "Book Cover Design"],
        "links": [],
    },
    {
        "id": "photography-video-editing",
        "name": "Photography & Video Editing",
        "category": "Creative",
        "icon": "camera",
        "tone": "blue",
        "description": "Photography, photo editing, video editing, photo & video ads and promotional content.",
        "detail": (
            "Visual storytelling through photography, photo editing and color grading, video editing, "
            "promotional videos, digital advertising and social media content creation."
        ),
        "tags": ["Photography", "Photo Editing", "Color Grading", "Video Editing", "Digital Ads"],
        "links": [],
    },
]

DIFF_CLASS = {"easy": "pill-easy", "medium": "pill-medium", "hard": "pill-hard"}


# ---------------------------------------------------------------------------
# Small helpers
# ---------------------------------------------------------------------------
def esc(value) -> str:
    return html.escape(str(value if value is not None else ""), quote=True)


def money(value) -> str:
    value = float(value or 0)
    return ("\u2212\u20b9" if value < 0 else "\u20b9") + inr(abs(value))


def signed_amount(value) -> str:
    value = float(value or 0)
    return "(" + money(abs(value)) + ")" if value < 0 else money(value)


def pct(value) -> str:
    value = float(value or 0)
    text = f"{value:.2f}".rstrip("0").rstrip(".")
    return (text or "0") + "%"


def compact_money(value) -> str:
    value = float(value or 0)
    a = abs(value)
    sign = "\u2212" if value < 0 else ""
    if a >= 1e7:
        num = a / 1e7
        return f"{sign}\u20b9{num:.{0 if a % 1e7 == 0 else 1}f}".rstrip("0").rstrip(".") + " Cr"
    if a >= 1e5:
        num = a / 1e5
        return f"{sign}\u20b9{num:.{0 if a % 1e5 == 0 else 1}f}".rstrip("0").rstrip(".") + " L"
    if a >= 1e3:
        num = a / 1e3
        return f"{sign}\u20b9{num:.{0 if a % 1e3 == 0 else 1}f}".rstrip("0").rstrip(".") + "k"
    return f"{sign}\u20b9{a:.0f}"


ICONS = {
    "logo": '<path d="M5 4.5A2.5 2.5 0 0 1 7.5 2H19v17.5H7.5A2.5 2.5 0 0 0 5 22z"/><path d="M5 19.5A2.5 2.5 0 0 1 7.5 17H19"/><path d="M9 6.5h6M9 10h4"/>',
    "library": '<path d="M4 19.5V5a2 2 0 0 1 2-2h12v16H6a2 2 0 0 0-2 2.5z"/><path d="M4 19.5A2.5 2.5 0 0 1 6.5 17H18"/><path d="M8 7h6M8 10.5h4"/>',
    "upload": '<path d="M12 16V4"/><path d="m7 9 5-5 5 5"/><path d="M4 16v3a1 1 0 0 0 1 1h14a1 1 0 0 0 1-1v-3"/>',
    "calculator": '<rect x="4" y="2.5" width="16" height="19" rx="2.5"/><path d="M8 6.5h8"/><path d="M8 11h.01M12 11h.01M16 11h.01M8 15h.01M12 15h.01M16 15h.01M8 18.5h.01M12 18.5h.01M16 18.5h.01"/>',
    "chart": '<path d="M3 3v18h18"/><path d="M7 15l4-4 3 3 6-7"/><path d="M17 7h3v3"/>',
    "search": '<circle cx="11" cy="11" r="7"/><path d="m20 20-3.2-3.2"/>',
    "filter": '<path d="M4 5h16l-6 7.5V19l-4 1.5v-8z"/>',
    "download": '<path d="M12 4v12"/><path d="m7 11 5 5 5-5"/><path d="M4 20h16"/>',
    "check": '<path d="m4 12.5 5 5L20 6.5"/>',
    "spark": '<path d="M12 3l1.9 5.1L19 10l-5.1 1.9L12 17l-1.9-5.1L5 10l5.1-1.9z"/><path d="M19 16l.8 2.2L22 19l-2.2.8L19 22l-.8-2.2L16 19l2.2-.8z"/>',
    "shield": '<path d="M12 3 5 6v5c0 4.4 2.9 8.3 7 9.5 4.1-1.2 7-5.1 7-9.5V6z"/><path d="m9 12 2 2 4-4"/>',
    "printer": '<path d="M6 9V3h12v6"/><rect x="3" y="9" width="18" height="8" rx="2"/><path d="M7 14h10v7H7z"/>',
    "arrow": '<path d="M5 12h14"/><path d="m13 6 6 6-6 6"/>',
    "refresh": '<path d="M3 12a9 9 0 0 1 15.5-6.2L21 8"/><path d="M21 3v5h-5"/><path d="M21 12a9 9 0 0 1-15.5 6.2L3 16"/><path d="M3 21v-5h5"/>',
    "plus": '<path d="M12 5v14M5 12h14"/>',
    "table": '<rect x="3" y="4" width="18" height="16" rx="2"/><path d="M3 9h18M3 14h18M9 4v16"/>',
    "info": '<circle cx="12" cy="12" r="9"/><path d="M12 11v5"/><path d="M12 7.5h.01"/>',
    "warn": '<path d="M12 3 2.5 20h19z"/><path d="M12 9v5"/><path d="M12 17h.01"/>',
    "file": '<path d="M6 2.5h8L20 8.5v13H6z"/><path d="M14 2.5v6h6"/><path d="M9 13h7M9 17h5"/>',
    "code": '<path d="m8 6-5 6 5 6"/><path d="m16 6 5 6-5 6"/><path d="m13.5 4-3 16"/>',
    "briefcase": '<rect x="3" y="7" width="18" height="13" rx="2"/><path d="M8 7V5a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2"/><path d="M3 13h18"/>',
    "palette": '<path d="M12 3a9 9 0 1 0 0 18h1.5a2.5 2.5 0 0 0 0-5H12a2 2 0 0 1 0-4h3a5 5 0 0 0 0-9z"/><circle cx="7.5" cy="11" r="1"/><circle cx="10" cy="7.5" r="1"/><circle cx="14" cy="7" r="1"/>',
    "camera": '<path d="M4 7h3l1.5-2h7L17 7h3a1 1 0 0 1 1 1v10a1 1 0 0 1-1 1H4a1 1 0 0 1-1-1V8a1 1 0 0 1 1-1z"/><circle cx="12" cy="13" r="3.5"/>',
    "mail": '<rect x="3" y="5" width="18" height="14" rx="2"/><path d="m3.5 7 8.5 6 8.5-6"/>',
    "linkedin": '<rect x="3" y="3" width="18" height="18" rx="3"/><path d="M8 10.5V17"/><path d="M8 7.5h.01"/><path d="M12 17v-4a2.5 2.5 0 0 1 5 0v4"/><path d="M12 10.5V17"/>',
    "github": '<path d="M9 19c-4.3 1.3-4.3-2.2-6-2.5"/><path d="M15 21v-3.5c0-1 .1-1.4-.5-2 2.8-.3 5.5-1.4 5.5-6a4.6 4.6 0 0 0-1.3-3.2 4.2 4.2 0 0 0-.1-3.2s-1.1-.3-3.5 1.3a12 12 0 0 0-6.2 0C6.5 1.7 5.4 2 5.4 2a4.2 4.2 0 0 0-.1 3.2A4.6 4.6 0 0 0 4 8.5c0 4.6 2.7 5.7 5.5 6-.6.6-.6 1.2-.5 2V21"/>',
    "instagram": '<rect x="3" y="3" width="18" height="18" rx="5"/><circle cx="12" cy="12" r="4"/><path d="M17.5 6.5h.01"/>',
    "facebook": '<path d="M14.5 8.5H17V5h-2.5A3.5 3.5 0 0 0 11 8.5V11H8.5v3.5H11V21h3.5v-6.5H17l.6-3.5H14.5V9.2c0-.4.2-.7.7-.7z"/>',
    "youtube": '<rect x="2.5" y="5.5" width="19" height="13" rx="4"/><path d="m10 9.5 5 2.5-5 2.5z"/>',
    "pin": '<path d="M12 21s7-5.6 7-11a7 7 0 1 0-14 0c0 5.4 7 11 7 11z"/><circle cx="12" cy="10" r="2.5"/>',
    "graduation": '<path d="m2 9 10-5 10 5-10 5z"/><path d="M6 11.5V16c0 1.4 2.7 3 6 3s6-1.6 6-3v-4.5"/><path d="M22 9v6"/>',
    "copy": '<rect x="9" y="9" width="11" height="11" rx="2"/><path d="M5 15H4a1 1 0 0 1-1-1V4a1 1 0 0 1 1-1h10a1 1 0 0 1 1 1v1"/>',
    "target": '<circle cx="12" cy="12" r="9"/><circle cx="12" cy="12" r="5"/><circle cx="12" cy="12" r="1.5"/>',
    "trend": '<path d="m3 17 6-6 4 4 8-8"/><path d="M15 7h6v6"/>',
    "award": '<circle cx="12" cy="9" r="6"/><path d="m8.5 14-1.5 7 5-3 5 3-1.5-7"/>',
    "pen": '<path d="M4 20h4L20 8l-4-4L4 16z"/><path d="m14 6 4 4"/>',
    "film": '<rect x="3" y="4" width="18" height="16" rx="2"/><path d="M7 4v16M17 4v16M3 9h4M3 15h4M17 9h4M17 15h4"/>',
    "layers": '<path d="m12 3 9 5-9 5-9-5z"/><path d="m3 13 9 5 9-5"/><path d="m3 17 9 5 9-5"/>',
    "bell": '<path d="M6 9a6 6 0 0 1 12 0c0 4 1.5 5.5 2 6.5H4c.5-1 2-2.5 2-6.5z"/><path d="M10 18.5a2 2 0 0 0 4 0"/>',
}


def icon(name: str, size: int | None = None) -> str:
    style = f' style="width:{size}px;height:{size}px"' if size else ""
    return (f'<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" '
            f'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"{style}>{ICONS[name]}</svg>')


# ---------------------------------------------------------------------------
# Dataset loading + validation
# ---------------------------------------------------------------------------
REQUIRED_COLUMNS = [
    "id", "title", "business", "proprietor", "period_end", "currency", "difficulty",
    "topic", "source", "concepts", "scenario", "adjustment_text", "trial_balance_json",
    "adjustments_json", "answers_json", "total_debit", "gross_profit", "net_profit",
    "balance_sheet_total",
]


def load_dataset(path: Path = DATA_CSV) -> list[dict]:
    if not path.exists():
        raise SystemExit(f"Dataset not found: {path}\nRun 'python tools/seed_dataset.py' first.")
    with path.open(encoding="utf-8-sig", newline="") as fh:
        reader = csv.DictReader(fh)
        missing = [c for c in REQUIRED_COLUMNS if c not in (reader.fieldnames or [])]
        if missing:
            raise SystemExit("Dataset is missing column(s): " + ", ".join(missing))
        raw_rows = list(reader)
    if not raw_rows:
        raise SystemExit("Dataset has no problem rows.")

    problems, errors, seen = [], [], set()
    for line_no, row in enumerate(raw_rows, start=2):
        pid = (row.get("id") or "").strip()
        label = pid or f"line {line_no}"
        try:
            if not pid:
                raise ValueError("id is empty")
            if pid in seen:
                raise ValueError("duplicate id")
            seen.add(pid)
            title = (row.get("title") or "").strip()
            if not title:
                raise ValueError("title is empty")
            try:
                tb = json.loads(row["trial_balance_json"])
                adjustments = json.loads(row["adjustments_json"])
            except json.JSONDecodeError as exc:
                raise ValueError(f"invalid JSON: {exc}") from exc
            if not isinstance(tb, list) or not isinstance(adjustments, list):
                raise ValueError("trial_balance_json and adjustments_json must be JSON arrays")

            proprietor = (row.get("proprietor") or "").strip()
            solution = calculate(tb, adjustments, proprietor=proprietor)
            summary = solution["summary"]

            # The published answers must match a fresh run of the engine.
            stored_answers = json.loads(row.get("answers_json") or "null")
            if stored_answers is not None and stored_answers != solution:
                raise ValueError("answers_json does not match a fresh engine calculation; rerun tools/seed_dataset.py")
            for col, key in (("total_debit", "total_debit"), ("gross_profit", "gross_profit"),
                             ("net_profit", "net_profit"), ("balance_sheet_total", "balance_sheet_total")):
                try:
                    stated = float(row[col])
                except (TypeError, ValueError) as exc:
                    raise ValueError(f"{col} is not numeric") from exc
                if abs(stated - float(summary[key])) > 0.005:
                    raise ValueError(f"{col}={stated} but engine gives {summary[key]}")

            difficulty = (row.get("difficulty") or "Medium").strip().title()
            if difficulty.lower() not in DIFF_CLASS:
                difficulty = "Medium"
            adjustment_text = [x.strip() for x in (row.get("adjustment_text") or "").split("||") if x.strip()]
            problems.append({
                "id": pid,
                "title": title,
                "business": (row.get("business") or proprietor or "Sole proprietor").strip(),
                "proprietor": proprietor,
                "periodEnd": (row.get("period_end") or "").strip(),
                "currency": (row.get("currency") or "INR").strip(),
                "difficulty": difficulty,
                "topic": (row.get("topic") or "Final Accounts").strip(),
                "source": (row.get("source") or "Work Portfolio").strip(),
                "concepts": [x.strip() for x in (row.get("concepts") or "").split("|") if x.strip()],
                "scenario": (row.get("scenario") or "").strip(),
                "adjustmentText": adjustment_text,
                "trialBalance": tb,
                "adjustments": adjustments,
                "solution": solution,
                "summary": summary,
            })
        except Exception as exc:  # noqa: BLE001 - report dataset rows clearly
            errors.append(f"{label}: {exc}")
    if errors:
        raise SystemExit("Dataset validation failed:\n  - " + "\n  - ".join(errors))
    return problems


# ---------------------------------------------------------------------------
# Certificates (data/certificates.csv)
# ---------------------------------------------------------------------------
CERT_TABS = [
    ("academic", "Academic Certificates", "Academic"),
    ("extracurricular", "Extra-Curricular Certificates", "Extra-Curricular"),
]
CERT_IMAGE_EXT = (".png", ".jpg", ".jpeg", ".webp", ".gif", ".svg", ".avif")


def _slug_category(value: str) -> str:
    return "".join(ch for ch in (value or "").lower() if ch.isalnum())


def load_certificates(path: Path = CERT_CSV) -> dict[str, list[dict]]:
    """Read certificate entries from data/certificates.csv and group them by tab.

    An absent or header-only CSV is valid: both tabs then show "Coming soon".
    """
    groups: dict[str, list[dict]] = {"Academic": [], "Extra-Curricular": []}
    if not path.exists():
        return groups
    with path.open(encoding="utf-8-sig", newline="") as fh:
        reader = csv.DictReader(fh)
        fieldnames = [(name or "").strip() for name in (reader.fieldnames or [])]
        missing = [col for col in CERT_COLUMNS if col not in fieldnames]
        if missing:
            raise SystemExit("Certificates CSV is missing column(s): " + ", ".join(missing))
        for line_no, row in enumerate(reader, start=2):
            entry = {col: (row.get(col) or "").strip() for col in CERT_COLUMNS}
            if not any(entry.values()):
                continue
            key = _slug_category(entry["category"])
            if key.startswith("academic"):
                group = "Academic"
            elif key.startswith("extra") or "curric" in key:
                group = "Extra-Curricular"
            else:
                raise SystemExit(
                    f"Certificates CSV line {line_no}: category must be 'Academic' or "
                    f"'Extra-Curricular' (got {entry['category']!r})."
                )
            if not entry["title"]:
                raise SystemExit(f"Certificates CSV line {line_no}: title is empty.")
            groups[group].append(entry)
    return groups


def safe_href(value: str) -> str:
    """Reject script-bearing URLs; allow https/http, mailto and relative file paths."""
    href = (value or "").strip()
    if not href:
        return ""
    low = href.lower()
    if low.startswith(("javascript:", "vbscript:", "data:")):
        return ""
    return href


def _cert_is_image(href: str) -> bool:
    clean = href.split("?", 1)[0].split("#", 1)[0].lower()
    return clean.endswith(CERT_IMAGE_EXT)


def cert_status_pill(status: str) -> str:
    text = (status or "").strip()
    if not text:
        return ""
    low = text.lower()
    if low == "completed":
        cls = "pill-green"
    elif low == "exam pending":
        cls = "pill-amber"
    else:
        cls = "pill-outline"
    return f'<span class="pill {cls}">{esc(text)}</span>'


def certificate_card_html(entry: dict) -> str:
    title = esc(entry["title"])
    file_href = safe_href(entry["file"])
    verify_href = safe_href(entry["verify_link"])
    if file_href and _cert_is_image(file_href):
        thumb = (
            f'<div class="cert-thumb"><img src="{esc(file_href)}" '
            f'alt="{title} certificate thumbnail" loading="lazy" decoding="async"></div>'
        )
    else:
        label = "PDF / document" if file_href else "Preview not uploaded"
        thumb = (
            f'<div class="cert-thumb cert-thumb-doc" aria-hidden="true">'
            f'{icon("award", 30)}<span>{label}</span></div>'
        )
    meta = " · ".join(part for part in (esc(entry["issuer"]), esc(entry["date"])) if part)
    meta_html = f'<p class="cert-meta">{meta}</p>' if meta else ""
    status_html = cert_status_pill(entry["status"])
    actions = []
    view_href = file_href or verify_href
    if view_href:
        actions.append(
            f'<a class="btn btn-primary btn-sm" href="{esc(view_href)}" target="_blank" '
            f'rel="noopener noreferrer">{icon("file", 15)} View</a>'
        )
    else:
        actions.append('<button class="btn btn-primary btn-sm" type="button" disabled>View</button>')
    if verify_href and verify_href != file_href:
        actions.append(
            f'<a class="btn btn-outline btn-sm" href="{esc(verify_href)}" target="_blank" '
            f'rel="noopener noreferrer">Verify</a>'
        )
    return (
        '<article class="card cert-card">'
        f'{thumb}'
        '<div class="cert-body">'
        f'<div class="cert-head">{status_html}</div>'
        f'<h3>{title}</h3>'
        f'{meta_html}'
        f'<div class="cert-actions">{"".join(actions)}</div>'
        '</div></article>'
    )


def certificates_html(groups: dict[str, list[dict]] | None = None) -> str:
    data = load_certificates() if groups is None else groups
    tabs, panels = [], []
    for index, (key, label, group) in enumerate(CERT_TABS):
        entries = data.get(group, [])
        active = index == 0
        tabs.append(
            f'<button class="cert-tab{" active" if active else ""}" type="button" role="tab" '
            f'id="cert-tab-{key}" aria-selected="{"true" if active else "false"}" '
            f'aria-controls="cert-panel-{key}" data-cert-tab="{key}" '
            f'tabindex="{0 if active else -1}">{esc(label)}<b>{len(entries)}</b></button>'
        )
        if entries:
            content = '<div class="cert-grid">' + "".join(certificate_card_html(e) for e in entries) + '</div>'
        else:
            content = (
                '<div class="cert-empty">'
                f'<span class="cert-empty-icon">{icon("award", 28)}</span>'
                '<h3>Coming soon</h3>'
                f'<p>No {esc(label.lower())} have been added yet.</p>'
                '</div>'
            )
        panels.append(
            f'<div class="cert-panel{" active" if active else ""}" id="cert-panel-{key}" role="tabpanel" '
            f'aria-labelledby="cert-tab-{key}" data-cert-panel="{key}"{"" if active else " hidden"}>'
            f'{content}</div>'
        )
    return f'''
  <section class="section" id="certificates">
    <div class="container">
      <div class="section-head">
        <div><span class="eyebrow">Certificates</span><h2>Certificates</h2></div>
        <p class="muted">Academic and extra-curricular certificates, listed with the status shown on each record.</p>
      </div>
      <div class="card cert-board">
        <div class="cert-tabs" role="tablist" aria-label="Certificate categories">{"".join(tabs)}</div>
        {"".join(panels)}
      </div>
    </div>
  </section>'''


# ---------------------------------------------------------------------------
# Shared page chrome
# ---------------------------------------------------------------------------
FAVICON = ("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 64 64'%3E"
           "%3Crect width='64' height='64' rx='16' fill='%23306998'/%3E"
           "%3Cpath d='M19 16h26v34H24a7 7 0 0 0-5 2z' fill='none' stroke='%23ffffff' stroke-width='4' stroke-linejoin='round'/%3E"
           "%3Cpath d='M25 25h13M25 33h9' stroke='%23FFD43B' stroke-width='4' stroke-linecap='round'/%3E%3C/svg%3E")

NAV_ITEMS = [
    ("home", "Home", "index.html"),
    ("about", "About", "index.html#about"),
    ("certificates", "Certificates", "index.html#certificates"),
    ("projects", "Projects", "index.html#projects"),
    ("analytics", "Analytics", "index.html#analytics"),
    ("creative", "Creative", "index.html#creative"),
    ("lab", "Accounting Lab", "browse.html"),
    ("ai", "AI in Accounting", "ai-in-accounting.html"),
    ("resume", "Resume", "resume.html"),
    ("contact", "Contact", "index.html#contact"),
]

LAB_LINKS = [
    ("Problem library", "browse.html"),
    ("Auto-calculator", "calculator.html"),
    ("Visual insights", "insights.html"),
    ("Invoice processing demo", "invoice-processing.html"),
    ("Sample dataset CSV", "data/accounting_dataset.csv"),
    ("Resume PDF", "assets/Fakru_Uddin_Papon_Resume.pdf"),
]

PROFILE_CANDIDATES = ("profile.jpg", "profile.jpeg", "profile.png", "profile.webp")


def profile_image_name() -> str:
    """Use a real portrait from assets/ when supplied; otherwise a branded monogram."""
    for name in PROFILE_CANDIDATES:
        if (ASSETS / name).exists():
            return name
    return "profile-placeholder.svg"


def avatar_attrs(base: str, sizes_css: str) -> str:
    """Serve the sharp 96px / 192px square crops with srcset when available."""
    profile = profile_image_name()
    crops = (ASSETS / "profile-96.jpg", ASSETS / "profile-192.jpg")
    if profile != "profile-placeholder.svg" and all(p.exists() for p in crops):
        return (
            f'src="{base}assets/profile-192.jpg" '
            f'srcset="{base}assets/profile-96.jpg 96w, {base}assets/profile-192.jpg 192w" '
            f'sizes="{sizes_css}"'
        )
    return f'src="{base}assets/{esc(profile)}"'


def brand_mark_html(base: str, sidebar: bool = False) -> str:
    """Use assets/logo.png when supplied; otherwise keep the inline brand monogram."""
    if sidebar and LOGO_FILE.exists():
        return (
            '<span class="brand-mark brand-mark-logo">'
            f'<img src="{base}assets/logo.png" alt="" width="36" height="36"></span>'
        )
    return f'<span class="brand-mark">{icon("logo")}</span>'


NOTIFICATIONS = [
    ("graduation", "Course milestone completed",
     "AI in Accounting (IIMB · SWAYAM) — the 8-week syllabus is now in Education.", "index.html#iimb-course", "Recently"),
    ("library", "Illustration 12 verified",
     "Trial balance, gross profit ₹5,544 and net profit ₹3,318 tie to the textbook solution.", "problems/IL12.html", "Accounting Lab"),
    ("file", "One-page resume refreshed",
     "BHU Semesters 1–5 coursework and the IIMB course are now included.", "resume.html", "Profile"),
]

TOPBAR_LABELS = {
    "home": "Dashboard",
    "lab": "Accounting Lab",
    "ai": "AI in Accounting",
    "invoice": "Invoice Processing",
    "resume": "Resume",
}


def site_header(active: str, base: str) -> str:
    # The invoice demo lives under AI in Accounting, so highlight that sidebar entry.
    nav_active = "ai" if active == "invoice" else active
    links = "".join(
        f'<a href="{base}{href}"{" class=\"active\" aria-current=\"page\"" if key == nav_active else ""}>{label}</a>'
        for key, label, href in NAV_ITEMS
    )
    profile = profile_image_name()
    return (
        '<header class="site-header" id="siteSidebar">'
        '<div class="sidebar-head">'
        f'<a class="brand" href="{base}index.html" aria-label="Fakru Uddin Papon — portfolio home">'
        f'{brand_mark_html(base, sidebar=True)}'
        '<span class="brand-text"><span class="brand-name">Fakru Uddin Papon</span>'
        '<span class="brand-sub">Commerce · Finance · Creativity</span></span>'
        '</a>'
        '<button class="nav-toggle" type="button" aria-label="Toggle navigation" aria-expanded="false" aria-controls="sidebarBody">'
        '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><path d="M4 7h16M4 12h16M4 17h16"/></svg>'
        '</button>'
        '</div>'
        '<div class="sidebar-body" id="sidebarBody">'
        '<div class="sidebar-label">Workspace</div>'
        f'<nav class="nav-links" aria-label="Primary">{links}</nav>'
        '<div class="sidebar-spacer"></div>'
        '<div class="sidebar-label">Profile</div>'
        f'<a class="sidebar-profile" href="{base}resume.html" aria-label="View the resume of Fakru Uddin Papon">'
        f'<img {avatar_attrs(base, "38px")} alt="" width="38" height="38" loading="lazy" decoding="async">'
        '<span class="sidebar-profile-copy"><b>Fakru Uddin Papon</b><small>B.Com (Hons.) · BHU</small></span>'
        '<span class="profile-dot" aria-hidden="true"></span>'
        '</a>'
        '<div class="nav-cta">'
        f'<a class="btn btn-sm" href="{base}assets/Fakru_Uddin_Papon_Resume.pdf" download>{icon("download")} Download resume</a>'
        '</div>'
        '</div>'
        '</header>'
    )


def site_topbar(active: str, base: str, title: str) -> str:
    page_title = "Dashboard" if title == SITE_TITLE else title
    notif_items = "".join(
        f'<a class="notif-item unread" href="{base}{href}">'
        f'<span class="notif-icon">{icon(ic, 16)}</span>'
        f'<span class="notif-copy"><b>{esc(head)}</b><small>{esc(text)}</small></span>'
        f'<span class="notif-time">{esc(when)}</span></a>'
        for ic, head, text, href, when in NOTIFICATIONS
    )
    profile = profile_image_name()
    return (
        '<div class="topbar">'
        '<div class="topbar-title">'
        f'<span class="topbar-kicker">{esc(TOPBAR_LABELS.get(active, "Workspace"))}</span>'
        f'<strong title="{esc(page_title)}">{esc(page_title)}</strong>'
        '</div>'
        f'<form class="topbar-search" action="{base}browse.html" method="get" role="search">'
        f'{icon("search")}'
        '<input type="search" name="q" id="globalSearch" placeholder="Search problems, topics, concepts…" aria-label="Search the accounting library" autocomplete="off">'
        '<button type="submit" class="topbar-search-btn">Search</button>'
        '</form>'
        '<div class="topbar-actions">'
        '<div class="notif-wrap">'
        f'<button class="icon-btn notif-btn" id="notifBtn" type="button" aria-label="Notifications — 3 unread" aria-expanded="false" aria-controls="notifPanel">'
        f'{icon("bell")}<span class="notif-badge" id="notifBadge">3</span></button>'
        '<div class="notif-panel" id="notifPanel" role="region" aria-label="Notifications" hidden>'
        '<div class="notif-head"><div><b>Notifications</b><small>Updates from the portfolio and lab</small></div>'
        '<button class="notif-mark" id="notifMarkRead" type="button">Mark all read</button></div>'
        f'<div class="notif-list">{notif_items}</div>'
        '</div>'
        '</div>'
        f'<a class="topbar-profile" href="{base}resume.html" aria-label="Fakru Uddin Papon — profile">'
        f'<img {avatar_attrs(base, "32px")} alt="" width="32" height="32" decoding="async">'
        '<span><b>Fakru Uddin Papon</b><small>B.Com (Hons.) · BHU</small></span></a>'
        f'<a class="btn btn-primary btn-sm topbar-cta" href="{base}calculator.html">{icon("calculator")} New calculation</a>'
        '</div>'
        '</div>'
    )


def footer_social_links() -> str:
    return "".join(
        f'<a href="{url}" target="_blank" rel="noopener noreferrer" aria-label="{label} — {handle} (Papon From BD)">'
        f'{icon(key)}<span>{label}</span></a>'
        for key, label, _name, handle, url in SOCIAL_CHANNELS
    )


def social_pills_html() -> str:
    return "".join(
        f'<a href="{url}" target="_blank" rel="noopener noreferrer" aria-label="{label} — Papon From BD">{icon(key)} {label}</a>'
        for key, label, _name, _handle, url in SOCIAL_CHANNELS
    )


def social_contact_items() -> str:
    return "".join(
        f'<a class="contact-item" href="{url}" target="_blank" rel="noopener noreferrer">'
        f'<span>{icon(key, 20)}</span><div><small>{label} · Papon From BD</small>'
        f'<b>{handle}</b></div></a>'
        for key, label, _name, handle, url in SOCIAL_CHANNELS
    )


def social_resume_links(icon_size: int = 15) -> str:
    return "".join(
        f'<a href="{url}" target="_blank" rel="noopener noreferrer">{icon(key, icon_size)} {label}: {handle}</a>'
        for key, label, _name, handle, url in SOCIAL_CHANNELS
    )


def site_footer(base: str) -> str:
    portfolio_links = "".join(
        f'<a href="{base}{href}">{label}</a>'
        for key, label, href in NAV_ITEMS if key in {"about", "certificates", "projects", "analytics", "creative", "ai", "resume", "contact"}
    )
    lab_links = "".join(f'<a href="{base}{href}">{label}</a>' for label, href in LAB_LINKS)
    return (
        '<footer class="site-footer"><div class="container">'
        '<div class="footer-grid pf-footer-grid">'
        '<div class="footer-brand">'
        f'<a class="brand" href="{base}index.html"><span class="brand-mark">{icon("logo")}</span>'
        '<span><span class="brand-name">Fakru Uddin Papon</span><span class="brand-sub">Commerce · Finance · Creativity</span></span></a>'
        '<p>Bangladeshi international student pursuing B.Com (Hons.) at Banaras Hindu University, India — '
        'connecting Commerce, Finance, Technology, Creativity and International Business.</p>'
        '<div class="pf-footer-socials">'
        f'<a href="mailto:{EMAIL}" aria-label="Email Fakru Uddin Papon">{icon("mail")}<span>Email</span></a>'
        f'<a href="{LINKEDIN_URL}" target="_blank" rel="noopener noreferrer" aria-label="LinkedIn profile">{icon("linkedin")}<span>LinkedIn</span></a>'
        f'<a href="{GITHUB_URL}" target="_blank" rel="noopener noreferrer" aria-label="GitHub profile">{icon("github")}<span>GitHub</span></a>'
        + footer_social_links()
        + '</div>'
        '</div>'
        f'<div class="footer-col"><h4>Portfolio</h4><div class="footer-links pf-footer-links">{portfolio_links}</div></div>'
        f'<div class="footer-col"><h4>Accounting Lab</h4><div class="footer-links pf-footer-links">{lab_links}</div></div>'
        '</div>'
        '<div class="footer-meta"><span>© 2026 Fakru Uddin Papon · Built with Python + vanilla JavaScript — no trackers, no CDN, works offline.</span>'
        '<span>Academic and personal projects only. Illustration 12 transcribed from supplied textbook photos; practice sets are original problems.</span></div>'
        '</div></footer>'
    )


def social_image_url() -> str:
    """Absolute URL of the image used for Open Graph / Twitter cards."""
    for name in ("profile.jpg", "profile-192.jpg", "profile-placeholder.svg"):
        if (ASSETS / name).exists():
            return SITE_URL + "assets/" + name
    return SITE_URL + "assets/profile-placeholder.svg"


def page(title: str, description: str, active: str, base: str, body: str, body_class: str = "",
         canonical: str = "", topbar_title: str = "") -> str:
    full_title = title if (title == SITE_TITLE or title.startswith(BRAND)) else f"{title} · {BRAND}"
    page_class = " ".join(part for part in (body_class, "has-vine" if VINE_FILE.exists() else "") if part)
    cls = f' class="{page_class}"' if page_class else ""
    body = body.replace("<main>", '<main id="main" tabindex="-1">', 1)
    favicon_tag = (f'<link rel="icon" type="image/png" href="{base}assets/logo.png">' if LOGO_FILE.exists()
                   else f'<link rel="icon" href="{FAVICON}">')
    canonical_tag = f'<link rel="canonical" href="{esc(canonical)}">\n' if canonical else ""
    og_url = f'<meta property="og:url" content="{esc(canonical)}">\n' if canonical else ""
    social_image = social_image_url()
    knows_about = list(dict.fromkeys([
        "Commerce", "Financial Accounting", "Advanced Accountancy", "Advanced Company Accounts",
        "Business Finance", "Financial Management", "Public Finance", "Monetary Theory",
        "Financial Markets and Institutions", "Business Economics", "Business Management",
        "Income Tax Law and Practices", "Business Law", "Business Environment",
        "Business Statistics", "Industrial Relations", "International Business",
        "Business Entrepreneurship", "Fundamentals of Marketing", "Human Resource Management",
        "Marketing Strategy", "Specialised Accounting", "Environmental Sciences",
        "Python", "Microsoft Excel", "Google Sheets", "Power BI", "Data Analytics",
        "NumPy", "Pandas", "Matplotlib", "Matplotlib Pyplot", "Machine Learning",
        "Natural Language Processing", "Robotic Process Automation", "AI in Accounting",
        "SWAYAM", "IIM Bangalore", "AI in Bookkeeping and Tax", "RPA and AI",
        "Fathom", "Digits", "Canopy", "Karbon", "AI and Keeper", "GPT and API",
        "Cloud-based AI Accounting Systems", "AI in Financial Forecasting",
        "Risk Management and Compliance", "Strategic Planning with AI", "AI Ethics",
        "AI-driven Accounting Software", "Automated Bookkeeping", "Financial Reporting",
        "Revenue Forecasting", "AI Automation", "Financial Technology", "Canva",
        "Graphic Design", "Brand Identity", "Poster Design", "Book Cover Design",
        "Photography", "Photo Editing", "Color Grading", "Video Editing", "Digital Advertising",
        "Social Media Content Creation",
    ]))
    person_ld = json.dumps({
        "@context": "https://schema.org",
        "@type": "Person",
        "name": BRAND,
        "url": SITE_URL,
        "image": social_image,
        "email": EMAIL,
        "sameAs": [LINKEDIN_URL, GITHUB_URL, INSTAGRAM_URL, FACEBOOK_URL, YOUTUBE_URL],
        "description": META_DESCRIPTION,
        "nationality": "Bangladeshi",
        "affiliation": [
            {"@type": "CollegeOrUniversity", "name": "Banaras Hindu University"},
            {"@type": "CollegeOrUniversity", "name": "Indian Institute of Management Bangalore"},
        ],
        "knowsAbout": knows_about,
    }, ensure_ascii=False).replace("</", "<\\/")
    return (
        '<!doctype html>\n<html lang="en">\n<head>\n<meta charset="utf-8">\n'
        '<meta name="viewport" content="width=device-width, initial-scale=1">\n'
        f'<title>{esc(full_title)}</title>\n'
        f'<meta name="description" content="{esc(description)}">\n'
        f'<meta name="author" content="{esc(BRAND)}">\n'
        f'<meta name="theme-color" content="#306998">\n'
        '<meta name="robots" content="index, follow">\n'
        f'{canonical_tag}'
        f'<meta property="og:type" content="website">\n'
        f'<meta property="og:site_name" content="{esc(BRAND)}">\n'
        '<meta property="og:locale" content="en_IN">\n'
        f'<meta property="og:title" content="{esc(full_title)}">\n'
        f'<meta property="og:description" content="{esc(description)}">\n'
        f'<meta property="og:image" content="{esc(social_image)}">\n'
        '<meta property="og:image:alt" content="Fakru Uddin Papon — B.Com (Hons.) student at BHU">\n'
        f'{og_url}'
        '<meta name="twitter:card" content="summary_large_image">\n'
        f'<meta name="twitter:title" content="{esc(full_title)}">\n'
        f'<meta name="twitter:description" content="{esc(description)}">\n'
        f'<meta name="twitter:image" content="{esc(social_image)}">\n'
        f'{favicon_tag}\n'
        f'<link rel="stylesheet" href="{base}assets/styles.css">\n'
        f'<script type="application/ld+json">{person_ld}</script>\n'
        '</head>\n'
        f'<body data-base="{base}"{cls}>\n'
        '<a class="skip-link" href="#main">Skip to content</a>\n'
        '<div class="app-shell">\n'
        f'{site_header(active, base)}\n'
        '<div class="app-main">\n'
        f'{site_topbar(active, base, topbar_title or title)}\n'
        f'{body}\n'
        f'{site_footer(base)}\n'
        '</div>\n</div>\n'
        f'<script src="{base}assets/engine.js"></script>\n'
        f'<script src="{base}assets/data.js"></script>\n'
        f'<script src="{base}assets/app.js"></script>\n'
        f'<script src="{base}assets/portfolio.js"></script>\n'
        '</body>\n</html>\n'
    )


def diff_pill(difficulty: str) -> str:
    d = str(difficulty or "Medium")
    return f'<span class="pill {DIFF_CLASS.get(d.lower(), "pill-medium")}">{esc(d)}</span>'


# ---------------------------------------------------------------------------
# Accounting statement rendering (static HTML mirrors assets/app.js)
# ---------------------------------------------------------------------------
def ledger_line_html(line: dict) -> str:
    subs = line.get("sub_lines") or []
    amount = float(line.get("amount") or 0)
    hint = f'<span class="line-hint">{esc(line["hint"])}</span>' if line.get("hint") else ""
    cls = "ledger-row main" + (" balance" if line.get("category") == "balancing" else "")
    amount_html = "" if (amount == 0 and subs) else money(amount)
    out = (f'<div class="{cls}"><div><span>{esc(line.get("label", ""))}</span>{hint}</div>'
           f'<div class="amt">{amount_html}</div></div>')
    if subs:
        for sub in subs:
            sub_amt = float(sub.get("amount") or 0)
            out += (f'<div class="ledger-row sub{" neg" if sub_amt < 0 else ""}">'
                    f'<div>{esc(sub.get("label", ""))}</div><div class="amt">{signed_amount(sub_amt)}</div></div>')
        out += f'<div class="ledger-row net"><div></div><div class="amt">{money(line.get("net"))}</div></div>'
    return out


def t_side_html(heading: str, drcr: str, lines: list[dict], total: float) -> str:
    drcr_html = f'<span class="dr-cr">{esc(drcr)}</span> ' if drcr else ""
    return (
        '<div class="t-side">'
        f'<div class="t-side-head"><span>{drcr_html}{esc(heading)}</span><span>Amount (₹)</span></div>'
        + "".join(ledger_line_html(line) for line in lines)
        + f'<div class="ledger-total"><span>Total</span><span class="amt">{money(total)}</span></div>'
        '</div>'
    )


def sheet_html(o: dict) -> str:
    return (
        '<section class="sheet card">'
        f'<div class="sheet-head"><div><h3>{esc(o["title"])}</h3><p class="sheet-sub">{esc(o["subtitle"])}</p></div>'
        f'<span class="sheet-stamp">✓ {esc(o.get("stamp") or "Balanced")}</span></div>'
        f'<div class="t-account">{o["left"]}{o["right"]}</div>'
        f'<div class="sheet-foot"><span>{o["foot_left"]}</span><span>{o["foot_right"]}</span></div>'
        '</section>'
    )


def statements_html(problem: dict, solution: dict) -> str:
    s = solution["summary"]
    period = problem.get("periodEnd") or ""
    trading_data = solution["trading"]
    pnl_data = solution["profitAndLoss"]
    bs_data = solution["balanceSheet"]

    trading = sheet_html({
        "title": "Trading Account",
        "subtitle": f"for the year ended {period}",
        "stamp": "Gross profit " + money(trading_data["gross_profit"]),
        "left": t_side_html("Particulars", "Dr.", trading_data["debit"], trading_data["total_debit"]),
        "right": t_side_html("Particulars", "Cr.", trading_data["credit"], trading_data["total_credit"]),
        "foot_left": "Gross profit carried to Profit &amp; Loss A/c: <b>" + money(trading_data["gross_profit"]) + "</b>",
        "foot_right": "Sales: " + money(s["sales"]) + " · GP margin " + pct(s["gross_margin"]),
    })
    pnl = sheet_html({
        "title": "Profit & Loss Account",
        "subtitle": f"for the year ended {period}",
        "stamp": "Net profit " + money(pnl_data["net_profit"]),
        "left": t_side_html("Particulars", "Dr.", pnl_data["debit"], pnl_data["total_debit"]),
        "right": t_side_html("Particulars", "Cr.", pnl_data["credit"], pnl_data["total_credit"]),
        "foot_left": "Net profit transferred to Capital A/c: <b>" + money(pnl_data["net_profit"]) + "</b>",
        "foot_right": ("Net loss for the year" if s["net_profit"] < 0 else "Net profit margin " + pct(s["net_margin"])),
    })
    bs = sheet_html({
        "title": "Balance Sheet",
        "subtitle": f"as at {period}",
        "stamp": "Total " + money(bs_data["total"]),
        "left": t_side_html("Liabilities", "", bs_data["liabilities"], bs_data["total_liabilities"]),
        "right": t_side_html("Assets", "", bs_data["assets"], bs_data["total_assets"]),
        "foot_left": "Capital and liabilities: <b>" + money(bs_data["total_liabilities"]) + "</b>",
        "foot_right": "Assets: <b>" + money(bs_data["total_assets"]) + "</b> · Difference ₹0",
    })
    return '<div class="statement-stack">' + trading + pnl + bs + "</div>"


def tb_table_html(tb: list[dict]) -> str:
    rows = []
    for entry in tb:
        dr = float(entry.get("debit") or 0)
        cr = float(entry.get("credit") or 0)
        rows.append(
            f'<tr><td>{esc(entry.get("account", ""))}</td>'
            f'<td class="num">{money(dr) if dr else "—"}</td>'
            f'<td class="num">{money(cr) if cr else "—"}</td></tr>'
        )
    total_dr = sum(float(e.get("debit") or 0) for e in tb)
    total_cr = sum(float(e.get("credit") or 0) for e in tb)
    return (
        '<div class="table-scroll"><table class="tb-question">'
        '<thead><tr><th>Particulars</th><th class="num">Debit (₹)</th><th class="num">Credit (₹)</th></tr></thead>'
        f'<tbody>{"".join(rows)}</tbody>'
        f'<tfoot><tr><td>Total</td><td class="num">{money(total_dr)}</td><td class="num">{money(total_cr)}</td></tr></tfoot>'
        '</table></div>'
    )


def adjustment_list_html(items: list[str]) -> str:
    return '<ol class="adjustment-list">' + "".join(f"<li>{esc(item)}</li>" for item in items) + "</ol>"


def notes_html(solution: dict) -> str:
    notes = solution.get("workingNotes") or []
    if not notes:
        return ('<div class="card card-pad muted">No year-end adjustments were required for this problem. '
                'The statements follow directly from the trial balance.</div>')
    cards = "".join(
        f'<div class="note-card"><span class="note-num">{i + 1}</span><div><h4>{esc(n["title"])}</h4>'
        f'<p>{esc(n["body"])}</p></div></div>'
        for i, n in enumerate(notes)
    )
    return f'<div class="notes-grid">{cards}</div>'


def charts_slot_html(problem_id: str) -> str:
    return f'<div class="chart-grid" data-chart-problem="{esc(problem_id)}"></div>'


# ---------------------------------------------------------------------------
# Home — Fakru Uddin Papon portfolio
# ---------------------------------------------------------------------------
def load_analytics() -> tuple[dict, list[dict]]:
    folder = ASSETS / "analytics"
    metrics_path = folder / "analytics_metrics.json"
    csv_path = folder / "sample_financials.csv"
    if not metrics_path.exists() or not csv_path.exists():
        raise SystemExit("Analytics showcase assets missing. Run 'python tools/analytics_demo.py' and retry.")
    metrics = json.loads(metrics_path.read_text(encoding="utf-8"))
    with csv_path.open(encoding="utf-8", newline="") as fh:
        rows = list(csv.DictReader(fh))
    return metrics, rows


def skill_dashboard_html() -> str:
    total = sum(len(g["skills"]) for g in SKILL_GROUPS)
    tabs, panels = [], []
    for idx, group in enumerate(SKILL_GROUPS):
        active = idx == 0
        count = len(group["skills"])
        share = round(count / total * 100)
        selected = "true" if active else "false"
        tabs.append(
            f'<button class="skill-tab{" active" if active else ""}" type="button" role="tab" '
            f'id="skill-tab-{group["key"]}" aria-controls="skill-panel-{group["key"]}" '
            f'aria-selected="{selected}" tabindex="{0 if active else -1}" '
            f'data-skill-tab="{group["key"]}">{icon(group["icon"], 18)}'
            f'<span>{esc(group["label"])}</span><b>{count}</b></button>'
        )
        items = "".join(
            f'<div class="skill-item"><span class="skill-check">{icon("check", 14)}</span>'
            f'<span class="skill-item-name">{esc(skill)}</span><small>{i + 1:02d}</small></div>'
            for i, skill in enumerate(group["skills"])
        )
        panels.append(
            f'<div class="skill-panel{" active" if active else ""}" role="tabpanel" '
            f'id="skill-panel-{group["key"]}" aria-labelledby="skill-tab-{group["key"]}" '
            f'data-skill-panel="{group["key"]}"{" hidden" if not active else ""}>'
            f'<div class="skill-panel-head"><div><h3>{esc(group["label"])}</h3>'
            f'<p class="muted">{esc(group["blurb"])}</p></div>'
            f'<div class="skill-ring" style="--pct:{share}" role="img" '
            f'aria-label="{esc(group["label"])}: {count} of {total} listed skills">'
            f'<span><b>{count}</b><small>of {total}</small></span></div></div>'
            f'<div class="skill-meter" aria-hidden="true"><span style="width:{share}%"></span></div>'
            f'<p class="tiny faint skill-meter-note">{count} of {total} listed skill topics · {share}% of this dashboard</p>'
            f'<div class="skill-items">{items}</div>'
            f'</div>'
        )
    return (
        '<div class="skill-dashboard card">'
        f'<div class="skill-tabs" role="tablist" aria-label="Skill groups">{"".join(tabs)}</div>'
        f'<div class="skill-panels">{"".join(panels)}</div>'
        '</div>'
    )


def project_links_html(links: list[tuple[str, str, str]]) -> str:
    out = []
    for i, (label, href, ic) in enumerate(links):
        cls = "btn-primary" if i == 0 else "btn-outline"
        extra = ""
        if href.startswith("http"):
            extra = ' target="_blank" rel="noopener noreferrer"'
        elif href.startswith("assets/"):
            extra = " download"
        out.append(f'<a class="btn {cls} btn-sm" href="{esc(href)}"{extra}>{icon(ic)} {esc(label)}</a>')
    return "".join(out)


def project_card_html(project: dict, index: int) -> str:
    tone = project.get("tone", "")
    tags = "".join(f'<span class="tag">{esc(t)}</span>' for t in project["tags"])
    links = project_links_html(project.get("links") or [])
    link_row = f'<div class="project-links row row-wrap">{links}</div>' if links else ""
    return (
        f'<article class="project-card card" data-project="{esc(project["id"])}">'
        f'<div class="project-top"><span class="project-icon {tone}">{icon(project["icon"])}</span>'
        f'<span class="pill pill-outline">{esc(project["category"])}</span>'
        f'<span class="project-num">0{index}</span></div>'
        f'<h3>{esc(project["name"])}</h3>'
        f'<p class="project-desc">{esc(project["description"])}</p>'
        f'<p class="muted small project-detail">{esc(project["detail"])}</p>'
        f'<div class="tags">{tags}</div>{link_row}</article>'
    )


def analytics_section_html(metrics: dict, rows: list[dict], project: dict) -> str:
    fmt = lambda value: f"{float(value):,.2f}"
    metric_cards = [
        ("Latest revenue", f"{float(metrics['latest_revenue_inr_thousand']):,.0f}", f"FY {metrics['latest_year']} · INR thousand (sample)", "trend", ""),
        ("Revenue CAGR", f"{float(metrics['revenue_cagr_pct']):.2f}%", f"{metrics['years'][0]}–{metrics['years'][-1]} compound annual growth", "chart", "amber"),
        ("Gross margin", f"{float(metrics['latest_gross_margin_pct']):.2f}%", f"FY {metrics['latest_year']} (sample)", "layers", ""),
        ("Net margin", f"{float(metrics['latest_net_margin_pct']):.2f}%", f"FY {metrics['latest_year']} (sample)", "target", "blue"),
        ("Net profit trend", f"+{float(metrics['net_profit_trend_slope_inr_thousand_per_year']):,.2f}", "INR thousand per year · NumPy polyfit slope", "spark", "amber"),
        ("5-year revenue", f"{float(metrics['five_year_total_revenue_inr_thousand']):,.0f}", "Total INR thousand across the sample period", "layers", "blue"),
    ]
    metric_html = "".join(
        f'<div class="pf-metric card"><span class="pf-metric-icon {tone}">{icon(ic)}</span>'
        f'<div class="pf-metric-k">{esc(label)}</div><div class="pf-metric-v">{esc(value)}</div>'
        f'<div class="pf-metric-s">{esc(sub)}</div></div>'
        for label, value, sub, ic, tone in metric_cards
    )

    table_rows = "".join(
        f'<tr><td>{esc(r["year"])}</td><td class="num">{fmt(r["revenue_inr_thousand"])}</td>'
        f'<td class="num">{fmt(r["cogs_inr_thousand"])}</td><td class="num">{fmt(r["operating_expenses_inr_thousand"])}</td>'
        f'<td class="num">{fmt(r["gross_profit_inr_thousand"])}</td><td class="num">{fmt(r["net_profit_inr_thousand"])}</td>'
        f'<td class="num">{float(r["gross_margin_pct"]):.2f}%</td><td class="num">{float(r["net_margin_pct"]):.2f}%</td></tr>'
        for r in rows
    )

    chart_specs = [
        ("revenue_profit_trend.svg", "Revenue, gross profit and net profit",
         "Line chart of revenue, gross profit and net profit from 2021 to 2025 (synthetic sample data).", "plt.plot"),
        ("margin_trend.svg", "Gross and net margin trend",
         "Line chart of gross margin and net margin percentages from 2021 to 2025 (synthetic sample data).", "plt.annotate"),
        ("revenue_breakdown_2025.svg", "Where 2025 revenue goes",
         "Donut chart splitting 2025 sample revenue into cost of goods sold, operating expenses, tax and net profit.", "plt.pie"),
    ]
    charts_html = "".join(
        f'<figure class="analytics-chart card"><div class="chart-head"><div><h3>{esc(title)}</h3>'
        f'<p class="chart-sub">Generated with Matplotlib.pyplot.</p></div>'
        f'<span class="pill pill-green">{esc(badge)}</span></div>'
        f'<img src="assets/analytics/{file}" alt="{esc(alt)}" width="740" height="420" loading="lazy" decoding="async">'
        f'</figure>'
        for file, title, alt, badge in chart_specs
    )

    snippet = (
        "import numpy as np\n"
        "import matplotlib.pyplot as plt\n\n"
        "years = np.array([2021, 2022, 2023, 2024, 2025])\n"
        "revenue = np.array([1200.0, 1380.0, 1560.0, 1750.0, 1980.0])\n"
        "cagr = (revenue[-1] / revenue[0]) ** (1 / (len(revenue) - 1)) - 1\n\n"
        "plt.plot(years, revenue, marker=\"o\", color=\"#306998\")\n"
        "plt.title(f\"Revenue trend · CAGR {cagr:.1%} (sample data)\")\n"
        "plt.show()"
    )

    return f'''
  <div class="pf-subhead">
    <span class="eyebrow">Project walkthrough</span>
    <h3>Inside the Financial Data Analytics project</h3>
    <p class="muted">From a synthetic five-year dataset to NumPy metrics, Pandas tables and Matplotlib.pyplot charts.</p>
  </div>
  <div class="analytics-note">
    {icon("info", 16)} <span>{esc(metrics["dataset_note"])}</span>
  </div>
  <div class="pf-metric-grid">{metric_html}</div>
  <div class="analytics-grid">{charts_html}</div>
  <div class="analytics-bottom">
    <div class="card card-pad analytics-table-card">
      <div class="spread" style="align-items:flex-start;flex-wrap:wrap;gap:12px;margin-bottom:12px">
        <div><span class="eyebrow no-rule">Processed with Pandas</span><h3 style="margin-top:4px">Sample financials, 2021–2025</h3></div>
        <span class="pill pill-blue">Amounts in INR thousand</span>
      </div>
      <div class="table-scroll">
        <table class="data-table">
          <thead><tr><th>Year</th><th class="num">Revenue</th><th class="num">COGS</th><th class="num">Operating expenses</th>
          <th class="num">Gross profit</th><th class="num">Net profit</th><th class="num">Gross margin</th><th class="num">Net margin</th></tr></thead>
          <tbody>{table_rows}</tbody>
        </table>
      </div>
    </div>
    <div class="stack">
      <div class="card card-pad pf-code-card">
        <div class="spread"><span class="eyebrow no-rule">NumPy + plt</span><span class="pill pill-outline">Python</span></div>
        <pre class="pf-code"><code>{esc(snippet)}</code></pre>
      </div>
      <div class="card card-pad">
        <h3 style="font-size:1.15rem;margin-bottom:8px">Download the demo</h3>
        <p class="muted small" style="margin-bottom:14px">The script is reproducible: it builds the synthetic dataset, computes the metrics with NumPy, shapes the table with Pandas and renders every chart with Matplotlib.pyplot.</p>
        <div class="row row-wrap">
          <a class="btn btn-primary btn-sm" href="assets/analytics_demo.py" download>{icon("code")} Python script</a>
          <a class="btn btn-outline btn-sm" href="assets/analytics/sample_financials.csv" download>{icon("download")} Sample CSV</a>
          <a class="btn btn-outline btn-sm" href="assets/analytics/analytics_metrics.json" download>{icon("download")} Metrics JSON</a>
        </div>
        <p class="tiny faint" style="margin-top:12px">The same project card is listed above with a direct download link.</p>
      </div>
    </div>
  </div>
  '''

def bhu_coursework_html() -> str:
    cards = ""
    for sem in BHU_SEMESTERS:
        rows = "".join(
            f'<li><div><b>{esc(title)}</b><small>{esc(code)} · {esc(category)}</small></div>'
            f'<span class="pf-sem-cr">{esc(credits)} cr</span></li>'
            for code, title, category, credits in sem["courses"]
        )
        cards += (
            f'<article class="card pf-sem-card"><header class="pf-sem-head">'
            f'<h4>{esc(sem["semester"])}</h4><span class="pf-sem-term">{esc(sem["term"])}</span></header>'
            f'<ul class="pf-sem-list">{rows}</ul></article>'
        )
    return f'<div class="pf-sem-grid">{cards}</div>'


def iimb_weeks_html() -> str:
    return "".join(
        f'<div class="pf-week"><span>{esc(week)}</span><b>{esc(topic)}</b><p>{esc(detail)}</p></div>'
        for week, topic, detail in IIMB_COURSE["weeks"]
    )


def home_overview_html(problems: list[dict], total_adjustments: int, balanced: int, concept_total: int) -> str:
    rows = ""
    for p in problems:
        s = p["summary"]
        ok = abs(s["total_debit"] - s["total_credit"]) < 0.005
        status = (f'<span class="pill pill-green">{icon("check", 12)} Balanced</span>' if ok
                  else '<span class="pill pill-hard">Review</span>')
        profit_cls = "profit-neg" if s["net_profit"] < 0 else "profit-pos"
        rows += (
            '<tr>'
            f'<td class="title-cell"><a href="problems/{esc(p["id"])}.html">{esc(p["title"])}</a>'
            f'<div class="meta"><span class="id-chip">{esc(p["id"])}</span><span>{esc(p["business"])}</span>'
            f'<span>·</span><span>{esc(p["topic"])}</span></div></td>'
            f'<td data-label="Level">{diff_pill(p["difficulty"])}</td>'
            f'<td class="num {profit_cls}" data-label="Net profit">{money(s["net_profit"])}</td>'
            f'<td class="num" data-label="Net margin"><span class="margin-pill">{pct(s["net_margin"])}</span></td>'
            f'<td class="num" data-label="Status">{status}</td></tr>'
        )
    quick = [
        ("calculator", "New calculation", "Edit a trial balance live", "calculator.html"),
        ("upload", "Upload a dataset CSV", "Validate and recalculate in-browser", "browse.html#upload"),
        ("chart", "Explore visual insights", "Six interactive charts from the dataset", "insights.html"),
        ("file", "View resume", "One-page academic and project profile", "resume.html"),
    ]
    quick_html = "".join(
        f'<a class="dash-quick" href="{href}"><span class="dash-quick-icon">{icon(ic, 18)}</span>'
        f'<span class="dash-quick-copy"><b>{title}</b><small>{desc}</small></span>{icon("arrow", 15)}</a>'
        for ic, title, desc, href in quick
    )
    return f'''
  <section class="section-tight dash-section" id="lab-overview">
    <div class="container">
      <div class="section-head">
        <div><span class="eyebrow">Live workspace</span><h2>Accounting lab overview</h2></div>
        <p class="muted">Every solved problem, recalculated from the same dataset behind the calculator, library and charts. Open any row for the full T-account solution.</p>
      </div>
      <div class="dash-grid">
        <div class="card dash-table-card">
          <div class="dash-card-head">
            <div><h3>Solved problem library</h3><p class="small muted">Final-accounts sets with structured year-end adjustments</p></div>
            <a class="btn btn-outline btn-sm" href="browse.html">Browse all {len(problems)} problems {icon("arrow")}</a>
          </div>
          <div class="table-scroll">
            <table class="data-table dash-table" aria-label="Solved problems overview">
              <thead><tr><th>Problem</th><th>Level</th><th class="num">Net profit</th><th class="num">Net margin</th><th class="num">Status</th></tr></thead>
              <tbody>{rows}</tbody>
            </table>
          </div>
        </div>
        <aside class="dash-side">
          <div class="card dash-quick-card">
            <h3>Quick actions</h3>
            <p class="small muted">Jump straight into the workspace tools.</p>
            <div class="dash-quick-list">{quick_html}</div>
          </div>
          <div class="card dash-kpi-card">
            <div class="dash-kpi-head"><h3>Dataset health</h3><span class="pill pill-green"><span class="dot"></span> Balanced</span></div>
            <div class="dash-kpi-rows">
              <div><span>Problems</span><b>{len(problems)}</b></div>
              <div><span>Structured adjustments</span><b>{total_adjustments}</b></div>
              <div><span>Balanced balance sheets</span><b>{balanced} / {len(problems)}</b></div>
              <div><span>Concepts covered</span><b>{concept_total}</b></div>
            </div>
          </div>
        </aside>
      </div>
    </div>
  </section>'''


def render_home(problems: list[dict]) -> str:
    featured = next((p for p in problems if p["id"] == "IL12"), problems[0])
    fs = featured["summary"]
    direct_costs = fs["sales"] - fs["gross_profit"]
    total_adjustments = sum(len(p["adjustments"]) for p in problems)
    balanced = sum(1 for p in problems if abs(p["summary"]["total_debit"] - p["summary"]["total_credit"]) < 0.005)
    concept_counts = Counter(c for p in problems for c in p["concepts"])
    concepts_sorted = sorted(concept_counts.items(), key=lambda kv: (-kv[1], kv[0]))
    total_skills = sum(len(g["skills"]) for g in SKILL_GROUPS)
    profile = profile_image_name()
    by_id = {p["id"]: p for p in PROJECTS}
    metrics, analytics_rows = load_analytics()

    feature_cards = [
        ("01", "library", "", "Solved library",
         "Every problem lays out the trial balance and adjustments first, then the Trading A/c, Profit &amp; Loss A/c and Balance Sheet as proper T-accounts.",
         f'{esc(featured["id"])} + six practice sets', "browse.html", "Browse the problems"),
        ("02", "upload", "amber", "Upload your own CSV",
         "Drop a dataset CSV onto the Browse page. The browser validates each row, recalculates the solution live and keeps your dataset on this device.",
         "Stored in localStorage", "browse.html#upload", "Upload a dataset"),
        ("03", "calculator", "blue", "Auto-calculator",
         "Edit any trial-balance line, add year-end adjustments and watch the statements, ratios and charts update as you type.",
         "Live recalculation", "calculator.html", "Open the calculator"),
        ("04", "chart", "amber", "Visual insights",
         "Profit bridges, expense bars, balance-sheet donuts and margin comparisons turn the arithmetic into a story you can see at a glance.",
         "No chart library needed", "insights.html", "Explore the charts"),
        ("05", "filter", "", "Search &amp; filter",
         "Filter by difficulty, topic or concept, search across titles and businesses, then sort by profit, margin or balance-sheet size.",
         "Built for revision", "browse.html#library", "Find a problem"),
        ("06", "printer", "blue", "Print or export",
         "Print any worked problem as a clean PDF for class notes, or export a trial balance as CSV and re-open it in the calculator.",
         "Offline-friendly", "calculator.html", "Try an export"),
    ]
    cards_html = ""
    for num, ic, tone, heading, text, _kicker, href, cta in feature_cards:
        cards_html += (
            f'<article class="feature-card card"><span class="feature-num">{num}</span>'
            f'<span class="feature-icon {tone}">{icon(ic)}</span>'
            f'<h3>{heading}</h3><p class="muted small">{text}</p>'
            f'<a class="link-arrow" href="{href}">{cta}</a></article>'
        )

    concept_tags = "".join(
        f'<span class="tag">{esc(name)}<b>{count}</b></span>' for name, count in concepts_sorted[:14]
    )

    accounting_cards = "".join(
        project_card_html(by_id[pid], i)
        for i, pid in enumerate(("papon-ledgerworks", "star-green-heaven"), start=1)
    )
    ai_card = project_card_html(by_id["ai-in-accounting"], 3)
    creative_cards = "".join(
        project_card_html(by_id[pid], i)
        for i, pid in enumerate(("creative-design-portfolio", "photography-video-editing"), start=1)
    )

    skills_html = skill_dashboard_html()
    certificates_section = certificates_html()
    analytics_html = analytics_section_html(metrics, analytics_rows, by_id["financial-data-analytics"])

    creative_tiles = [
        ("palette", "Graphic Design &amp; Brand Identity", "Logos, brand identity systems, book covers and print or digital layouts."),
        ("pen", "Posters &amp; University Event Designs", "Professional posters and promotional creatives for university events and campaigns."),
        ("camera", "Photography &amp; Photo Editing", "Visual storytelling, photo editing and color grading for brands and social content."),
        ("film", "Video Editing, Ads &amp; Social Content", "Promotional videos, photo &amp; video ads, and social media content creation."),
    ]
    creative_tiles_html = "".join(
        f'<div class="creative-tile tone-{i}"><span class="creative-tile-icon">{icon(ic, 26)}</span>'
        f'<h4>{title}</h4><p>{desc}</p></div>'
        for i, (ic, title, desc) in enumerate(creative_tiles, start=1)
    )

    body = f'''
<main>
  <section class="hero pf-hero" id="home">
    <div class="container">
      <div class="hero-grid pf-hero-grid">
        <div class="pf-hero-copy">
          <span class="eyebrow">Commerce · Finance · AI &amp; Technology · Creativity · International Business</span>
          <h1>Fakru Uddin Papon</h1>
          <p class="pf-role">B.Com (Hons.) Student at Banaras Hindu University <span>|</span> Accounting, Finance &amp; Business Management <span>|</span> AI in Accounting Coursework <span>|</span> Python, Excel &amp; Power BI <span>|</span> Data Analytics &amp; AI Automation <span>|</span> Graphic Designer <span>|</span> Photo &amp; Video Ads</p>
          <p class="lead">A Bangladeshi international student pursuing B.Com (Hons.) at Banaras Hindu University, India — connecting Commerce, Finance, Technology, Creativity and International Business with a global outlook.</p>
          <div class="hero-actions">
            <a class="btn btn-primary btn-lg" href="#projects">{icon("briefcase")} Explore my projects</a>
            <a class="btn btn-outline btn-lg" href="assets/Fakru_Uddin_Papon_Resume.pdf" download>{icon("download")} Download resume</a>
          </div>
          <div class="pf-socials" aria-label="Contact and social links">
            <a href="mailto:{EMAIL}">{icon("mail")} Email</a>
            <a href="{LINKEDIN_URL}" target="_blank" rel="noopener noreferrer">{icon("linkedin")} LinkedIn</a>
            <a href="{GITHUB_URL}" target="_blank" rel="noopener noreferrer">{icon("github")} GitHub</a>
            {social_pills_html()}
          </div>
        </div>
        <div class="hero-art pf-portrait-wrap">
          <figure class="pf-portrait-card">
            <img class="pf-portrait" src="assets/{esc(profile)}" alt="Fakru Uddin Papon" width="640" height="800">
            <figcaption class="pf-portrait-caption"><span class="pf-pulse"></span> Portfolio · 2026</figcaption>
          </figure>
          <div class="pf-hero-cards">
            <div class="pf-float pf-float-top">
              <span class="pf-float-icon">{icon("graduation")}</span>
              <div><b>B.Com (Hons.) · Banaras Hindu University</b><small>International student from Bangladesh</small></div>
            </div>
            <div class="pf-float pf-float-bottom">
              <span class="pf-float-icon amber">{icon("spark")}</span>
              <div><b>PAPON LedgerWorks</b><small>Final accounts automation, audit &amp; reconciliation</small></div>
            </div>
          </div>
        </div>
      </div>

      <div class="stats-strip pf-stats">
        <div class="stat-cell"><span class="stat-icon">{icon("briefcase")}</span><div><div class="stat-num">6</div><div class="stat-label">Projects across accounting, analytics, AI, design and media</div></div></div>
        <div class="stat-cell"><span class="stat-icon">{icon("library")}</span><div><div class="stat-num">{len(problems)}</div><div class="stat-label">Worked final-account problems in the live lab</div></div></div>
        <div class="stat-cell"><span class="stat-icon">{icon("spark")}</span><div><div class="stat-num">{total_skills}</div><div class="stat-label">Listed skills across {len(SKILL_GROUPS)} commerce, tech, AI &amp; creative areas</div></div></div>
        <div class="stat-cell"><span class="stat-icon">{icon("chart")}</span><div><div class="stat-num">3</div><div class="stat-label">Analytics charts built with NumPy, Pandas &amp; Matplotlib.pyplot</div></div></div>
      </div>
    </div>
  </section>
{home_overview_html(problems, total_adjustments, balanced, len(concept_counts))}

  <section class="section" id="about">
    <div class="container">
      <div class="section-head">
        <div><span class="eyebrow">About me</span><h2 style="margin-top:10px">A global Commerce student building across finance, technology and creativity.</h2></div>
        <p class="muted">Who I am, what I am studying, and the vision behind this portfolio.</p>
      </div>
      <div class="pf-about-grid">
        <div class="card card-pad pf-about-card">
          <p class="lead">I'm <strong>Fakru Uddin Papon</strong>, a Bangladeshi international student currently pursuing B.Com (Hons.) at Banaras Hindu University (BHU), India. My journey as an international student has strengthened my interest in business, global perspectives, cultural diversity and professional development.</p>
          <p>I aspire to build a career that connects Commerce, Finance, Technology, Creativity and International Business. My BHU coursework spans Semesters 1–5 — financial and advanced accounting, specialised and advanced company accounts, business finance and financial management, marketing, human resource management, public finance, monetary theory, financial markets, taxation, business law, business environment and statistics. I have also completed the <strong>AI in Accounting</strong> course from IIM Bangalore on SWAYAM, covering AI bookkeeping and tax, RPA, AI tools, GPT &amp; API models, cloud-based systems, forecasting and ethics — while working with Python, Excel, Power BI and automation.</p>
          <p>Alongside the numbers, I work on graphic design and brand identity, posters and university event designs, book covers, photography, photo and video editing, promotional ads and social media content. Every project shown here is academic or personal work, presented honestly.</p>
          <div class="tags" style="margin-top:16px">
            <span class="tag">Commerce &amp; Finance</span><span class="tag tag-amber">AI &amp; Data</span>
            <span class="tag">International Business</span><span class="tag tag-amber">Creative Design</span>
          </div>
        </div>
        <aside class="card card-pad pf-info-card">
          <h3>At a glance</h3>
          <ul class="pf-info-list">
            <li><span>Full name</span><b>Fakru Uddin Papon</b></li>
            <li><span>Degree</span><b>B.Com (Hons.) · Banaras Hindu University</b></li>
            <li><span>Background</span><b>Bangladeshi international student in India</b></li>
            <li><span>Coursework</span><b>AI in Accounting (SWAYAM) · IIM Bangalore — Completed</b></li>
            <li><span>BHU papers</span><b>Semesters 1–5 · 32 papers · 100 credits</b></li>
            <li><span>Focus</span><b>Commerce, Finance, Technology, Creativity &amp; International Business</b></li>
            <li><span>Open to</span><b>Internships, networking, collaborations &amp; freelance</b></li>
          </ul>
          <div class="row row-wrap" style="margin-top:18px">
            <a class="btn btn-primary btn-sm" href="#contact">{icon("mail")} Get in touch</a>
            <a class="btn btn-outline btn-sm" href="assets/Fakru_Uddin_Papon_Resume.pdf" download>{icon("download")} Resume PDF</a>
          </div>
        </aside>
      </div>
    </div>
  </section>

  <section class="section-tight" id="education">
    <div class="container">
      <div class="section-head">
        <div><span class="eyebrow">Education</span><h2 style="margin-top:10px">Academic background</h2></div>
        <p class="muted">Commerce education at Banaras Hindu University (Semesters 1–5 completed coursework), complemented by the completed AI in Accounting course from IIM Bangalore via SWAYAM.</p>
      </div>
      <div class="pf-edu-grid">
        <article class="card pf-edu-card">
          <span class="pf-edu-icon">{icon("graduation", 28)}</span>
          <div>
            <span class="pill pill-green">Currently pursuing</span>
            <h3 style="margin-top:10px">B.Com (Hons.)</h3>
            <p class="pf-edu-meta">Banaras Hindu University (BHU) · India</p>
            <p class="muted small">Bangladeshi international student with completed coursework through Semester 5 (July 2026) across financial and advanced accounting, specialised and advanced company accounts, business finance, management, marketing, public finance, financial markets, economics, taxation, business law and statistics.</p>
            <div class="tags" style="margin-top:12px">
              <span class="tag">Financial Accounting</span><span class="tag">Advanced Company Accounts</span>
              <span class="tag">Business Finance</span><span class="tag">Income Tax</span>
              <span class="tag">Business Law</span><span class="tag">Business Statistics</span>
              <span class="tag">Marketing Strategy</span>
            </div>
          </div>
        </article>
        <article class="card pf-edu-card">
          <span class="pf-edu-icon amber">{icon("spark", 28)}</span>
          <div>
            <span class="pill pill-amber">Completed · SWAYAM</span>
            <h3 style="margin-top:10px">AI in Accounting</h3>
            <p class="pf-edu-meta">Indian Institute of Management Bangalore (IIMB) · SWAYAM</p>
            <p class="muted small">Completed the 8-week AI in Accounting course from IIM Bangalore on SWAYAM — covering AI-driven bookkeeping and tax, RPA and AI tools, GPT &amp; API accounting models, cloud-based AI systems, financial forecasting, risk and compliance, integration and AI ethics.</p>
            <div class="tags" style="margin-top:12px">
              <span class="tag tag-amber">SWAYAM</span><span class="tag tag-amber">AI Bookkeeping &amp; Tax</span>
              <span class="tag tag-amber">RPA &amp; AI</span><span class="tag tag-amber">AI Ethics</span>
            </div>
          </div>
        </article>
      </div>

      <div class="pf-coursework" id="coursework">
        <div class="section-head pf-subhead">
          <div><span class="eyebrow">BHU Samarth portal</span><h3>Semester-wise BHU coursework</h3></div>
          <p class="muted">Semesters 1–5 (July 2024 – July 2026) · {sum(len(s["courses"]) for s in BHU_SEMESTERS)} papers · {sum(float(c[3]) for s in BHU_SEMESTERS for c in s["courses"]):.0f} credits, as listed on the supplied BHU programme record.</p>
        </div>
        {bhu_coursework_html()}
        <p class="tiny faint pf-course-note">Category key: Major / Minor = Commerce major or minor · SEC = Skill Enhancement Course · VAC = Value Added Course · AECC = Ability Enhancement Compulsory Course · MDC = Multidisciplinary Course.</p>

        <article class="card pf-iimb" id="iimb-course" style="margin-top:24px">
          <div class="pf-iimb-head">
            <div>
              <span class="eyebrow">IIM Bangalore · SWAYAM</span>
              <h3>AI in Accounting — completed course syllabus</h3>
              <p class="pf-edu-meta">Indian Institute of Management Bangalore (IIMB) · SWAYAM · Completed</p>
            </div>
            <span class="pill pill-amber">8-week course</span>
          </div>
          <p class="muted small">{esc(IIMB_COURSE["description"])}</p>
          <div class="pf-week-grid">{iimb_weeks_html()}</div>
        </article>
      </div>
    </div>
  </section>
{certificates_section}

  <section class="section" id="skills">
    <div class="container">
      <div class="section-head">
        <div><span class="eyebrow">Technical skills</span><h2 style="margin-top:10px">Interactive skills dashboard</h2></div>
        <p class="muted">Switch between the four skill groups. Each panel lists the Commerce subjects, tools and creative disciplines I study and work with across accounting, finance, AI, data and design.</p>
      </div>
      {skills_html}
      <div class="pf-toolbelt">
        <span class="pf-toolbelt-label">Core toolkit</span>
        <span class="pf-tool"><code>Python</code></span>
        <span class="pf-tool"><code>Microsoft Excel</code></span>
        <span class="pf-tool"><code>Google Sheets</code></span>
        <span class="pf-tool"><code>Power BI</code></span>
        <span class="pf-tool"><code>NumPy</code></span>
        <span class="pf-tool"><code>Pandas</code></span>
        <span class="pf-tool"><code>Matplotlib</code></span>
        <span class="pf-tool"><code>Matplotlib.pyplot (plt)</code></span>
        <span class="pf-tool"><code>RPA</code></span>
        <span class="pf-tool"><code>GPT &amp; API</code></span>
        <span class="pf-tool"><code>Fathom</code></span>
        <span class="pf-tool"><code>Digits</code></span>
        <span class="pf-tool"><code>Canopy</code></span>
        <span class="pf-tool"><code>Karbon</code></span>
        <span class="pf-tool"><code>Machine Learning</code></span>
        <span class="pf-tool"><code>NLP</code></span>
        <span class="pf-tool"><code>Canva</code></span>
      </div>
    </div>
  </section>

  <section class="section" id="projects">
    <div class="container">
      <div class="section-head">
        <div><span class="eyebrow">Portfolio</span><h2 style="margin-top:10px">Accounting &amp; Finance Projects</h2></div>
        <p class="muted">Academic and personal projects applying accounting, reporting, audit and business-management ideas.</p>
      </div>
      <div class="project-grid" id="accounting-projects">{accounting_cards}</div>
    </div>
  </section>

  <section class="section-tight" id="analytics">
    <div class="container">
      <div class="section-head">
        <div><span class="eyebrow">Python &amp; Data Analytics</span><h2 style="margin-top:10px">Python &amp; Data Analytics Projects</h2></div>
        <p class="muted">A reproducible NumPy, Pandas and Matplotlib.pyplot showcase built on a clearly labelled synthetic dataset.</p>
      </div>
      <div class="project-grid project-grid-single" id="analytics-projects">{project_card_html(by_id["financial-data-analytics"], 1)}</div>
      {analytics_html}
    </div>
  </section>

  <section class="section-tight" id="ai-automation">
    <div class="container">
      <div class="section-head">
        <div><span class="eyebrow">AI in Accounting &amp; Automation</span><h2 style="margin-top:10px">AI &amp; Automation</h2></div>
        <p class="muted">Exploring AI in modern financial operations — from IIM Bangalore coursework to Python, Google Sheets, RPA and automated bookkeeping and reporting workflows.</p>
      </div>
      <div class="project-grid project-grid-single" id="ai-projects">{ai_card}</div>
      <div class="row row-wrap" style="margin-top:18px">
        <a class="btn btn-primary" href="ai-in-accounting.html">{icon("spark")} Explore AI in Accounting</a>
        <a class="btn btn-outline" href="invoice-processing.html">{icon("file")} Try the invoice processing demo</a>
      </div>
    </div>
  </section>

  <section class="section" id="creative">
    <div class="container">
      <div class="section-head">
        <div><span class="eyebrow">Creative Portfolio</span><h2 style="margin-top:10px">Creative Portfolio</h2></div>
        <p class="muted">Graphic design, brand identity, posters, book covers, photography, video editing and digital ads bring a visual storytelling layer to the analytical work.</p>
      </div>
      <div class="project-grid" id="creative-projects">{creative_cards}</div>
      <div class="creative-tiles">{creative_tiles_html}</div>
    </div>
  </section>

  <section class="section-tight" id="vision">
    <div class="container">
      <div class="pf-vision">
        <div class="pf-vision-copy">
          <span class="eyebrow no-rule">My vision</span>
          <h2>THINK GLOBALLY, BUILD INTERNATIONALLY</h2>
          <p>Coming from Bangladesh and studying in India as an international student, I dream of building an international business career — exploring global markets, connecting with people across borders and creating business opportunities internationally.</p>
          <p>My long-term ambition is to combine Accounting, Finance, Business Management, AI, Technology and Creativity to develop innovative ideas and contribute to the global business environment.</p>
          <blockquote class="pf-quote">“Think Globally. Create Fearlessly. Innovate Continuously. Build Beyond Borders.”</blockquote>
        </div>
        <aside class="pf-vision-side">
          <span class="eyebrow no-rule">Open to</span>
          <h3>Let's connect, exchange ideas, and create opportunities together!</h3>
          <ul class="pf-open-list">
            <li>{icon("check", 15)} International Business Networking</li>
            <li>{icon("check", 15)} Accounting &amp; Finance Opportunities</li>
            <li>{icon("check", 15)} Internships</li>
            <li>{icon("check", 15)} Creative Freelance Projects</li>
            <li>{icon("check", 15)} Collaborations</li>
            <li>{icon("check", 15)} Global Connections</li>
          </ul>
          <a class="btn btn-amber" href="#contact">{icon("mail")} Start a conversation</a>
        </aside>
      </div>
    </div>
  </section>

  <section class="section" id="studio">
    <div class="container">
      <div class="section-head">
        <div><span class="eyebrow">PAPON LedgerWorks · Live lab</span><h2 style="margin-top:10px">One dataset. Six ways to learn from it.</h2></div>
        <p class="muted">The accounting studio is the working demo behind PAPON LedgerWorks. The dataset is the single source of truth, so the pages, calculator and charts never drift out of sync.</p>
      </div>
      <div class="feature-grid">{cards_html}</div>

      <div class="featured-band" style="margin-top:34px">
        <div>
          <span class="eyebrow">Featured · Illustration 12</span>
          <h2>Vijeta Shop, reconstructed from the textbook photos.</h2>
          <p class="lead">A complete final-accounts exercise: ten structured adjustments covering outstanding and prepaid items, a credit purchase of machinery, depreciation, a doubtful-debts provision, goods taken for personal use and the manager’s commission. Every figure ties to the printed solution — gross profit ₹5,544, net profit ₹3,318 and a balance sheet of ₹11,512.</p>
          <div class="row row-wrap" style="margin-top:22px">
            <a class="btn btn-amber" href="problems/{esc(featured["id"])}.html">{icon("library")} Read the full solution</a>
            <a class="btn btn-outline" href="calculator.html?problem={esc(featured["id"])}">{icon("calculator")} Open in calculator</a>
          </div>
        </div>
        <div class="featured-panel">
          <div class="fp-head"><span>Solution at a glance</span>{diff_pill(featured["difficulty"])}</div>
          <div class="serif" style="font-size:1.45rem;font-weight:600;line-height:1.2">{esc(featured["title"])}</div>
          <div class="small muted" style="margin-top:4px">{esc(featured["business"])} · year ended {esc(featured["periodEnd"])}</div>
          <div class="fp-metrics">
            <div class="fp-metric"><div class="k">Trial balance</div><div class="v">{money(fs["total_debit"])}</div></div>
            <div class="fp-metric"><div class="k">Gross profit</div><div class="v">{money(fs["gross_profit"])}</div></div>
            <div class="fp-metric"><div class="k">Net profit</div><div class="v">{money(fs["net_profit"])}</div></div>
          </div>
          <div class="fp-foot">
            <p class="tiny muted">Balance sheet total <b>{money(fs["balance_sheet_total"])}</b> · working notes explain each adjustment.</p>
            <a class="link-arrow small" href="problems/{esc(featured["id"])}.html">Open problem</a>
          </div>
        </div>
      </div>

      <div class="steps-grid" style="margin-top:34px">
        <article class="step-card card"><div class="step-kicker"><i>1</i> Start with the question</div>
          <h3>See the raw trial balance</h3>
          <p>The question card lists every ledger balance and every adjustment in plain language — exactly what you would be handed in an exam.</p>
          <code class="mono">Trial Balance Dr = Cr = ₹31,882</code></article>
        <article class="step-card card"><div class="step-kicker"><i>2</i> Follow the statements</div>
          <h3>Watch each figure travel</h3>
          <p>Adjustments appear as sub-lines inside the T-accounts, so you can see closing stock, prepaid wages or outstanding rent change one line at a time.</p>
          <code class="mono">Purchases − goods drawings = net Purchases</code></article>
        <article class="step-card card"><div class="step-kicker"><i>3</i> Change the numbers</div>
          <h3>Recalculate it yourself</h3>
          <p>Open the problem in the calculator, edit any amount or add a new adjustment, and the statements repaint instantly. No server, no waiting.</p>
          <code class="mono">profit → commission → net profit (live)</code></article>
      </div>

      <div class="card card-pad" style="margin-top:34px">
        <div class="spread" style="align-items:flex-start;flex-wrap:wrap;margin-bottom:16px">
          <div><span class="eyebrow">Concept coverage</span><h2 style="font-size:clamp(1.5rem,2.6vw,2rem);margin-top:8px">What the practice sets drill</h2></div>
          <a class="link-arrow" href="browse.html">Filter problems by concept</a>
        </div>
        <div class="concept-cloud">{concept_tags}</div>
      </div>

      <div class="cta-band" style="margin-top:34px">
        <div><span class="eyebrow no-rule">Bring your own numbers</span>
          <h2 style="margin-top:8px">Have a trial balance of your own?</h2>
          <p>Type it into the auto-calculator, or upload a whole dataset CSV to replace the library in your browser with your own problems.</p></div>
        <div class="row row-wrap">
          <a class="btn btn-primary" href="calculator.html">{icon("calculator")} Start calculating</a>
          <a class="btn btn-outline" href="browse.html#upload">{icon("upload")} Upload a CSV</a>
        </div>
      </div>
    </div>
  </section>

  <section class="section-tight" id="resume">
    <div class="container">
      <div class="cta-band pf-resume-band">
        <div><span class="eyebrow no-rule">Resume</span>
          <h2 style="margin-top:8px">Take the one-page resume with you.</h2>
          <p>A concise PDF built from the details on this site — education, AI in Accounting coursework, skills, projects, vision and contact links.</p></div>
        <div class="row row-wrap">
          <a class="btn btn-primary" href="assets/Fakru_Uddin_Papon_Resume.pdf" download>{icon("download")} Download resume PDF</a>
          <a class="btn btn-outline" href="resume.html">{icon("file")} View resume page</a>
        </div>
      </div>
    </div>
  </section>

  <section class="section" id="contact">
    <div class="container">
      <div class="contact-band">
        <div class="contact-copy">
          <span class="eyebrow no-rule">Contact</span>
          <h2 style="margin-top:8px">Let's connect.</h2>
          <p class="muted">Let's connect, exchange ideas, and create opportunities together! Reach out for international business networking, accounting and finance opportunities, internships, creative freelance projects or collaborations — or follow <strong>Papon From BD</strong> on Instagram, Facebook and YouTube.</p>
          <div class="row row-wrap" style="margin-top:20px;align-items:center">
            <a class="btn btn-amber" href="mailto:{EMAIL}">{icon("mail")} Email me</a>
            <button class="btn btn-outline pf-copy-btn" id="copyEmailBtn" type="button" data-email="{EMAIL}">{icon("copy")} Copy email</button>
            <span class="pf-copy-status" id="copyStatus" role="status" aria-live="polite"></span>
          </div>
        </div>
        <div class="contact-list">
          <a class="contact-item" href="mailto:{EMAIL}"><span>{icon("mail", 20)}</span><div><small>Email</small><b>{EMAIL}</b></div></a>
          <a class="contact-item" href="{LINKEDIN_URL}" target="_blank" rel="noopener noreferrer"><span>{icon("linkedin", 20)}</span><div><small>LinkedIn</small><b>linkedin.com/in/fakru-uddin-papon-635884412</b></div></a>
          <a class="contact-item" href="{GITHUB_URL}" target="_blank" rel="noopener noreferrer"><span>{icon("github", 20)}</span><div><small>GitHub</small><b>github.com/fakruuddinpapon-arch</b></div></a>
          {social_contact_items()}
        </div>
      </div>
    </div>
  </section>
</main>'''
    return page(SITE_TITLE, META_DESCRIPTION, "home", "", body, canonical=SITE_URL)


# ---------------------------------------------------------------------------
# Resume page
# ---------------------------------------------------------------------------
def render_resume() -> str:
    skill_rows = "".join(
        f'<div class="resume-skill-row"><b>{esc(group["label"])}</b><span>{esc(", ".join(group["skills"]))}</span></div>'
        for group in SKILL_GROUPS
    )
    project_items = "".join(
        f'<div class="resume-item"><h4>{esc(project["name"])}</h4>'
        f'<p>{esc(project["description"])}</p>'
        f'<div class="tags">{"".join(f"<span class=tag>{esc(t)}</span>" for t in project["tags"])}</div></div>'
        for project in PROJECTS
    )
    bhu_rows = "".join(
        f'<div class="resume-skill-row"><b>{esc(sem["semester"])} · {esc(sem["term"])}</b>'
        f'<span>{esc("; ".join(c[1] for c in sem["courses"]))}</span></div>'
        for sem in BHU_SEMESTERS
    )
    iimb_rows = "".join(
        f'<div class="resume-skill-row"><b>{esc(week)} · {esc(topic)}</b><span>{esc(detail)}</span></div>'
        for week, topic, detail in IIMB_COURSE["weeks"]
    )
    body = f'''
<main>
  <section class="page-head pf-resume-head">
    <div class="container">
      <div class="breadcrumb"><a href="index.html">Home</a><span class="sep">/</span><span class="current">Resume</span></div>
      <div class="pf-resume-top">
        <div>
          <span class="eyebrow">Resume</span>
          <h1 style="margin-top:10px">Fakru Uddin Papon</h1>
          <p class="lead">{esc(ROLE)}</p>
        </div>
        <div class="row row-wrap no-print">
          <a class="btn btn-primary" href="assets/Fakru_Uddin_Papon_Resume.pdf" download>{icon("download")} Download PDF</a>
          <button class="btn btn-outline" type="button" id="printResumeBtn">{icon("printer")} Print resume</button>
        </div>
      </div>
    </div>
  </section>
  <section class="section-tight" style="padding-top:8px">
    <div class="container">
      <article class="resume-sheet card">
        <header class="resume-header">
          <div>
            <h2>Fakru Uddin Papon</h2>
            <p class="resume-role">{esc(ROLE)}</p>
          </div>
          <div class="resume-contact">
            <a href="mailto:{EMAIL}">{icon("mail", 15)} {EMAIL}</a>
            <a href="{LINKEDIN_URL}" target="_blank" rel="noopener noreferrer">{icon("linkedin", 15)} linkedin.com/in/fakru-uddin-papon-635884412</a>
            <a href="{GITHUB_URL}" target="_blank" rel="noopener noreferrer">{icon("github", 15)} github.com/fakruuddinpapon-arch</a>
            {social_resume_links()}
          </div>
        </header>
        <div class="resume-grid">
          <aside class="resume-side">
            <section class="resume-block">
              <h3>Education &amp; Coursework</h3>
              <div class="resume-item">
                <h4>B.Com (Hons.)</h4>
                <p>Banaras Hindu University (BHU), India<br>Currently pursuing · Coursework through Semester 5 completed (July 2026) · Bangladeshi international student</p>
              </div>
              <div class="resume-item">
                <h4>AI in Accounting — SWAYAM Course</h4>
                <p>Indian Institute of Management Bangalore (IIMB) · SWAYAM<br>Completed 8-week course</p>
              </div>
            </section>
            <section class="resume-block">
              <h3>Skills &amp; Expertise</h3>
              {skill_rows}
            </section>
            <section class="resume-block">
              <h3>Contact</h3>
              <p class="small muted">Email: <a href="mailto:{EMAIL}">{EMAIL}</a></p>
              <p class="small muted">LinkedIn: <a href="{LINKEDIN_URL}" target="_blank" rel="noopener noreferrer">fakru-uddin-papon-635884412</a></p>
              <p class="small muted">GitHub: <a href="{GITHUB_URL}" target="_blank" rel="noopener noreferrer">fakruuddinpapon-arch</a></p>
              <p class="small muted">Papon From BD — <a href="{INSTAGRAM_URL}" target="_blank" rel="noopener noreferrer">Instagram</a> · <a href="{FACEBOOK_URL}" target="_blank" rel="noopener noreferrer">Facebook</a> · <a href="{YOUTUBE_URL}" target="_blank" rel="noopener noreferrer">YouTube</a></p>
            </section>
          </aside>
          <div class="resume-main">
            <section class="resume-block">
              <h3>Profile</h3>
              <p class="small">Bangladeshi international student pursuing B.Com (Hons.) at Banaras Hindu University, India, with BHU coursework through Semester 5 completed and the 8-week AI in Accounting course from the Indian Institute of Management Bangalore (IIMB · SWAYAM) completed. I connect Commerce, Finance, Business Management, AI, Technology, Creativity and International Business — working with Python, Excel, Power BI, data analytics, AI automation, graphic design and photo &amp; video ads.</p>
            </section>
            <section class="resume-block">
              <h3>BHU Coursework — Semesters 1–5 (Completed)</h3>
              {bhu_rows}
            </section>
            <section class="resume-block">
              <h3>IIMB · SWAYAM — AI in Accounting (Completed)</h3>
              <p class="small">8-week course covering accounting foundations, AI bookkeeping and tax, AI tools, GPT &amp; API accounting models, cloud-based AI systems, forecasting, risk and compliance, integration and ethics.</p>
              {iimb_rows}
            </section>
            <section class="resume-block">
              <h3>Projects &amp; Practical Work</h3>
              <p class="small">Academic and personal projects across final-accounts automation, business accounting, financial data analytics, AI-assisted accounting workflows, graphic design and multimedia storytelling.</p>
              <div class="resume-items">{project_items}</div>
            </section>
            <section class="resume-block">
              <h3>Vision &amp; Open To</h3>
              <p class="small"><strong>THINK GLOBALLY, BUILD INTERNATIONALLY.</strong> Coming from Bangladesh and studying in India, I aspire to build an international business career connecting Commerce, Finance, Business Management, AI, Technology and Creativity. “Think Globally. Create Fearlessly. Innovate Continuously. Build Beyond Borders.”</p>
              <p class="small">Open to: International Business Networking · Accounting &amp; Finance Opportunities · Internships · Creative Freelance Projects · Collaborations · Global Connections. Let's connect, exchange ideas, and create opportunities together!</p>
            </section>
          </div>
        </div>
        <footer class="resume-footer small muted">Resume content reflects the information supplied by Fakru Uddin Papon.</footer>
      </article>
    </div>
  </section>
</main>'''
    return page("Resume", f"Resume of {BRAND}: B.Com (Hons.) student at BHU, Semesters 1–5 coursework, IIM Bangalore AI in Accounting course (SWAYAM), skills and projects.", "resume", "", body, body_class="resume-page", canonical=SITE_URL + "resume.html")


# ---------------------------------------------------------------------------
# Browse
# ---------------------------------------------------------------------------
def render_browse(problems: list[dict]) -> str:
    body = f'''
<main>
  <section class="page-head">
    <div class="container">
      <div class="breadcrumb"><a href="index.html">Home</a><span class="sep">/</span><span class="current">Problems</span></div>
      <span class="eyebrow">Problem library</span>
      <h1>Find the right final-accounts problem.</h1>
      <p class="lead">Browse {len(problems)} solved sets, filter by difficulty, topic or concept, and open any problem for the full T-account solution. Upload your own dataset CSV to replace the library in this browser.</p>
    </div>
  </section>

  <section class="section-tight" id="upload" style="padding-top:8px">
    <div class="container">
      <div class="card upload-bar">
        <div class="dropzone" id="uploadZone" role="button" tabindex="0" aria-label="Upload a dataset CSV">
          <span class="dropzone-icon">{icon("upload")}</span>
          <div><strong>Upload a dataset CSV</strong><small>Drop your file here or click to browse — up to 8 MB. Solutions are recalculated live in this browser.</small></div>
          <input type="file" id="datasetFileInput" accept=".csv,text/csv" hidden>
        </div>
        <div class="upload-side">
          <div class="upload-actions">
            <a class="btn btn-outline btn-sm" href="data/accounting_dataset.csv" download>{icon("download")} Sample dataset CSV</a>
            <a class="btn btn-ghost btn-sm" href="data/upload_trial_balance_template.csv" download>Trial-balance template</a>
          </div>
          <p class="upload-note">Dataset columns: <span class="mono">id, title, trial_balance_json, adjustments_json</span> and optional descriptive fields. Missing answers are fine — the engine computes them. Invalid rows are skipped with a reason.</p>
        </div>
      </div>
      <div id="uploadMessages" aria-live="polite"></div>
      <div id="datasetStatus"></div>
      <div class="mini-stats" id="browseStats"></div>
    </div>
  </section>

  <section class="section-tight" id="library" style="padding-top:6px">
    <div class="container">
      <div class="card toolbar" role="search" aria-label="Filter problems">
        <div class="search-wrap">
          {icon("search")}
          <input class="input" id="searchInput" type="search" placeholder="Search title, business, concept, ID…" aria-label="Search problems" autocomplete="off">
        </div>
        <div class="field narrow"><label for="difficultyFilter">Level</label>
          <select class="select" id="difficultyFilter"><option value="all">All levels</option><option value="easy">Easy</option><option value="medium">Medium</option><option value="hard">Hard</option></select></div>
        <div class="field wide"><label for="topicFilter">Topic</label><select class="select" id="topicFilter"><option value="all">All topics</option></select></div>
        <div class="field wide"><label for="conceptFilter">Concept</label><select class="select" id="conceptFilter"><option value="all">All concepts</option></select></div>
        <div class="field"><label for="sortSelect">Sort by</label>
          <select class="select" id="sortSelect">
            <option value="order">Dataset order</option><option value="title">Title A–Z</option><option value="net_profit">Net profit (high → low)</option>
            <option value="net_margin">Net margin (high → low)</option><option value="gross_profit">Gross profit (high → low)</option>
            <option value="sales">Sales (high → low)</option><option value="balance_sheet_total">Balance sheet (high → low)</option>
          </select></div>
        <div class="field narrow"><label for="pageSizeSelect">Rows</label>
          <select class="select" id="pageSizeSelect"><option value="4">4 per page</option><option value="8">8 per page</option><option value="all">Show all</option></select></div>
        <div class="field" style="flex:0 0 auto;justify-content:flex-end"><label>&nbsp;</label><button class="btn btn-ghost btn-sm" id="clearFiltersBtn" type="button">{icon("refresh")} Clear</button></div>
      </div>

      <div class="result-count" id="resultCount"></div>
      <div class="card table-card">
        <div class="table-scroll">
          <table class="data-table" aria-label="Solved problems">
            <thead><tr><th>Problem</th><th>Level &amp; topic</th><th class="num">Sales</th><th class="num">Gross profit</th><th class="num">Net profit</th><th class="num">Net margin</th><th class="num">Actions</th></tr></thead>
            <tbody id="problemTableBody"></tbody>
          </table>
        </div>
        <div class="pagination" id="pagination"></div>
      </div>
    </div>
  </section>

  <section class="section-tight" style="padding-top:10px">
    <div class="container">
      <div class="info-grid">
        <div class="note-card"><span class="note-num">{icon("file", 14)}</span><div><h4>Uploading a dataset</h4><p>Each CSV row is one problem with JSON arrays for <span class="mono">trial_balance_json</span> and <span class="mono">adjustments_json</span>. The engine validates the trial balance and rebuilds the whole solution.</p></div></div>
        <div class="note-card"><span class="note-num">{icon("shield", 14)}</span><div><h4>Nothing leaves your device</h4><p>Uploaded datasets are parsed and stored only in this browser (localStorage). If the dataset is too large it stays in memory for the current page visit.</p></div></div>
        <div class="note-card"><span class="note-num">{icon("calculator", 14)}</span><div><h4>Your data, still editable</h4><p>Uploaded problems can be previewed in place and opened in the calculator, where you can edit the trial balance, add adjustments and export the result.</p></div></div>
      </div>
    </div>
  </section>
</main>'''
    return page("Problem library", "Browse, search and filter solved final accounts problems, or upload your own accounting dataset CSV in the browser.", "lab", "", body, canonical=SITE_URL + "browse.html")


# ---------------------------------------------------------------------------
# Problem detail
# ---------------------------------------------------------------------------
def render_problem(problem: dict, problems: list[dict]) -> str:
    base = "../"
    pid = problem["id"]
    s = problem["summary"]
    sol = problem["solution"]
    idx = next((i for i, p in enumerate(problems) if p["id"] == pid), 0)
    prev_p = problems[idx - 1] if idx > 0 else None
    nxt_p = problems[idx + 1] if idx < len(problems) - 1 else None
    adj_texts = problem["adjustmentText"] or [f"Adjustment {i + 1}" for i in range(len(problem["adjustments"]))]
    ratio_text = "Current ratio " + (f'{s["current_ratio"]:.2f}×' if s["current_ratio"] is not None else "—")
    tb_note = (f"Total debit equals total credit at {money(s['total_debit'])}. "
               "Every adjustment below is applied before the statements are prepared.") if abs(s["total_debit"] - s["total_credit"]) < 0.005 else \
              f"Trial balance differs by {money(abs(s['total_debit'] - s['total_credit']))} — check the source data."

    prev_html = (f'<a href="{esc(prev_p["id"])}.html"><div class="pn-label">← Previous problem</div>'
                 f'<div class="pn-title">{esc(prev_p["id"])} · {esc(prev_p["title"])}</div></a>') if prev_p else "<span></span>"
    next_html = (f'<a class="next" href="{esc(nxt_p["id"])}.html"><div class="pn-label">Next problem →</div>'
                 f'<div class="pn-title">{esc(nxt_p["id"])} · {esc(nxt_p["title"])}</div></a>') if nxt_p else "<span></span>"

    body = f'''
<main>
  <section class="problem-hero">
    <div class="container">
      <div class="breadcrumb"><a href="{base}index.html">Home</a><span class="sep">/</span><a href="{base}browse.html">Problems</a><span class="sep">/</span><span class="current">{esc(pid)}</span></div>
      <div class="problem-hero-grid">
        <div>
          <span class="eyebrow">{esc(problem["topic"])} · {esc(problem["source"])}</span>
          <h1>{esc(problem["title"])}</h1>
          <div class="problem-meta">
            <span>{esc(problem["business"])}</span><span class="dot-sep">·</span>
            <span>Proprietor: {esc(problem["proprietor"])}</span><span class="dot-sep">·</span>
            <span>Year ended {esc(problem["periodEnd"])}</span><span class="dot-sep">·</span>
            {diff_pill(problem["difficulty"])}
            <span class="pill pill-outline">{len(problem["adjustments"])} adjustments</span>
          </div>
          <div class="problem-actions">
            <a class="btn btn-primary" href="#solution">Jump to solution</a>
            <a class="btn btn-outline" href="{base}calculator.html?problem={esc(pid)}">{icon("calculator")} Open in calculator</a>
            <button class="btn btn-ghost no-print" type="button" onclick="window.print()">{icon("printer")} Print / save PDF</button>
          </div>
        </div>
        <div class="problem-side-stats">
          <div class="side-stat"><div class="k">Trial balance</div><div class="v">{money(s["total_debit"])}</div><div class="s">Debit = credit</div></div>
          <div class="side-stat"><div class="k">Gross profit</div><div class="v">{money(s["gross_profit"])}</div><div class="s">GP margin {pct(s["gross_margin"])}</div></div>
          <div class="side-stat accent"><div class="k">Net profit</div><div class="v">{money(s["net_profit"])}</div><div class="s">NP margin {pct(s["net_margin"])}</div></div>
          <div class="side-stat"><div class="k">Balance sheet</div><div class="v">{money(s["balance_sheet_total"])}</div><div class="s">{esc(ratio_text)}</div></div>
        </div>
      </div>
    </div>
  </section>

  <section class="section-tight" style="padding-top:18px">
    <div class="container">
      <div class="question-grid">
        <article class="question-card card">
          <div class="question-card-head"><h3>The question</h3><span class="pill pill-green">{icon("table", 13)} Trial balance</span></div>
          <div class="question-card-body">
            <p class="scenario-text">{esc(problem["scenario"])}</p>
            {tb_table_html(problem["trialBalance"])}
            <p class="tb-note">{esc(tb_note)}</p>
          </div>
        </article>
        <article class="question-card card">
          <div class="question-card-head"><h3>Adjustments</h3><span class="pill pill-amber">{len(adj_texts)} item{"s" if len(adj_texts) != 1 else ""}</span></div>
          <div class="question-card-body">
            {adjustment_list_html(adj_texts)}
            <p class="tb-note">Adjustments are applied by the accounting engine in the order shown — each one flows into the Trading A/c, Profit &amp; Loss A/c or Balance Sheet automatically.</p>
          </div>
        </article>
      </div>
    </div>
  </section>

  <section class="section-tight" id="solution" style="padding-top:22px">
    <div class="container">
      <div class="solution-head">
        <div><span class="eyebrow">Worked solution</span><h2 style="margin-top:8px">From trial balance to balance sheet</h2>
          <p class="muted">T-format statements with every adjustment shown where it lands. Figures in brackets reduce the line above.</p></div>
        <div class="row row-wrap no-print">
          <button class="btn btn-outline btn-sm" id="toggleAnswersBtn" type="button">Hide solution</button>
        </div>
      </div>

      <div class="answer-peek card hidden" id="answerPeek">
        <h3>Ready when you are</h3>
        <p>The solution is hidden so you can attempt the problem first. Try the adjustments on paper, then reveal the statements to check your figures.</p>
        <button class="btn btn-primary" id="revealAnswersBtn" type="button">Reveal solution</button>
      </div>

      <div class="solution-body" id="solutionBody">
        {statements_html(problem, sol)}

        <section>
          <div class="section-head" style="margin-bottom:16px">
            <div><span class="eyebrow">Visual read</span><h2 style="font-size:clamp(1.45rem,2.5vw,1.95rem);margin-top:7px">The shape of the numbers</h2></div>
            <p class="small muted" style="max-width:420px">Three quick views of the same result: how sales become net profit, where the expenses go, and what the business owns.</p>
          </div>
          {charts_slot_html(pid)}
        </section>

        <section>
          <div class="section-head" style="margin-bottom:16px">
            <div><span class="eyebrow">Working notes</span><h2 style="font-size:clamp(1.45rem,2.5vw,1.95rem);margin-top:7px">How each adjustment was handled</h2></div>
            <p class="small muted" style="max-width:420px">The double-entry reasoning behind every adjusted line, in the order the engine applied it.</p>
          </div>
          {notes_html(sol)}
        </section>
      </div>

      <div class="prevnext no-print">{prev_html}{next_html}</div>
    </div>
  </section>
</main>'''
    seo_title = f'{problem["id"]} · {problem["business"]} Final Accounts'
    return page(seo_title, f'{problem["business"]} final accounts: trial balance, adjustments, solved Trading and Profit & Loss Account, Balance Sheet and working notes.', "lab", base, body, canonical=SITE_URL + f'problems/{problem["id"]}.html', topbar_title=f'{problem["id"]} · {problem["business"]}')


# ---------------------------------------------------------------------------
# Auto-calculator
# ---------------------------------------------------------------------------
def render_calculator() -> str:
    body = f'''
<main>
  <section class="page-head">
    <div class="container">
      <div class="breadcrumb"><a href="index.html">Home</a><span class="sep">/</span><span class="current">Calculator</span></div>
      <span class="eyebrow">Auto-calculator</span>
      <h1>Change a number. Watch the statements follow.</h1>
      <p class="lead">Load any problem from the dataset, edit its trial balance, add or remove year-end adjustments, and the Trading A/c, Profit &amp; Loss A/c, Balance Sheet, ratios and charts recalculate instantly in your browser.</p>
    </div>
  </section>

  <section class="section-tight" style="padding-top:8px">
    <div class="container-wide">
      <div class="card calc-toolbar">
        <div class="field"><label for="calcExample">Load a problem from the active dataset</label>
          <select class="select" id="calcExample"></select></div>
        <div class="spacer"></div>
        <div class="tb-actions">
          <button class="btn btn-soft btn-sm" id="calcResetBtn" type="button">{icon("refresh")} Reset values</button>
          <button class="btn btn-outline btn-sm" id="tbUploadBtn" type="button">{icon("upload")} Upload trial balance CSV</button>
          <input type="file" id="tbFileInput" accept=".csv,text/csv" hidden>
          <button class="btn btn-outline btn-sm" id="tbDownloadBtn" type="button">{icon("download")} Download TB CSV</button>
          <a class="btn btn-ghost btn-sm" href="data/upload_trial_balance_template.csv" download>Template</a>
        </div>
      </div>

      <div class="calc-workbench">
        <div class="stack">
          <section class="card calc-panel">
            <div class="calc-section-head">
              <div class="step"><span class="step-num">1</span><h3>Trial balance</h3></div>
              <button class="btn btn-soft btn-sm" id="tbAddRowBtn" type="button">{icon("plus")} Add account</button>
            </div>
            <div class="calc-section-body">
              <div style="overflow-x:auto">
                <table class="tb-editor" aria-label="Editable trial balance">
                  <thead><tr><th>Account</th><th class="num">Debit (₹)</th><th class="num">Credit (₹)</th><th>Group</th><th><span class="sr-only">Remove</span></th></tr></thead>
                  <tbody id="tbBody"></tbody>
                </table>
              </div>
              <div class="tb-editor-foot"><div class="tb-totals" id="tbTotals"></div></div>
              <p class="tiny faint" style="margin-top:9px;line-height:1.55">Type amounts without commas. A row’s <b>group</b> decides where it lands: Trading A/c, P&amp;L, Balance Sheet, or an opening adjustment linked to an expense.</p>
            </div>
          </section>

          <section class="card calc-panel">
            <div class="calc-section-head">
              <div class="step"><span class="step-num">2</span><h3>Adjustments</h3></div>
              <span class="pill pill-amber" id="adjCount">0 items</span>
            </div>
            <div class="calc-section-body">
              <div class="adj-list" id="adjList"></div>
              <div class="adj-add-row">
                <div class="field"><label for="adjTypeSelect">Adjustment type</label><select class="select" id="adjTypeSelect"></select></div>
                <button class="btn btn-amber" id="adjAddBtn" type="button">{icon("plus")} Add adjustment</button>
              </div>
            </div>
          </section>
        </div>

        <div class="calc-output" id="calcOutput">
          <div class="card calc-placeholder"><h3>Calculating…</h3><p>If this message stays visible, enable JavaScript — the calculator runs entirely in your browser.</p></div>
        </div>
      </div>
    </div>
  </section>

  <section class="section-tight" style="padding-top:14px">
    <div class="container-wide">
      <div class="section-head" style="margin-bottom:18px">
        <div><span class="eyebrow">How the engine thinks</span><h2 style="font-size:clamp(1.5rem,2.6vw,2rem);margin-top:7px">Rules behind the live numbers</h2></div>
        <p class="small muted" style="max-width:440px">The browser engine mirrors the Python engine used to build this site, so built-in and uploaded problems follow exactly the same accounting logic.</p>
      </div>
      <div class="info-grid">
        <div class="note-card"><span class="note-num">A</span><div><h4>Groups route every ledger balance</h4><p><span class="mono">purchases</span>, <span class="mono">sales</span> and direct items feed the Trading A/c; indirect items feed Profit &amp; Loss; assets, liabilities and capital build the Balance Sheet. The opening prepaid and outstanding groups are linked to their matching expense account.</p></div></div>
        <div class="note-card"><span class="note-num">B</span><div><h4>Opening adjustments are special</h4><p>The engine adds <span class="mono">opening_prepaid_expense</span> to the related expense and deducts <span class="mono">opening_outstanding_expense</span> from it. Supplies, bad debts and old provisions in the trial balance are netted automatically when you add a new provision.</p></div></div>
        <div class="note-card"><span class="note-num">C</span><div><h4>Stock, drawings and rounding</h4><p>A <span class="mono">stock</span> row is closing stock already adjusted in purchases; use the <span class="mono">closing_stock</span> adjustment only when stock is not in the trial balance. Goods drawings reduce purchases and capital. Manager’s commission rounds to the nearest rupee; everything else to two decimals.</p></div></div>
      </div>
      <div class="alert alert-info" style="margin-top:16px">{icon("info", 18)}<div><strong>Uploading your own trial balance?</strong> Use the template (columns <span class="mono">account, debit, credit, group, role</span>). Uploading replaces the trial balance and clears adjustments so you can build a fresh solution. For the exact group names and roles, choose any problem above and press <b>Download TB CSV</b> to see a working example.</div></div>
    </div>
  </section>
</main>'''
    return page("Auto-calculator", "Live final accounts calculator: edit a trial balance, add adjustments and see the Trading A/c, P&L A/c, Balance Sheet and charts update instantly.", "lab", "", body, canonical=SITE_URL + "calculator.html")


# ---------------------------------------------------------------------------
# Insights
# ---------------------------------------------------------------------------
def render_insights() -> str:
    body = f'''
<main>
  <section class="page-head">
    <div class="container">
      <div class="breadcrumb"><a href="index.html">Home</a><span class="sep">/</span><span class="current">Insights</span></div>
      <span class="eyebrow">Visual insights</span>
      <h1>See the story the numbers tell.</h1>
      <p class="lead">Compare profitability and margins across every problem, inspect what a balance sheet is made of, and spot which adjustments show up most often. Every chart is drawn from the active dataset — built-in or uploaded.</p>
    </div>
  </section>

  <section class="section-tight" style="padding-top:8px">
    <div class="container" id="insightsApp">
      <p class="small muted" id="insightsStatus" style="margin-bottom:18px">Charts are drawn from the built-in CSV dataset. Upload your own dataset on the <a href="browse.html">Browse page</a> and these charts update automatically.</p>

      <div class="card empty-state hidden" id="insightsEmpty">
        <span class="emoji">📊</span><h3>No dataset to visualise yet</h3>
        <p>Load the built-in problems or upload a dataset CSV, then come back to see the charts.</p>
        <a class="btn btn-primary" href="browse.html">Go to Browse</a>
      </div>

      <div id="insightsContent">
        <div class="mini-stats" id="insightStats"></div>

        <div class="insight-grid">
          <section class="insight-card card">
            <div class="chart-head"><div><h3>Profitability by problem</h3><p class="chart-sub">Sales, gross profit and net profit on a common rupee scale. Hover any bar for the exact amount.</p></div></div>
            <div class="chart-box" id="profitChart"></div>
          </section>
          <section class="insight-card card">
            <div class="chart-head"><div><h3>Margin profile</h3><p class="chart-sub">Gross margin shows trading efficiency; net margin shows what survives after every expense and adjustment.</p></div></div>
            <div class="chart-box" id="marginChart"></div>
          </section>
        </div>

        <div class="insight-grid">
          <section class="insight-card card">
            <div class="chart-head">
              <div><h3>Balance sheet composition</h3><p class="chart-sub" id="donutSub">Choose a problem and a side of the balance sheet.</p></div>
              <div class="row row-wrap no-print">
                <select class="select" id="donutProblem" aria-label="Problem to inspect"></select>
                <select class="select" id="donutSide" aria-label="Balance sheet side" style="min-width:150px">
                  <option value="assets">Assets</option><option value="liabilities">Capital &amp; liabilities</option>
                </select>
              </div>
            </div>
            <div class="chart-box" id="donutChart" style="min-height:220px"></div>
          </section>
          <section class="insight-card card">
            <div class="chart-head"><div><h3>Which adjustments appear most</h3><p class="chart-sub">How often each structured adjustment type is used across the active dataset.</p></div></div>
            <div class="chart-box" id="adjustChart"></div>
            <p class="insight-foot">Outstanding expenses, prepaid expenses and depreciation are the backbone of almost every set.</p>
          </section>
        </div>

        <div class="insight-grid">
          <section class="insight-card card">
            <div class="chart-head"><div><h3>Difficulty mix</h3><p class="chart-sub">How the active problem set is levelled, so you can pick the next challenge.</p></div></div>
            <div class="chart-box" id="difficultyChart"></div>
            <p class="insight-foot">Easy sets isolate the core adjustments; hard sets combine every adjustment type, including mid-year purchases and the manager’s commission.</p>
          </section>
          <section class="insight-card card">
            <div class="chart-head"><div><h3>Concept coverage</h3><p class="chart-sub">The concepts that appear in the most problems — useful for planning a revision session.</p></div></div>
            <div class="chart-box" id="conceptChart"></div>
            <p class="insight-foot">Every problem is tagged with the adjustments and ideas it practises; use the concept filter on <a href="browse.html">Browse</a> to drill into one.</p>
          </section>
        </div>
      </div>
    </div>
  </section>
</main>'''
    return page("Insights", "Visual insights from the accounting dataset: profitability, margins, balance sheet composition, adjustment frequency and concept coverage.", "lab", "", body, canonical=SITE_URL + "insights.html")


# ---------------------------------------------------------------------------
# AI in Accounting page
# ---------------------------------------------------------------------------
AI_TOPICS = [
    ("Machine learning",
     "Supervised, unsupervised and semi-supervised learning — how labelled and unlabelled data are used to "
     "classify transactions, group similar records and predict outcomes."),
    ("Deep learning &amp; neural networks",
     "Layered neural networks that learn patterns from large datasets; studied as the foundation behind modern "
     "document-reading and language tools."),
    ("Natural language processing (NLP)",
     "How software reads and organises human language and text, such as invoice descriptions, contracts and "
     "expense notes."),
    ("Robotic process automation (RPA)",
     "Rule-based software bots that move data between spreadsheets, email, ERP and accounting systems for "
     "repetitive accounting automation."),
    ("Cognitive automation",
     "Combining RPA with machine learning or NLP so a workflow can handle documents and exceptions instead of "
     "only fixed rules."),
    ("ANI and AGI",
     "ANI (artificial narrow intelligence) is AI built for one specific task, like reading an invoice. AGI "
     "(artificial general intelligence) is a hypothetical future system with human-like general ability — "
     "<strong>AGI does not exist yet</strong>."),
    ("Predictive modelling",
     "Using historical financial data and statistical models to estimate future outcomes, with assumptions "
     "that must be checked."),
    ("Revenue forecasting",
     "Projecting future revenue from trends, seasonality and business assumptions; studied as a forecast to "
     "review, not a guarantee."),
    ("Fraud detection &amp; anomaly detection",
     "Fraud detection and anomaly detection use rules and models to surface unusual payments, duplicate "
     "invoices or outliers for human investigation."),
    ("KPI tracking",
     "Choosing and monitoring key performance indicators such as margins, receivables days and expense ratios "
     "so performance can be reviewed consistently."),
    ("Financial reporting",
     "How AI can support faster financial reporting — reconciliations, summaries, dashboards and statement "
     "preparation — with a person checking the output."),
    ("Tax and compliance",
     "AI-assisted tax preparation, GST and compliance checks, document collection and deadline tracking, "
     "always subject to current law and professional review."),
    ("Data security",
     "Protecting financial data through access control, encryption, careful vendor selection and avoiding "
     "unnecessary sharing of confidential records."),
]

AI_TOOLS = [
    ("Fathom", "Financial analysis, KPI dashboards and management reporting."),
    ("Digits", "AI-assisted bookkeeping, expense tracking and anomaly surfacing."),
    ("Canopy", "Practice management and client accounting workflow software."),
    ("Karbon", "Workflow, task and team management for accounting practices."),
    ("Workiva", "Connected financial reporting, compliance and audit documentation."),
    ("Xero", "Cloud accounting with bank feeds, reconciliations and reporting."),
    ("QuickBooks", "Small-business bookkeeping, invoicing and financial reports."),
    ("TallyPrime", "Accounting, inventory, GST and compliance workflows used in India."),
    ("ClearTax", "Indian income-tax and GST filing and compliance software."),
    ("Power BI", "Business-intelligence dashboards and KPI reporting."),
    ("Tableau", "Interactive data visualisation and analytics dashboards."),
]

AI_PROJECTS = [
    ("Data entry automation", "Planned",
     "A planned project for moving repetitive ledger and form entries into spreadsheets with fewer manual steps."),
    ("Invoice processing", "Built",
     "A working browser demo that reads an invoice CSV and flags duplicates, missing fields, total mismatches "
     "and unusually large amounts."),
    ("Financial forecasting", "Planned",
     "A later project to test simple revenue and profit forecasts on a clearly labelled sample dataset."),
    ("Fraud and anomaly detection", "Planned",
     "A planned exercise in flagging unusual invoices and duplicate payments using a transparent rules-first approach."),
    ("Compliance checks", "Planned",
     "A planned checklist tool for basic invoice and tax compliance checks, with gaps handed to a human reviewer."),
]

AI_STATUS_CLASS = {"Built": "status-built", "In progress": "status-progress", "Planned": "status-planned"}


def render_ai_accounting() -> str:
    topic_cards = "".join(
        f'<article class="ai-topic-card"><h3>{title}</h3><p>{detail}</p></article>'
        for title, detail in AI_TOPICS
    )
    tool_cards = "".join(
        f'<article class="ai-tool-card"><div class="ai-tool-head"><h3>{esc(name)}</h3>'
        '<span class="pill pill-blue">Studied</span></div>'
        f'<p>{esc(detail)}</p></article>'
        for name, detail in AI_TOOLS
    )
    project_cards = []
    for name, status, detail in AI_PROJECTS:
        cls = AI_STATUS_CLASS.get(status, "status-planned")
        if status == "Built":
            action = (f'<a class="btn btn-primary btn-sm" href="invoice-processing.html">'
                      f'{icon("arrow")} Open the invoice processing demo</a>')
        else:
            action = '<span class="ai-soon">Not built yet — no results claimed</span>'
        project_cards.append(
            f'<article class="ai-project-card">'
            f'<div class="ai-project-head"><h3>{esc(name)}</h3>'
            f'<span class="status-pill {cls}">{esc(status)}</span></div>'
            f'<p>{esc(detail)}</p>'
            f'<div class="ai-project-foot">{action}</div>'
            '</article>'
        )
    project_cards_html = "".join(project_cards)
    body = f'''
<main>
  <section class="page-head">
    <div class="container">
      <div class="breadcrumb"><a href="index.html">Home</a><span class="sep">/</span><span class="current">AI in Accounting</span></div>
      <span class="eyebrow">AI in Accounting · IIMB SWAYAM notes</span>
      <h1>AI in Accounting: what I studied, what I built, and what AI still cannot do.</h1>
      <p class="lead">I'm Fakru Uddin Papon, a B.Com student at BHU (Banaras Hindu University). This page keeps my AI in Accounting learning honest: the concepts I studied, the tools I only studied, one working invoice processing demo, and the limits I would not ignore in real accounting automation. I also use Python for finance practice to check the arithmetic behind each example.</p>
      <div class="row row-wrap" style="margin-top:18px">
        <a class="btn btn-primary" href="invoice-processing.html">{icon("file")} Try the invoice processing demo</a>
        <a class="btn btn-outline" href="#studied">{icon("library")} Jump to what I studied</a>
      </div>
    </div>
  </section>

  <section class="section-tight" id="studied">
    <div class="container">
      <div class="ai-block card card-pad">
        <div class="ai-block-head">
          <span class="ai-block-num">01</span>
          <div>
            <span class="eyebrow">Block 1</span>
            <h2>What I studied</h2>
            <p class="muted">Topics covered through the completed AI in Accounting course (IIM Bangalore · SWAYAM), my B.Com coursework and self-study. Studying a topic is not the same as professional expertise.</p>
          </div>
        </div>
        <div class="ai-topic-grid">{topic_cards}</div>
        <div class="ai-callout">
          <span class="pill pill-amber">Important note</span>
          <p><strong>AGI does not exist yet.</strong> ANI (artificial narrow intelligence) describes the task-specific tools used today, such as document readers and forecasting models. AGI (artificial general intelligence) is still a research goal, not a product anyone can use in accounting.</p>
        </div>
      </div>
    </div>
  </section>

  <section class="section-tight" id="tools">
    <div class="container">
      <div class="ai-block card card-pad">
        <div class="ai-block-head">
          <span class="ai-block-num">02</span>
          <div>
            <span class="eyebrow">Block 2</span>
            <h2>Tools I studied</h2>
            <p class="muted">Each tool below is labelled <strong>Studied</strong>, not “expert”. I have studied these tools through coursework, demos and reading about how they are used in accounting and financial reporting workflows; this is not a claim of professional proficiency or certification.</p>
          </div>
        </div>
        <div class="ai-tool-grid">{tool_cards}</div>
      </div>
    </div>
  </section>

  <section class="section-tight" id="projects">
    <div class="container">
      <div class="ai-block card card-pad">
        <div class="ai-block-head">
          <span class="ai-block-num">03</span>
          <div>
            <span class="eyebrow">Block 3</span>
            <h2>Projects — Built, In progress or Planned</h2>
            <p class="muted">Every project carries an honest status. <strong>Built</strong> means a working demo is available now; <strong>In progress</strong> means started but not ready to show; <strong>Planned</strong> means not started yet. Only invoice processing is built so far.</p>
          </div>
        </div>
        <div class="ai-project-grid">{project_cards_html}</div>
      </div>
    </div>
  </section>

  <section class="section-tight" id="limits">
    <div class="container">
      <div class="ai-block card card-pad">
        <div class="ai-block-head">
          <span class="ai-block-num">04</span>
          <div>
            <span class="eyebrow">Block 4</span>
            <h2>Limits and risks</h2>
            <p class="muted">AI can help with accounting automation, but it is not a replacement for accounting judgement. These are the limits I would keep in view before trusting any AI output with real books.</p>
          </div>
        </div>
        <div class="ai-risk-grid">
          <article class="ai-risk-card">
            <span class="ai-risk-icon">{icon("target", 20)}</span>
            <div><h3>Accuracy</h3><p>OCR and language models can misread a vendor name, miss a tax line or make an arithmetic slip. Every extracted figure and every flag should be checked against the source document — especially totals, tax and dates.</p></div>
          </article>
          <article class="ai-risk-card">
            <span class="ai-risk-icon">{icon("shield", 20)}</span>
            <div><h3>Data privacy</h3><p>Invoices and ledgers contain confidential client and business data. Avoid pasting real financial records into unknown AI tools, check where data is stored, and prefer tools with clear access controls. This demo runs in your browser on made-up sample data only.</p></div>
          </article>
          <article class="ai-risk-card">
            <span class="ai-risk-icon">{icon("check", 20)}</span>
            <div><h3>Human review</h3><p>AI should prepare, flag and summarise; a qualified person should review and sign off. Fraud detection, tax and compliance outputs can be wrong in both directions, and a clean flag is not proof that an invoice is valid.</p></div>
          </article>
        </div>
        <p class="tiny faint ai-disclaimer">This page is study material and a learning demo, not professional accounting, tax or audit advice.</p>
      </div>
    </div>
  </section>
</main>'''
    return page(
        "AI in Accounting Notes & Projects",
        "AI in Accounting notes by Fakru Uddin Papon: what I studied, tools I studied, honest project status and limits — including an invoice processing demo.",
        "ai", "", body, canonical=SITE_URL + "ai-in-accounting.html",
    )


# ---------------------------------------------------------------------------
# Invoice processing demo (data/sample_invoices.csv, validated in Python + JS)
# ---------------------------------------------------------------------------
def parse_invoice_amount(raw) -> float | None:
    text = str(raw if raw is not None else "").strip().replace(",", "").replace("\u20b9", "").replace("₹", "").strip()
    if not text:
        return None
    try:
        value = float(text)
    except ValueError:
        return None
    return value if math.isfinite(value) else None


def load_sample_invoices(path: Path = SAMPLE_INVOICES_CSV) -> list[dict]:
    if not path.exists():
        raise SystemExit(f"Missing sample invoices CSV: {path}")
    with path.open(encoding="utf-8-sig", newline="") as fh:
        reader = csv.DictReader(fh)
        fieldnames = [(name or "").strip() for name in (reader.fieldnames or [])]
        missing = [col for col in INVOICE_COLUMNS if col not in fieldnames]
        if missing:
            raise SystemExit("Sample invoices CSV is missing column(s): " + ", ".join(missing))
        rows = []
        for row in reader:
            clean = {col: (row.get(col) or "").strip() for col in INVOICE_COLUMNS}
            if any(clean.values()):
                rows.append(clean)
    if not rows:
        raise SystemExit("Sample invoices CSV has no rows.")
    return rows


def validate_invoices(rows: list[dict]) -> list[dict]:
    """Flag duplicate invoice numbers, missing fields, total mismatches and large totals.

    Mirrors validateInvoices() in assets/portfolio.js so server-rendered sample
    results and browser-uploaded results follow the same rules.
    """
    cleaned = []
    for row in rows:
        inv = {col: str(row.get(col) if row.get(col) is not None else "").strip() for col in INVOICE_COLUMNS}
        cleaned.append(inv)
    counts = Counter(inv["invoice_no"].lower() for inv in cleaned if inv["invoice_no"])
    results = []
    for inv in cleaned:
        flags = []
        missing = [col for col in ("invoice_no", "date", "vendor") if not inv[col]]
        amount = parse_invoice_amount(inv["amount"])
        tax = parse_invoice_amount(inv["tax"])
        total = parse_invoice_amount(inv["total"])
        invalid = []
        for name, value in (("amount", amount), ("tax", tax), ("total", total)):
            if not inv[name]:
                missing.append(name)
            elif value is None:
                invalid.append(name)
        if missing:
            flags.append("Missing field: " + ", ".join(missing))
        if invalid:
            flags.append("Invalid number: " + ", ".join(invalid))
        key = inv["invoice_no"].lower()
        if key and counts.get(key, 0) > 1:
            flags.append(f"Duplicate invoice number ({counts[key]}×)")
        if amount is not None and tax is not None and total is not None:
            expected = amount + tax
            if abs(total - expected) > 0.005:
                flags.append(f"Total ≠ amount + tax (expected {expected:.2f})")
        if total is not None and total >= LARGE_INVOICE_THRESHOLD:
            flags.append("Unusually large amount (≥ ₹1,00,000)")
        results.append({
            "invoice_no": inv["invoice_no"], "date": inv["date"], "vendor": inv["vendor"],
            "amount": amount, "tax": tax, "total": total, "flags": flags,
        })
    return results


def invoice_summary(results: list[dict]) -> dict:
    total = len(results)
    clean = sum(1 for r in results if not r["flags"])
    return {
        "total": total,
        "clean": clean,
        "flagged": total - clean,
        "issues": sum(len(r["flags"]) for r in results),
    }


def invoice_flags_html(flags: list[str]) -> str:
    if not flags:
        return '<span class="flag-pill flag-ok">OK — no issues</span>'
    return '<div class="flag-list">' + "".join(
        f'<span class="flag-pill flag-bad">{esc(flag)}</span>' for flag in flags
    ) + '</div>'


def _invoice_text_cell(value: str) -> str:
    if value:
        return esc(value)
    return '<span class="inv-missing">Missing</span>'


def _invoice_money_cell(value: float | None) -> str:
    if value is None:
        return '<td class="num inv-missing">—</td>'
    return f'<td class="num">{esc(money(value))}</td>'


def invoice_rows_html(results: list[dict]) -> str:
    rows = []
    for r in results:
        row_cls = ' class="inv-row-flagged"' if r["flags"] else ""
        rows.append(
            f'<tr{row_cls}>'
            f'<td>{_invoice_text_cell(r["invoice_no"])}</td>'
            f'<td>{_invoice_text_cell(r["date"])}</td>'
            f'<td>{_invoice_text_cell(r["vendor"])}</td>'
            f'{_invoice_money_cell(r["amount"])}'
            f'{_invoice_money_cell(r["tax"])}'
            f'{_invoice_money_cell(r["total"])}'
            f'<td>{invoice_flags_html(r["flags"])}</td>'
            '</tr>'
        )
    return "".join(rows)


def invoice_stats_html(results: list[dict]) -> str:
    s = invoice_summary(results)
    cards = [
        ("Invoices checked", s["total"], "Rows read from the CSV"),
        ("Clean rows", s["clean"], "No flags raised"),
        ("Flagged rows", s["flagged"], "Need a closer look"),
        ("Flags raised", s["issues"], "Across all rules"),
    ]
    return "".join(
        f'<div class="mini-stat card"><div class="k">{esc(k)}</div><div class="v">{v}</div><div class="d">{esc(d)}</div></div>'
        for k, v, d in cards
    )


def render_invoice_processing() -> str:
    sample_rows = load_sample_invoices()
    results = validate_invoices(sample_rows)
    summary = invoice_summary(results)
    body = f'''
<main>
  <section class="page-head">
    <div class="container">
      <div class="breadcrumb"><a href="index.html">Home</a><span class="sep">/</span><a href="ai-in-accounting.html">AI in Accounting</a><span class="sep">/</span><span class="current">Invoice processing</span></div>
      <span class="eyebrow">Project · Built · Browser demo</span>
      <h1>Invoice processing demo: upload a CSV, see what gets flagged.</h1>
      <p class="lead">A browser-only demo of accounting automation for invoice processing. Upload a CSV with <span class="mono">invoice_no, date, vendor, amount, tax, total</span> and the page flags duplicate invoice numbers, missing fields, totals that do not equal amount + tax, and unusually large amounts.</p>
      <div class="row row-wrap" style="margin-top:18px">
        <a class="btn btn-outline" href="ai-in-accounting.html">{icon("spark")} Back to AI in Accounting</a>
      </div>
    </div>
  </section>

  <section class="section-tight" id="invoice-demo" style="padding-top:8px">
    <div class="container">
      <div class="sample-banner" role="note">
        <span class="pill pill-amber">Sample data</span>
        <p><strong>All built-in invoices are made up.</strong> Invoice numbers, vendors, dates and amounts in the sample file are fictional and exist only to demonstrate the validation rules. Upload your own CSV to test other rows — the file is read in your browser and never uploaded to a server.</p>
      </div>

      <div class="card upload-bar" id="invoiceDemo">
        <div class="dropzone" id="invoiceUploadZone" role="button" tabindex="0" aria-label="Upload an invoices CSV">
          <span class="dropzone-icon">{icon("upload")}</span>
          <div><strong>Upload an invoices CSV</strong><small>Drop your file here or click to browse — up to 1 MB and 500 invoices. Required columns: invoice_no, date, vendor, amount, tax, total.</small></div>
          <input type="file" id="invoiceFileInput" accept=".csv,text/csv" hidden>
        </div>
        <div class="upload-side">
          <div class="upload-actions">
            <a class="btn btn-outline btn-sm" href="data/sample_invoices.csv" download>{icon("download")} Sample invoices CSV</a>
            <button class="btn btn-ghost btn-sm" id="invoiceResetBtn" type="button">{icon("refresh")} Reset to sample</button>
          </div>
          <p class="upload-note">Rows are never silently dropped: missing or non-numeric values are flagged in the table. Start from the sample CSV to see every rule in action.</p>
        </div>
      </div>
      <div id="invoiceMessages" aria-live="polite"></div>
      <p class="result-count" id="invoiceStatus">Showing built-in sample data — {summary["total"]} made-up invoices.</p>
      <div class="mini-stats" id="invoiceStats">{invoice_stats_html(results)}</div>

      <div class="card table-card">
        <div class="table-scroll">
          <table class="data-table invoice-table" aria-label="Invoice validation results">
            <thead><tr><th>Invoice no</th><th>Date</th><th>Vendor</th><th class="num">Amount (₹)</th><th class="num">Tax (₹)</th><th class="num">Total (₹)</th><th>Flags</th></tr></thead>
            <tbody id="invoiceTableBody">{invoice_rows_html(results)}</tbody>
          </table>
        </div>
      </div>
    </div>
  </section>

  <section class="section-tight" id="invoice-rules">
    <div class="container">
      <div class="section-head">
        <div><span class="eyebrow">Validation rules</span><h2 style="margin-top:8px">What the demo checks</h2></div>
        <p class="muted">Four transparent rules, applied to every row. They are deliberately simple so the logic can be read and tested.</p>
      </div>
      <div class="info-grid invoice-rules">
        <div class="note-card"><span class="note-num">{icon("copy", 14)}</span><div><h4>1 · Duplicate invoice numbers</h4><p>If an <span class="mono">invoice_no</span> appears more than once, every matching row is flagged with the number of occurrences.</p></div></div>
        <div class="note-card"><span class="note-num">{icon("warn", 14)}</span><div><h4>2 · Missing fields</h4><p>Blank <span class="mono">invoice_no</span>, <span class="mono">date</span>, <span class="mono">vendor</span>, <span class="mono">amount</span>, <span class="mono">tax</span> or <span class="mono">total</span> is listed. Non-numeric amounts are flagged separately.</p></div></div>
        <div class="note-card"><span class="note-num">{icon("calculator", 14)}</span><div><h4>3 · Total check</h4><p><span class="mono">total</span> must equal <span class="mono">amount + tax</span> within ₹0.01. Mismatches show the expected figure.</p></div></div>
        <div class="note-card"><span class="note-num">{icon("trend", 14)}</span><div><h4>4 · Unusually large amounts</h4><p>A total of ₹1,00,000 or more is flagged for review. This threshold is a demo choice, not a real audit limit.</p></div></div>
      </div>
      <div class="card card-pad invoice-limits" style="margin-top:18px">
        <div class="row row-wrap" style="align-items:flex-start;gap:12px">
          <span class="pill pill-outline">Limits</span>
          <div class="grow">
            <h3 style="font-size:1.05rem;margin-bottom:4px">A learning demo, not an accounting system</h3>
            <p class="muted small">This page does not verify GST rates, vendor master data, dates or approvals, and it does not replace human review. Flagged rows always need a person to check the source document. Built as the first project on the <a href="ai-in-accounting.html">AI in Accounting page</a>; the validation rules run both at build time in Python and live in your browser.</p>
          </div>
        </div>
      </div>
    </div>
  </section>
</main>'''
    return page(
        "Invoice Processing Demo",
        "Try a browser invoice processing demo with sample CSV data: flags duplicates, missing fields, tax total mismatches and unusually large amounts.",
        "invoice", "", body, canonical=SITE_URL + "invoice-processing.html",
    )


# ---------------------------------------------------------------------------
# Site writer
# ---------------------------------------------------------------------------
def render_data_js(problems: list[dict]) -> str:
    payload = {"problems": problems}
    raw = json.dumps(payload, ensure_ascii=False, separators=(",", ":"))
    raw = raw.replace("</", "<\\/").replace("\u2028", "\\u2028").replace("\u2029", "\\u2029")
    return "/* Generated by build.py from data/accounting_dataset.csv — do not edit by hand. */\nwindow.ACCOUNTING_DATA = " + raw + ";\n"


def build_site(problems: list[dict]) -> None:
    # Prepare output folders, clearing stale generated problem pages only.
    (SITE / "problems").mkdir(parents=True, exist_ok=True)
    (SITE / "assets").mkdir(parents=True, exist_ok=True)
    (SITE / "data").mkdir(parents=True, exist_ok=True)
    for old in (SITE / "problems").glob("*.html"):
        old.unlink()

    # Copy client assets and downloadable data.
    for name in ("styles.css", "engine.js", "app.js", "portfolio.js", "profile-placeholder.svg"):
        shutil.copyfile(ASSETS / name, SITE / "assets" / name)
    profile = profile_image_name()
    if profile != "profile-placeholder.svg":
        shutil.copyfile(ASSETS / profile, SITE / "assets" / profile)
    for name in ("profile-96.jpg", "profile-192.jpg", "logo.png", "logo.svg",
                 "vine-border.png", "vine-border.svg"):
        if (ASSETS / name).exists():
            shutil.copyfile(ASSETS / name, SITE / "assets" / name)
    certs_dir = ASSETS / "certificates"
    if certs_dir.is_dir():
        shutil.copytree(certs_dir, SITE / "assets" / "certificates", dirs_exist_ok=True)
    shutil.copyfile(DATA_CSV, SITE / "data" / "accounting_dataset.csv")
    if not TEMPLATE_CSV.exists():
        raise SystemExit(f"Missing trial-balance template: {TEMPLATE_CSV}")
    shutil.copyfile(TEMPLATE_CSV, SITE / "data" / "upload_trial_balance_template.csv")
    if not SAMPLE_INVOICES_CSV.exists():
        raise SystemExit(f"Missing sample invoices CSV: {SAMPLE_INVOICES_CSV}")
    shutil.copyfile(SAMPLE_INVOICES_CSV, SITE / "data" / "sample_invoices.csv")
    if CERT_CSV.exists():
        shutil.copyfile(CERT_CSV, SITE / "data" / "certificates.csv")
    else:
        (SITE / "data" / "certificates.csv").write_text(",".join(CERT_COLUMNS) + "\n", encoding="utf-8", newline="\n")

    # Downloadable resume, Python analytics showcase and demo script.
    resume_pdf = ASSETS / "Fakru_Uddin_Papon_Resume.pdf"
    if not resume_pdf.exists():
        raise SystemExit("Missing resume PDF. Run 'python tools/make_resume.py' first.")
    shutil.copyfile(resume_pdf, SITE / "assets" / resume_pdf.name)
    analytics_src = ASSETS / "analytics"
    if not (analytics_src / "analytics_metrics.json").exists():
        raise SystemExit("Missing analytics showcase. Run 'python tools/analytics_demo.py' first.")
    shutil.copytree(analytics_src, SITE / "assets" / "analytics", dirs_exist_ok=True)
    shutil.copyfile(ROOT / "tools" / "analytics_demo.py", SITE / "assets" / "analytics_demo.py")

    # GitHub Pages preparation: no Jekyll processing, robots and sitemap.
    (SITE / ".nojekyll").write_text("", encoding="utf-8")
    (SITE / "robots.txt").write_text(
        "User-agent: *\nAllow: /\n\nSitemap: " + SITE_URL + "sitemap.xml\n",
        encoding="utf-8", newline="\n",
    )
    sitemap_pages = [
        ("index.html", "1.0", "monthly"),
        ("browse.html", "0.8", "monthly"),
        ("calculator.html", "0.8", "monthly"),
        ("insights.html", "0.8", "monthly"),
        ("ai-in-accounting.html", "0.8", "monthly"),
        ("invoice-processing.html", "0.7", "monthly"),
        ("resume.html", "0.8", "monthly"),
    ] + [(f'problems/{p["id"]}.html', "0.7", "yearly") for p in problems]
    sitemap_urls = []
    for rel, priority, freq in sitemap_pages:
        loc = SITE_URL if rel == "index.html" else SITE_URL + rel
        sitemap_urls.append(
            f"  <url><loc>{esc(loc)}</loc><changefreq>{freq}</changefreq><priority>{priority}</priority></url>"
        )
    (SITE / "sitemap.xml").write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        + "\n".join(sitemap_urls) + "\n</urlset>\n",
        encoding="utf-8", newline="\n",
    )

    # Data bridge for the browser.
    (SITE / "assets" / "data.js").write_text(render_data_js(problems), encoding="utf-8", newline="\n")

    outputs = {
        "index.html": render_home(problems),
        "browse.html": render_browse(problems),
        "calculator.html": render_calculator(),
        "insights.html": render_insights(),
        "ai-in-accounting.html": render_ai_accounting(),
        "invoice-processing.html": render_invoice_processing(),
        "resume.html": render_resume(),
    }
    for problem in problems:
        outputs[f'problems/{problem["id"]}.html'] = render_problem(problem, problems)
    for rel, content in outputs.items():
        (SITE / rel).write_text(content, encoding="utf-8", newline="\n")


def main() -> None:
    problems = load_dataset()
    build_site(problems)
    total_adj = sum(len(p["adjustments"]) for p in problems)
    print(f"Built Fakru Uddin Papon portfolio site in {SITE}")
    print(f"  Problems:    {len(problems)} ({', '.join(p['id'] for p in problems)})")
    print(f"  Adjustments: {total_adj}")
    for p in problems:
        s = p["summary"]
        print(f"  {p['id']:<5} TB {inr(s['total_debit']):>9} | GP {inr(s['gross_profit']):>9} | "
              f"NP {inr(s['net_profit']):>9} | BS {inr(s['balance_sheet_total']):>9}")
    pages = sorted(p.relative_to(SITE).as_posix() for p in SITE.rglob("*.html"))
    print(f"  HTML pages:  {len(pages)}")
    print("  Open site/index.html in a browser (works directly from file://).")


if __name__ == "__main__":
    main()
