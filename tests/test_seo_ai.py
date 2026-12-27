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

    # Block 3: only invoice processing is Built; everything else is Planned.
    assert page.count('<span class="status-pill status-built">Built</span>') == 1
    assert page.count('<span class="status-pill status-progress">') == 0
    assert page.count('<span class="status-pill status-planned">Planned</span>') == 4
    assert ('<h3>Invoice processing</h3><span class="status-pill status-built">Built</span>' in page)
    for name in ("Data entry automation", "Financial forecasting", "Fraud and anomaly detection", "Compliance checks"):
        assert f'<h3>{name}</h3><span class="status-pill status-planned">Planned</span>' in page, name
    assert "invoice-processing.html" in page
    assert "In progress" in page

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
    assert 'href="invoice-processing.html"' in home
    page = build.render_ai_accounting()
    assert 'class="active" aria-current="page">AI in Accounting</a>' in page
    assert 'href="data/sample_invoices.csv"' not in page  # download is on the demo page
    invoice = build.render_invoice_processing()
    assert 'href="data/sample_invoices.csv"' in invoice
    assert 'href="ai-in-accounting.html"' in invoice
    assert 'class="active" aria-current="page">AI in Accounting</a>' in invoice
    assert "Invoice Processing" in invoice  # topbar kicker for the demo page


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
