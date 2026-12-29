"""Tests for SEO metadata, the AI in Accounting page and the invoice demo.

Run:  python -m pytest -q
"""
from __future__ import annotations

import csv
import html as html_lib
import json
import re
import xml.etree.ElementTree as ET
from pathlib import Path

import pytest

import build


def all_rendered_pages() -> dict[str, str]:
    problems = build.load_dataset()
    pages = {
        "index.html": build.render_home(problems),
        "browse.html": build.render_browse(problems),
        "calculator.html": build.render_calculator(),
        "insights.html": build.render_insights(),
        "resume.html": build.render_resume(),
        "ai-in-accounting.html": build.render_ai_accounting(),
        "invoice-processing.html": build.render_invoice_processing(),
        "data-entry.html": build.render_data_entry(),
        "financial-forecasting.html": build.render_financial_forecasting(),
        "fraud-detection.html": build.render_fraud_detection(),
        "compliance-checks.html": build.render_compliance_checks(),
        "run-all-checks.html": build.render_run_all_checks(),
    }
    for problem in problems:
        pages[f'problems/{problem["id"]}.html'] = build.render_problem(problem, problems)
    return pages


def meta_content(page: str, attr: str, name: str) -> str | None:
    match = re.search(rf'<meta {re.escape(attr)}="{re.escape(name)}" content="([^"]*)">', page)
    return html_lib.unescape(match.group(1)) if match else None


def json_ld(page: str) -> dict:
    match = re.search(r'<script type="application/ld\+json">(.*?)</script>', page, re.S)
    assert match, "missing JSON-LD block"
    return json.loads(match.group(1))


# ---------------------------------------------------------------------------
# SEO
# ---------------------------------------------------------------------------
def test_every_page_has_unique_short_title_and_description():
    pages = all_rendered_pages()
    titles: dict[str, str] = {}
    descriptions: dict[str, str] = {}
    for rel, page in pages.items():
        title_tag = re.search(r"<title>(.*?)</title>", page, re.S)
        assert title_tag, rel
        title = html_lib.unescape(title_tag.group(1)).strip()
        desc = meta_content(page, "name", "description")
        assert desc, rel
        assert len(title) < 60, f"{rel}: title is {len(title)} chars — {title!r}"
        assert len(desc) < 155, f"{rel}: description is {len(desc)} chars — {desc!r}"
        assert title not in titles, f"duplicate title on {rel} and {titles[title]}"
        assert desc not in descriptions, f"duplicate description on {rel} and {descriptions[desc]}"
        titles[title] = rel
        descriptions[desc] = rel
    # The home title stays branded but now fits under 60 characters.
    assert "Fakru Uddin Papon" in next(t for t, rel in titles.items() if rel == "index.html")


def test_no_stuffed_meta_keywords_and_open_graph_complete():
    pages = all_rendered_pages()
    for rel, page in pages.items():
        assert 'name="keywords"' not in page, rel
        title = html_lib.unescape(re.search(r"<title>(.*?)</title>", page).group(1))
        desc = meta_content(page, "name", "description")
        canonical = re.search(r'<link rel="canonical" href="([^"]+)">', page)
        assert canonical, rel
        canonical_url = html_lib.unescape(canonical.group(1))
        assert canonical_url.startswith(build.SITE_URL), (rel, canonical_url)
        assert meta_content(page, "property", "og:title") == title, rel
        assert meta_content(page, "property", "og:description") == desc, rel
        assert meta_content(page, "property", "og:url") == canonical_url, rel
        assert meta_content(page, "property", "og:site_name") == build.BRAND, rel
        assert meta_content(page, "property", "og:type") == "website", rel
        assert meta_content(page, "property", "og:locale") == "en_IN", rel
        og_image = meta_content(page, "property", "og:image")
        assert og_image and og_image.startswith("https://"), (rel, og_image)
        rel_asset = og_image[len(build.SITE_URL):]
        assert (build.ROOT / rel_asset).exists(), f"{rel}: og:image asset missing — {rel_asset}"
        assert meta_content(page, "property", "og:image:alt"), rel
        assert meta_content(page, "name", "twitter:card") == "summary_large_image", rel
        assert meta_content(page, "name", "twitter:title") == title, rel
        assert meta_content(page, "name", "twitter:description") == desc, rel
        assert meta_content(page, "name", "twitter:image") == og_image, rel


def test_structured_data_is_valid_and_clean():
    for rel, page in all_rendered_pages().items():
        data = json_ld(page)
        assert data["@context"] == "https://schema.org", rel
        assert data["@type"] == "Person", rel
        assert data["name"] == build.BRAND, rel
        assert data["url"] == build.SITE_URL, rel
        assert data["email"] == build.EMAIL, f"{rel}: email must be plain, not mailto"
        assert data["image"].startswith("https://"), rel
        knows = data["knowsAbout"]
        assert len(knows) == len(set(knows)), f"{rel}: duplicate knowsAbout entries"
        for expected in ("AI in Accounting", "Financial Reporting", "Python", "Machine Learning"):
            assert expected in knows, (rel, expected)
        for url in (build.LINKEDIN_URL, build.GITHUB_URL, build.INSTAGRAM_URL,
                    build.FACEBOOK_URL, build.YOUTUBE_URL):
            assert url in data["sameAs"], (rel, url)


