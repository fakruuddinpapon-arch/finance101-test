"""Core tests for the accounting engine, dataset and generated HTML.

Run:  python -m pytest -q
"""
from __future__ import annotations

import csv
import json
import re
from pathlib import Path

import pytest

import build
from accounting_engine import EngineError, calculate


# ---------------------------------------------------------------------------
# Engine behaviour
# ---------------------------------------------------------------------------
def test_minimal_accounts_and_manager_commission_rounding():
    tb = [
        {"account": "Purchases", "debit": 60000, "credit": 0, "group": "purchases", "role": "purchases"},
        {"account": "Salaries", "debit": 20000, "credit": 0, "group": "expense", "role": "salaries"},
        {"account": "Bank", "debit": 50000, "credit": 0, "group": "cash_bank", "role": "bank"},
        {"account": "Sales", "debit": 0, "credit": 100000, "group": "sales", "role": "sales"},
        {"account": "Capital", "debit": 0, "credit": 30000, "group": "capital", "role": "capital"},
    ]
    sol = calculate(tb, [{"type": "manager_commission", "rate": 10}], proprietor="Test")
    s = sol["summary"]
    assert s["gross_profit"] == 40000
    assert s["profit_before_commission"] == 20000
    # 10% of profit after charging commission: 20,000 x 10 / 110 = 1,818.18 -> 1,818 (nearest rupee)
    assert s["net_profit"] == 18182
    assert s["current_liabilities"] == 1818
    assert sol["profitAndLoss"]["total_debit"] == sol["profitAndLoss"]["total_credit"] == 40000
    assert sol["balanceSheet"]["total_assets"] == sol["balanceSheet"]["total_liabilities"] == 50000
    labels = [line["label"] for line in sol["profitAndLoss"]["debit"]]
    assert "To Manager's Commission" in labels


def test_featured_il12_matches_textbook_solution():
    problems = build.load_dataset()
    il12 = next(p for p in problems if p["id"] == "IL12")
    s = il12["summary"]
    assert s["total_debit"] == s["total_credit"] == 31882
    assert s["gross_profit"] == 5544
    assert s["profit_before_commission"] == 3650
    assert s["net_profit"] == 3318
    assert s["balance_sheet_total"] == 11512
    assert s["current_assets"] == 6196 and s["current_liabilities"] == 2720

    # Spot-check the balance sheet composition from the textbook page 256.
    bs = il12["solution"]["balanceSheet"]
    assets = {line["label"]: line["net"] for line in bs["assets"]}
    liabilities = {line["label"]: line["net"] for line in bs["liabilities"]}
    assert assets["Furniture"] == 756
    assert assets["Machinery"] == 4360
    assert liabilities["Creditors"] == 2300
    assert liabilities["Vijeta Capital"] == 8792
    assert len(il12["solution"]["workingNotes"]) == 10
    # Manager's commission is rounded to the nearest rupee, not to paise.
    pnl_lines = {line["label"]: line["net"] for line in il12["solution"]["profitAndLoss"]["debit"]}
    assert pnl_lines["To Manager's Commission"] == 332


def test_engine_rejects_invalid_inputs_with_clear_messages():
    bad_group = [{"account": "X", "debit": 10, "credit": 0, "group": "nonsense", "role": "x"}]
    with pytest.raises(EngineError, match="Unknown group"):
        calculate(bad_group, [])

    unbalanced = [
        {"account": "Sales", "debit": 0, "credit": 100, "group": "sales", "role": "sales"},
        {"account": "Cash", "debit": 90, "credit": 0, "group": "cash_bank", "role": "cash"},
    ]
    with pytest.raises(EngineError, match="out of balance"):
        calculate(unbalanced, [])

    good = [
        {"account": "Sales", "debit": 0, "credit": 100, "group": "sales", "role": "sales"},
        {"account": "Rent", "debit": 20, "credit": 0, "group": "expense", "role": "rent"},
        {"account": "Cash", "debit": 80, "credit": 0, "group": "cash_bank", "role": "cash"},
    ]
    with pytest.raises(EngineError, match="Unknown adjustment type"):
        calculate(good, [{"type": "bogus"}])
    with pytest.raises(EngineError, match="amount must be greater than zero"):
        calculate(good, [{"type": "outstanding_expense", "target": "rent", "amount": -5, "label": "O/s Rent"}])
    with pytest.raises(EngineError, match="choose an expense account"):
        calculate(good, [{"type": "outstanding_expense", "target": "missing", "amount": 5, "label": "O/s X"}])


