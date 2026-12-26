"""Fakru Uddin Papon portfolio — PAPON LedgerWorks accounting engine (Python reference implementation).

Turns a trial balance plus structured year-end adjustments into a Trading and
Profit & Loss Account and a Balance Sheet. No third-party dependencies.

Conventions
-----------
* Purchases are net of stock (as in the source illustration). A ``stock`` row
  is a closing-stock asset; alternatively add a ``closing_stock`` adjustment.
* Opening prepaid / outstanding items are special trial-balance rows that share
  a ``role`` with the expense they belong to.
* Amounts are rounded to 2 decimals; manager's commission is rounded to the
  nearest whole currency unit, matching the textbook illustration.
"""
from __future__ import annotations

import math
import re
from typing import Any

GROUP_LABELS = {
    "purchases": "Purchases",
    "sales": "Sales",
    "direct_expense": "Direct expense (Trading A/c)",
    "direct_income": "Direct income (Trading A/c)",
    "expense": "Indirect expense (P&L)",
    "other_income": "Other income (P&L)",
    "bad_debts": "Bad debts (P&L)",
    "reserve_bad_debts": "Reserve for doubtful debts (credit)",
    "fixed_asset": "Fixed asset",
    "investment": "Investment",
    "debtor": "Sundry debtors",
    "stock": "Stock (closing stock asset)",
    "cash_bank": "Cash / bank",
    "current_asset": "Other current asset",
    "current_liability": "Current liability",
    "capital": "Capital",
    "opening_prepaid_expense": "Opening prepaid expense (add to expense)",
    "opening_outstanding_expense": "Opening outstanding expense (less from expense)",
}

DEBIT_GROUPS = {
    "purchases", "direct_expense", "expense", "bad_debts", "fixed_asset",
    "investment", "debtor", "stock", "cash_bank", "current_asset",
    "opening_prepaid_expense",
}
CREDIT_GROUPS = {
    "sales", "direct_income", "other_income", "reserve_bad_debts",
    "current_liability", "capital", "opening_outstanding_expense",
}
OPENING_GROUPS = {"opening_prepaid_expense", "opening_outstanding_expense"}

ADJUSTMENT_TYPES = [
    "outstanding_expense", "prepaid_expense", "depreciation", "credit_purchase",
    "goods_for_personal_use", "provision_for_doubtful_debts", "manager_commission",
    "closing_stock", "accrued_income",
]
ADJUSTMENT_LABELS = {
    "outstanding_expense": "Outstanding expense",
    "prepaid_expense": "Prepaid expense",
    "depreciation": "Depreciation",
    "credit_purchase": "Credit purchase of fixed asset",
    "goods_for_personal_use": "Goods taken for personal use",
    "provision_for_doubtful_debts": "Provision for doubtful debts",
    "manager_commission": "Manager's commission",
    "closing_stock": "Closing stock (not in trial balance)",
    "accrued_income": "Accrued income",
}


class EngineError(ValueError):
    """Raised when inputs are invalid or final accounts do not balance."""


# ---------------------------------------------------------------------------
# Small numeric / formatting helpers (mirrored in assets/engine.js)
# ---------------------------------------------------------------------------
def r2(value: float) -> float:
    """Round half-up to 2 decimal places, avoiding binary representation drift."""
    value = float(value)
    return math.copysign(math.floor(abs(value) * 100 + 0.5 + 1e-9) / 100, value)


def r0(value: float) -> float:
    """Round half-up to a whole unit (used for manager's commission)."""
    value = float(value)
    return math.copysign(math.floor(abs(value) + 0.5 + 1e-9), value)


def num(value: Any, label: str = "amount") -> float:
    if value is None or value == "":
        return 0.0
    if isinstance(value, bool):
        raise EngineError(f"{label} must be a number.")
    if isinstance(value, (int, float)):
        out = float(value)
    else:
        text = str(value).replace(",", "").replace("₹", "").strip()
        try:
            out = float(text)
        except ValueError as exc:
            raise EngineError(f"{label} must be a number (got {value!r}).") from exc
    if not math.isfinite(out):
        raise EngineError(f"{label} must be a finite number.")
    return out


def inr(value: float) -> str:
    """Format a number with Indian digit grouping, e.g. 108200 -> 1,08,200."""
    value = r2(value)
    sign = "-" if value < 0 else ""
    value = abs(value)
    whole = int(math.floor(value + 1e-9))
    frac = int(round((value - whole) * 100))
    if frac == 100:
        whole, frac = whole + 1, 0
    digits = str(whole)
    if len(digits) > 3:
        last3, rest = digits[-3:], digits[:-3]
        groups = []
        while rest:
            groups.insert(0, rest[-2:])
            rest = rest[:-2]
        digits = ",".join(groups + [last3])
    if frac:
        digits += "." + f"{frac:02d}".rstrip("0")
    return sign + digits