def test_headings_alts_and_lazy_loading():
    pages = all_rendered_pages()
    for rel, page in pages.items():
        assert len(re.findall(r"<h1\b", page)) == 1, f"{rel}: expected exactly one <h1>"
        for tag in re.findall(r"<img\b[^>]*>", page):
            assert re.search(r'\balt="[^"]*"', tag), f"{rel}: img missing alt — {tag[:120]}"
    home = pages["index.html"]
    for tag in re.findall(r"<img\b[^>]*>", home):
        if 'src="assets/analytics/' in tag:
            assert 'loading="lazy"' in tag, f"analytics chart image should lazy-load — {tag}"
            assert re.search(r'\balt="[^"]+"', tag), f"analytics chart needs descriptive alt — {tag}"
        if 'class="pf-portrait"' in tag:
            assert 'loading="lazy"' not in tag, "hero portrait is above the fold and should load eagerly"
    invoice = pages["invoice-processing.html"]
    assert len(re.findall(r"<h1\b", invoice)) == 1


def test_sitemap_and_robots_are_valid_and_complete(tmp_path: Path, monkeypatch):
    problems = build.load_dataset()
    monkeypatch.setattr(build, "SITE", tmp_path)
    build.build_site(problems)
    sitemap_text = (tmp_path / "sitemap.xml").read_text(encoding="utf-8")
    root = ET.fromstring(sitemap_text)
    ns = {"s": "http://www.sitemaps.org/schemas/sitemap/0.9"}
    locs = [node.text for node in root.findall("s:url/s:loc", ns)]
    assert len(locs) == len(set(locs)), "sitemap lists a URL twice"
    expected = {
        build.SITE_URL,
        build.SITE_URL + "browse.html",
        build.SITE_URL + "calculator.html",
        build.SITE_URL + "insights.html",
        build.SITE_URL + "resume.html",
        build.SITE_URL + "ai-in-accounting.html",
        build.SITE_URL + "invoice-processing.html",
        build.SITE_URL + "data-entry.html",
        build.SITE_URL + "financial-forecasting.html",
        build.SITE_URL + "fraud-detection.html",
        build.SITE_URL + "compliance-checks.html",
        build.SITE_URL + "run-all-checks.html",
    } | {build.SITE_URL + f'problems/{p["id"]}.html' for p in problems}
    assert set(locs) == expected
    generated = sorted(p.relative_to(tmp_path).as_posix() for p in tmp_path.rglob("*.html"))
    for rel in generated:
        expected_loc = build.SITE_URL if rel == "index.html" else build.SITE_URL + rel
        assert expected_loc in locs, f"{rel} is missing from sitemap.xml"
    robots = (tmp_path / "robots.txt").read_text(encoding="utf-8")
    assert "User-agent: *" in robots and "Allow: /" in robots
    assert f"Sitemap: {build.SITE_URL}sitemap.xml" in robots


# ---------------------------------------------------------------------------
# Brand assets (logo + vine border)
# ---------------------------------------------------------------------------
def test_brand_logo_and_vine_border_are_wired():
    for rel in ("logo.png", "logo.svg", "vine-border.png", "vine-border.svg"):
        assert (build.ASSETS / rel).exists(), f"missing brand asset {rel}"
    home = build.render_home(build.load_dataset())
    assert '<img src="assets/logo.png" alt="" width="36" height="36">' in home
    assert '<link rel="icon" type="image/png" href="assets/logo.png">' in home
    assert "has-vine" in re.search(r"<body[^>]*>", home).group(0)
    css = (build.ASSETS / "styles.css").read_text(encoding="utf-8")
    assert 'background: url("vine-border.png") repeat-x left bottom / auto 10px;' in css
    problem = build.render_problem(build.load_dataset()[0], build.load_dataset())
    assert '<link rel="icon" type="image/png" href="../assets/logo.png">' in problem


def test_python_viper_theme_tokens_and_no_stale_emerald():
    css = (build.ASSETS / "styles.css").read_text(encoding="utf-8")
    for token in ("#306998", "#27567F", "#FFD43B", "#FAF7F0", "#6B5033", "#8A6A45", "#1B140E"):
        assert token in css, f"missing theme token {token}"
    for stale in ("#047857", "#D4A017", "#F8FAFC", "#0F172A"):
        assert stale not in css, f"stale emerald/gold palette value {stale}"
    assert 'content: ">>>"' in css  # Python REPL eyebrows


