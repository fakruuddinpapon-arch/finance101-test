# Corporate Junior Accountant Work Portfolio

An accounting dataset, a Python static-site generator, and a zero-dependency browser app for learning final accounts.

The built-in dataset contains **7 complete problems**: Illustration 12 (Vijeta Shop, transcribed from the supplied textbook photos) and six original Corporate Junior Accountant Work Portfolio practice sets. Every problem stores a trial balance, structured year-end adjustments and a fully calculated solution (Trading Account, Profit & Loss Account, Balance Sheet, summary ratios and working notes).

The generated site turns that CSV into a polished multi-page website with:

- **Solved library** (`site/browse.html` and `site/problems/<id>.html`) — question, trial balance, adjustments, T-format statements, working notes, charts, search/filter/sort/pagination.
- **Dataset upload** (on Browse) — load your own dataset CSV; every row is validated and recalculated live in the browser, saved locally, then usable across Browse, Insights and Calculator.
- **Auto-calculator** (`site/calculator.html`) — edit any trial-balance row, add/remove adjustments, upload/export a trial-balance CSV and watch all statements, ratios, charts and notes update live.
- **Visual insights** (`site/insights.html`) — profitability bars, margin profile, balance-sheet composition donut, adjustment frequency, difficulty mix and concept coverage, drawn with hand-built inline SVG.
- **Offline-first** — no CDN, no build tooling beyond Python's standard library, no network calls. Works by opening `site/index.html` directly or serving `site/` locally.

---

## Quick start

```powershell
# 1. (Optional) Regenerate the CSV from the authoring script
python tools/seed_dataset.py

# 2. Build the static site into site/
python build.py

# 3. Open the site
start site\index.html
```

For the most consistent browser-storage behaviour across browsers, serve the generated folder locally instead:

```powershell
python -m http.server 8000 --directory site
# then open http://localhost:8000/
```

Run the tests:

```powershell
python -m pytest -q
```

Run the optional browser audit (needs Google Chrome, `requests` and `websockets`; not needed to build or use the site):

```powershell
python tools/browser_audit.py
```

It drives headless Chrome through 55 checks covering rendering, filters, pagination, dataset upload/reload, live calculator edits, wrong-side group and adjustment-account guidance, error handling, CSV import and mobile overflow, and saves screenshots to the OS temp folder (`.../Temp/opencode/shots`).

---

## Project layout

```
accounting_engine.py          Python calculation engine + validation (source of truth)
build.py                      Stdlib-only static site generator
assets/
  engine.js                   Browser mirror of accounting_engine.py
  app.js                      Shared UI: upload, browse, calculator, charts, insights
  styles.css                  Shared stylesheet (responsive + print)
data/
  accounting_dataset.csv      The dataset: 7 problems, 51 structured adjustments
  upload_trial_balance_template.csv  Small balanced sample for the TB uploader
tools/
  seed_dataset.py             Authoring script that writes accounting_dataset.csv
  browser_audit.py            Optional headless-Chrome QA script
tests/
  test_accounting.py          Engine, dataset and rendered-output tests
  conftest.py                 Adds the repo root to sys.path
  engine_parity.html          Optional browser harness: engine.js vs Python summary figures
site/                         Generated output (index, browse, 7 problems, calculator, insights)
```

`build.py` copies `assets/*` and the CSV files into `site/`, writes `site/assets/data.js` from the validated dataset, and generates every HTML page. Re-running it overwrites generated pages and removes stale `site/problems/*.html` files.

---

## Dataset schema

`data/accounting_dataset.csv` is a wide CSV (one problem per row):

