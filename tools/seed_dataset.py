"""Authoring script for data/accounting_dataset.csv.

Run:  python tools/seed_dataset.py
The seven problems include the textbook Illustration 12 (transcribed from the
supplied photos) and six original Work Portfolio practice sets. Every answer is
computed by accounting_engine.calculate, so the CSV is self-consistent.
"""
from __future__ import annotations

import csv
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from accounting_engine import calculate  # noqa: E402

COLS = ["id", "title", "business", "proprietor", "period_end", "currency", "difficulty",
        "topic", "source", "concepts", "scenario", "adjustment_text", "trial_balance_json",
        "adjustments_json", "answers_json", "total_debit", "gross_profit", "net_profit",
        "balance_sheet_total"]


def tb(rows):
    out = []
    for r in rows:
        e = {"account": r[0], "debit": r[1], "credit": r[2], "group": r[3]}
        if len(r) > 4 and r[4]:
            e["role"] = r[4]
        out.append(e)
    return out


PROBLEMS = []

# ---------------------------------------------------------------------------
# Illustration 12 - Vijeta Shop (reconstructed from the supplied photos)
# ---------------------------------------------------------------------------
PROBLEMS.append({
    "id": "IL12",
    "title": "Vijeta Shop — Complete Final Accounts",
    "business": "Vijeta Shop",
    "proprietor": "Vijeta",
    "period_end": "31 March 2016",
    "currency": "INR",
    "difficulty": "Easy",
    "topic": "Comprehensive Final Accounts",
    "source": "Illustration 12 · textbook pp. 255–256 (transcribed from supplied photos)",
    "concepts": ["Trial Balance", "Outstanding Expenses", "Prepaid Expenses", "Credit Purchase",
                 "Depreciation", "Provision for Doubtful Debts", "Goods Drawings",
                 "Manager's Commission"],
    "scenario": "The following Trial Balance has been prepared as on 31st March, 2016 in the "
                "books of Vijeta Shop. Prepare the Final Accounts for the year ended 31st March, "
                "2016 after taking the adjustments into consideration.",
    "adjustment_text": [
        "Outstanding expenses: Rent ₹40; Salaries ₹48.",
        "Prepaid expenses: Insurance ₹20; Wages ₹32.",
        "Machinery worth ₹800 was purchased on credit on 1-10-2015 for which no entry has been made.",
        "Write off depreciation on machinery and furniture @ 10% p.a.",
        "Maintain the Reserve for Doubtful Debts at 4% on Debtors.",
        "Goods worth ₹220 were taken for personal use by Vijeta but no entry has been made in the books.",
        "Provide for Manager's commission at 10% on net profit after charging such commission.",
    ],
    "trial_balance": tb([
        ("Purchases (adjusted by Stock A/c)", 15000, 0, "purchases", "purchases"),
        ("Wages", 1860, 0, "direct_expense", "wages"),
        ("Factory Expenses", 1440, 0, "direct_expense", "factory_expenses"),
        ("Carriage", 480, 0, "direct_expense", "carriage"),
        ("Outstanding Wages upto 1-4-2015", 0, 72, "opening_outstanding_expense", "wages"),
        ("Sales", 0, 24000, "sales", "sales"),
        ("Prepaid Insurance upto 1-4-2015", 50, 0, "opening_prepaid_expense", "rent_insurance"),
        ("Bad debts", 48, 0, "bad_debts", "bad_debts"),
        ("Rent and Insurance", 620, 0, "expense", "rent_insurance"),
        ("Salaries", 1080, 0, "expense", "salaries"),
        ("Bad debts Reserve", 0, 200, "reserve_bad_debts", "reserve_bad_debts"),
        ("Dividend and Interest", 0, 416, "other_income", "dividend_interest"),
        ("Sundry Debtors", 3000, 0, "debtor", "debtors"),
        ("Stock (31-3-2016)", 1640, 0, "stock", "stock"),
        ("Investment", 200, 0, "investment", "investment"),
        ("Bank", 1600, 0, "cash_bank", "bank"),
        ("Accrued Interest upto 31-3-2016", 24, 0, "current_asset", "accrued_interest"),
        ("Furniture", 840, 0, "fixed_asset", "furniture"),
        ("Machinery", 4000, 0, "fixed_asset", "machinery"),
        ("Creditors", 0, 1500, "current_liability", "creditors"),
        ("Capital", 0, 5694, "capital", "capital"),
    ]),
    "adjustments": [
        {"type": "outstanding_expense", "target": "rent_insurance", "amount": 40, "label": "Outstanding Rent"},
        {"type": "outstanding_expense", "target": "salaries", "amount": 48, "label": "Outstanding Salaries"},
        {"type": "prepaid_expense", "target": "rent_insurance", "amount": 20, "label": "Prepaid Insurance"},
        {"type": "prepaid_expense", "target": "wages", "amount": 32, "label": "Prepaid Wages"},
        {"type": "credit_purchase", "target": "machinery", "liability": "creditors", "amount": 800,
         "rate": 10, "months": 6, "label": "Purchased on 1.10.2015"},
        {"type": "depreciation", "target": "machinery", "rate": 10, "months": 12},
        {"type": "depreciation", "target": "furniture", "rate": 10, "months": 12},
        {"type": "provision_for_doubtful_debts", "rate": 4},
        {"type": "goods_for_personal_use", "amount": 220},
        {"type": "manager_commission", "rate": 10},
    ],
})