# ---------------------------------------------------------------------------
# AI in Accounting page
# ---------------------------------------------------------------------------
def test_ai_page_has_four_separate_blocks_and_honest_content():
    page = build.render_ai_accounting()
    assert "<title>AI in Accounting Notes &amp; Projects · Fakru Uddin Papon</title>" in page
    for block_id in ("studied", "tools", "projects", "limits"):
        assert f'id="{block_id}"' in page, block_id
    for heading in ("What I studied", "Tools I studied", "Projects — Built, In progress or Planned", "Limits and risks"):
        assert heading in page, heading
    for block_num in ("01", "02", "03", "04"):
        assert f'<span class="ai-block-num">{block_num}</span>' in page

    # Block 1: exact topics requested, including the AGI caveat.
    lowered = page.lower()
    for topic in ("machine learning", "supervised", "unsupervised", "semi-supervised",
                  "deep learning", "neural networks", "natural language processing", "rpa",
                  "robotic process automation", "cognitive automation", "ani", "agi",
                  "predictive modelling", "revenue forecasting", "fraud detection",
                  "anomaly detection", "kpi tracking", "financial reporting",
                  "tax and compliance", "data security"):
        assert topic in lowered, topic
    assert "AGI does not exist yet" in page

    # Block 2: every tool is labelled "Studied", never "Expert".
    for tool in ("Fathom", "Digits", "Canopy", "Karbon", "Workiva", "Xero", "QuickBooks",
                 "TallyPrime", "ClearTax", "Power BI", "Tableau"):
        assert tool in page, tool
    assert page.count('<span class="pill pill-blue">Studied</span>') == 11
    assert ">Expert<" not in page

    # Block 3: all five demos are Built and linked to working pages; none is Planned.
    assert page.count('<span class="status-pill status-built">Built</span>') == 5
    assert page.count('<span class="status-pill status-progress">') == 0
    assert page.count('<span class="status-pill status-planned">Planned</span>') == 0
    expected_links = {
        "Data entry automation": "data-entry.html",
        "Invoice processing": "invoice-processing.html",
        "Financial forecasting": "financial-forecasting.html",
        "Fraud and anomaly detection": "fraud-detection.html",
        "Compliance checks": "compliance-checks.html",
    }
    for name, href in expected_links.items():
        assert f'<h3>{name}</h3><span class="status-pill status-built">Built</span>' in page, name
        assert f'href="{href}"' in page, href
    assert "Not built yet" not in page
    assert "run-all-checks.html" in page
    assert "rule-based" in page and "not trained AI models" in page
    assert "review this row" in page and "not proof" in page
    assert "In progress" in page
    assert "Only invoice processing is built so far" not in page

    # Block 4: the three required risk areas.
    for risk in ("Accuracy", "Data privacy", "Human review"):
        assert f"<h3>{risk}</h3>" in page, risk

    # Natural keyword coverage.
    for keyword in ("AI in Accounting", "accounting automation", "B.Com student at BHU",
                    "Python for finance", "invoice processing", "fraud detection", "financial reporting"):
        assert keyword.lower() in lowered, keyword


def test_ai_page_is_linked_from_navigation_and_home():
    problems = build.load_dataset()
    home = build.render_home(problems)
    assert 'href="ai-in-accounting.html">AI in Accounting</a>' in home
    for href in ("invoice-processing.html", "data-entry.html", "financial-forecasting.html",
                 "fraud-detection.html", "compliance-checks.html", "run-all-checks.html"):
        assert f'href="{href}"' in home, href
    page = build.render_ai_accounting()
    assert 'class="active" aria-current="page">AI in Accounting</a>' in page
    assert 'href="data/sample_invoices.csv"' not in page  # download is on the demo page
    invoice = build.render_invoice_processing()
    assert 'href="data/sample_invoices.csv"' in invoice
    assert 'href="ai-in-accounting.html"' in invoice
    assert 'class="active" aria-current="page">AI in Accounting</a>' in invoice
    assert "Invoice Processing" in invoice  # topbar kicker for the demo page

    demo_pages = [
        (build.render_data_entry(), "sample_ledger_lines.txt", "Data Entry"),
        (build.render_financial_forecasting(), "sample_revenue.csv", "Financial Forecasting"),
        (build.render_fraud_detection(), "sample_fraud_payments.csv", "Fraud"),
        (build.render_compliance_checks(), "sample_compliance_invoices.csv", "Compliance Checks"),
        (build.render_run_all_checks(), "sample_all_checks.csv", "Run All Checks"),
    ]
    for demo, csv_name, kicker in demo_pages:
        assert f'href="data/{csv_name}"' in demo, csv_name
        assert 'href="ai-in-accounting.html"' in demo
        assert 'class="active" aria-current="page">AI in Accounting</a>' in demo
        assert kicker in demo, kicker
        lowered = demo.lower()
        assert "made up" in lowered and ("never uploaded" in lowered or "never sent to a server" in lowered)


# ---------------------------------------------------------------------------
# Invoice processing demo
# ---------------------------------------------------------------------------
def test_sample_invoice_csv_is_made_up_and_covers_every_rule():
    with build.SAMPLE_INVOICES_CSV.open(encoding="utf-8-sig", newline="") as fh:
        reader = csv.DictReader(fh)
        assert reader.fieldnames == list(build.INVOICE_COLUMNS)
        rows = list(reader)
    assert len(rows) == 10
    results = build.validate_invoices(rows)
    summary = build.invoice_summary(results)
    assert summary == {"total": 10, "clean": 4, "flagged": 6, "issues": 6}
    flags_by_invoice: dict[str, list[str]] = {}
    for result in results:
        flags_by_invoice.setdefault(result["invoice_no"], []).extend(result["flags"])
    assert flags_by_invoice["SMP-1001"] == []
    assert flags_by_invoice["SMP-1002"].count("Duplicate invoice number (2×)") == 2
    assert "Missing field: vendor" in flags_by_invoice["SMP-1004"]
    assert "Total ≠ amount + tax (expected 17700.00)" in flags_by_invoice["SMP-1005"]
    assert "Unusually large amount (≥ ₹1,00,000)" in flags_by_invoice["SMP-1006"]
    assert "Missing field: date" in flags_by_invoice["SMP-1007"]
    # Sample vendors are obviously fictional and marked as sample data.
    assert any("Sample" in r["vendor"] for r in rows)
    page = build.render_invoice_processing()
    assert "Sample data" in page and "made up" in page