def test_wrong_side_amounts_suggest_the_right_group():
    # Credit amount parked in a debit-balance group (the "Extra income as Cash / bank" mistake).
    with pytest.raises(EngineError) as excinfo:
        calculate([{"account": "Extra income", "debit": 0, "credit": 5000, "group": "cash_bank", "role": "extra_income"}], [])
    message = str(excinfo.value)
    assert "'Extra income' is in the 'Cash / bank' group, which only accepts a Debit balance" in message
    assert "Other income (P&L), Direct income (Trading A/c) or Sales" in message
    assert "keep it in Credit" in message

    # Debit amount parked in a credit-balance group.
    with pytest.raises(EngineError) as excinfo:
        calculate([{"account": "Rent", "debit": 500, "credit": 0, "group": "sales", "role": "rent"}], [])
    message = str(excinfo.value)
    assert "'Rent' is in the 'Sales' group, which only accepts a Credit balance" in message
    assert "Indirect expense (P&L), Purchases, Fixed asset or Cash / bank" in message
    assert "keep it in Debit" in message

    # Following the advice (credit amount + Other income group + matching debit) builds the statements.
    tb = [
        {"account": "Cash in Hand", "debit": 15000, "credit": 0, "group": "cash_bank", "role": "cash"},
        {"account": "Capital", "debit": 0, "credit": 10000, "group": "capital", "role": "capital"},
        {"account": "Extra income", "debit": 0, "credit": 5000, "group": "other_income", "role": "extra_income"},
    ]
    sol = calculate(tb, [])
    assert sol["summary"]["net_profit"] == 5000
    assert sol["summary"]["balance_sheet_total"] == 15000
    assert "By Extra income" in [line["label"] for line in sol["profitAndLoss"]["credit"]]


def test_adjustment_target_errors_name_the_required_group():
    tb = [
        {"account": "Sales", "debit": 0, "credit": 100, "group": "sales", "role": "sales"},
        {"account": "Rent", "debit": 20, "credit": 0, "group": "expense", "role": "rent"},
        {"account": "Cash", "debit": 80, "credit": 0, "group": "cash_bank", "role": "cash"},
    ]
    with pytest.raises(EngineError) as excinfo:
        calculate(tb, [{"type": "outstanding_expense", "target": "cash", "amount": 5, "label": "O/s Rent"}])
    assert "choose an expense account from the trial balance (its Group must be Direct expense (Trading A/c) or Indirect expense (P&L))" in str(excinfo.value)

    with pytest.raises(EngineError) as excinfo:
        calculate(tb, [{"type": "depreciation", "target": "cash", "rate": 10}])
    assert "choose a fixed asset account (its Group must be Fixed asset)" in str(excinfo.value)

    with pytest.raises(EngineError) as excinfo:
        calculate(tb, [{"type": "credit_purchase", "target": "cash", "liability": "cash", "amount": 50, "rate": 10}])
    assert "choose a fixed asset account (its Group must be Fixed asset)" in str(excinfo.value)

    with pytest.raises(EngineError) as excinfo:
        calculate(tb, [{"type": "provision_for_doubtful_debts", "rate": 5}])
    assert "add a Sundry Debtors account first (its Group must be Sundry debtors)" in str(excinfo.value)

    with pytest.raises(EngineError) as excinfo:
        calculate(tb, [{"type": "accrued_income", "target": "rent", "amount": 10, "label": "Accrued"}])
    assert "choose an other-income account (its Group must be Other income (P&L))" in str(excinfo.value)

    # Fixed asset exists, but the creditor picker points at capital instead of a current liability.
    cap_tb = [
        {"account": "Machinery", "debit": 100, "credit": 0, "group": "fixed_asset", "role": "machinery"},
        {"account": "Capital", "debit": 0, "credit": 100, "group": "capital", "role": "capital"},
    ]
    with pytest.raises(EngineError) as excinfo:
        calculate(cap_tb, [{"type": "credit_purchase", "target": "machinery", "liability": "capital", "amount": 50, "rate": 10}])
    assert "choose a creditor / current liability account (its Group must be Current liability)" in str(excinfo.value)