def slug(text: str) -> str:
    return re.sub(r"_+", "_", re.sub(r"[^a-z0-9]+", "_", str(text).lower())).strip("_")


def entry_key(entry: dict) -> str:
    role = str(entry.get("role") or "").strip()
    return role or slug(entry.get("account", ""))


def _line(label: str, amount: float, net: float | None = None, subs: list | None = None,
          hint: str = "", category: str = "") -> dict:
    subs = subs or []
    if net is None:
        net = amount if not subs else r2(amount + sum(s["amount"] for s in subs))
    out = {
        "label": label,
        "amount": r2(amount),
        "sub_lines": [
            {"label": s["label"], "amount": r2(s["amount"])} for s in subs
        ],
        "net": r2(net),
        "hint": hint,
    }
    if category:
        out["category"] = category
    return out


def _sub(label: str, amount: float) -> dict:
    return {"label": label, "amount": r2(amount)}


# ---------------------------------------------------------------------------
# Input preparation & validation
# ---------------------------------------------------------------------------
def prepare(tb: list[dict], adjustments: list[dict]) -> tuple[list[dict], list[dict]]:
    """Validate raw inputs and return normalised copies."""
    if not isinstance(tb, list) or not tb:
        raise EngineError("Add at least one trial balance row.")
    if adjustments is None:
        adjustments = []
    if not isinstance(adjustments, list):
        raise EngineError("Adjustments must be a list.")

    entries: list[dict] = []
    for i, raw in enumerate(tb, start=1):
        if not isinstance(raw, dict):
            raise EngineError(f"Trial balance row {i} is not an object.")
        account = str(raw.get("account", "")).strip()
        if not account:
            raise EngineError(f"Trial balance row {i} needs an account name.")
        group = str(raw.get("group", "")).strip()
        if group not in GROUP_LABELS:
            raise EngineError(
                f"Unknown group for '{account}'. Choose a group from the calculator list."
            )
        debit = r2(num(raw.get("debit"), f"Debit for '{account}'"))
        credit = r2(num(raw.get("credit"), f"Credit for '{account}'"))
        if debit < 0 or credit < 0:
            raise EngineError(f"Debit and credit for '{account}' cannot be negative.")
        if debit > 0 and credit > 0:
            raise EngineError(f"Enter either a debit or a credit for '{account}', not both.")
        if debit == 0 and credit == 0:
            raise EngineError(f"Enter a debit or credit amount for '{account}'.")
        if group in DEBIT_GROUPS and debit <= 0:
            raise EngineError(
                f"'{account}' is in the '{GROUP_LABELS[group]}' group, which only accepts a Debit balance. "
                "If it is an expense or asset, enter the amount in Debit. "
                f"If it is an income account, change the group to {GROUP_LABELS['other_income']}, "
                f"{GROUP_LABELS['direct_income']} or {GROUP_LABELS['sales']} and keep it in Credit."
            )
        if group in CREDIT_GROUPS and credit <= 0:
            raise EngineError(
                f"'{account}' is in the '{GROUP_LABELS[group]}' group, which only accepts a Credit balance. "
                "If it is income or capital, enter the amount in Credit. "
                f"If it is an expense or asset, change the group to {GROUP_LABELS['expense']}, "
                f"{GROUP_LABELS['purchases']}, {GROUP_LABELS['fixed_asset']} or {GROUP_LABELS['cash_bank']} and keep it in Debit."
            )
        role = str(raw.get("role") or "").strip()
        entry = {"account": account, "debit": debit, "credit": credit,
                 "group": group, "role": role}
        entry["key"] = entry_key(entry)
        entries.append(entry)

    total_dr = r2(sum(e["debit"] for e in entries))
    total_cr = r2(sum(e["credit"] for e in entries))
    if abs(total_dr - total_cr) > 0.005:
        raise EngineError(
            f"Trial balance is out of balance: debits ₹{inr(total_dr)} vs credits "
            f"₹{inr(total_cr)} (difference ₹{inr(abs(total_dr - total_cr))})."
        )

    targets: dict[str, dict] = {}
    for e in entries:
        if e["group"] in OPENING_GROUPS:
            continue
        if e["key"] in targets:
            raise EngineError(
                f"Duplicate account key '{e['key']}'. Give one of the accounts a distinct role."
            )
        targets[e["key"]] = e

    for e in entries:
        if e["group"] not in OPENING_GROUPS:
            continue
        target = targets.get(e["key"])
        if target is None or target["group"] not in {"direct_expense", "expense"}:
            raise EngineError(
                f"'{e['account']}' ({GROUP_LABELS[e['group']]}) must share its role with an "
                "expense account (direct or indirect)."
            )

    norm_adj: list[dict] = []
    seen_commission = False
    seen_provision = False
    for i, raw in enumerate(adjustments, start=1):
        if not isinstance(raw, dict):
            raise EngineError(f"Adjustment {i} is not an object.")
        typ = str(raw.get("type", "")).strip()
        if typ not in ADJUSTMENT_TYPES:
            raise EngineError(f"Unknown adjustment type for adjustment {i}.")
        adj = dict(raw)
        adj["type"] = typ
        adj["label"] = str(raw.get("label") or "").strip()
        label = f"Adjustment {i} ({ADJUSTMENT_LABELS[typ]})"

        if typ in {"outstanding_expense", "prepaid_expense"}:
            target = targets.get(str(raw.get("target") or ""))
            if target is None or target["group"] not in {"direct_expense", "expense"}:
                raise EngineError(
                    f"{label}: choose an expense account from the trial balance "
                    f"(its Group must be {GROUP_LABELS['direct_expense']} or {GROUP_LABELS['expense']})."
                )
            adj["amount"] = r2(num(raw.get("amount"), f"{label} amount"))
            if adj["amount"] <= 0:
                raise EngineError(f"{label}: amount must be greater than zero.")
            adj["target"] = target["key"]

        elif typ == "depreciation":
            target = targets.get(str(raw.get("target") or ""))
            if target is None or target["group"] != "fixed_asset":
                raise EngineError(f"{label}: choose a fixed asset account (its Group must be {GROUP_LABELS['fixed_asset']}).")
            adj["rate"] = num(raw.get("rate"), f"{label} rate")
            adj["months"] = num(raw.get("months", 12), f"{label} months")
            if adj["rate"] <= 0 or adj["rate"] > 100:
                raise EngineError(f"{label}: rate must be between 0 and 100.")
            if adj["months"] <= 0 or adj["months"] > 12:
                raise EngineError(f"{label}: months must be between 0 and 12.")
            adj["target"] = target["key"]

        elif typ == "credit_purchase":
            target = targets.get(str(raw.get("target") or ""))
            if target is None or target["group"] != "fixed_asset":
                raise EngineError(f"{label}: choose a fixed asset account (its Group must be {GROUP_LABELS['fixed_asset']}).")
            liability = targets.get(str(raw.get("liability") or ""))
            if liability is None or liability["group"] != "current_liability":
                raise EngineError(f"{label}: choose a creditor / current liability account (its Group must be {GROUP_LABELS['current_liability']}).")
            adj["amount"] = r2(num(raw.get("amount"), f"{label} amount"))
            if adj["amount"] <= 0:
                raise EngineError(f"{label}: purchase amount must be greater than zero.")
            adj["rate"] = num(raw.get("rate", 0), f"{label} depreciation rate")
            adj["months"] = num(raw.get("months", 12), f"{label} months")
            if adj["rate"] < 0 or adj["rate"] > 100:
                raise EngineError(f"{label}: depreciation rate must be between 0 and 100.")
            if adj["months"] <= 0 or adj["months"] > 12:
                raise EngineError(f"{label}: months must be between 0 and 12.")
            adj["target"] = target["key"]
            adj["liability"] = liability["key"]

        elif typ == "goods_for_personal_use":
            adj["amount"] = r2(num(raw.get("amount"), f"{label} amount"))
            if adj["amount"] <= 0:
                raise EngineError(f"{label}: amount must be greater than zero.")

        elif typ == "provision_for_doubtful_debts":
            if seen_provision:
                raise EngineError("Use a single provision-for-doubtful-debts adjustment.")
            seen_provision = True
            adj["rate"] = num(raw.get("rate"), f"{label} rate")
            if adj["rate"] < 0 or adj["rate"] > 100:
                raise EngineError(f"{label}: rate must be between 0 and 100.")
            if not any(e["group"] == "debtor" for e in entries):
                raise EngineError(f"{label}: add a Sundry Debtors account first (its Group must be {GROUP_LABELS['debtor']}).")

        elif typ == "manager_commission":
            if seen_commission:
                raise EngineError("Use a single manager's commission adjustment.")
            seen_commission = True
            adj["rate"] = num(raw.get("rate"), f"{label} rate")
            if adj["rate"] <= 0 or adj["rate"] > 100:
                raise EngineError(f"{label}: rate must be between 0 and 100.")

        elif typ == "closing_stock":
            adj["amount"] = r2(num(raw.get("amount"), f"{label} amount"))
            if adj["amount"] <= 0:
                raise EngineError(f"{label}: amount must be greater than zero.")
            if any(e["group"] == "stock" for e in entries):
                raise EngineError(
                    f"{label}: stock is already in the trial balance; remove one of the two."
                )

        elif typ == "accrued_income":
            target = targets.get(str(raw.get("target") or ""))
            if target is None or target["group"] != "other_income":
                raise EngineError(f"{label}: choose an other-income account (its Group must be {GROUP_LABELS['other_income']}).")
            adj["amount"] = r2(num(raw.get("amount"), f"{label} amount"))
            if adj["amount"] <= 0:
                raise EngineError(f"{label}: amount must be greater than zero.")
            adj["target"] = target["key"]

        norm_adj.append(adj)

    return entries, norm_adj