def test_validate_invoices_flags_each_rule_with_edge_cases():
    base = {"invoice_no": "A-1", "date": "2026-01-01", "vendor": "Alpha", "amount": "100", "tax": "18", "total": "118"}
    rows = [
        dict(base),
        {**base, "date": "2026-01-02"},
        {"invoice_no": "A-2", "date": "", "vendor": "Beta", "amount": "50", "tax": "9", "total": "59"},
        {"invoice_no": "A-3", "date": "2026-01-03", "vendor": "", "amount": "50", "tax": "9", "total": "59"},
        {"invoice_no": "A-4", "date": "2026-01-04", "vendor": "Gamma", "amount": "100", "tax": "18", "total": "120"},
        {"invoice_no": "A-5", "date": "2026-01-05", "vendor": "Delta", "amount": "abc", "tax": "", "total": "0"},
        {"invoice_no": "A-6", "date": "2026-01-06", "vendor": "Epsilon", "amount": "90000", "tax": "10000", "total": "100000"},
        {"invoice_no": "A-7", "date": "2026-01-07", "vendor": "Zeta", "amount": "90000", "tax": "9999.99", "total": "99999.99"},
        {"invoice_no": "A-8", "date": "2026-01-08", "vendor": "Eta", "amount": "1,000", "tax": "₹180", "total": "1180"},
        {"invoice_no": "", "date": "2026-01-09", "vendor": "Theta", "amount": "10", "tax": "2", "total": "12"},
    ]
    results = build.validate_invoices(rows)
    assert results[0]["flags"] == ["Duplicate invoice number (2×)"]
    assert results[1]["flags"] == ["Duplicate invoice number (2×)"]
    assert results[2]["flags"] == ["Missing field: date"]
    assert results[3]["flags"] == ["Missing field: vendor"]
    assert results[4]["flags"] == ["Total ≠ amount + tax (expected 118.00)"]
    assert results[5]["flags"] == ["Missing field: tax", "Invalid number: amount"]
    assert results[6]["flags"] == ["Unusually large amount (≥ ₹1,00,000)"]
    assert results[7]["flags"] == []
    assert results[8]["flags"] == [] and results[8]["total"] == 1180.0
    assert results[9]["flags"] == ["Missing field: invoice_no"]


def test_invoice_demo_page_has_hooks_server_rendered_rows_and_badges():
    page = build.render_invoice_processing()
    for hook in ("invoiceDemo", "invoiceUploadZone", "invoiceFileInput", "invoiceResetBtn",
                 "invoiceMessages", "invoiceStatus", "invoiceStats", "invoiceTableBody"):
        assert f'id="{hook}"' in page, hook
    tbody = page.split('id="invoiceTableBody">', 1)[1].split("</tbody>", 1)[0]
    assert tbody.count("<tr") == 10
    assert tbody.count('<tr class="inv-row-flagged">') == 6
    for flag in ("Duplicate invoice number (2×)", "Missing field: vendor", "Missing field: date",
                 "Total ≠ amount + tax (expected 17700.00)", "Unusually large amount (≥ ₹1,00,000)",
                 "OK — no issues"):
        assert flag in tbody, flag
    assert "invoice_no, date, vendor, amount, tax, total" in page
    for rule in ("Duplicate invoice numbers", "Missing fields", "Total check", "Unusually large amounts"):
        assert rule in page, rule
    # Browser logic mirrors the Python rules.
    js = (build.ASSETS / "portfolio.js").read_text(encoding="utf-8")
    for marker in ("function initInvoiceDemo", "LARGE_THRESHOLD = 100000", "MAX_ROWS = 500",
                   "Missing field: ", "Invalid number: ", "Duplicate invoice number (",
                   "Total ≠ amount + tax (expected ", "Unusually large amount (≥ ₹1,00,000)",
                   "invoiceFileInput", "FileReader"):
        assert marker in js, marker


# ---------------------------------------------------------------------------
# Data entry automation demo
# ---------------------------------------------------------------------------
def test_data_entry_parser_handles_sample_and_edge_cases():
    sample = build.read_sample_text(build.SAMPLE_LEDGER_LINES_TXT, "ledger lines")
    results = build.parse_ledger_lines(sample)
    assert build.entry_summary(results) == {"total": 11, "ready": 6, "review": 5, "issues": 6}
    by_line = {r["line"]: r for r in results}
    assert by_line[1]["flags"] == [] and by_line[1]["date"] == "2026-01-05"
    assert by_line[2]["date"] == "2026-01-07" and by_line[2]["amount"] == 8250.5
    assert by_line[7]["flags"] == ["Invalid date: 31/02/2026"]
    assert by_line[8]["flags"] == ["Missing party"]
    assert by_line[9]["flags"] == ["Missing reference"]
    assert by_line[10]["flags"] == ["Invalid amount: about 3,000"]
    assert by_line[11]["flags"] == [
        "Expected 4 fields: date | party | reference | amount", "Missing amount"]

    rows = build.parse_ledger_lines("\n".join([
        "2026-03-01 | Alpha Sample | REF-1 | ₹1,200.50",
        "5-1-2026 | Beta Demo | REF-2 | 1,000",
        " | Gamma Mock | REF-3 | -5",
        "not-a-date | Delta Test |  | ",
        "",
        "   ",
    ]))
    assert len(rows) == 4
    assert [r["date"] for r in rows] == ["2026-03-01", "2026-01-05", "", "not-a-date"]
    assert [r["amount"] for r in rows] == [1200.5, 1000.0, None, None]
    assert rows[0]["flags"] == [] and rows[1]["flags"] == []
    assert rows[2]["flags"] == ["Missing date", "Negative amount: -5"]
    assert rows[3]["flags"] == ["Invalid date: not-a-date", "Missing reference", "Missing amount"]
    assert build.parse_entry_date("31/02/2026") == ("", False)
    assert build.parse_entry_date("2026-01-05") == ("2026-01-05", True)
    assert build.parse_entry_amount("about 3,000") == (None, "Invalid amount: about 3,000")
    assert build.parse_entry_amount("") == (None, "Missing amount")