# ---------------------------------------------------------------------------
# PS01 - Sunrise Traders (easy)
# ---------------------------------------------------------------------------
PROBLEMS.append({
    "id": "PS01",
    "title": "Sunrise Traders — First Final Accounts",
    "business": "Sunrise Traders",
    "proprietor": "Rohan Mehta",
    "period_end": "31 March 2025",
    "currency": "INR",
    "difficulty": "Easy",
    "topic": "Introduction to Final Accounts",
    "source": "Practice Set 01 · Work Portfolio original",
    "concepts": ["Trial Balance", "Outstanding Expenses", "Prepaid Expenses", "Depreciation",
                 "Provision for Doubtful Debts", "Goods Drawings"],
    "scenario": "The following trial balance was extracted from the books of Sunrise Traders as on "
                "31st March, 2025. Prepare the Trading and Profit & Loss Account for the year ended "
                "31st March, 2025 and the Balance Sheet as at that date, after giving effect to the "
                "adjustments.",
    "adjustment_text": [
        "Outstanding Rent ₹1,000.",
        "Prepaid Insurance ₹500.",
        "Depreciate Furniture and Machinery @ 10% p.a.",
        "Maintain the Reserve for Doubtful Debts at 5% on Debtors.",
        "Goods worth ₹2,000 were taken by Rohan Mehta for personal use.",
    ],
    "trial_balance": tb([
        ("Purchases (adjusted by stock)", 80000, 0, "purchases", "purchases"),
        ("Wages", 12000, 0, "direct_expense", "wages"),
        ("Carriage", 3000, 0, "direct_expense", "carriage"),
        ("Rent", 9000, 0, "expense", "rent"),
        ("Salaries", 18000, 0, "expense", "salaries"),
        ("Bad debts", 600, 0, "bad_debts", "bad_debts"),
        ("Sundry Debtors", 24000, 0, "debtor", "debtors"),
        ("Stock (31-3-2025)", 16000, 0, "stock", "stock"),
        ("Bank", 14500, 0, "cash_bank", "bank"),
        ("Furniture", 30000, 0, "fixed_asset", "furniture"),
        ("Machinery", 40000, 0, "fixed_asset", "machinery"),
        ("Insurance", 2500, 0, "expense", "insurance"),
        ("Sales", 0, 180000, "sales", "sales"),
        ("Creditors", 0, 18000, "current_liability", "creditors"),
        ("Bad debts Reserve", 0, 1000, "reserve_bad_debts", "reserve_bad_debts"),
        ("Capital", 0, 50600, "capital", "capital"),
    ]),
    "adjustments": [
        {"type": "outstanding_expense", "target": "rent", "amount": 1000, "label": "Outstanding Rent"},
        {"type": "prepaid_expense", "target": "insurance", "amount": 500, "label": "Prepaid Insurance"},
        {"type": "depreciation", "target": "furniture", "rate": 10, "months": 12},
        {"type": "depreciation", "target": "machinery", "rate": 10, "months": 12},
        {"type": "provision_for_doubtful_debts", "rate": 5},
        {"type": "goods_for_personal_use", "amount": 2000},
    ],
})