def fnum(value: float) -> str:
    """Compact number for labels: 10.0 -> '10', 7.5 -> '7.5'."""
    value = r2(value)
    return str(int(value)) if value == int(value) else str(value).rstrip("0").rstrip(".")


def calculate(tb: list[dict], adjustments: list[dict] | None = None,
              proprietor: str = "") -> dict:
    """Compute the complete final accounts for one problem.

    Returns a JSON-serialisable dict with ``trading``, ``profitAndLoss``,
    ``balanceSheet``, ``summary`` and ``workingNotes``.
    """
    entries, adjs = prepare(tb, adjustments or [])
    targets = {e["key"]: e for e in entries if e["group"] not in OPENING_GROUPS}
    by_type = lambda typ: [a for a in adjs if a["type"] == typ]
    out_adjs = by_type("outstanding_expense")
    pre_adjs = by_type("prepaid_expense")
    dep_adjs = by_type("depreciation")
    cp_adjs = by_type("credit_purchase")
    draw_adjs = by_type("goods_for_personal_use")
    rdd_adjs = by_type("provision_for_doubtful_debts")
    comm_adjs = by_type("manager_commission")
    cs_adjs = by_type("closing_stock")
    accr_adjs = by_type("accrued_income")
    drawings = r2(sum(a["amount"] for a in draw_adjs))

    # -- expense lines (direct -> Trading, indirect -> P&L) -----------------
    def expense_line(e: dict) -> dict:
        acc, key = e["account"], e["key"]
        base = r2(e["debit"] - e["credit"])
        adds, deds = [], []
        for o in entries:
            if o["group"] == "opening_prepaid_expense" and o["key"] == key:
                adds.append(_sub("Add: " + o["account"], o["debit"]))
        for a in out_adjs:
            if a["target"] == key:
                adds.append(_sub("Add: " + (a["label"] or "Outstanding " + acc), a["amount"]))
        for a in pre_adjs:
            if a["target"] == key:
                deds.append(_sub("Less: " + (a["label"] or "Prepaid " + acc), -a["amount"]))
        for o in entries:
            if o["group"] == "opening_outstanding_expense" and o["key"] == key:
                deds.append(_sub("Less: " + o["account"], -o["credit"]))
        subs = adds + deds
        net = r2(base + sum(s["amount"] for s in subs))
        if net < -0.005:
            raise EngineError(
                f"'{acc}' becomes negative after adjustments (₹{inr(net)}). "
                "Check the adjustment amounts."
            )
        return _line("To " + acc, base, net, subs)

    purchases = [e for e in entries if e["group"] == "purchases"]
    total_purchases = r2(sum(e["debit"] - e["credit"] for e in purchases))
    if drawings > total_purchases + 0.005:
        raise EngineError("Goods taken for personal use cannot exceed total purchases.")
    remaining = drawings
    trading_dr: list[dict] = []
    for e in purchases:
        base = r2(e["debit"] - e["credit"])
        subs = []
        alloc = r2(min(remaining, base))
        if alloc > 0:
            subs.append(_sub("Less: Goods taken for personal use", -alloc))
            remaining = r2(remaining - alloc)
        trading_dr.append(_line("To " + e["account"], base, r2(base - alloc), subs))
    for e in entries:
        if e["group"] == "direct_expense":
            trading_dr.append(expense_line(e))

    trading_cr: list[dict] = []
    for e in entries:
        if e["group"] == "sales":
            trading_cr.append(_line("By " + e["account"], r2(e["credit"] - e["debit"])))
    for e in entries:
        if e["group"] == "direct_income":
            trading_cr.append(_line("By " + e["account"], r2(e["credit"] - e["debit"])))
    closing_stock_asset: dict | None = None
    if cs_adjs:
        cs = cs_adjs[0]
        trading_cr.append(_line("By Closing Stock", cs["amount"]))
        closing_stock_asset = _line("Closing Stock", cs["amount"], category="current_asset")

    dr_pre = r2(sum(l["net"] for l in trading_dr))
    cr_pre = r2(sum(l["net"] for l in trading_cr))
    gp = r2(cr_pre - dr_pre)
    if gp >= 0:
        trading_dr.append(_line("To Gross Profit c/d", gp, category="balancing"))
    else:
        trading_cr.append(_line("By Gross Loss c/d", -gp, category="balancing"))
    trading_total = r2(max(dr_pre, cr_pre))
    trading = {
        "title": "Trading Account",
        "debit": trading_dr,
        "credit": trading_cr,
        "total_debit": trading_total,
        "total_credit": trading_total,
        "gross_profit": gp,
    }

    # -- fixed assets and depreciation --------------------------------------
    seen_dep: set[str] = set()
    for a in dep_adjs:
        if a["target"] in seen_dep:
            raise EngineError("Use one depreciation adjustment per asset.")
        seen_dep.add(a["target"])
    fixed_assets: list[dict] = []
    for e in entries:
        if e["group"] != "fixed_asset":
            continue
        key, acc = e["key"], e["account"]
        base = r2(e["debit"] - e["credit"])
        bs_subs: list[dict] = []
        comps: list[dict] = []
        for a in dep_adjs:
            if a["target"] != key:
                continue
            dep = r2(base * a["rate"] / 100 * a["months"] / 12)
            rate_s, months_s = fnum(a["rate"]), fnum(a["months"])
            hint = f"@{rate_s}% p.a. on ₹{inr(base)}" + (
                "" if a["months"] == 12 else f" for {months_s} months")
            suffix = " p.a." if a["months"] == 12 else f" for {months_s} months"
            bs_subs.append(_sub(f"Less: Depreciation @{rate_s}%{suffix}", -dep))
            comps.append({"amount": dep, "hint": hint, "months": a["months"]})
        for a in cp_adjs:
            if a["target"] != key:
                continue
            bs_subs.append(_sub("Add: " + (a["label"] or "Purchased on credit"), a["amount"]))
            if a["rate"] > 0:
                dep = r2(a["amount"] * a["rate"] / 100 * a["months"] / 12)
                rate_s, months_s = fnum(a["rate"]), fnum(a["months"])
                hint = f"@{rate_s}% p.a. on ₹{inr(a['amount'])}" + (
                    "" if a["months"] == 12 else f" for {months_s} months")
                bs_subs.append(_sub(
                    f"Less: Depreciation on addition @{rate_s}% for {months_s} months", -dep))
                comps.append({"amount": dep, "hint": hint, "months": a["months"]})
        net = r2(base + sum(s["amount"] for s in bs_subs))
        if net < -0.005:
            raise EngineError(f"'{acc}' becomes negative after depreciation; check rates and amounts.")
        line = _line(acc, base, net, bs_subs, category="fixed_asset")
        fixed_assets.append({"entry": e, "line": line, "components": comps, "net": net})

    # -- profit & loss account ----------------------------------------------
    pnl_dr: list[dict] = []
    pnl_cr: list[dict] = []
    if gp < 0:
        pnl_dr.append(_line("To Gross Loss b/d", -gp, category="balancing"))
    for e in entries:
        if e["group"] == "expense":
            pnl_dr.append(expense_line(e))
    for fa in fixed_assets:
        comps = fa["components"]
        if not comps:
            continue
        label = "To Depreciation on " + fa["entry"]["account"]
        if len(comps) == 1:
            pnl_dr.append(_line(label, comps[0]["amount"], hint=comps[0]["hint"]))
        else:
            subs = [_sub(f"Add: Depreciation on addition ({fnum(c['months'])} months)", c["amount"])
                    for c in comps[1:]]
            pnl_dr.append(_line(label, comps[0]["amount"],
                                r2(sum(c["amount"] for c in comps)), subs, hint=comps[0]["hint"]))
    if gp > 0:
        pnl_cr.append(_line("By Gross Profit b/d", gp, category="balancing"))

    accrued_assets: list[dict] = []
    accrued_by_target: dict[str, list[dict]] = {}
    for a in accr_adjs:
        t = targets[a["target"]]
        lab = a["label"] or "Accrued " + t["account"]
        accrued_by_target.setdefault(a["target"], []).append(_sub("Add: " + lab, a["amount"]))
        accrued_assets.append(_line(lab, a["amount"], category="current_asset"))
    for e in entries:
        if e["group"] != "other_income":
            continue
        base = r2(e["credit"] - e["debit"])
        subs = accrued_by_target.get(e["key"], [])
        pnl_cr.append(_line("By " + e["account"], base,
                            r2(base + sum(s["amount"] for s in subs)), subs))

    # -- provision for doubtful debts ---------------------------------------
    rdd_info: dict | None = None
    if rdd_adjs:
        a = rdd_adjs[0]
        gross_debtors = r2(sum(e["debit"] - e["credit"] for e in entries if e["group"] == "debtor"))
        old_reserve = r2(sum(e["credit"] - e["debit"] for e in entries if e["group"] == "reserve_bad_debts"))
        bad_debts = r2(sum(e["debit"] - e["credit"] for e in entries if e["group"] == "bad_debts"))
        new_prov = r2(gross_debtors * a["rate"] / 100)
        net_reserve = r2(old_reserve - bad_debts - new_prov)
        reserve_acc = next((e["account"] for e in entries if e["group"] == "reserve_bad_debts"), "Bad Debts Reserve")
        rdd_info = {"gross": gross_debtors, "oldReserve": old_reserve, "badDebts": bad_debts,
                    "newProvision": new_prov, "netReserve": net_reserve, "rate": a["rate"],
                    "netDebtors": r2(gross_debtors - new_prov)}
        if net_reserve > 0:
            subs = []
            if bad_debts:
                subs.append(_sub("Less: Bad Debts", -bad_debts))
            if new_prov:
                subs.append(_sub(f"Less: New Provision @{fnum(a['rate'])}% on ₹{inr(gross_debtors)}", -new_prov))
            pnl_cr.append(_line("By " + reserve_acc, old_reserve, net_reserve, subs))
        elif net_reserve < 0:
            subs = []
            if new_prov:
                subs.append(_sub(f"Add: New Provision @{fnum(a['rate'])}% on ₹{inr(gross_debtors)}", new_prov))
            if old_reserve:
                subs.append(_sub("Less: Old Reserve for Doubtful Debts", -old_reserve))
            pnl_dr.append(_line("To Bad Debts and Provision for Doubtful Debts",
                                bad_debts, -net_reserve, subs))
    else:
        for e in entries:
            if e["group"] == "bad_debts":
                pnl_dr.append(_line("To " + e["account"], r2(e["debit"] - e["credit"])))
            elif e["group"] == "reserve_bad_debts":
                pnl_cr.append(_line("By " + e["account"], r2(e["credit"] - e["debit"])))

    # -- manager's commission & balancing -----------------------------------
    profit_before_commission = r2(
        sum(l["net"] for l in pnl_cr) - sum(l["net"] for l in pnl_dr))
    commission = 0.0
    commission_info: dict | None = None
    if comm_adjs:
        a = comm_adjs[0]
        rate = a["rate"]
        raw = profit_before_commission * rate / (100 + rate) if profit_before_commission > 0 else 0.0
        commission = r0(raw) if raw > 0 else 0.0
        commission_info = {"rate": rate, "preProfit": profit_before_commission,
                           "exact": r2(raw), "commission": commission}
        if commission > 0:
            hint = (f"₹{inr(profit_before_commission)} × {fnum(rate)}/{fnum(100 + rate)}"
                    f" = ₹{inr(commission)} (rounded)")
            pnl_dr.append(_line("To Manager's Commission", commission, hint=hint))
    net_profit = r2(profit_before_commission - commission)
    if net_profit >= 0:
        pnl_dr.append(_line("To Net Profit (transferred to Capital A/c)", net_profit, category="balancing"))
    else:
        pnl_cr.append(_line("By Net Loss", -net_profit, category="balancing"))
    pnl_total = r2(max(sum(l["net"] for l in pnl_dr), sum(l["net"] for l in pnl_cr)))
    profit_and_loss = {
        "title": "Profit & Loss Account",
        "debit": pnl_dr,
        "credit": pnl_cr,
        "total_debit": pnl_total,
        "total_credit": pnl_total,
        "net_profit": net_profit,
        "profit_before_commission": profit_before_commission,
    }

    # -- balance sheet -------------------------------------------------------
    bs_liab: list[dict] = []
    for e in entries:
        if e["group"] != "current_liability":
            continue
        base = r2(e["credit"] - e["debit"])
        subs = [_sub("Add: " + (a["label"] or "Purchased on credit"), a["amount"])
                for a in cp_adjs if a["liability"] == e["key"]]
        bs_liab.append(_line(e["account"], base, r2(base + sum(s["amount"] for s in subs)),
                             subs, category="liability"))
    for a in out_adjs:
        t = targets[a["target"]]
        lab = a["label"] or "Outstanding " + t["account"]
        bs_liab.append(_line(lab, a["amount"], category="liability"))
    if commission > 0:
        bs_liab.append(_line("Manager's Commission", commission, category="liability"))
    for e in entries:
        if e["group"] != "capital":
            continue
        label = e["account"]
        if proprietor and label.strip().lower() == "capital":
            label = f"{proprietor} Capital"
        base = r2(e["credit"] - e["debit"])
        subs = []
        if net_profit > 0:
            subs.append(_sub("Add: Net Profit", net_profit))
        elif net_profit < 0:
            subs.append(_sub("Less: Net Loss", net_profit))
        if drawings > 0:
            subs.append(_sub("Less: Goods taken for personal use", -drawings))
        bs_liab.append(_line(label, base, r2(base + sum(s["amount"] for s in subs)),
                             subs, category="equity"))

    bs_assets: list[dict] = [fa["line"] for fa in fixed_assets]
    for e in entries:
        if e["group"] == "investment":
            bs_assets.append(_line(e["account"], r2(e["debit"] - e["credit"]), category="investment"))
    for e in entries:
        if e["group"] == "stock":
            bs_assets.append(_line(e["account"], r2(e["debit"] - e["credit"]), category="current_asset"))
    debtor_entries = [e for e in entries if e["group"] == "debtor"]
    if debtor_entries:
        gross = r2(sum(e["debit"] - e["credit"] for e in debtor_entries))
        label = debtor_entries[0]["account"] if len(debtor_entries) == 1 else "Sundry Debtors"
        subs = []
        net_debtors = gross
        if rdd_info:
            if rdd_info["newProvision"] > 0:
                subs.append(_sub(
                    f"Less: Provision for doubtful debts @{fnum(rdd_info['rate'])}%",
                    -rdd_info["newProvision"]))
            net_debtors = rdd_info["netDebtors"]
        bs_assets.append(_line(label, gross, net_debtors, subs, category="current_asset"))
    for e in entries:
        if e["group"] in {"cash_bank", "current_asset"}:
            bs_assets.append(_line(e["account"], r2(e["debit"] - e["credit"]), category="current_asset"))
    if closing_stock_asset:
        bs_assets.append(closing_stock_asset)
    for a in pre_adjs:
        t = targets[a["target"]]
        lab = a["label"] or "Prepaid " + t["account"]
        bs_assets.append(_line(lab, a["amount"], category="current_asset"))
    bs_assets.extend(accrued_assets)

    liab_total = r2(sum(l["net"] for l in bs_liab))
    asset_total = r2(sum(l["net"] for l in bs_assets))
    diff = r2(liab_total - asset_total)
    if abs(diff) > 0.005:
        raise EngineError(
            f"The calculated Balance Sheet does not balance (difference ₹{inr(abs(diff))}). "
            "Check the trial balance groups and adjustments."
        )
    balance_sheet = {
        "title": "Balance Sheet",
        "liabilities": bs_liab,
        "assets": bs_assets,
        "total_liabilities": liab_total,
        "total_assets": asset_total,
        "total": liab_total,
    }

    # -- summary metrics -----------------------------------------------------
    sales = r2(sum(e["credit"] - e["debit"] for e in entries if e["group"] == "sales"))
    current_assets = r2(sum(l["net"] for l in bs_assets if l.get("category") == "current_asset"))
    current_liabilities = r2(sum(l["net"] for l in bs_liab if l.get("category") == "liability"))
    asset_mix = {"fixed_asset": 0.0, "investment": 0.0, "current_asset": 0.0}
    for l in bs_assets:
        cat = l.get("category", "current_asset")
        asset_mix[cat] = r2(asset_mix.get(cat, 0.0) + l["net"])
    liability_mix = {"equity": 0.0, "liability": 0.0}
    for l in bs_liab:
        cat = l.get("category", "liability")
        liability_mix[cat] = r2(liability_mix.get(cat, 0.0) + l["net"])
    summary = {
        "total_debit": r2(sum(e["debit"] for e in entries)),
        "total_credit": r2(sum(e["credit"] for e in entries)),
        "sales": sales,
        "gross_profit": gp,
        "net_profit": net_profit,
        "balance_sheet_total": liab_total,
        "gross_margin": r2(gp / sales * 100) if sales else 0.0,
        "net_margin": r2(net_profit / sales * 100) if sales else 0.0,
        "current_assets": current_assets,
        "current_liabilities": current_liabilities,
        "current_ratio": r2(current_assets / current_liabilities) if current_liabilities > 0 else None,
        "profit_before_commission": profit_before_commission,
        "adjustment_count": len(adjs),
        "asset_mix": asset_mix,
        "liability_mix": liability_mix,
    }

    # -- working notes (one per structured adjustment, in input order) ------
    notes: list[dict] = []

    def note(title: str, body: str) -> None:
        notes.append({"title": title, "body": body})

    for a in adjs:
        typ = a["type"]
        if typ in {"outstanding_expense", "prepaid_expense"}:
            t = targets[a["target"]]
            lab = a["label"] or (("Outstanding " if typ == "outstanding_expense" else "Prepaid ") + t["account"])
            if typ == "outstanding_expense":
                note("Outstanding expense — " + t["account"],
                     f"₹{inr(a['amount'])} is added to {t['account']} and shown as "
                     f"“{lab}” under current liabilities.")
            else:
                note("Prepaid expense — " + t["account"],
                     f"₹{inr(a['amount'])} is deducted from {t['account']} and shown as "
                     f"“{lab}” under current assets.")
        elif typ == "credit_purchase":
            t, liab = targets[a["target"]], targets[a["liability"]]
            title = "Credit purchase — " + t["account"]
            body = (f"{(a['label'] or 'Asset acquired on credit')}: ₹{inr(a['amount'])} added to "
                    f"{t['account']} and to {liab['account']}.")
            if a["rate"] > 0:
                dep = r2(a["amount"] * a["rate"] / 100 * a["months"] / 12)
                rate_s, months_s = fnum(a["rate"]), fnum(a["months"])
                body += (f" Depreciation on the addition for {months_s} months @{rate_s}% p.a. = "
                         f"₹{inr(a['amount'])} × {rate_s}% × {months_s}/12 = ₹{inr(dep)}.")
            note(title, body)
        elif typ == "depreciation":
            t = targets[a["target"]]
            base = r2(t["debit"] - t["credit"])
            dep = r2(base * a["rate"] / 100 * a["months"] / 12)
            rate_s, months_s = fnum(a["rate"]), fnum(a["months"])
            formula = (f"₹{inr(base)} × {rate_s}%" if a["months"] == 12
                       else f"₹{inr(base)} × {rate_s}% × {months_s}/12")
            note("Depreciation — " + t["account"],
                 f"{formula} = ₹{inr(dep)}. Deducted from the asset and charged to Profit & Loss A/c.")
        elif typ == "goods_for_personal_use":
            note("Goods taken for personal use",
                 f"₹{inr(a['amount'])} is deducted from Purchases in the Trading A/c and from "
                 "Capital in the Balance Sheet (drawings).")
        elif typ == "provision_for_doubtful_debts":
            r = rdd_info
            assert r is not None
            effect = ("credited to Profit & Loss A/c as an excess reserve written back"
                      if r["netReserve"] > 0 else
                      ("debited to Profit & Loss A/c" if r["netReserve"] < 0 else "nil"))
            note("Provision for doubtful debts",
                 f"New provision = {fnum(r['rate'])}% × ₹{inr(r['gross'])} = ₹{inr(r['newProvision'])}. "
                 f"Old reserve ₹{inr(r['oldReserve'])} − bad debts ₹{inr(r['badDebts'])} − new provision "
                 f"₹{inr(r['newProvision'])} = ₹{inr(r['netReserve'])} ({effect}). Balance Sheet debtors: "
                 f"₹{inr(r['gross'])} − ₹{inr(r['newProvision'])} = ₹{inr(r['netDebtors'])}.")
        elif typ == "manager_commission":
            c = commission_info
            assert c is not None
            if c["preProfit"] <= 0:
                body = (f"Profit before commission is ₹{inr(c['preProfit'])}; no commission is payable "
                        "when there is no profit.")
            else:
                rate_s, denom_s = fnum(c["rate"]), fnum(100 + c["rate"])
                body = (f"Profit before commission and after all other expenses/incomes = "
                        f"₹{inr(c['preProfit'])}. Commission = ₹{inr(c['preProfit'])} × {rate_s}/{denom_s} "
                        f"= ₹{inr(c['exact'])} ≈ ₹{inr(c['commission'])} (rounded to the nearest rupee). "
                        f"Net profit = ₹{inr(c['preProfit'])} − ₹{inr(c['commission'])} = "
                        f"₹{inr(net_profit)}")
                body += "." if net_profit >= 0 else " (net loss)."
            note("Manager's commission", body)
        elif typ == "closing_stock":
            note("Closing stock",
                 f"Closing stock of ₹{inr(a['amount'])} is credited to the Trading A/c and shown "
                 "as a current asset (not yet recorded in the trial balance).")
        elif typ == "accrued_income":
            t = targets[a["target"]]
            lab = a["label"] or "Accrued " + t["account"]
            note("Accrued income — " + t["account"],
                 f"₹{inr(a['amount'])} is added to {t['account']} and shown as “{lab}” under current assets.")

    return {
        "trading": trading,
        "profitAndLoss": profit_and_loss,
        "balanceSheet": balance_sheet,
        "summary": summary,
        "workingNotes": notes,
    }


def summary_only(solution: dict) -> dict:
    return solution["summary"]