def test_goods_drawings_and_closing_stock_rules():
    tb = [
        {"account": "Purchases", "debit": 50000, "credit": 0, "group": "purchases", "role": "purchases"},
        {"account": "Sales", "debit": 0, "credit": 80000, "group": "sales", "role": "sales"},
        {"account": "Debtors", "debit": 40000, "credit": 0, "group": "debtor", "role": "debtors"},
        {"account": "Bank", "debit": 50000, "credit": 0, "group": "cash_bank", "role": "bank"},
        {"account": "Capital", "debit": 0, "credit": 60000, "group": "capital", "role": "capital"},
    ]
    # Stock is NOT in this trial balance, so closing_stock must add both the Trading credit and the asset.
    sol = calculate(tb, [
        {"type": "closing_stock", "amount": 10000},
        {"type": "goods_for_personal_use", "amount": 2000},
    ])
    assert sol["summary"]["gross_profit"] == 42000  # 80,000 - (50,000 - 2,000 + 10,000)
    assert sol["summary"]["net_profit"] == 42000
    # Capital falls by the drawings (2,000) and rises by net profit (42,000).
    liabilities = {line["label"]: line["net"] for line in sol["balanceSheet"]["liabilities"]}
    assert liabilities["Capital"] == 100000
    assets = {line["label"]: line["net"] for line in sol["balanceSheet"]["assets"]}
    assert assets["Closing Stock"] == 10000


# ---------------------------------------------------------------------------
# Dataset validation
# ---------------------------------------------------------------------------
def test_dataset_has_expected_problems_and_all_answers_are_consistent():
    problems = build.load_dataset()
    assert [p["id"] for p in problems] == ["IL12", "PS01", "PS06", "PS02", "PS03", "PS04", "PS05"]
    assert len(problems) == 7
    assert sum(len(p["adjustments"]) for p in problems) == 51
    for p in problems:
        fresh = calculate(p["trialBalance"], p["adjustments"], proprietor=p["proprietor"])
        assert fresh == p["solution"], p["id"]
        s = fresh["summary"]
        assert abs(s["total_debit"] - s["total_credit"]) < 0.005, p["id"]
        assert abs(fresh["balanceSheet"]["total_assets"] - fresh["balanceSheet"]["total_liabilities"]) < 0.005, p["id"]
        assert abs(s["balance_sheet_total"] - fresh["balanceSheet"]["total_assets"]) < 0.005, p["id"]
        assert p["adjustmentText"], p["id"]
        assert p["concepts"] and p["difficulty"] in {"Easy", "Medium", "Hard"}


def test_csv_columns_and_answers_json_roundtrip():
    with build.DATA_CSV.open(encoding="utf-8", newline="") as fh:
        reader = csv.DictReader(fh)
        assert reader.fieldnames == build.REQUIRED_COLUMNS
        rows = list(reader)
    assert len(rows) == 7
    for row in rows:
        stored = json.loads(row["answers_json"])
        fresh = calculate(json.loads(row["trial_balance_json"]), json.loads(row["adjustments_json"]), proprietor=row["proprietor"])
        assert stored == fresh
        assert float(row["net_profit"]) == fresh["summary"]["net_profit"]
        assert float(row["total_debit"]) == fresh["summary"]["total_debit"]


def test_load_dataset_reports_bad_rows(tmp_path: Path):
    with build.DATA_CSV.open(encoding="utf-8", newline="") as fh:
        rows = list(csv.DictReader(fh))
    bad = dict(rows[0])
    bad["id"] = "BROKEN"
    bad["trial_balance_json"] = "{not valid json"
    bad_path = tmp_path / "bad.csv"
    with bad_path.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=build.REQUIRED_COLUMNS)
        writer.writeheader()
        writer.writerow(bad)
    with pytest.raises(SystemExit) as excinfo:
        build.load_dataset(bad_path)
    message = str(excinfo.value)
    assert "Dataset validation failed" in message
    assert "BROKEN" in message and "invalid JSON" in message


def test_load_dataset_detects_stale_answers(tmp_path: Path):
    with build.DATA_CSV.open(encoding="utf-8", newline="") as fh:
        rows = list(csv.DictReader(fh))
    bad = dict(rows[0])
    bad["net_profit"] = "999999"
    bad_path = tmp_path / "stale.csv"
    with bad_path.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=build.REQUIRED_COLUMNS)
        writer.writeheader()
        writer.writerow(bad)
    with pytest.raises(SystemExit, match="net_profit=999999.0"):
        build.load_dataset(bad_path)


