/* Fakru Uddin Papon portfolio — PAPON LedgerWorks browser accounting engine. Mirrors accounting_engine.py. */
(function (global) {
  "use strict";

  const GROUP_LABELS = {
    purchases: "Purchases",
    sales: "Sales",
    direct_expense: "Direct expense (Trading A/c)",
    direct_income: "Direct income (Trading A/c)",
    expense: "Indirect expense (P&L)",
    other_income: "Other income (P&L)",
    bad_debts: "Bad debts (P&L)",
    reserve_bad_debts: "Reserve for doubtful debts (credit)",
    fixed_asset: "Fixed asset",
    investment: "Investment",
    debtor: "Sundry debtors",
    stock: "Stock (closing stock asset)",
    cash_bank: "Cash / bank",
    current_asset: "Other current asset",
    current_liability: "Current liability",
    capital: "Capital",
    opening_prepaid_expense: "Opening prepaid expense (add to expense)",
    opening_outstanding_expense: "Opening outstanding expense (less from expense)",
  };
  const DEBIT_GROUPS = new Set(["purchases", "direct_expense", "expense", "bad_debts",
    "fixed_asset", "investment", "debtor", "stock", "cash_bank", "current_asset",
    "opening_prepaid_expense"]);
  const CREDIT_GROUPS = new Set(["sales", "direct_income", "other_income", "reserve_bad_debts",
    "current_liability", "capital", "opening_outstanding_expense"]);
  const OPENING_GROUPS = new Set(["opening_prepaid_expense", "opening_outstanding_expense"]);
  const ADJUSTMENT_TYPES = ["outstanding_expense", "prepaid_expense", "depreciation",
    "credit_purchase", "goods_for_personal_use", "provision_for_doubtful_debts",
    "manager_commission", "closing_stock", "accrued_income"];
  const ADJUSTMENT_LABELS = {
    outstanding_expense: "Outstanding expense",
    prepaid_expense: "Prepaid expense",
    depreciation: "Depreciation",
    credit_purchase: "Credit purchase of fixed asset",
    goods_for_personal_use: "Goods taken for personal use",
    provision_for_doubtful_debts: "Provision for doubtful debts",
    manager_commission: "Manager's commission",
    closing_stock: "Closing stock (not in trial balance)",
    accrued_income: "Accrued income",
  };

  class EngineError extends Error {
    constructor(message) { super(message); this.name = "EngineError"; }
  }

  const r2 = (x) => {
    x = Number(x);
    if (!isFinite(x)) return 0;
    return Math.sign(x) * Math.floor(Math.abs(x) * 100 + 0.5 + 1e-9) / 100;
  };
  const r0 = (x) => {
    x = Number(x);
    if (!isFinite(x)) return 0;
    return Math.sign(x) * Math.floor(Math.abs(x) + 0.5 + 1e-9);
  };
  function num(value, label) {
    label = label || "amount";
    if (value === null || value === undefined || value === "") return 0;
    if (typeof value === "boolean") throw new EngineError(label + " must be a number.");
    let out;
    if (typeof value === "number") out = value;
    else {
      const text = String(value).replace(/,/g, "").replace(/₹/g, "").trim();
      if (!/^[-+]?(\d+\.?\d*|\.\d+)$/.test(text)) {
        throw new EngineError(label + " must be a number (got " + JSON.stringify(value) + ").");
      }
      out = Number(text);
    }
    if (!isFinite(out)) throw new EngineError(label + " must be a finite number.");
    return out;
  }
  function inr(value) {
    value = r2(value);
    const sign = value < 0 ? "-" : "";
    value = Math.abs(value);
    let whole = Math.floor(value + 1e-9);
    let frac = Math.round((value - whole) * 100);
    if (frac === 100) { whole += 1; frac = 0; }
    let digits = String(whole);
    if (digits.length > 3) {
      const last3 = digits.slice(-3);
      let rest = digits.slice(0, -3);
      const groups = [];
      while (rest.length > 0) { groups.unshift(rest.slice(-2)); rest = rest.slice(0, -2); }
      digits = groups.join(",") + "," + last3;
    }
    if (frac) digits += "." + String(frac).padStart(2, "0").replace(/0+$/, "");
    return sign + digits;
  }
  const slug = (text) => String(text).toLowerCase().replace(/[^a-z0-9]+/g, "_").replace(/_+/g, "_").replace(/^_+|_+$/g, "");
  const entryKey = (entry) => String(entry.role || "").trim() || slug(entry.account || "");
  const fnum = (value) => {
    value = r2(value);
    return value === Math.trunc(value) ? String(Math.trunc(value)) : String(value).replace(/0+$/, "").replace(/\.$/, "");
  };
  const sub = (label, amount) => ({ label: label, amount: r2(amount) });
  function line(label, amount, opts) {
    opts = opts || {};
    const subs = opts.subs || [];
    let net = opts.net;
    if (net === undefined || net === null) {
      net = subs.length ? r2(amount + subs.reduce((s, x) => s + x.amount, 0)) : amount;
    }
    const out = { label: label, amount: r2(amount),
      sub_lines: subs.map((s) => ({ label: s.label, amount: r2(s.amount) })),
      net: r2(net), hint: opts.hint || "" };
    if (opts.category) out.category = opts.category;
    return out;
  }

  // -------------------------------------------------------------------------
  // Input validation
  // -------------------------------------------------------------------------
  function prepare(tb, adjustments) {
    if (!Array.isArray(tb) || !tb.length) throw new EngineError("Add at least one trial balance row.");
    if (adjustments === null || adjustments === undefined) adjustments = [];
    if (!Array.isArray(adjustments)) throw new EngineError("Adjustments must be a list.");

    const entries = [];
    tb.forEach((raw, idx) => {
      const n = idx + 1;
      if (!raw || typeof raw !== "object") throw new EngineError("Trial balance row " + n + " is not an object.");
      const account = String(raw.account || "").trim();
      if (!account) throw new EngineError("Trial balance row " + n + " needs an account name.");
      const group = String(raw.group || "").trim();
      if (!(group in GROUP_LABELS)) throw new EngineError("Unknown group for '" + account + "'. Choose a group from the calculator list.");
      const debit = r2(num(raw.debit, "Debit for '" + account + "'"));
      const credit = r2(num(raw.credit, "Credit for '" + account + "'"));
      if (debit < 0 || credit < 0) throw new EngineError("Debit and credit for '" + account + "' cannot be negative.");
      if (debit > 0 && credit > 0) throw new EngineError("Enter either a debit or a credit for '" + account + "', not both.");
      if (debit === 0 && credit === 0) throw new EngineError("Enter a debit or credit amount for '" + account + "'.");
      if (DEBIT_GROUPS.has(group) && debit <= 0) throw new EngineError("'" + account + "' is in the '" + GROUP_LABELS[group] + "' group, which only accepts a Debit balance. If it is an expense or asset, enter the amount in Debit. If it is an income account, change the group to " + GROUP_LABELS.other_income + ", " + GROUP_LABELS.direct_income + " or " + GROUP_LABELS.sales + " and keep it in Credit.");
      if (CREDIT_GROUPS.has(group) && credit <= 0) throw new EngineError("'" + account + "' is in the '" + GROUP_LABELS[group] + "' group, which only accepts a Credit balance. If it is income or capital, enter the amount in Credit. If it is an expense or asset, change the group to " + GROUP_LABELS.expense + ", " + GROUP_LABELS.purchases + ", " + GROUP_LABELS.fixed_asset + " or " + GROUP_LABELS.cash_bank + " and keep it in Debit.");
      const role = String(raw.role || "").trim();
      const e = { account, debit, credit, group, role };
      e.key = entryKey(e);
      entries.push(e);
    });

    const totalDr = r2(entries.reduce((s, e) => s + e.debit, 0));
    const totalCr = r2(entries.reduce((s, e) => s + e.credit, 0));
    if (Math.abs(totalDr - totalCr) > 0.005) {
      throw new EngineError("Trial balance is out of balance: debits ₹" + inr(totalDr) + " vs credits ₹" + inr(totalCr) + " (difference ₹" + inr(Math.abs(totalDr - totalCr)) + ").");
    }

    const targets = {};
    for (const e of entries) {
      if (OPENING_GROUPS.has(e.group)) continue;
      if (e.key in targets) throw new EngineError("Duplicate account key '" + e.key + "'. Give one of the accounts a distinct role.");
      targets[e.key] = e;
    }
    for (const e of entries) {
      if (!OPENING_GROUPS.has(e.group)) continue;
      const t = targets[e.key];
      if (!t || !["direct_expense", "expense"].includes(t.group)) {
        throw new EngineError("'" + e.account + "' (" + GROUP_LABELS[e.group] + ") must share its role with an expense account (direct or indirect).");
      }
    }

    const norm = [];
    let seenCommission = false, seenProvision = false;
    adjustments.forEach((raw, idx) => {
      const i = idx + 1;
      if (!raw || typeof raw !== "object") throw new EngineError("Adjustment " + i + " is not an object.");
      const typ = String(raw.type || "").trim();
      if (!ADJUSTMENT_TYPES.includes(typ)) throw new EngineError("Unknown adjustment type for adjustment " + i + ".");
      const adj = Object.assign({}, raw, { type: typ, label: String(raw.label || "").trim() });
      const label = "Adjustment " + i + " (" + ADJUSTMENT_LABELS[typ] + ")";

      if (typ === "outstanding_expense" || typ === "prepaid_expense") {
        const t = targets[String(raw.target || "")];
        if (!t || !["direct_expense", "expense"].includes(t.group)) throw new EngineError(label + ": choose an expense account from the trial balance (its Group must be " + GROUP_LABELS.direct_expense + " or " + GROUP_LABELS.expense + ").");
        adj.amount = r2(num(raw.amount, label + " amount"));
        if (adj.amount <= 0) throw new EngineError(label + ": amount must be greater than zero.");
        adj.target = t.key;
      } else if (typ === "depreciation") {
        const t = targets[String(raw.target || "")];
        if (!t || t.group !== "fixed_asset") throw new EngineError(label + ": choose a fixed asset account (its Group must be " + GROUP_LABELS.fixed_asset + ").");
        adj.rate = num(raw.rate, label + " rate");
        adj.months = num(raw.months === undefined || raw.months === null ? 12 : raw.months, label + " months");
        if (adj.rate <= 0 || adj.rate > 100) throw new EngineError(label + ": rate must be between 0 and 100.");
        if (adj.months <= 0 || adj.months > 12) throw new EngineError(label + ": months must be between 0 and 12.");
        adj.target = t.key;
      } else if (typ === "credit_purchase") {
        const t = targets[String(raw.target || "")];
        if (!t || t.group !== "fixed_asset") throw new EngineError(label + ": choose a fixed asset account (its Group must be " + GROUP_LABELS.fixed_asset + ").");
        const liab = targets[String(raw.liability || "")];
        if (!liab || liab.group !== "current_liability") throw new EngineError(label + ": choose a creditor / current liability account (its Group must be " + GROUP_LABELS.current_liability + ").");
        adj.amount = r2(num(raw.amount, label + " amount"));
        if (adj.amount <= 0) throw new EngineError(label + ": purchase amount must be greater than zero.");
        adj.rate = num(raw.rate === undefined || raw.rate === null ? 0 : raw.rate, label + " depreciation rate");
        adj.months = num(raw.months === undefined || raw.months === null ? 12 : raw.months, label + " months");
        if (adj.rate < 0 || adj.rate > 100) throw new EngineError(label + ": depreciation rate must be between 0 and 100.");
        if (adj.months <= 0 || adj.months > 12) throw new EngineError(label + ": months must be between 0 and 12.");
        adj.target = t.key; adj.liability = liab.key;
      } else if (typ === "goods_for_personal_use") {
        adj.amount = r2(num(raw.amount, label + " amount"));
        if (adj.amount <= 0) throw new EngineError(label + ": amount must be greater than zero.");
      } else if (typ === "provision_for_doubtful_debts") {
        if (seenProvision) throw new EngineError("Use a single provision-for-doubtful-debts adjustment.");
        seenProvision = true;
        adj.rate = num(raw.rate, label + " rate");
        if (adj.rate < 0 || adj.rate > 100) throw new EngineError(label + ": rate must be between 0 and 100.");
        if (!entries.some((e) => e.group === "debtor")) throw new EngineError(label + ": add a Sundry Debtors account first (its Group must be " + GROUP_LABELS.debtor + ").");
      } else if (typ === "manager_commission") {
        if (seenCommission) throw new EngineError("Use a single manager's commission adjustment.");
        seenCommission = true;
        adj.rate = num(raw.rate, label + " rate");
        if (adj.rate <= 0 || adj.rate > 100) throw new EngineError(label + ": rate must be between 0 and 100.");
      } else if (typ === "closing_stock") {
        adj.amount = r2(num(raw.amount, label + " amount"));
        if (adj.amount <= 0) throw new EngineError(label + ": amount must be greater than zero.");
        if (entries.some((e) => e.group === "stock")) throw new EngineError(label + ": stock is already in the trial balance; remove one of the two.");
      } else if (typ === "accrued_income") {
        const t = targets[String(raw.target || "")];
        if (!t || t.group !== "other_income") throw new EngineError(label + ": choose an other-income account (its Group must be " + GROUP_LABELS.other_income + ").");
        adj.amount = r2(num(raw.amount, label + " amount"));
        if (adj.amount <= 0) throw new EngineError(label + ": amount must be greater than zero.");
        adj.target = t.key;
      }
      norm.push(adj);
    });
    return { entries, adjs: norm };
  }

  function calculate(tb, adjustments, options) {
    const proprietor = typeof options === "string" ? options : ((options && options.proprietor) || "");
    const prepared = prepare(tb, adjustments);
    const entries = prepared.entries, adjs = prepared.adjs;
    const targets = {};
    entries.forEach((e) => { if (!OPENING_GROUPS.has(e.group)) targets[e.key] = e; });
    const byType = (typ) => adjs.filter((a) => a.type === typ);
    const outAdjs = byType("outstanding_expense"), preAdjs = byType("prepaid_expense");
    const depAdjs = byType("depreciation"), cpAdjs = byType("credit_purchase");
    const drawAdjs = byType("goods_for_personal_use"), rddAdjs = byType("provision_for_doubtful_debts");
    const commAdjs = byType("manager_commission"), csAdjs = byType("closing_stock");
    const accrAdjs = byType("accrued_income");
    const sumNet = (arr) => arr.reduce((s, l) => s + l.net, 0);
    const drawings = r2(drawAdjs.reduce((s, a) => s + a.amount, 0));

    function expenseLine(e) {
      const acc = e.account, key = e.key;
      const base = r2(e.debit - e.credit);
      const adds = [], deds = [];
      entries.forEach((o) => {
        if (o.group === "opening_prepaid_expense" && o.key === key) adds.push(sub("Add: " + o.account, o.debit));
      });
      outAdjs.forEach((a) => { if (a.target === key) adds.push(sub("Add: " + (a.label || "Outstanding " + acc), a.amount)); });
      preAdjs.forEach((a) => { if (a.target === key) deds.push(sub("Less: " + (a.label || "Prepaid " + acc), -a.amount)); });
      entries.forEach((o) => {
        if (o.group === "opening_outstanding_expense" && o.key === key) deds.push(sub("Less: " + o.account, -o.credit));
      });
      const subs = adds.concat(deds);
      const net = r2(base + subs.reduce((s, x) => s + x.amount, 0));
      if (net < -0.005) throw new EngineError("'" + acc + "' becomes negative after adjustments (₹" + inr(net) + "). Check the adjustment amounts.");
      return line("To " + acc, base, { net, subs });
    }

    const purchases = entries.filter((e) => e.group === "purchases");
    const totalPurchases = r2(purchases.reduce((s, e) => s + e.debit - e.credit, 0));
    if (drawings > totalPurchases + 0.005) throw new EngineError("Goods taken for personal use cannot exceed total purchases.");
    let remaining = drawings;
    const tradingDr = [];
    purchases.forEach((e) => {
      const base = r2(e.debit - e.credit);
      const subs = [];
      const alloc = r2(Math.min(remaining, base));
      if (alloc > 0) { subs.push(sub("Less: Goods taken for personal use", -alloc)); remaining = r2(remaining - alloc); }
      tradingDr.push(line("To " + e.account, base, { net: r2(base - alloc), subs }));
    });
    entries.forEach((e) => { if (e.group === "direct_expense") tradingDr.push(expenseLine(e)); });

    const tradingCr = [];
    entries.forEach((e) => { if (e.group === "sales") tradingCr.push(line("By " + e.account, r2(e.credit - e.debit))); });
    entries.forEach((e) => { if (e.group === "direct_income") tradingCr.push(line("By " + e.account, r2(e.credit - e.debit))); });
    let closingStockAsset = null;
    if (csAdjs.length) {
      const cs = csAdjs[0];
      tradingCr.push(line("By Closing Stock", cs.amount));
      closingStockAsset = line("Closing Stock", cs.amount, { category: "current_asset" });
    }
    const drPre = r2(sumNet(tradingDr)), crPre = r2(sumNet(tradingCr));
    const gp = r2(crPre - drPre);
    if (gp >= 0) tradingDr.push(line("To Gross Profit c/d", gp, { category: "balancing" }));
    else tradingCr.push(line("By Gross Loss c/d", -gp, { category: "balancing" }));
    const tradingTotal = r2(Math.max(drPre, crPre));
    const trading = { title: "Trading Account", debit: tradingDr, credit: tradingCr,
      total_debit: tradingTotal, total_credit: tradingTotal, gross_profit: gp };

    // -- fixed assets and depreciation --------------------------------------
    const seenDep = new Set();
    depAdjs.forEach((a) => {
      if (seenDep.has(a.target)) throw new EngineError("Use one depreciation adjustment per asset.");
      seenDep.add(a.target);
    });
    const fixedAssets = [];
    entries.forEach((e) => {
      if (e.group !== "fixed_asset") return;
      const key = e.key, acc = e.account;
      const base = r2(e.debit - e.credit);
      const bsSubs = [], comps = [];
      depAdjs.forEach((a) => {
        if (a.target !== key) return;
        const dep = r2(base * a.rate / 100 * a.months / 12);
        const rs = fnum(a.rate), ms = fnum(a.months);
        const hint = "@" + rs + "% p.a. on ₹" + inr(base) + (a.months === 12 ? "" : " for " + ms + " months");
        const suffix = a.months === 12 ? " p.a." : " for " + ms + " months";
        bsSubs.push(sub("Less: Depreciation @" + rs + "%" + suffix, -dep));
        comps.push({ amount: dep, hint, months: a.months });
      });
      cpAdjs.forEach((a) => {
        if (a.target !== key) return;
        bsSubs.push(sub("Add: " + (a.label || "Purchased on credit"), a.amount));
        if (a.rate > 0) {
          const dep = r2(a.amount * a.rate / 100 * a.months / 12);
          const rs = fnum(a.rate), ms = fnum(a.months);
          const hint = "@" + rs + "% p.a. on ₹" + inr(a.amount) + (a.months === 12 ? "" : " for " + ms + " months");
          bsSubs.push(sub("Less: Depreciation on addition @" + rs + "% for " + ms + " months", -dep));
          comps.push({ amount: dep, hint, months: a.months });
        }
      });
      const net = r2(base + bsSubs.reduce((s, x) => s + x.amount, 0));
      if (net < -0.005) throw new EngineError("'" + acc + "' becomes negative after depreciation; check rates and amounts.");
      fixedAssets.push({ entry: e, line: line(acc, base, { net, subs: bsSubs, category: "fixed_asset" }), components: comps, net });
    });

    // -- profit & loss account ----------------------------------------------
    const pnlDr = [], pnlCr = [];
    if (gp < 0) pnlDr.push(line("To Gross Loss b/d", -gp, { category: "balancing" }));
    entries.forEach((e) => { if (e.group === "expense") pnlDr.push(expenseLine(e)); });
    fixedAssets.forEach((fa) => {
      const comps = fa.components;
      if (!comps.length) return;
      const label = "To Depreciation on " + fa.entry.account;
      if (comps.length === 1) pnlDr.push(line(label, comps[0].amount, { hint: comps[0].hint }));
      else {
        const subs = comps.slice(1).map((c) => sub("Add: Depreciation on addition (" + fnum(c.months) + " months)", c.amount));
        pnlDr.push(line(label, comps[0].amount, { net: r2(comps.reduce((s, c) => s + c.amount, 0)), subs, hint: comps[0].hint }));
      }
    });
    if (gp > 0) pnlCr.push(line("By Gross Profit b/d", gp, { category: "balancing" }));

    const accruedAssets = [], accruedByTarget = {};
    accrAdjs.forEach((a) => {
      const t = targets[a.target];
      const lab = a.label || "Accrued " + t.account;
      (accruedByTarget[a.target] = accruedByTarget[a.target] || []).push(sub("Add: " + lab, a.amount));
      accruedAssets.push(line(lab, a.amount, { category: "current_asset" }));
    });
    entries.forEach((e) => {
      if (e.group !== "other_income") return;
      const base = r2(e.credit - e.debit);
      const subs = accruedByTarget[e.key] || [];
      pnlCr.push(line("By " + e.account, base, { net: r2(base + subs.reduce((s, x) => s + x.amount, 0)), subs }));
    });

    // -- provision for doubtful debts ---------------------------------------
    let rddInfo = null;
    if (rddAdjs.length) {
      const a = rddAdjs[0];
      const grossDebtors = r2(entries.filter((e) => e.group === "debtor").reduce((s, e) => s + e.debit - e.credit, 0));
      const oldReserve = r2(entries.filter((e) => e.group === "reserve_bad_debts").reduce((s, e) => s + e.credit - e.debit, 0));
      const badDebts = r2(entries.filter((e) => e.group === "bad_debts").reduce((s, e) => s + e.debit - e.credit, 0));
      const newProv = r2(grossDebtors * a.rate / 100);
      const netReserve = r2(oldReserve - badDebts - newProv);
      const found = entries.find((e) => e.group === "reserve_bad_debts");
      const reserveAcc = found ? found.account : "Bad Debts Reserve";
      rddInfo = { gross: grossDebtors, oldReserve, badDebts, newProvision: newProv, netReserve,
        rate: a.rate, netDebtors: r2(grossDebtors - newProv) };
      if (netReserve > 0) {
        const subs = [];
        if (badDebts) subs.push(sub("Less: Bad Debts", -badDebts));
        if (newProv) subs.push(sub("Less: New Provision @" + fnum(a.rate) + "% on ₹" + inr(grossDebtors), -newProv));
        pnlCr.push(line("By " + reserveAcc, oldReserve, { net: netReserve, subs }));
      } else if (netReserve < 0) {
        const subs = [];
        if (newProv) subs.push(sub("Add: New Provision @" + fnum(a.rate) + "% on ₹" + inr(grossDebtors), newProv));
        if (oldReserve) subs.push(sub("Less: Old Reserve for Doubtful Debts", -oldReserve));
        pnlDr.push(line("To Bad Debts and Provision for Doubtful Debts", badDebts, { net: -netReserve, subs }));
      }
    } else {
      entries.forEach((e) => {
        if (e.group === "bad_debts") pnlDr.push(line("To " + e.account, r2(e.debit - e.credit)));
        else if (e.group === "reserve_bad_debts") pnlCr.push(line("By " + e.account, r2(e.credit - e.debit)));
      });
    }

    // -- manager's commission & balancing -----------------------------------
    const profitBeforeCommission = r2(sumNet(pnlCr) - sumNet(pnlDr));
    let commission = 0, commissionInfo = null;
    if (commAdjs.length) {
      const a = commAdjs[0], rate = a.rate;
      const raw = profitBeforeCommission > 0 ? profitBeforeCommission * rate / (100 + rate) : 0;
      commission = raw > 0 ? r0(raw) : 0;
      commissionInfo = { rate, preProfit: profitBeforeCommission, exact: r2(raw), commission };
      if (commission > 0) {
        const hint = "₹" + inr(profitBeforeCommission) + " × " + fnum(rate) + "/" + fnum(100 + rate) + " = ₹" + inr(commission) + " (rounded)";
        pnlDr.push(line("To Manager's Commission", commission, { hint }));
      }
    }
    const netProfit = r2(profitBeforeCommission - commission);
    if (netProfit >= 0) pnlDr.push(line("To Net Profit (transferred to Capital A/c)", netProfit, { category: "balancing" }));
    else pnlCr.push(line("By Net Loss", -netProfit, { category: "balancing" }));
    const pnlTotal = r2(Math.max(sumNet(pnlDr), sumNet(pnlCr)));
    const profitAndLoss = { title: "Profit & Loss Account", debit: pnlDr, credit: pnlCr,
      total_debit: pnlTotal, total_credit: pnlTotal, net_profit: netProfit,
      profit_before_commission: profitBeforeCommission };

    // -- balance sheet -------------------------------------------------------
    const bsLiab = [];
    entries.forEach((e) => {
      if (e.group !== "current_liability") return;
      const base = r2(e.credit - e.debit);
      const subs = cpAdjs.filter((a) => a.liability === e.key)
        .map((a) => sub("Add: " + (a.label || "Purchased on credit"), a.amount));
      bsLiab.push(line(e.account, base, { net: r2(base + subs.reduce((s, x) => s + x.amount, 0)), subs, category: "liability" }));
    });
    outAdjs.forEach((a) => {
      const t = targets[a.target];
      const lab = a.label || "Outstanding " + t.account;
      bsLiab.push(line(lab, a.amount, { category: "liability" }));
    });
    if (commission > 0) bsLiab.push(line("Manager's Commission", commission, { category: "liability" }));
    entries.forEach((e) => {
      if (e.group !== "capital") return;
      let label = e.account;
      if (proprietor && label.trim().toLowerCase() === "capital") label = proprietor + " Capital";
      const base = r2(e.credit - e.debit);
      const subs = [];
      if (netProfit > 0) subs.push(sub("Add: Net Profit", netProfit));
      else if (netProfit < 0) subs.push(sub("Less: Net Loss", netProfit));
      if (drawings > 0) subs.push(sub("Less: Goods taken for personal use", -drawings));
      bsLiab.push(line(label, base, { net: r2(base + subs.reduce((s, x) => s + x.amount, 0)), subs, category: "equity" }));
    });

    const bsAssets = fixedAssets.map((fa) => fa.line);
    entries.forEach((e) => {
      if (e.group === "investment") bsAssets.push(line(e.account, r2(e.debit - e.credit), { category: "investment" }));
    });
    entries.forEach((e) => {
      if (e.group === "stock") bsAssets.push(line(e.account, r2(e.debit - e.credit), { category: "current_asset" }));
    });
    const debtorEntries = entries.filter((e) => e.group === "debtor");
    if (debtorEntries.length) {
      const gross = r2(debtorEntries.reduce((s, e) => s + e.debit - e.credit, 0));
      const label = debtorEntries.length === 1 ? debtorEntries[0].account : "Sundry Debtors";
      const subs = [];
      let netDebtors = gross;
      if (rddInfo) {
        if (rddInfo.newProvision > 0) subs.push(sub("Less: Provision for doubtful debts @" + fnum(rddInfo.rate) + "%", -rddInfo.newProvision));
        netDebtors = rddInfo.netDebtors;
      }
      bsAssets.push(line(label, gross, { net: netDebtors, subs, category: "current_asset" }));
    }
    entries.forEach((e) => {
      if (e.group === "cash_bank" || e.group === "current_asset") {
        bsAssets.push(line(e.account, r2(e.debit - e.credit), { category: "current_asset" }));
      }
    });
    if (closingStockAsset) bsAssets.push(closingStockAsset);
    preAdjs.forEach((a) => {
      const t = targets[a.target];
      bsAssets.push(line(a.label || "Prepaid " + t.account, a.amount, { category: "current_asset" }));
    });
    accruedAssets.forEach((l) => bsAssets.push(l));

    const liabTotal = r2(sumNet(bsLiab)), assetTotal = r2(sumNet(bsAssets));
    const diff = r2(liabTotal - assetTotal);
    if (Math.abs(diff) > 0.005) {
      throw new EngineError("The calculated Balance Sheet does not balance (difference ₹" + inr(Math.abs(diff)) + "). Check the trial balance groups and adjustments.");
    }
    const balanceSheet = { title: "Balance Sheet", liabilities: bsLiab, assets: bsAssets,
      total_liabilities: liabTotal, total_assets: assetTotal, total: liabTotal };

    // -- summary metrics -----------------------------------------------------
    const sales = r2(entries.filter((e) => e.group === "sales").reduce((s, e) => s + e.credit - e.debit, 0));
    const currentAssets = r2(bsAssets.filter((l) => l.category === "current_asset").reduce((s, l) => s + l.net, 0));
    const currentLiabilities = r2(bsLiab.filter((l) => l.category === "liability").reduce((s, l) => s + l.net, 0));
    const assetMix = { fixed_asset: 0, investment: 0, current_asset: 0 };
    bsAssets.forEach((l) => { const c = l.category || "current_asset"; assetMix[c] = r2((assetMix[c] || 0) + l.net); });
    const liabilityMix = { equity: 0, liability: 0 };
    bsLiab.forEach((l) => { const c = l.category || "liability"; liabilityMix[c] = r2((liabilityMix[c] || 0) + l.net); });
    const summary = {
      total_debit: r2(entries.reduce((s, e) => s + e.debit, 0)),
      total_credit: r2(entries.reduce((s, e) => s + e.credit, 0)),
      sales, gross_profit: gp, net_profit: netProfit, balance_sheet_total: liabTotal,
      gross_margin: sales ? r2(gp / sales * 100) : 0,
      net_margin: sales ? r2(netProfit / sales * 100) : 0,
      current_assets: currentAssets, current_liabilities: currentLiabilities,
      current_ratio: currentLiabilities > 0 ? r2(currentAssets / currentLiabilities) : null,
      profit_before_commission: profitBeforeCommission, adjustment_count: adjs.length,
      asset_mix: assetMix, liability_mix: liabilityMix,
    };

    const notes = [];
    const note = (title, body) => notes.push({ title, body });
    adjs.forEach((a) => {
      const typ = a.type;
      if (typ === "outstanding_expense" || typ === "prepaid_expense") {
        const t = targets[a.target];
        const lab = a.label || ((typ === "outstanding_expense" ? "Outstanding " : "Prepaid ") + t.account);
        if (typ === "outstanding_expense") {
          note("Outstanding expense — " + t.account, "₹" + inr(a.amount) + " is added to " + t.account + " and shown as “" + lab + "” under current liabilities.");
        } else {
          note("Prepaid expense — " + t.account, "₹" + inr(a.amount) + " is deducted from " + t.account + " and shown as “" + lab + "” under current assets.");
        }
      } else if (typ === "credit_purchase") {
        const t = targets[a.target], liab = targets[a.liability];
        let body = (a.label || "Asset acquired on credit") + ": ₹" + inr(a.amount) + " added to " + t.account + " and to " + liab.account + ".";
        if (a.rate > 0) {
          const dep = r2(a.amount * a.rate / 100 * a.months / 12);
          const rs = fnum(a.rate), ms = fnum(a.months);
          body += " Depreciation on the addition for " + ms + " months @" + rs + "% p.a. = ₹" + inr(a.amount) + " × " + rs + "% × " + ms + "/12 = ₹" + inr(dep) + ".";
        }
        note("Credit purchase — " + t.account, body);
      } else if (typ === "depreciation") {
        const t = targets[a.target];
        const base = r2(t.debit - t.credit);
        const dep = r2(base * a.rate / 100 * a.months / 12);
        const rs = fnum(a.rate), ms = fnum(a.months);
        const formula = a.months === 12 ? "₹" + inr(base) + " × " + rs + "%" : "₹" + inr(base) + " × " + rs + "% × " + ms + "/12";
        note("Depreciation — " + t.account, formula + " = ₹" + inr(dep) + ". Deducted from the asset and charged to Profit & Loss A/c.");
      } else if (typ === "goods_for_personal_use") {
        note("Goods taken for personal use", "₹" + inr(a.amount) + " is deducted from Purchases in the Trading A/c and from Capital in the Balance Sheet (drawings).");
      } else if (typ === "provision_for_doubtful_debts") {
        const r = rddInfo;
        const effect = r.netReserve > 0 ? "credited to Profit & Loss A/c as an excess reserve written back" : (r.netReserve < 0 ? "debited to Profit & Loss A/c" : "nil");
        note("Provision for doubtful debts", "New provision = " + fnum(r.rate) + "% × ₹" + inr(r.gross) + " = ₹" + inr(r.newProvision) + ". Old reserve ₹" + inr(r.oldReserve) + " − bad debts ₹" + inr(r.badDebts) + " − new provision ₹" + inr(r.newProvision) + " = ₹" + inr(r.netReserve) + " (" + effect + "). Balance Sheet debtors: ₹" + inr(r.gross) + " − ₹" + inr(r.newProvision) + " = ₹" + inr(r.netDebtors) + ".");
      } else if (typ === "manager_commission") {
        const c = commissionInfo;
        let body;
        if (c.preProfit <= 0) {
          body = "Profit before commission is ₹" + inr(c.preProfit) + "; no commission is payable when there is no profit.";
        } else {
          const rs = fnum(c.rate), ds = fnum(100 + c.rate);
          body = "Profit before commission and after all other expenses/incomes = ₹" + inr(c.preProfit) + ". Commission = ₹" + inr(c.preProfit) + " × " + rs + "/" + ds + " = ₹" + inr(c.exact) + " ≈ ₹" + inr(c.commission) + " (rounded to the nearest rupee). Net profit = ₹" + inr(c.preProfit) + " − ₹" + inr(c.commission) + " = ₹" + inr(netProfit);
          body += netProfit >= 0 ? "." : " (net loss).";
        }
        note("Manager's commission", body);
      } else if (typ === "closing_stock") {
        note("Closing stock", "Closing stock of ₹" + inr(a.amount) + " is credited to the Trading A/c and shown as a current asset (not yet recorded in the trial balance).");
      } else if (typ === "accrued_income") {
        const t = targets[a.target];
        const lab = a.label || "Accrued " + t.account;
        note("Accrued income — " + t.account, "₹" + inr(a.amount) + " is added to " + t.account + " and shown as “" + lab + "” under current assets.");
      }
    });
    return { trading, profitAndLoss, balanceSheet, summary, workingNotes: notes };
  }

  global.LedgerEngine = { calculate, prepare, inr, r2, r0, num, slug, EngineError,
    GROUP_LABELS, ADJUSTMENT_TYPES, ADJUSTMENT_LABELS };
})(typeof window !== "undefined" ? window : globalThis);