# ---------------------------------------------------------------------------
# PS06 - Gomti Sweets (easy)
# ---------------------------------------------------------------------------
PROBLEMS.append({
    "id": "PS06",
    "title": "Gomti Sweets — Depreciation & Drawings",
    "business": "Gomti Sweets",
    "proprietor": "Gomti Devi",
    "period_end": "31 March 2025",
    "currency": "INR",
    "difficulty": "Easy",
    "topic": "Depreciation & Drawings",
    "source": "Practice Set 06 · Work Portfolio original",
    "concepts": ["Trial Balance", "Outstanding Expenses", "Prepaid Expenses", "Depreciation",
                 "Goods Drawings"],
    "scenario": "Gomti Sweets is a sole proprietorship run by Gomti Devi. From the trial balance "
                "given below for the year ended 31st March, 2025, prepare the final accounts after "
                "making the necessary adjustments.",
    "adjustment_text": [
        "Outstanding Wages ₹600.",
        "Prepaid Insurance ₹300.",
        "Depreciate Furniture @ 10% p.a. and Equipment @ 20% p.a.",
        "Goods worth ₹1,500 were taken by Gomti Devi for personal use.",
    ],
    "trial_balance": tb([
        ("Purchases (adjusted by stock)", 70000, 0, "purchases", "purchases"),
        ("Wages", 9000, 0, "direct_expense", "wages"),
        ("Carriage", 1500, 0, "direct_expense", "carriage"),
        ("Rent", 12000, 0, "expense", "rent"),
        ("Salaries", 16000, 0, "expense", "salaries"),
        ("Sundry Debtors", 15000, 0, "debtor", "debtors"),
        ("Stock (31-3-2025)", 12000, 0, "stock", "stock"),
        ("Bank", 9500, 0, "cash_bank", "bank"),
        ("Furniture", 28000, 0, "fixed_asset", "furniture"),
        ("Equipment", 20000, 0, "fixed_asset", "equipment"),
        ("Insurance", 1500, 0, "expense", "insurance"),
        ("Sales", 0, 135000, "sales", "sales"),
        ("Creditors", 0, 15000, "current_liability", "creditors"),
        ("Capital", 0, 44500, "capital", "capital"),
    ]),
    "adjustments": [
        {"type": "outstanding_expense", "target": "wages", "amount": 600, "label": "Outstanding Wages"},
        {"type": "prepaid_expense", "target": "insurance", "amount": 300, "label": "Prepaid Insurance"},
        {"type": "depreciation", "target": "furniture", "rate": 10, "months": 12},
        {"type": "depreciation", "target": "equipment", "rate": 20, "months": 12},
        {"type": "goods_for_personal_use", "amount": 1500},
    ],
})

