#!/usr/bin/env python3
"""Build the static Corporate Junior Accountant Work Portfolio site from data/accounting_dataset.csv.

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
import shutil
from collections import Counter
from pathlib import Path

from accounting_engine import calculate, inr

ROOT = Path(__file__).resolve().parent
DATA_CSV = ROOT / "data" / "accounting_dataset.csv"
TEMPLATE_CSV = ROOT / "data" / "upload_trial_balance_template.csv"
ASSETS = ROOT / "assets"
SITE = ROOT / "site"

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
# Shared page chrome
# ---------------------------------------------------------------------------
FAVICON = ("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 64 64'%3E"
           "%3Crect width='64' height='64' rx='16' fill='%231d5a43'/%3E"
           "%3Cpath d='M19 16h26v34H24a7 7 0 0 0-5 2z' fill='none' stroke='%23fffdf8' stroke-width='4' stroke-linejoin='round'/%3E"
           "%3Cpath d='M25 25h13M25 33h9' stroke='%23e2b164' stroke-width='4' stroke-linecap='round'/%3E%3C/svg%3E")

NAV_ITEMS = [
    ("home", "Home", "index.html"),
    ("browse", "Problems", "browse.html"),
    ("calculator", "Calculator", "calculator.html"),
    ("insights", "Insights", "insights.html"),
]


def site_header(active: str, base: str) -> str:
    links = "".join(
        f'<a href="{base}{href}"{" class=\"active\" aria-current=\"page\"" if key == active else ""}>{label}</a>'
        for key, label, href in NAV_ITEMS
    )
    return (
        '<header class="site-header">'
        '<div class="container nav">'
        f'<a class="brand" href="{base}index.html" aria-label="Corporate Junior Accountant Work Portfolio home">'
        f'<span class="brand-mark">{icon("logo")}</span>'
        '<span><span class="brand-name">Corporate Junior Accountant</span><span class="brand-sub">Work Portfolio</span></span>'
        '</a>'
        f'<nav class="nav-links" aria-label="Primary">{links}</nav>'
        '<div class="nav-cta">'
        f'<a class="btn btn-primary btn-sm" href="{base}calculator.html">{icon("calculator")} Open calculator</a>'
        '</div>'
        '<button class="nav-toggle" type="button" aria-label="Toggle navigation" aria-expanded="false">'
        '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><path d="M4 7h16M4 12h16M4 17h16"/></svg>'
        '</button>'
        '</div></header>'
    )


def site_footer(base: str) -> str:
    links = "".join(f'<a href="{base}{href}">{label}</a>' for _, label, href in NAV_ITEMS)
    return (
        '<footer class="site-footer"><div class="container">'
        '<div class="footer-grid">'
        '<div class="footer-brand">'
        f'<a class="brand" href="{base}index.html"><span class="brand-mark">{icon("logo")}</span>'
        '<span><span class="brand-name">Corporate Junior Accountant</span><span class="brand-sub">Work Portfolio</span></span></a>'
        '<p>A study-ready accounting dataset and calculator. Read the question, follow each T-account, then change the numbers yourself to see how the statements respond.</p>'
        '</div>'
        f'<div class="footer-links">{links}</div>'
        '</div>'
        '<div class="footer-meta"><span>Built with Python + vanilla JavaScript — no trackers, no CDN, works offline.</span>'
        '<span>Illustration 12 transcribed from supplied textbook photos; practice sets are original Corporate Junior Accountant Work Portfolio problems.</span></div>'
        '</div></footer>'
    )


def page(title: str, description: str, active: str, base: str, body: str, body_class: str = "") -> str:
    brand = "Corporate Junior Accountant Work Portfolio"
    full_title = title if title.startswith(brand) else f"{title} · {brand}"
    cls = f' class="{body_class}"' if body_class else ""
    return (
        '<!doctype html>\n<html lang="en">\n<head>\n<meta charset="utf-8">\n'
        '<meta name="viewport" content="width=device-width, initial-scale=1">\n'
        f'<title>{esc(full_title)}</title>\n'
        f'<meta name="description" content="{esc(description)}">\n'
        f'<meta name="theme-color" content="#0c4e39">\n'
        f'<link rel="icon" href="{FAVICON}">\n'
        f'<link rel="stylesheet" href="{base}assets/styles.css">\n'
        '</head>\n'
        f'<body data-base="{base}"{cls}>\n'
        f'{site_header(active, base)}\n'
        f'{body}\n'
        f'{site_footer(base)}\n'
        f'<script src="{base}assets/engine.js"></script>\n'
        f'<script src="{base}assets/data.js"></script>\n'
        f'<script src="{base}assets/app.js"></script>\n'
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
# Home
# ---------------------------------------------------------------------------
def render_home(problems: list[dict]) -> str:
    featured = next((p for p in problems if p["id"] == "IL12"), problems[0])
    fs = featured["summary"]
    direct_costs = fs["sales"] - fs["gross_profit"]
    total_adjustments = sum(len(p["adjustments"]) for p in problems)
    balanced = sum(1 for p in problems if abs(p["summary"]["total_debit"] - p["summary"]["total_credit"]) < 0.005)
    concept_counts = Counter(c for p in problems for c in p["concepts"])
    concepts_sorted = sorted(concept_counts.items(), key=lambda kv: (-kv[1], kv[0]))

    feature_cards = [
        ("01", "library", "", "Solved library",
         "Every problem lays out the trial balance and adjustments first, then the Trading A/c, Profit &amp; Loss A/c and Balance Sheet as proper T-accounts.",
         f'{esc(featured["id"])} + six practice sets', f'{esc("")}browse.html', "Browse the problems"),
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

    body = f'''
<main>
  <section class="hero">
    <div class="container">
      <div class="hero-grid">
        <div>
          <span class="eyebrow">Illustration 12 + six practice sets</span>
          <h1>Final accounts,<br><em>worked line by line.</em></h1>
          <p class="lead">Start with Vijeta Shop’s textbook problem, then practise on six original sets. Every trial balance, adjustment, T-account, working note and chart is generated from one open CSV — and you can recalculate it yourself.</p>
          <div class="hero-actions">
            <a class="btn btn-primary btn-lg" href="browse.html">{icon("library")} Explore solved problems</a>
            <a class="btn btn-outline btn-lg" href="calculator.html">{icon("calculator")} Open auto-calculator</a>
          </div>
          <div class="hero-note">
            <span><b class="check">✓</b> {len(problems)} solved problems</span>
            <span><b class="check">✓</b> {total_adjustments} structured adjustments</span>
            <span><b class="check">✓</b> Works offline in your browser</span>
          </div>
        </div>
        <div class="hero-art" aria-hidden="true">
          <span class="hero-badge">{icon("shield", 15)} Trial balance tallies at {money(fs["total_debit"])}</span>
          <div class="hero-card-main">
            <div class="spread"><div><div class="eyebrow no-rule">Trading &amp; P&amp;L snapshot</div>
              <h3 class="serif" style="font-size:1.55rem;margin-top:6px">{esc(featured["business"])}</h3></div>
              {diff_pill(featured["difficulty"])}</div>
            <div class="mini-ledger">
              <div class="mini-ledger-row"><span>Sales</span><span>{money(fs["sales"])}</span></div>
              <div class="mini-ledger-row sub"><span>Less: direct costs (purchases, wages, factory expenses…)</span><span>({money(direct_costs)})</span></div>
              <div class="mini-ledger-row"><span>Gross profit</span><span>{money(fs["gross_profit"])}</span></div>
              <div class="mini-ledger-row sub"><span>Less: net expenses after other income</span><span>({money(fs["gross_profit"] - fs["net_profit"])})</span></div>
              <div class="mini-ledger-row total"><span>Net profit</span><span>{money(fs["net_profit"])}</span></div>
            </div>
            <p class="tiny faint" style="margin-top:14px">Year ended {esc(featured["periodEnd"])} · after manager’s commission and all adjustments</p>
          </div>
          <div class="hero-slip">
            <div class="label">Balance sheet total</div>
            <div class="value">{money(fs["balance_sheet_total"])}</div>
            <div class="sub">Net margin {pct(fs["net_margin"])} · GP margin {pct(fs["gross_margin"])}</div>
          </div>
        </div>
      </div>

      <div class="stats-strip">
        <div class="stat-cell"><div class="stat-num">{len(problems)}</div><div class="stat-label">Solved final-account sets, friendly for beginners</div></div>
        <div class="stat-cell"><div class="stat-num">{total_adjustments}</div><div class="stat-label">Year-end adjustments applied by the engine</div></div>
        <div class="stat-cell"><div class="stat-num">9</div><div class="stat-label">Structured adjustment types you can add live</div></div>
        <div class="stat-cell"><div class="stat-num">{balanced} / {len(problems)}</div><div class="stat-label">Balance sheets that tie to the rupee</div></div>
      </div>
    </div>
  </section>

  <section class="section" id="studio">
    <div class="container">
      <div class="section-head">
        <div><span class="eyebrow">Inside the studio</span><h2 style="margin-top:10px">One dataset. Six ways to learn from it.</h2></div>
        <p class="muted">The dataset is the single source of truth. The pages, calculator and charts are all built from the same numbers, so nothing drifts out of sync.</p>
      </div>
      <div class="feature-grid">{cards_html}</div>
    </div>
  </section>

  <section class="section-tight">
    <div class="container">
      <div class="featured-band">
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
    </div>
  </section>

  <section class="section">
    <div class="container">
      <div class="section-head">
        <div><span class="eyebrow">How it works</span><h2 style="margin-top:10px">Read it, follow it, then change it.</h2></div>
      </div>
      <div class="steps-grid">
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
    </div>
  </section>

  <section class="section-tight">
    <div class="container">
      <div class="card card-pad">
        <div class="spread" style="align-items:flex-start;flex-wrap:wrap;margin-bottom:16px">
          <div><span class="eyebrow">Concept coverage</span><h2 style="font-size:clamp(1.5rem,2.6vw,2rem);margin-top:8px">What the practice sets drill</h2></div>
          <a class="link-arrow" href="browse.html">Filter problems by concept</a>
        </div>
        <div class="concept-cloud">{concept_tags}</div>
      </div>
    </div>
  </section>

  <section class="section-tight" style="padding-top:0">
    <div class="container">
      <div class="cta-band">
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
</main>'''
    return page("Corporate Junior Accountant Work Portfolio", "Solved final accounts problems, a live auto-calculator, CSV uploads and visual insights — built from one open accounting dataset.", "home", "", body)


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
    return page("Problem library", "Browse, search and filter solved final accounts problems, or upload your own accounting dataset CSV in the browser.", "browse", "", body)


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
    return page(problem["title"], f'{problem["business"]} final accounts: trial balance, adjustments, solved Trading and Profit & Loss Account, Balance Sheet and working notes.', "browse", base, body)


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
    return page("Auto-calculator", "Live final accounts calculator: edit a trial balance, add year-end adjustments and see the Trading A/c, P&L A/c, Balance Sheet and charts update instantly.", "calculator", "", body)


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
    return page("Insights", "Visual insights from the accounting dataset: profitability, margins, balance sheet composition, adjustment frequency and concept coverage.", "insights", "", body)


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
    for name in ("styles.css", "engine.js", "app.js"):
        shutil.copyfile(ASSETS / name, SITE / "assets" / name)
    shutil.copyfile(DATA_CSV, SITE / "data" / "accounting_dataset.csv")
    if not TEMPLATE_CSV.exists():
        raise SystemExit(f"Missing trial-balance template: {TEMPLATE_CSV}")
    shutil.copyfile(TEMPLATE_CSV, SITE / "data" / "upload_trial_balance_template.csv")

    # Data bridge for the browser.
    (SITE / "assets" / "data.js").write_text(render_data_js(problems), encoding="utf-8", newline="\n")

    outputs = {
        "index.html": render_home(problems),
        "browse.html": render_browse(problems),
        "calculator.html": render_calculator(),
        "insights.html": render_insights(),
    }
    for problem in problems:
        outputs[f'problems/{problem["id"]}.html'] = render_problem(problem, problems)
    for rel, content in outputs.items():
        (SITE / rel).write_text(content, encoding="utf-8", newline="\n")


def main() -> None:
    problems = load_dataset()
    build_site(problems)
    total_adj = sum(len(p["adjustments"]) for p in problems)
    print(f"Built Corporate Junior Accountant Work Portfolio site in {SITE}")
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