# ---------------------------------------------------------------------------
# Rendered HTML
# ---------------------------------------------------------------------------
@pytest.fixture(scope="module")
def problems():
    return build.load_dataset()


def test_home_and_navigation_render(problems):
    html = build.render_home(problems)
    assert "<title>Fakru Uddin Papon — Accounting, Finance &amp; AI Portfolio</title>" in html
    assert "assets/styles.css" in html and "assets/app.js" in html and "assets/engine.js" in html
    assert "assets/portfolio.js" in html
    assert 'class="active" aria-current="page">Home</a>' in html
    for href in ("browse.html", "calculator.html", "insights.html", "problems/IL12.html",
                 "resume.html", "assets/Fakru_Uddin_Papon_Resume.pdf"):
        assert href in html, href
    assert "₹31,882" in html and "₹5,544" in html and "₹3,318" in html
    assert "Fakru Uddin Papon" in html
    # Updated bio facts replace the old/fake profile claims.
    assert "B.Com (Hons.) Student at Banaras Hindu University" in html
    for claim in ("Aspiring Accounting &amp; Finance Professional", "Third Year Student",
                  "Third-year", "Bachelor's in Accounting", "Academic Projects Only"):
        assert claim not in html, claim
    # Required portfolio sections and anchors.
    for section_id in ("about", "education", "coursework", "iimb-course", "skills", "projects",
                       "analytics", "ai-automation", "creative", "vision", "resume", "contact", "studio"):
        assert f'id="{section_id}"' in html, section_id
    # All six projects and the required skill names.
    for project in ("PAPON LedgerWorks", "STAR GREEN HEAVEN", "AI in Accounting",
                    "Financial Data Analytics", "Creative Design Portfolio",
                    "Photography &amp; Video Editing"):
        assert project in html, project
    for skill in ("NumPy", "Matplotlib", "Matplotlib Pyplot (plt)", "Pandas", "Google Sheets",
                  "Canva", "Photography", "Video Editing", "AI in Accounting",
                  "Microsoft Excel", "Power BI", "RPA", "Machine Learning Fundamentals",
                  "Natural Language Processing (NLP)", "Revenue Forecasting Concepts",
                  "Financial Accounting &amp; Advanced Accountancy",
                  "Specialized Accounting &amp; Advanced Company Accounts",
                  "Business Finance &amp; Financial Management",
                  "Public Finance &amp; Monetary Theory", "Financial Markets &amp; Institutions",
                  "Business Economics &amp; Business Management", "Income Tax Law &amp; Practices",
                  "Business Law &amp; Business Environment",
                  "Business Statistics &amp; Industrial Relations",
                  "AI-driven Accounting Software", "Automated Bookkeeping",
                  "Automated Financial Reporting", "AI Automation &amp; Financial Technology",
                  "Graphic Design &amp; Brand Identity",
                  "Professional Posters &amp; University Event Designs", "Book Cover Design",
                  "Photography &amp; Visual Storytelling", "Photo Editing &amp; Color Grading",
                  "Video Editing &amp; Ads", "Promotional Videos &amp; Digital Advertising",
                  "Social Media Content Creation"):
        assert skill in html, skill
    # Education, coursework and vision copy.
    assert "Banaras Hindu University (BHU) · India" in html
    assert "Indian Institute of Management Bangalore (IIMB)" in html
    assert "AI in Accounting coursework" in html
    assert "THINK GLOBALLY, BUILD INTERNATIONALLY" in html
    assert "Think Globally. Create Fearlessly. Innovate Continuously. Build Beyond Borders." in html
    assert "Let's connect, exchange ideas, and create opportunities together!" in html
    for item in ("International Business Networking", "Accounting &amp; Finance Opportunities",
                 "Internships", "Creative Freelance Projects", "Collaborations", "Global Connections"):
        assert item in html, item
    assert "Graphic Designer" in html and "Photo &amp; Video Ads" in html
    # BHU semester-wise coursework record (Semesters 1–5) from the supplied Samarth screenshots.
    assert "32 papers" in html and "100 credits" in html
    for code in ("COMMJ11", "COMMN11", "COMSE11", "ENVVA11", "AYUVA11", "ENGAE11", "VYAMD11",
                 "COMMJ21", "COMMN21", "COMSE21", "DHAMD21", "YOGVA21",
                 "COMMJ31", "COMMJ32", "COMMV31", "COMSE31", "SOCMD31",
                 "COMMJ41", "COMMJ42", "COMMJ43", "COMMJ44", "COMMN41", "ENGAE41",
                 "COMMJ51", "COMMJ52", "COMMJ53", "COMMJ55", "COMMV51", "COMIN51"):
        assert code in html, code
    for course in ("Business Economics", "Business Entrepreneurship", "Environmental Sciences",
                   "Ayurveda: Traditional Health Care &amp; Management Principles", "Writing Skills",
                   "Business Management", "Monetary Theory", "Listening and Speaking Skills",
                   "Fundamentals of Marketing", "Human Resource Management", "Specialised Accounting",
                   "Public Finance", "Reading Skills", "Cinema and Society", "Advanced Accountancy",
                   "Financial Management", "Marketing Strategy", "Industrial Relations",
                   "Business Statistics", "Academic Writing", "Advanced Company Accounts",
                   "Business Environment", "Internship"):
        assert course in html, course
    # IIM Bangalore SWAYAM course + 8-week outline.
    assert "SWAYAM" in html
    for week in ("Week 1", "Week 2", "Week 3", "Week 4", "Week 5", "Week 6", "Week 7", "Week 8"):
        assert week in html, week
    for topic in ("Introduction to Accounting", "AI in Bookkeeping and Tax",
                  "AI Applications in Accounting, RPA and AI", "AI Models for Accounting",
                  "Implementing and Managing AI Systems",
                  "AI in Financial Analysis and Strategic Planning",
                  "Integrating AI Tools into Existing Systems",
                  "Ethical and Practical Considerations in AI for Accounting",
                  "Fathom, Digits, Canopy, Karbon, AI and Keeper", "GPT and API",
                  "AI Ethics in Accounting", "AI Integration &amp; Change Management"):
        assert topic in html, topic
    # Contact links and downloadable outputs.
    assert "mailto:fakruuddinpapon@gmail.com" in html
    assert "https://linkedin.com/in/fakru-uddin-papon-635884412" in html
    assert "https://github.com/fakruuddinpapon-arch" in html
    # Social channels: Papon From BD.
    assert html.count("https://www.instagram.com/paponfrombd/") >= 3
    assert html.count("https://www.facebook.com/paponfrombd") >= 3
    assert html.count("https://www.youtube.com/@paponfrombd") >= 3
    assert "Papon From BD" in html
    # Real portrait is now supplied; the placeholder remains the documented fallback.
    assert build.profile_image_name() == "profile.jpg"
    assert 'src="assets/profile.jpg"' in html
    assert 'src="assets/profile-placeholder.svg"' not in html
    assert "assets/analytics/revenue_profit_trend.svg" in html
    assert "assets/analytics/sample_financials.csv" in html
    assert "assets/analytics_demo.py" in html
    assert "synthetic" in html.lower()
    # SEO + accessibility hooks.
    assert 'rel="canonical"' in html and 'property="og:title"' in html
    assert 'application/ld+json' in html and 'class="skip-link"' in html