def test_data_entry_demo_page_has_hooks_server_rendered_rows_and_js_rules():
    page = build.render_data_entry()
    for hook in ("dataEntryDemo", "dataEntryInput", "dataEntryUploadZone", "dataEntryFileInput",
                 "dataEntryParseBtn", "dataEntryResetBtn", "dataEntryDownloadBtn",
                 "dataEntryMessages", "dataEntryStatus", "dataEntryStats", "dataEntryTableBody"):
        assert f'id="{hook}"' in page, hook
    tbody = page.split('id="dataEntryTableBody">', 1)[1].split("</tbody>", 1)[0]
    assert tbody.count("<tr") == 11
    assert tbody.count('<tr class="inv-row-flagged">') == 5
    assert tbody.count('flag-ok">Ready<') == 6
    assert tbody.count('flag-bad">Needs review<') == 5
    for flag in ("Invalid date: 31/02/2026", "Missing party", "Missing reference",
                 "Invalid amount: about 3,000",
                 "Expected 4 fields: date | party | reference | amount", "Missing amount"):
        assert flag in tbody, flag
    assert 'href="data/sample_ledger_lines.txt"' in page
    assert "made up" in page.lower() and "never sent to a server" in page.lower()
    for rule in ("Four pipe-separated fields", "Real calendar dates", "Party and reference present",
                 "Numeric amount"):
        assert rule in page, rule
    js = (build.ASSETS / "portfolio.js").read_text(encoding="utf-8")
    for marker in ("function initDataEntryDemo", "function parseLedgerLines", "Needs review",
                   "Expected 4 fields: date | party | reference | amount",
                   "Invalid date: ", "Missing party", "Missing reference",
                   "Invalid amount: ", "Negative amount: ", "data-entry-results.csv", "FileReader"):
        assert marker in js, marker


# ---------------------------------------------------------------------------
# Financial forecasting demo
# ---------------------------------------------------------------------------
def test_forecast_math_and_sample_results():
    series = build.load_sample_revenue()
    assert len(series) == 12
    assert series[0] == {"period": "2025-01", "revenue": 120000.0}
    res = build.forecast_revenue(series)
    assert res["n"] == 12 and res["window"] == 3
    assert res["forecast_periods"] == ["2026-01", "2026-02", "2026-03"]
    assert abs(res["slope"] - 4222.027972) < 0.001
    assert abs(res["mae"] - 560.606061) < 0.001
    assert [round(v, 2) for v in res["forecast_values"]] == [170818.18, 175040.21, 179262.24]
    assert len(res["errors"]) == 3
    assert round(res["errors"][0], 2) == 152.10

    linear = [{"period": f"2025-0{i}", "revenue": float(v)} for i, v in enumerate([100, 200, 300], start=1)]
    r2 = build.forecast_revenue(linear)
    assert abs(r2["slope"] - 100.0) < 1e-9 and abs(r2["mae"]) < 1e-9
    assert [round(v, 6) for v in r2["forecast_values"]] == [400.0, 500.0, 600.0]
    assert r2["forecast_periods"] == ["2025-04", "2025-05", "2025-06"]
    assert build.forecast_period_labels(["2025-11", "2025-12"]) == ["2026-01", "2026-02", "2026-03"]
    assert build.forecast_period_labels(["Q1", "Q2"]) == ["Next 1", "Next 2", "Next 3"]
    assert build.fit_linear_trend([5.0, 5.0, 5.0])[0] == 0.0

    rows = [
        {"period": "", "revenue": "100"},
        {"period": "2025-02", "revenue": "abc"},
        {"period": "2025-03", "revenue": "-5"},
        {"period": "2025-04", "revenue": "100"},
    ]
    cleaned, errors = build.validate_revenue_rows(rows)
    assert cleaned == [{"period": "2025-04", "revenue": 100.0}]
    assert errors == [
        "Row 1: missing period.",
        "Row 2: revenue is not a number (abc).",
        "Row 3: revenue cannot be negative (-5).",
    ]
    with pytest.raises(ValueError):
        build.forecast_revenue([{"period": "2025-01", "revenue": 1.0},
                                {"period": "2025-02", "revenue": 2.0}])


def test_forecast_demo_page_has_hooks_server_rendered_rows_chart_and_js_rules():
    page = build.render_financial_forecasting()
    for hook in ("forecastDemo", "forecastUploadZone", "forecastFileInput", "forecastResetBtn",
                 "forecastDownloadBtn", "forecastMessages", "forecastStatus", "forecastStats",
                 "forecastChart", "forecastTableBody", "forecastSampleCsv"):
        assert f'id="{hook}"' in page, hook
    tbody = page.split('id="forecastTableBody">', 1)[1].split("</tbody>", 1)[0]
    assert tbody.count("<tr") == 15
    assert tbody.count('<tr class="inv-row-forecast">') == 3
    for label in ("2026-01", "2026-02", "2026-03"):
        assert label in tbody, label
    assert "₹1,70,818.18" in page and "₹560.61" in page
    assert 'class="forecast-chart"' in page and "Line chart of 12 actual periods and 3 forecast periods" in page
    chart = page.split('id="forecastChart">', 1)[1].split("</div>", 1)[0]
    assert chart.count("<polyline") == 2 and chart.count("<circle") == 15
    assert 'href="data/sample_revenue.csv"' in page
    assert "made up" in page.lower() and "never uploaded" in page.lower()
    for note in ("Straight-line trend", "Three-period forecast", "Average error (last 3)", "Input checks"):
        assert note in page, note
    js = (build.ASSETS / "portfolio.js").read_text(encoding="utf-8")
    for marker in ("function initForecastDemo", "function computeForecast", "function chartSvg",
                   "At least 3 periods are needed", "financial-forecast-results.csv",
                   'demoReadEmbedded("forecastSampleCsv")'):
        assert marker in js, marker