# ---------------------------------------------------------------------------
# PS02 - Meera Boutique (medium)
# ---------------------------------------------------------------------------
PROBLEMS.append({
    "id": "PS02",
    "title": "Meera Boutique — Mid-year Equipment Purchase",
    "business": "Meera Boutique",
    "proprietor": "Meera Nair",
    "period_end": "31 March 2025",
    "currency": "INR",
    "difficulty": "Easy",
    "topic": "Fixed Assets & Commission",
    "source": "Practice Set 02 · Work Portfolio original",
    "concepts": ["Trial Balance", "Outstanding Expenses", "Prepaid Expenses", "Credit Purchase",
                 "Depreciation", "Provision for Doubtful Debts", "Goods Drawings",
                 "Manager's Commission"],
    "scenario": "Meera Boutique was started by Meera Nair three years ago. The trial balance given "
                "below was prepared as on 31st March, 2025. Prepare the Trading and Profit & Loss "
                "Account for the year ended 31st March, 2025 and the Balance Sheet as at that date, "
                "taking into account the adjustments.",
    "adjustment_text": [
        "Outstanding expenses: Rent ₹1,500; Salaries ₹2,500.",
        "Prepaid Insurance ₹800.",
        "Equipment worth ₹12,000 was purchased on credit on 1-10-2024; no entry has been made.",
        "Depreciate Furniture and Equipment @ 10% p.a.",
        "Maintain the Reserve for Doubtful Debts at 5% on Debtors.",
        "Goods worth ₹3,000 were taken by Meera for personal use.",
        "Provide for Manager's commission at 5% on net profit after charging such commission.",
    ],
    "trial_balance": tb([
        ("Purchases (adjusted by stock)", 120000, 0, "purchases", "purchases"),
        ("Wages", 18000, 0, "direct_expense", "wages"),
        ("Carriage Inward", 4000, 0, "direct_expense", "carriage"),
        ("Rent", 12000, 0, "expense", "rent"),
        ("Salaries", 24000, 0, "expense", "salaries"),
        ("Advertisement", 3000, 0, "expense", "advertisement"),
        ("Bad debts", 1500, 0, "bad_debts", "bad_debts"),
        ("Sundry Debtors", 40000, 0, "debtor", "debtors"),
        ("Stock (31-3-2025)", 22000, 0, "stock", "stock"),
        ("Bank", 18500, 0, "cash_bank", "bank"),
        ("Furniture", 25000, 0, "fixed_asset", "furniture"),
        ("Equipment", 60000, 0, "fixed_asset", "equipment"),
        ("Insurance", 4000, 0, "expense", "insurance"),
        ("Sales", 0, 270000, "sales", "sales"),
        ("Creditors", 0, 30000, "current_liability", "creditors"),
        ("Bad debts Reserve", 0, 2000, "reserve_bad_debts", "reserve_bad_debts"),
        ("Capital", 0, 50000, "capital", "capital"),
    ]),
    "adjustments": [
        {"type": "outstanding_expense", "target": "rent", "amount": 1500, "label": "Outstanding Rent"},
        {"type": "outstanding_expense", "target": "salaries", "amount": 2500, "label": "Outstanding Salaries"},
        {"type": "prepaid_expense", "target": "insurance", "amount": 800, "label": "Prepaid Insurance"},
        {"type": "credit_purchase", "target": "equipment", "liability": "creditors", "amount": 12000,
         "rate": 10, "months": 6, "label": "Purchased on 1.10.2024"},
        {"type": "depreciation", "target": "equipment", "rate": 10, "months": 12},
        {"type": "depreciation", "target": "furniture", "rate": 10, "months": 12},
        {"type": "provision_for_doubtful_debts", "rate": 5},
        {"type": "goods_for_personal_use", "amount": 3000},
        {"type": "manager_commission", "rate": 5},
    ],
})