def test_resume_page_renders_only_supplied_facts():
    html = build.render_resume()
    assert "<title>Resume · Fakru Uddin Papon</title>" in html
    assert 'class="active" aria-current="page">Resume</a>' in html
    assert "B.Com (Hons.)" in html
    assert "Banaras Hindu University (BHU), India" in html
    assert "Indian Institute of Management Bangalore (IIMB)" in html
    assert "SWAYAM" in html and "Completed 8-week course" in html
    assert "Coursework through Semester 5 completed (July 2026)" in html
    for item in ("Semester 1 · July 2024", "Semester 5 · July 2026",
                 "Week 1 · Introduction to Accounting",
                 "Week 8 · Ethical and Practical Considerations in AI for Accounting",
                 "Fathom, Digits, Canopy, Karbon, AI and Keeper",
                 "Financial Accounting", "Advanced Company Accounts", "Business Statistics",
                 "Marketing Strategy", "Income Tax Law &amp; Practices", "Internship"):
        assert item in html, item
    for claim in ("Bachelor's in Accounting", "Third Year Student", "Third-year",
                  "Academic Projects Only"):
        assert claim not in html, claim
    assert "THINK GLOBALLY, BUILD INTERNATIONALLY" in html
    assert "Think Globally. Create Fearlessly. Innovate Continuously. Build Beyond Borders." in html
    assert "assets/Fakru_Uddin_Papon_Resume.pdf" in html
    for project in ("PAPON LedgerWorks", "STAR GREEN HEAVEN", "AI in Accounting",
                    "Financial Data Analytics", "Creative Design Portfolio",
                    "Photography &amp; Video Editing"):
        assert project in html, project
    for skill in ("NumPy", "Matplotlib Pyplot (plt)", "Pandas", "Google Sheets", "Power BI",
                  "Financial Accounting &amp; Advanced Accountancy", "RPA"):
        assert skill in html, skill
    for url in ("https://www.instagram.com/paponfrombd/", "https://www.facebook.com/paponfrombd",
                "https://www.youtube.com/@paponfrombd"):
        assert url in html, url
    assert "Papon From BD" in html