# ---------------------------------------------------------------------------
# Fraud and anomaly detection demo
# ---------------------------------------------------------------------------
def test_fraud_detection_flags_sample_and_edge_cases():
    rows = build.load_sample_csv(build.SAMPLE_FRAUD_CSV, build.FRAUD_COLUMNS, "fraud payments")
    results = build.detect_fraud(rows)
    assert build.fraud_summary(results) == {"total": 16, "clean": 8, "flagged": 8, "issues": 10}
    flags_by_id = {r["payment_id"]: r["flags"] for r in results}
    assert flags_by_id["PAY-3001"] == []
    assert flags_by_id["PAY-3002"] == ["Duplicate payment: invoice INV-3002, amount 8300.00 (2×)"]
    assert flags_by_id["PAY-3011"] == ["Duplicate payment: invoice INV-3002, amount 8300.00 (2×)"]
    assert flags_by_id["PAY-3003"] == [
        "Unusually large amount: robust z = 4.24 (median 8900.00, MAD 2400.00)"]
    assert flags_by_id["PAY-3012"] == ["Sunday entry: 2026-01-18 falls on a Sunday"]
    assert flags_by_id["PAY-3013"] == [
        "Unusually large amount: robust z = 11.55 (median 8900.00, MAD 2400.00)",
        "Large round amount: 50000.00 is a multiple of 10000 (≥ 10000)",
    ]
    assert flags_by_id["PAY-3014"] == [
        "Unusually large amount: robust z = 78.28 (median 8900.00, MAD 2400.00)"]
    assert flags_by_id["PAY-3015"] == [
        "Large round amount: 10000.00 is a multiple of 10000 (≥ 10000)",
        "Sunday entry: 2026-01-11 falls on a Sunday",
    ]
    assert flags_by_id["PAY-3016"] == ["Missing date"]

    # Edge cases: same invoice with a different amount is not a duplicate; invalid/missing values flagged.
    edge = build.detect_fraud([
        {"payment_id": "T-1", "date": "2026-01-05", "vendor": "Alpha Sample", "invoice_no": "INV-9", "amount": "100"},
        {"payment_id": "T-2", "date": "2026-01-05", "vendor": "Alpha Sample", "invoice_no": "INV-9", "amount": "200"},
        {"payment_id": "T-3", "date": "2026-13-40", "vendor": "Beta Demo", "invoice_no": "INV-10", "amount": "abc"},
        {"payment_id": "T-4", "date": "2026-01-06", "vendor": "Gamma Mock", "invoice_no": "INV-11", "amount": "-5"},
    ])
    assert edge[0]["flags"] == [] and edge[1]["flags"] == []
    assert edge[2]["flags"] == ["Invalid date: 2026-13-40 (use YYYY-MM-DD)", "Invalid amount: abc"]
    assert edge[3]["flags"] == ["Invalid amount: -5"]
    # Only two valid amounts -> outlier rule needs at least 3 valid amounts.
    small = build.detect_fraud([
        {"payment_id": "S-1", "date": "2026-01-05", "vendor": "A", "invoice_no": "I-1", "amount": "100"},
        {"payment_id": "S-2", "date": "2026-01-05", "vendor": "B", "invoice_no": "I-2", "amount": "100000"},
    ])
    assert small[1]["flags"] == [
        "Large round amount: 100000.00 is a multiple of 10000 (≥ 10000)"]
    # Zero MAD falls back to mean absolute deviation from the median.
    zero_mad = build.detect_fraud(
        [{"payment_id": f"Z-{i}", "date": "2026-01-05", "vendor": "A", "invoice_no": f"I-{i}", "amount": "100"}
         for i in range(10)]
        + [{"payment_id": "Z-99", "date": "2026-01-05", "vendor": "A", "invoice_no": "I-99", "amount": "5000"}]
    )
    assert any("Unusually large amount" in f for f in zero_mad[-1]["flags"])


def test_fraud_demo_page_has_hooks_server_rendered_rows_and_js_rules():
    page = build.render_fraud_detection()
    for hook in ("fraudDemo", "fraudUploadZone", "fraudFileInput", "fraudResetBtn",
                 "fraudDownloadBtn", "fraudMessages", "fraudStatus", "fraudStats",
                 "fraudTableBody", "fraudSampleCsv"):
        assert f'id="{hook}"' in page, hook
    tbody = page.split('id="fraudTableBody">', 1)[1].split("</tbody>", 1)[0]
    assert tbody.count("<tr") == 16
    assert tbody.count('<tr class="inv-row-flagged">') == 8
    for flag in ("Duplicate payment: invoice INV-3002, amount 8300.00 (2×)",
                 "Unusually large amount: robust z = 4.24 (median 8900.00, MAD 2400.00)",
                 "Large round amount: 50000.00 is a multiple of 10000 (≥ 10000)",
                 "Sunday entry: 2026-01-11 falls on a Sunday", "Missing date",
                 "OK — no issues"):
        assert flag in tbody, flag
    assert 'href="data/sample_fraud_payments.csv"' in page
    assert "made up" in page.lower() and "not proof of fraud" in page.lower()
    assert "median/MAD" in page and "0.6745" in page
    js = (build.ASSETS / "portfolio.js").read_text(encoding="utf-8")
    for marker in ("function initFraudDemo", "function detectFraudShared", "MAD_SCALE = 0.6745",
                   "MAD_Z_LIMIT = 3.5", "ROUND_MIN = 10000", "Duplicate payment: invoice ",
                   "Unusually large amount: robust z = ", "Large round amount: ",
                   "Sunday entry: ", "fraud-detection-results.csv", "demoReadEmbedded"):
        assert marker in js, marker