| Column | Required in uploads? | Meaning |
| --- | --- | --- |
| `id` | yes | Unique short ID, e.g. `IL12`, `PS01`. Used in URLs and localStorage. |
| `title` | yes | Problem title shown on cards and pages. |
| `trial_balance_json` | yes | JSON array of trial-balance rows (see below). |
| `adjustments_json` | yes | JSON array of structured adjustments (see below). |
| `business` | no | Business name (defaults to proprietor). |
| `proprietor` | no | Owner name; used in labels such as “Vijeta Capital”. |
| `period_end` | no | Display date, e.g. `31 March 2016`. |
| `currency` | no | Display only; defaults to `INR`. Amounts are always formatted with ₹. |
| `difficulty` | no | `Easy`, `Medium` or `Hard`; unknown values fall back to `Medium`. |
| `topic` | no | Used by the Browse topic filter. |
| `source` | no | Attribution line shown on the problem page. |
| `concepts` | no | Pipe-separated tags, e.g. `Depreciation|Goods Drawings`. |
| `scenario` | no | Question paragraph. If empty, the question card shows no paragraph. |
| `adjustment_text` | no | Human-readable adjustments separated by `||`. If empty, labels are generated from `adjustments_json`. |
| `answers_json` | no | Full stored solution. Checked for equality by `build.py` / `load_dataset` when present. |
| `total_debit`, `gross_profit`, `net_profit`, `balance_sheet_total` | no | Quick totals checked against the recalculated solution when loading the built-in dataset. |

**Uploads only require** `id`, `title`, `trial_balance_json` and `adjustments_json`. Omit the answer columns and the browser calculates everything fresh. Download the built-in CSV from Browse to see a complete example with every optional column.

### Trial-balance row

```json
{
  "account": "Wages",
  "debit": 1860,
  "credit": 0,
  "group": "direct_expense",
  "role": "wages"
}
```

- `debit` / `credit`: non-negative numbers; enter an amount on exactly one side. The trial balance must balance (`total debit = total credit`).
- `role`: optional stable key. Defaults to a slug of the account name. Adjustments refer to accounts by this key; if two accounts would otherwise share a key, give them distinct roles.
- `group`: one of the following:

| Group | Side | Where it goes |
| --- | --- | --- |
| `purchases` | debit | Trading A/c (net of goods drawings) |
| `sales` | credit | Trading A/c |
| `direct_expense` | debit | Trading A/c |
| `direct_income` | credit | Trading A/c |
| `expense` | debit | Profit & Loss A/c |
| `other_income` | credit | Profit & Loss A/c |
| `bad_debts` | debit | Profit & Loss A/c |
| `reserve_bad_debts` | credit | Deducted from debtors; netted against a new provision |
| `fixed_asset` | debit | Balance Sheet asset (depreciable) |
| `investment` | debit | Balance Sheet asset |
| `debtor` | debit | Balance Sheet asset (provision applies) |
| `stock` | debit | Closing-stock asset already adjusted in purchases (not shown separately in Trading) |
| `cash_bank` | debit | Current asset |
| `current_asset` | debit | Current asset |
| `current_liability` | credit | Current liability |
| `capital` | credit | Capital / equity |
| `opening_prepaid_expense` | debit | Special: added to the linked expense (role must match that expense) |
| `opening_outstanding_expense` | credit | Special: deducted from the linked expense (role must match that expense) |

> Purchases in this convention are entered **net of closing stock** whenever a `stock` row is present. Do not also add a `closing_stock` adjustment in that case.

### Adjustment objects

`adjustments_json` is an array of objects. `label` is used as the Balance Sheet asset/liability caption; when empty, the engine uses a sensible default.

```json
[
  { "type": "outstanding_expense", "target": "rent_insurance", "amount": 40, "label": "Outstanding Rent" },
  { "type": "prepaid_expense", "target": "rent_insurance", "amount": 20, "label": "Prepaid Insurance" },
  { "type": "depreciation", "target": "machinery", "rate": 10, "months": 12 },
  { "type": "credit_purchase", "target": "machinery", "liability": "creditors", "amount": 800, "rate": 10, "months": 6, "label": "Purchased on 1.10.2015" },
  { "type": "goods_for_personal_use", "amount": 220 },
  { "type": "provision_for_doubtful_debts", "rate": 4 },
  { "type": "manager_commission", "rate": 10 },
  { "type": "closing_stock", "amount": 14000 },
  { "type": "accrued_income", "target": "dividend_interest", "amount": 24, "label": "Accrued Interest" }
]
```