# ---------------------------------------------------------------------------
# PS03 - Kiran Hardware (medium)
# ---------------------------------------------------------------------------
PROBLEMS.append({
    "id": "PS03",
    "title": "Kiran Hardware — Provisions & Accruals",
    "business": "Kiran Hardware",
    "proprietor": "Kiran Patel",
    "period_end": "31 March 2025",
    "currency": "INR",
    "difficulty": "Easy",
    "topic": "Provisions & Accruals",
    "source": "Practice Set 03 · Work Portfolio original",
    "concepts": ["Trial Balance", "Outstanding Expenses", "Prepaid Expenses", "Depreciation",
                 "Provision for Doubtful Debts", "Goods Drawings"],
    "scenario": "The books of Kiran Hardware, owned by Kiran Patel, showed the following balances "
                "as on 31st March, 2025. Prepare the final accounts for the year ended 31st March, "
                "2025 after incorporating the adjustments given below.",
    "adjustment_text": [
        "Outstanding expenses: Rent ₹1,000; Factory Power ₹500.",
        "Prepaid Insurance ₹500.",
        "Depreciate Delivery Van @ 15% p.a.",
        "Maintain the Reserve for Doubtful Debts at 4% on Debtors.",
        "Goods worth ₹1,800 were taken by Kiran for personal use.",
    ],
    "trial_balance": tb([
        ("Purchases (adjusted by stock)", 95000, 0, "purchases", "purchases"),
        ("Wages", 15000, 0, "direct_expense", "wages"),
        ("Factory Power", 5000, 0, "direct_expense", "factory_power"),
        ("Carriage", 2500, 0, "direct_expense", "carriage"),
        ("Rent", 10000, 0, "expense", "rent"),
        ("Salaries", 20000, 0, "expense", "salaries"),
        ("Bad debts", 1200, 0, "bad_debts", "bad_debts"),
        ("Advertisement", 2800, 0, "expense", "advertisement"),
        ("Sundry Debtors", 30000, 0, "debtor", "debtors"),
        ("Stock (31-3-2025)", 18000, 0, "stock", "stock"),
        ("Bank", 12000, 0, "cash_bank", "bank"),
        ("Delivery Van", 45000, 0, "fixed_asset", "delivery_van"),
        ("Insurance", 3000, 0, "expense", "insurance"),
        ("Sales", 0, 200000, "sales", "sales"),
        ("Creditors", 0, 22000, "current_liability", "creditors"),
        ("Bad debts Reserve", 0, 2500, "reserve_bad_debts", "reserve_bad_debts"),
        ("Capital", 0, 35000, "capital", "capital"),
    ]),
    "adjustments": [
        {"type": "outstanding_expense", "target": "rent", "amount": 1000, "label": "Outstanding Rent"},
        {"type": "outstanding_expense", "target": "factory_power", "amount": 500, "label": "Outstanding Factory Power"},
        {"type": "prepaid_expense", "target": "insurance", "amount": 500, "label": "Prepaid Insurance"},
        {"type": "depreciation", "target": "delivery_van", "rate": 15, "months": 12},
        {"type": "provision_for_doubtful_debts", "rate": 4},
        {"type": "goods_for_personal_use", "amount": 1800},
    ],
})