# ---------------------------------------------------------------------------
# Compliance checks demo
# ---------------------------------------------------------------------------
def test_compliance_checks_sample_editable_rates_and_edge_cases():
    rows = build.load_sample_csv(build.SAMPLE_COMPLIANCE_CSV, build.COMPLIANCE_COLUMNS,
                                 "compliance invoices")
    results = build.validate_compliance(rows)
    assert build.invoice_summary(results) == {"total": 12, "clean": 4, "flagged": 8, "issues": 8}
    flags: dict[str, list[str]] = {}
    for r in results:
        flags.setdefault(r["invoice_no"], []).extend(r["flags"])
    assert flags["CMP-4001"] == []
    assert flags["CMP-4002"] == ["Duplicate invoice number (2×)", "Duplicate invoice number (2×)"]
    assert flags["CMP-4006"] == ["Invalid GSTIN format: 27SAMPL1234A1Z"]
    assert flags["CMP-4007"] == ["Tax rate 15% is not in the allowed list (0, 5, 12, 18, 28)"]
    assert flags["CMP-4008"] == ["Invalid date: 2026-02-31 (use YYYY-MM-DD)"]
    assert flags["CMP-4009"] == ["Tax ≠ taxable value × rate (expected 1980.00 at 18%)"]
    assert flags["CMP-4010"] == ["Total ≠ taxable value + tax (expected 5900.00)"]
    assert flags["CMP-4011"] == ["Missing field: gstin"]

    # Editable allowed rates change the result without re-uploading.
    add15 = build.validate_compliance(rows, [0, 5, 12, 15, 18, 28])
    assert build.invoice_summary(add15) == {"total": 12, "clean": 5, "flagged": 7, "issues": 7}
    assert "CMP-4007" in {r["invoice_no"] for r in add15 if not r["flags"]}
    no28 = build.validate_compliance(rows, [0, 5, 12, 15, 18])
    assert any("Tax rate 28% is not in the allowed list (0, 5, 12, 15, 18)" in r["flags"]
               for r in no28 if r["invoice_no"] == "CMP-4004")

    assert build.parse_tax_rates("0, 5, 12, 18, 28") == ([0.0, 5.0, 12.0, 18.0, 28.0], "")
    assert build.parse_tax_rates("18%, 12, 12") == ([12.0, 18.0], "")
    assert build.parse_tax_rates("")[0] is None
    assert build.parse_tax_rates("abc") == (
        None, '"abc" is not a number. Enter tax rates like 0, 5, 12, 18, 28.')
    assert build.parse_tax_rates("0, 150") == (
        None, "Tax rates must be numbers between 0 and 100.")
    assert build.rates_text([0, 5, 12, 18, 28]) == "0, 5, 12, 18, 28"
    assert build.fmt_num(18.0) == "18" and build.fmt_num(18.5) == "18.5"

    assert build.gstin_format_ok("27SAMPL1234A1Z5")
    assert build.gstin_format_ok("27sampl1234a1z5")
    assert not build.gstin_format_ok("27SAMPL1234A1Z")
    assert not build.gstin_format_ok("27SAMPL1234A0Z5")
    assert not build.gstin_format_ok("")


def test_compliance_demo_page_has_hooks_server_rendered_rows_editable_rates_and_js_rules():
    page = build.render_compliance_checks()
    for hook in ("complianceDemo", "complianceUploadZone", "complianceFileInput",
                 "complianceResetBtn", "complianceDownloadBtn", "complianceMessages",
                 "complianceStatus", "complianceStats", "complianceRates",
                 "complianceRatesBtn", "complianceTableBody", "complianceSampleCsv"):
        assert f'id="{hook}"' in page, hook
    assert 'id="complianceRates" type="text" value="0, 5, 12, 18, 28"' in page
    tbody = page.split('id="complianceTableBody">', 1)[1].split("</tbody>", 1)[0]
    assert tbody.count("<tr") == 12
    assert tbody.count('<tr class="inv-row-flagged">') == 8
    for flag in ("Duplicate invoice number (2×)", "Invalid GSTIN format: 27SAMPL1234A1Z",
                 "Tax rate 15% is not in the allowed list (0, 5, 12, 18, 28)",
                 "Invalid date: 2026-02-31 (use YYYY-MM-DD)",
                 "Tax ≠ taxable value × rate (expected 1980.00 at 18%)",
                 "Total ≠ taxable value + tax (expected 5900.00)", "Missing field: gstin",
                 "OK — no issues"):
        assert flag in tbody, flag
    assert 'href="data/sample_compliance_invoices.csv"' in page
    assert "made up" in page.lower() and "never uploaded" in page.lower()
    assert "[0-9]{2}[A-Z]{5}[0-9]{4}[A-Z][1-9A-Z]Z[0-9A-Z]" in page
    js = (build.ASSETS / "portfolio.js").read_text(encoding="utf-8")
    for marker in ("function initComplianceDemo", "function validateComplianceShared",
                   "function parseTaxRatesShared", "DEFAULT_TAX_RATES = [0, 5, 12, 18, 28]",
                   "Invalid GSTIN format: ", "not in the allowed list (",
                   "Tax ≠ taxable value × rate (expected ", "Total ≠ taxable value + tax (expected ",
                   "Missing field: ", "compliance-check-results.csv", "complianceRatesBtn"):
        assert marker in js, marker