def test_generated_resume_and_analytics_assets_exist():
    resume = build.ASSETS / "Fakru_Uddin_Papon_Resume.pdf"
    assert resume.exists() and resume.read_bytes().startswith(b"%PDF")
    resume_pages = re.findall(rb"/Type\s*/Page\b", resume.read_bytes())
    assert len(resume_pages) == 1, "resume PDF must stay one page"
    metrics = json.loads((build.ASSETS / "analytics" / "analytics_metrics.json").read_text(encoding="utf-8"))
    assert metrics["dataset_note"].startswith("Synthetic")
    assert metrics["latest_year"] == 2025
    assert abs(metrics["revenue_cagr_pct"] - 13.34) < 0.01
    for name in ("revenue_profit_trend.svg", "margin_trend.svg", "revenue_breakdown_2025.svg"):
        svg = (build.ASSETS / "analytics" / name).read_text(encoding="utf-8")
        assert "<svg" in svg
    assert (build.ASSETS / "profile-placeholder.svg").exists()
    assert (build.ASSETS / "profile.jpg").exists()
    from PIL import Image
    with Image.open(build.ASSETS / "profile.jpg") as portrait:
        assert portrait.size == (1176, 1470)
        assert portrait.mode == "RGB"
    assert (build.ASSETS / "portfolio.js").exists()


def test_problem_page_renders_statements_and_escapes_correctly(problems):
    il12 = problems[0]
    html = build.render_problem(il12, problems)
    assert "../assets/styles.css" in html and "../calculator.html?problem=IL12" in html
    assert "Trading Account" in html and "Balance Sheet" in html
    assert "Profit &amp; Loss Account</h3>" in html
    assert "Profit &amp;amp; Loss" not in html  # no double escaping
    assert 'data-chart-problem="IL12"' in html
    assert html.count("sheet card") == 3
    assert html.count("note-card") == 10
    assert html.count("adjustment-list") == 1 and html.count("<li>") == 7
    # next link on the first problem points to the second
    assert 'href="PS01.html"' in html


def test_last_problem_has_no_next_link(problems):
    html = build.render_problem(problems[-1], problems)
    assert "Next problem" not in html
    assert 'href="PS04.html"' in html
    assert "Previous problem" in html


def test_browse_calculator_and_insights_pages_have_required_hooks(problems):
    browse = build.render_browse(problems)
    for hook in ("datasetFileInput", "uploadZone", "searchInput", "difficultyFilter", "topicFilter",
                 "conceptFilter", "sortSelect", "pageSizeSelect", "problemTableBody", "pagination",
                 "uploadMessages", "datasetStatus", "browseStats"):
        assert f'id="{hook}"' in browse, hook
    assert "data/accounting_dataset.csv" in browse and "data/upload_trial_balance_template.csv" in browse

    calc = build.render_calculator()
    for hook in ("calcExample", "calcResetBtn", "tbUploadBtn", "tbFileInput", "tbDownloadBtn",
                 "tbAddRowBtn", "tbBody", "tbTotals", "adjTypeSelect", "adjAddBtn", "adjList", "calcOutput"):
        assert f'id="{hook}"' in calc, hook

    ins = build.render_insights()
    for hook in ("insightsApp", "insightsStatus", "insightsEmpty", "insightsContent", "insightStats",
                 "profitChart", "marginChart", "donutProblem", "donutSide", "donutChart", "adjustChart",
                 "difficultyChart", "conceptChart"):
        assert f'id="{hook}"' in ins, hook