# ---------------------------------------------------------------------------
# PS04 - Neelam Stationers (medium) - closing stock + accrued income
# ---------------------------------------------------------------------------
PROBLEMS.append({
    "id": "PS04",
    "title": "Neelam Stationers — Closing Stock & Accrued Income",
    "business": "Neelam Stationers",
    "proprietor": "Neelam Joshi",
    "period_end": "31 March 2026",
    "currency": "INR",
    "difficulty": "Easy",
    "topic": "Stock & Accrued Income",
    "source": "Practice Set 04 · Work Portfolio original",
    "concepts": ["Trial Balance", "Closing Stock", "Outstanding Expenses", "Prepaid Expenses",
                 "Depreciation", "Accrued Income", "Goods Drawings"],
    "scenario": "Neelam Stationers is owned by Neelam Joshi. The following trial balance was taken "
                "from the books on 31st March, 2026. Closing stock had not yet been recorded. "
                "Prepare the Trading and Profit & Loss Account for the year ended 31st March, 2026 "
                "and the Balance Sheet as at that date.",
    "adjustment_text": [
        "Closing stock on 31st March, 2026 was ₹14,000 (not included in the trial balance).",
        "Outstanding Rent ₹1,000.",
        "Prepaid Insurance ₹400.",
        "Depreciate Furniture @ 10% p.a.",
        "Accrued interest on investments ₹1,200.",
        "Goods worth ₹1,000 were taken by Neelam for personal use.",
    ],
    "trial_balance": tb([
        ("Purchases", 60000, 0, "purchases", "purchases"),
        ("Wages", 8000, 0, "direct_expense", "wages"),
        ("Carriage Inward", 2000, 0, "direct_expense", "carriage"),
        ("Rent", 9000, 0, "expense", "rent"),
        ("Salaries", 14000, 0, "expense", "salaries"),
        ("Printing & Stationery", 1500, 0, "expense", "printing"),
        ("Sundry Debtors", 20000, 0, "debtor", "debtors"),
        ("Bank", 22000, 0, "cash_bank", "bank"),
        ("Furniture", 35000, 0, "fixed_asset", "furniture"),
        ("Investments", 10000, 0, "investment", "investments"),
        ("Insurance", 2000, 0, "expense", "insurance"),
        ("Sales", 0, 130000, "sales", "sales"),
        ("Creditors", 0, 16000, "current_liability", "creditors"),
        ("Interest on Investments", 0, 1500, "other_income", "interest_on_investments"),
        ("Capital", 0, 36000, "capital", "capital"),
    ]),
    "adjustments": [
        {"type": "closing_stock", "amount": 14000},
        {"type": "outstanding_expense", "target": "rent", "amount": 1000, "label": "Outstanding Rent"},
        {"type": "prepaid_expense", "target": "insurance", "amount": 400, "label": "Prepaid Insurance"},
        {"type": "depreciation", "target": "furniture", "rate": 10, "months": 12},
        {"type": "accrued_income", "target": "interest_on_investments", "amount": 1200,
         "label": "Accrued Interest on Investments"},
        {"type": "goods_for_personal_use", "amount": 1000},
    ],
})

# ---------------------------------------------------------------------------
# PS05 - Arjun Electricals (hard)
# ---------------------------------------------------------------------------
PROBLEMS.append({
    "id": "PS05",
    "title": "Arjun Electricals — Full Adjustment Set",
    "business": "Arjun Electricals",
    "proprietor": "Arjun Verma",
    "period_end": "31 March 2026",
    "currency": "INR",
    "difficulty": "Easy",
    "topic": "Comprehensive Final Accounts",
    "source": "Practice Set 05 · Work Portfolio original",
    "concepts": ["Trial Balance", "Outstanding Expenses", "Prepaid Expenses", "Credit Purchase",
                 "Depreciation", "Provision for Doubtful Debts", "Goods Drawings",
                 "Manager's Commission"],
    "scenario": "Arjun Electricals, a sole proprietorship of Arjun Verma, expanded its machinery "
                "during the year. The trial balance as on 31st March, 2026 does not record the "
                "expansion or the year-end adjustments. Prepare the final accounts for the year "
                "ended 31st March, 2026.",
    "adjustment_text": [
        "Outstanding expenses: Rent ₹2,000; Salaries ₹3,000.",
        "Prepaid Insurance ₹1,000.",
        "Machinery worth ₹20,000 was purchased on credit on 1-10-2025; no entry has been made.",
        "Depreciate Furniture and Machinery @ 10% p.a.",
        "Maintain the Reserve for Doubtful Debts at 5% on Debtors.",
        "Goods worth ₹4,000 were taken by Arjun for personal use.",
        "Provide for Manager's commission at 10% on net profit after charging such commission.",
    ],
    "trial_balance": tb([
        ("Purchases (adjusted by stock)", 150000, 0, "purchases", "purchases"),
        ("Wages", 22000, 0, "direct_expense", "wages"),
        ("Factory Expenses", 9000, 0, "direct_expense", "factory_expenses"),
        ("Carriage", 4000, 0, "direct_expense", "carriage"),
        ("Rent", 15000, 0, "expense", "rent"),
        ("Salaries", 30000, 0, "expense", "salaries"),
        ("Bad debts", 2000, 0, "bad_debts", "bad_debts"),
        ("Advertisement", 5000, 0, "expense", "advertisement"),
        ("Sundry Debtors", 50000, 0, "debtor", "debtors"),
        ("Stock (31-3-2026)", 28000, 0, "stock", "stock"),
        ("Bank", 26000, 0, "cash_bank", "bank"),
        ("Furniture", 40000, 0, "fixed_asset", "furniture"),
        ("Machinery", 80000, 0, "fixed_asset", "machinery"),
        ("Insurance", 5000, 0, "expense", "insurance"),
        ("Sales", 0, 360000, "sales", "sales"),
        ("Creditors", 0, 40000, "current_liability", "creditors"),
        ("Bad debts Reserve", 0, 3000, "reserve_bad_debts", "reserve_bad_debts"),
        ("Capital", 0, 63000, "capital", "capital"),
    ]),
    "adjustments": [
        {"type": "outstanding_expense", "target": "rent", "amount": 2000, "label": "Outstanding Rent"},
        {"type": "outstanding_expense", "target": "salaries", "amount": 3000, "label": "Outstanding Salaries"},
        {"type": "prepaid_expense", "target": "insurance", "amount": 1000, "label": "Prepaid Insurance"},
        {"type": "credit_purchase", "target": "machinery", "liability": "creditors", "amount": 20000,
         "rate": 10, "months": 6, "label": "Purchased on 1.10.2025"},
        {"type": "depreciation", "target": "machinery", "rate": 10, "months": 12},
        {"type": "depreciation", "target": "furniture", "rate": 10, "months": 12},
        {"type": "provision_for_doubtful_debts", "rate": 5},
        {"type": "goods_for_personal_use", "amount": 4000},
        {"type": "manager_commission", "rate": 10},
    ],
})


