# Progress Log

Working notes for the current task: fresh emerald/gold palette, home-page hero redesign,
the four remaining AI in Accounting project demos and a combined "Run all checks" demo.

Rules for this task: edit `build.py` and `assets/` only (plus sample data in `data/` and tests),
never edit `site/` by hand — regenerate it with `python build.py`. Do not commit or push.

## Status

- [x] Create `PROGRESS.md` and log the plan (this file).
- [x] Palette: switch the whole site to emerald/gold light palette (`assets/styles.css`,
      `assets/app.js`, `assets/analytics/*.svg`, `build.py` theme-color / snippet).
- [x] Home hero: caduceus logo top-right (no overlap), education infographic left of the photo
      aligned with its top corner, remove the old degree card, stack under 900px.
- [x] Project demo 1 — Data entry automation (pasted text lines -> structured rows).
- [x] Project demo 2 — Financial forecasting (period,revenue CSV -> linear trend + MAE last 3).
- [x] Project demo 3 — Fraud and anomaly detection (duplicates, median/MAD outliers, round
      amounts, Sunday entries, reason per flag).
- [x] Project demo 4 — Compliance checks (missing fields, duplicate invoice numbers, dates,
      GSTIN format, tax + total arithmetic, editable allowed tax rates).
- [x] "Run all checks": one invoice CSV through invoice processing + fraud + compliance.
- [x] AI in Accounting page: update statuses to Built, label rule-based demos, remove
      "only invoice processing is built so far".
- [x] Tests updated (without deleting existing checks), `python build.py` + `python -m pytest -q`
      green, browser verification with screenshots at 390 / 768 / 1366 px.

## Log

- 2026-12-28: Started from checkpoint; no `PROGRESS.md` existed yet. Inspected `build.py`,
  `assets/styles.css`, `assets/portfolio.js`, `assets/app.js` and tests. No code edits yet.
- 2026-12-28: Applied the emerald/gold light palette across `assets/styles.css`, `assets/app.js`,
  `assets/analytics/*.svg` and the `build.py` theme-color/Python snippet. Rebuilt (30 tests green).
- 2026-12-28: Redesigned the home hero: caduceus logo top-right (PNG with SVG fallback), education
  infographic left of the photo aligned to its top corner, old degree card removed, stacking under
  900px. Verified with screenshots at 1366 / 768 / 390.
- 2026-12-29: Built the five rule-based browser demos end to end:
  - Added fictional sample files in `data/`: `sample_ledger_lines.txt`, `sample_revenue.csv`,
    `sample_fraud_payments.csv`, `sample_compliance_invoices.csv`, `sample_all_checks.csv`.
  - Added Python logic + renderers in `build.py` (build-time sample results) and matching JS in
    `assets/portfolio.js` (shared helpers, `initDataEntryDemo`, `initForecastDemo`,
    `initFraudDemo`, `initComplianceDemo`, `initAllChecksDemo`) so uploads, pasted lines, editable
    tax rates, reset, error alerts and results CSV downloads run fully in the browser.
  - Added demo styles + responsive rules in `assets/styles.css`.
  - New pages: `data-entry.html`, `financial-forecasting.html`, `fraud-detection.html`,
    `compliance-checks.html`, `run-all-checks.html`; sample files copied to `site/data/`; sitemap,
    home links, footer links and AI page project cards/buttons updated (all five projects marked
    **Built**, labelled rule-based / not trained AI, flag = review not proof).
  - Updated `tests/test_seo_ai.py` and `tests/test_accounting.py` and added tests for the parsers,
    forecast math/MAE, fraud rules, compliance rules + editable rates and combined checks.
  - `python build.py` -> 19 HTML pages; `python -m pytest -q` -> 40 passed.
  - Browser verification (headless Chrome, file://): 165/165 checks passed across the five demos
    (initial sample results, parse/upload/error/reset/download flows, editable rates, combined
    engine counts, invoice demo regression, AI page/nav/footer) at 390 / 768 / 1366 px with no
    horizontal overflow and no console/runtime errors; screenshots reviewed.
- 2026-12-29: Task complete. Nothing committed or pushed (as instructed).
- 2026-12-29: Redesigned the whole portfolio around a "Python & Russell's Viper" theme matched
  to the existing caduceus logo: viper-cream paper `#FAF7F0`, white cards, Python blue
  `#306998` / `#27567F`, Python yellow `#FFD43B`, Russell's viper browns `#6B5033`, `#8A6A45`,
  `#A98860`, viper-ink `#1B140E`, olive success, brick danger, amber warning. Added CSS-only
  viper chain/scale lattices (body, sidebar, hero watermark, footer), the blue/yellow/brown
  signature band on the header, topbar, cards, feature bands and footer, monospace Python REPL
  `>>>` eyebrows/kickers, tactile Python-blue buttons and yellow accents. Recolored
  `assets/app.js`, `assets/portfolio.js`, `assets/profile-placeholder.svg`, `build.py`
  (favicon, theme-color, forecast chart, code snippet), `tools/analytics_demo.py`
  (`assets/analytics/*.svg` regenerated), `tools/make_resume.py` (resume PDF regenerated) and
  updated README palette notes. Rebuilt (19 pages), 40 pytest passed, 68/68 browser audit,
  165/165 demo checks, links/anchors/ids clean, screenshots reviewed at 390 / 768 / 1366.
  Committed and pushed to `origin/main`, verified live GitHub Pages.