| Type | Fields | Effect |
| --- | --- | --- |
| `outstanding_expense` | `target`, `amount`, `label` | Adds to the target expense (Trading or P&L) and creates a current liability. |
| `prepaid_expense` | `target`, `amount`, `label` | Deducts from the target expense and creates a current asset. |
| `depreciation` | `target`, `rate` (% p.a.), `months` (up to 12, default 12) | Expense in P&L and reduces the fixed asset. One depreciation adjustment per asset. |
| `credit_purchase` | `target` (fixed asset), `liability` (current liability), `amount`, `rate`, `months`, `label` | Adds the asset and creditor, and depreciates the new asset for `months` (`rate` defaults to 0). |
| `goods_for_personal_use` | `amount` | Reduces Purchases in Trading and reduces Capital. |
| `provision_for_doubtful_debts` | `rate` (% of debtors) | New provision less existing reserve and bad debts goes to P&L; the closing provision reduces debtors. Single adjustment only; requires a `debtor` account. |
| `manager_commission` | `rate` | Commission = profit before commission × rate ÷ (100 + rate), rounded to the nearest rupee. Single adjustment only. |
| `closing_stock` | `amount` | Adds a Trading credit and a stock asset. Not allowed if a `stock` row already exists. |
| `accrued_income` | `target` (`other_income`), `amount`, `label` | Adds other income in P&L and creates a current asset. |

JSON example for the trial-balance CSV uploader (separate from dataset uploads):

```csv
account,debit,credit,group,role
Purchases,50000,,purchases,purchases
Sales,,90000,sales,sales
Capital,,30000,capital,capital
...
```

`data/upload_trial_balance_template.csv` is a complete, balanced 12-row sample. After uploading it in the calculator, use **Download TB CSV** on any problem to see a working example with every role and opening-adjustment convention.

---

## Accounting conventions and rounding

- **Balancing:** `calculate()` rejects an unbalanced trial balance, rows with both/neither debit and credit, negative amounts, unknown groups, and a wrong-side amount (e.g. a credit amount on a debit-balance group). Wrong-side errors name the group and suggest the right ones — e.g. a credit amount in the `Cash / bank` group is told to move to Debit if it is an expense/asset, or to switch to `Other income (P&L)`, `Direct income (Trading A/c)` or `Sales` and keep it in Credit if it is income.
- **Where profit goes:** the Balance Sheet transfers net profit (or loss) to existing `capital` accounts, so a trial balance needs a capital row (as every built-in problem has) for the statements to close.
- **Opening items:** `opening_prepaid_expense` is added to the linked expense and `opening_outstanding_expense` is deducted from it. Their `role` must match the expense account's `role`.
- **Stock:** A `stock` row is closing stock whose value is already reflected in purchases; use `closing_stock` only when the trial balance has no `stock` row.
- **Manager's commission:** rounded to the nearest whole rupee (`r0`) to reproduce the textbook: ₹3,650 × 10 / 110 = ₹331.82 → **₹332**, leaving net profit **₹3,318** for IL12.
- **Other amounts:** rounded half-up to two decimal places (`r2`) — trial-balance and adjustment amounts are rounded before the statements are built.
- **IL12 counts:** the textbook prints 7 numbered adjustment items; they expand into 10 structured engine adjustments (for example, the first item covers Outstanding Rent and Outstanding Salaries separately). Across the dataset there are 51 structured adjustments.

---

## How the browser pieces fit together