# ---------------------------------------------------------------------------
# Run all checks (combined demo)
# ---------------------------------------------------------------------------
def test_all_checks_runs_three_engines_on_the_sample_and_covers_each_rule():
    rows = build.load_sample_csv(build.SAMPLE_ALL_CHECKS_CSV, build.ALL_CHECK_COLUMNS, "all checks")
    merged = build.run_all_checks(rows)
    assert build.all_checks_summary(merged) == {
        "total": 16, "clean": 3, "flagged": 13, "issues": 22,
        "invoice_flags": 5, "compliance_flags": 9, "fraud_flags": 8,
        "invoice_rows": 5, "compliance_rows": 9, "fraud_rows": 7,
    }
    by_id = {m["payment_id"]: m for m in merged}
    assert by_id["ALL-5001"]["invoice_flags"] == []
    assert by_id["ALL-5001"]["compliance_flags"] == []
    assert by_id["ALL-5001"]["fraud_flags"] == []
    assert by_id["ALL-5002"]["invoice_flags"] == ["Duplicate invoice number (2×)"]
    assert by_id["ALL-5002"]["compliance_flags"] == ["Duplicate invoice number (2×)"]
    assert by_id["ALL-5002"]["fraud_flags"] == [
        "Duplicate payment: invoice INV-5002, amount 7840.00 (2×)"]
    assert by_id["ALL-5005"]["fraud_flags"] == [
        "Duplicate payment: invoice INV-5002, amount 7840.00 (2×)"]
    assert by_id["ALL-5007"]["compliance_flags"] == ["Invalid GSTIN format: 27SAMPL1234A1Z"]
    assert by_id["ALL-5008"]["compliance_flags"] == [
        "Tax rate 15% is not in the allowed list (0, 5, 12, 18, 28)"]
    assert by_id["ALL-5009"]["compliance_flags"] == [
        "Tax ≠ taxable value × rate (expected 1800.00 at 18%)"]
    assert by_id["ALL-5010"]["invoice_flags"] == ["Total ≠ amount + tax (expected 5900.00)"]
    assert by_id["ALL-5010"]["compliance_flags"] == [
        "Total ≠ taxable value + tax (expected 5900.00)"]
    assert by_id["ALL-5012"]["invoice_flags"] == ["Unusually large amount (≥ ₹1,00,000)"]
    assert by_id["ALL-5015"]["compliance_flags"] == [
        "Invalid date: 2026-02-30 (use YYYY-MM-DD)"]
    assert by_id["ALL-5015"]["fraud_flags"] == [
        "Invalid date: 2026-02-30 (use YYYY-MM-DD)"]
    assert by_id["ALL-5016"]["invoice_flags"] == ["Missing field: vendor"]
    assert by_id["ALL-5016"]["compliance_flags"] == ["Missing field: vendor"]


def test_run_all_checks_page_has_hooks_server_rendered_rows_and_js_rules():
    page = build.render_run_all_checks()
    for hook in ("allChecksDemo", "allChecksUploadZone", "allChecksFileInput",
                 "allChecksResetBtn", "allChecksDownloadBtn", "allChecksMessages",
                 "allChecksStatus", "allChecksStats", "allChecksEngines",
                 "allChecksTableBody", "allChecksSampleCsv"):
        assert f'id="{hook}"' in page, hook
    tbody = page.split('id="allChecksTableBody">', 1)[1].split("</tbody>", 1)[0]
    assert tbody.count("<tr") == 16
    assert tbody.count('<tr class="inv-row-flagged">') == 13
    assert tbody.count('flag-ok">Clean<') == 27  # 48 engine cells minus 21 cells with flags
    for flag in ("Duplicate payment: invoice INV-5002, amount 7840.00 (2×)",
                 "Missing field: vendor", "Invalid GSTIN format: 27SAMPL1234A1Z",
                 "Tax rate 15% is not in the allowed list (0, 5, 12, 18, 28)",
                 "Tax ≠ taxable value × rate (expected 1800.00 at 18%)",
                 "Total ≠ amount + tax (expected 5900.00)",
                 "Total ≠ taxable value + tax (expected 5900.00)",
                 "Unusually large amount (≥ ₹1,00,000)",
                 "Sunday entry: 2026-01-11 falls on a Sunday",
                 "Large round amount: 60000.00 is a multiple of 10000 (≥ 10000)"):
        assert flag in tbody, flag
    assert "payment_id, invoice_no, date, vendor, gstin, taxable_value, tax_rate, tax, total" in page
    assert 'href="data/sample_all_checks.csv"' in page
    assert "made up" in page.lower() and "never uploaded" in page.lower()
    assert "Invoice processing" in page and "Compliance checks" in page and "Fraud &amp; anomaly" in page
    js = (build.ASSETS / "portfolio.js").read_text(encoding="utf-8")
    for marker in ("function initAllChecksDemo", "function runAllChecksShared",
                   "all-checks-results.csv", "allChecksEngines", "demoReadEmbedded"):
        assert marker in js, marker
    # All five demo initialisers are wired up.
    for marker in ("initDataEntryDemo();", "initForecastDemo();", "initFraudDemo();",
                   "initComplianceDemo();", "initAllChecksDemo();"):
        assert marker in js, marker