def test_render_data_js_is_safe_for_script_tags(problems):
    fake = dict(problems[0])
    fake["title"] = "Bad </script><script>alert(1)</script> title"
    js = build.render_data_js([fake])
    assert js.startswith("/* Generated by build.py")
    assert "window.ACCOUNTING_DATA = " in js
    assert "</script>" not in js
    payload = js.split("window.ACCOUNTING_DATA = ", 1)[1].rstrip().rstrip(";")
    parsed = json.loads(payload)
    assert parsed["problems"][0]["title"] == fake["title"]


def test_build_site_writes_all_pages_into_target(problems, tmp_path: Path, monkeypatch):
    monkeypatch.setattr(build, "SITE", tmp_path)
    build.build_site(problems)
    expected = ["index.html", "browse.html", "calculator.html", "insights.html", "resume.html",
                "ai-in-accounting.html", "invoice-processing.html",
                "data-entry.html", "financial-forecasting.html", "fraud-detection.html",
                "compliance-checks.html", "run-all-checks.html",
                "assets/styles.css", "assets/engine.js", "assets/app.js", "assets/portfolio.js",
                "assets/data.js", "assets/profile-placeholder.svg", "assets/profile.jpg",
                "assets/logo.png", "assets/logo.svg", "assets/vine-border.png", "assets/vine-border.svg",
                "assets/Fakru_Uddin_Papon_Resume.pdf", "assets/analytics_demo.py",
                "assets/analytics/analytics_metrics.json", "assets/analytics/sample_financials.csv",
                "assets/analytics/revenue_profit_trend.svg", "assets/analytics/margin_trend.svg",
                "assets/analytics/revenue_breakdown_2025.svg",
                "data/accounting_dataset.csv", "data/upload_trial_balance_template.csv",
                "data/sample_invoices.csv", "data/sample_ledger_lines.txt", "data/sample_revenue.csv",
                "data/sample_fraud_payments.csv", "data/sample_compliance_invoices.csv",
                "data/sample_all_checks.csv", "robots.txt", "sitemap.xml"]
    expected += [f"problems/{p['id']}.html" for p in problems]
    for rel in expected:
        path = tmp_path / rel
        assert path.exists() and path.stat().st_size > 0, rel
    assert (tmp_path / ".nojekyll").exists()
    data_js = (tmp_path / "assets" / "data.js").read_text(encoding="utf-8")
    data = json.loads(data_js.split("window.ACCOUNTING_DATA = ", 1)[1].rstrip().rstrip(";"))
    assert [p["id"] for p in data["problems"]] == [p["id"] for p in problems]
    assert '"summary"' in data_js and '"trialBalance"' in data_js
    # Every generated page references engine, data, app and portfolio scripts.
    for rel in ["index.html", "browse.html", "calculator.html", "insights.html", "resume.html",
                "ai-in-accounting.html", "invoice-processing.html", "data-entry.html",
                "financial-forecasting.html", "fraud-detection.html", "compliance-checks.html",
                "run-all-checks.html", "problems/IL12.html"]:
        page = (tmp_path / rel).read_text(encoding="utf-8")
        assert ("assets/engine.js" in page and "assets/data.js" in page
                and "assets/app.js" in page and "assets/portfolio.js" in page)
    sitemap = (tmp_path / "sitemap.xml").read_text(encoding="utf-8")
    assert "resume.html" in sitemap and "problems/IL12.html" in sitemap
    for rel in ("ai-in-accounting.html", "invoice-processing.html", "data-entry.html",
                "financial-forecasting.html", "fraud-detection.html", "compliance-checks.html",
                "run-all-checks.html"):
        assert rel in sitemap, rel
    robots = (tmp_path / "robots.txt").read_text(encoding="utf-8")
    assert "Sitemap:" in robots and "sitemap.xml" in robots


def test_rebuild_removes_stale_problem_pages(problems, tmp_path: Path, monkeypatch):
    monkeypatch.setattr(build, "SITE", tmp_path)
    (tmp_path / "problems").mkdir(parents=True, exist_ok=True)
    stale = tmp_path / "problems" / "OLD99.html"
    stale.write_text("stale", encoding="utf-8")
    build.build_site(problems)
    assert not stale.exists()
    assert (tmp_path / "problems" / "IL12.html").exists()