1. `assets/engine.js` exposes `window.LedgerEngine`, a faithful browser port of `accounting_engine.py` (same group names, preparation rules, statement line schema, summary fields and error messages).
2. `assets/data.js` is generated by `build.py` and contains the validated built-in problems, their solutions and summaries.
3. `assets/app.js` boots the features present on the current page:
   - **Browse:** reads the active dataset (built-in, or a custom dataset from `localStorage` key `ledgerlab.dataset.v1`), renders stats/filters/table/pagination, parses uploaded dataset CSVs with a quote-aware CSV parser, recalculates each row with `LedgerEngine.calculate`, reports per-row errors, and lets you preview uploaded problems in a modal. **Reset to built-in** removes the stored dataset.
   - **Calculator:** loads any active problem, renders editable trial-balance rows and adjustment cards, and recalculates synchronously on every input. Invalid intermediate states (for example, an adjustment whose amount is still blank) show an inline error instead of breaking the page. Adjustment account pickers (expense, fixed asset, creditor, other income) refresh automatically when trial-balance rows are added, renamed, regrouped or removed; if a row with no eligible account leaves the picker empty, it auto-selects the first eligible account as soon as one appears. Trial-balance CSV import replaces the rows and clears adjustments.
   - **Insights:** computes and draws all charts from the active dataset; the donut lets you pick any problem and switch between assets and capital/liabilities.
   - **Problem pages:** `initProblemPage` powers Hide/Reveal solution; `initStaticCharts` draws the three charts from the embedded built-in data.
4. Everything user-supplied is inserted with `textContent` or the `esc()` HTML-escaping helper. Dataset data is embedded as JSON with `</` escaped, so a title or scenario cannot close a script tag.

### Upload persistence notes

- Built-in dataset: static pages under `site/problems/` are pre-generated for every built-in problem.
- Uploaded dataset: solutions are calculated in the browser. Uploaded problems therefore have no pre-generated page; they open in a live **Preview** modal and in the **Calculator**. Stored in `localStorage` when possible, or kept in memory for the current page if storage is full/unavailable.
- On `file://`, Chromium browsers share `localStorage` across the local files in this folder, which the audit confirms. If your browser isolates `file://` storage per file, uploaded datasets may not follow you between pages when opened directly; serve `site/` with `python -m http.server` for consistent local-origin storage.

---

## Verification

- `python -m pytest -q` — 17 tests: engine rules, manager's commission rounding, IL12 textbook figures, wrong-side group guidance, adjustment-target Group guidance, goods drawings/closing-stock behaviour, dataset consistency, CSV validation failures, HTML rendering/escaping, generated data bridge and full `build_site` output.
- `python tools/browser_audit.py` — 55 browser checks, all passing on Chrome, including (this script was also run back-to-back to confirm it is not timing-flaky):
  - search/filter/pagination/empty states,
  - quoted-JSON dataset upload, preview modal, persistence across pages, reset and invalid-upload handling,
  - hiding/revealing solutions and static charts on IL12,
  - live calculator edits (Bank +₹100 and Sales +₹100 → GP ₹5,644, NP ₹3,409; adding accrued income ₹100 → NP ₹3,500, BS ₹11,712), a wrong-side "Extra income in Cash / bank" error that explains the fix and then resolves after switching the group to Other income and balancing with a cash debit, an "Outstanding expense" adjustment with no eligible expense account that shows the required Group and auto-links once a Rent row is grouped as an expense (then builds GP ₹40,000 / NP ₹38,500 / BS ₹77,000 after entering ₹500 outstanding rent), incomplete-adjustment errors, reset, example switching and trial-balance CSV upload,
  - donut interaction and all six insight charts,
  - no page-level horizontal overflow at 390 px on every page,
  - zero uncaught exceptions or console errors.
- `tests/engine_parity.html` — open it in Chrome (or dump it from headless Chrome with `--dump-dom`). It prints `PASS` for all seven problems, confirming `assets/engine.js` reproduces the Python summary figures (sales, gross/net profit, balance-sheet total, margins and ratios).

---

## Attribution

- **Illustration 12 (Vijeta Shop)** is transcribed from the supplied textbook photos (question, adjustments and solution on pp. 255–256). The dataset presents the textbook solution; minor rounding follows the textbook as described above.
- **PS01–PS06** are original practice sets written for the Corporate Junior Accountant Work Portfolio, not taken from any textbook.