def main() -> None:
    # Keep the textbook illustration first, then easy -> medium -> hard.
    order = {"IL12": 0, "PS01": 1, "PS06": 2, "PS02": 3, "PS03": 4, "PS04": 5, "PS05": 6}
    problems = sorted(PROBLEMS, key=lambda p: order.get(p["id"], 99))
    rows = []
    for p in problems:
        sol = calculate(p["trial_balance"], p["adjustments"], proprietor=p["proprietor"])
        s = sol["summary"]
        rows.append({
            "id": p["id"], "title": p["title"], "business": p["business"],
            "proprietor": p["proprietor"], "period_end": p["period_end"],
            "currency": p["currency"], "difficulty": p["difficulty"], "topic": p["topic"],
            "source": p["source"], "concepts": "|".join(p["concepts"]),
            "scenario": p["scenario"], "adjustment_text": "||".join(p["adjustment_text"]),
            "trial_balance_json": json.dumps(p["trial_balance"], ensure_ascii=False, separators=(",", ":")),
            "adjustments_json": json.dumps(p["adjustments"], ensure_ascii=False, separators=(",", ":")),
            "answers_json": json.dumps(sol, ensure_ascii=False, separators=(",", ":")),
            "total_debit": s["total_debit"], "gross_profit": s["gross_profit"],
            "net_profit": s["net_profit"], "balance_sheet_total": s["balance_sheet_total"],
        })
        print(f"{p['id']:5s} TB {s['total_debit']:>10,.0f}  GP {s['gross_profit']:>10,.0f}  "
              f"NP {s['net_profit']:>10,.0f}  BS {s['balance_sheet_total']:>10,.0f}")
    out = ROOT / "data" / "accounting_dataset.csv"
    out.parent.mkdir(exist_ok=True)
    with out.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=COLS)
        writer.writeheader()
        writer.writerows(rows)
    print(f"Wrote {len(rows)} problems -> {out}")


if __name__ == "__main__":
    main()
