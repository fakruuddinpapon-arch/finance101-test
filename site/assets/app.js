/* Fakru Uddin Papon portfolio — accounting lab app: dataset explorer, calculator, charts, uploads. */
(function () {
  "use strict";

  const Engine = window.LedgerEngine;
  const DATA = window.ACCOUNTING_DATA || { problems: [] };
  const BUILTIN = (DATA.problems || []).map((p) => Object.assign({}, p, { custom: false }));
  const STORAGE_KEY = "ledgerlab.dataset.v1";
  const COLORS = { green: "#306998", greenBright: "#5B90BE", amber: "#B8860B", amberLight: "#C8920E",
    blue: "#8A6A45", red: "#B43A2E", ink: "#1B140E", soft: "#E9F1DF", line: "#E6DAC6", faint: "#5B4B3C",
    sky: "#C9DFF0", sand: "#C9A66B" };
  const BASE = (document.body && document.body.dataset.base) || "";
  const $ = (sel, root) => (root || document).querySelector(sel);
  const $$ = (sel, root) => Array.from((root || document).querySelectorAll(sel));

  // -------------------------------------------------------------------------
  // Formatting helpers
  // -------------------------------------------------------------------------
  const esc = (value) => String(value === null || value === undefined ? "" : value)
    .replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;").replace(/'/g, "&#39;");
  function money(value) {
    value = Number(value) || 0;
    const digits = Number.isInteger(value) ? 0 : 2;
    const body = Math.abs(value).toLocaleString("en-IN", { minimumFractionDigits: digits, maximumFractionDigits: 2 });
    return (value < 0 ? "−₹" : "₹") + body;
  }
  function signedAmount(value) {
    value = Number(value) || 0;
    return value < 0 ? "(" + money(Math.abs(value)) + ")" : money(value);
  }
  const pct = (value) => (Number(value) || 0).toFixed(2).replace(/\.00$/, "") + "%";
  function trimNum(text) { return String(text).replace(/\.0+$/, ""); }
  function compactMoney(value) {
    const v = Number(value) || 0, a = Math.abs(v), sign = v < 0 ? "−" : "";
    if (a >= 1e7) return sign + "₹" + trimNum((a / 1e7).toFixed(a % 1e7 === 0 ? 0 : 1)) + " Cr";
    if (a >= 1e5) return sign + "₹" + trimNum((a / 1e5).toFixed(a % 1e5 === 0 ? 0 : 1)) + " L";
    if (a >= 1e3) return sign + "₹" + trimNum((a / 1e3).toFixed(a % 1e3 === 0 ? 0 : 1)) + "k";
    return sign + "₹" + trimNum(a.toFixed(0));
  }
  const titleCase = (s) => String(s || "").replace(/\b\w/g, (c) => c.toUpperCase());
  const diffClass = (d) => "pill-" + String(d || "").toLowerCase();
  const normDiff = (d) => { const s = String(d || "").toLowerCase(); return ["easy", "medium", "hard"].includes(s) ? titleCase(s) : "Medium"; };
  function fmtSaved(iso) {
    try { const d = new Date(iso); return d.toLocaleString("en-IN", { day: "numeric", month: "short", year: "numeric", hour: "2-digit", minute: "2-digit" }); }
    catch (e) { return ""; }
  }
  function truncate(text, n) { text = String(text || ""); return text.length > n ? text.slice(0, n - 1).trimEnd() + "…" : text; }
  function debounce(fn, wait) { let t; return function () { const a = arguments, ctx = this; clearTimeout(t); t = setTimeout(() => fn.apply(ctx, a), wait); }; }

  // -------------------------------------------------------------------------
  // Active dataset (built-in CSV build, or a CSV uploaded in this browser)
  // -------------------------------------------------------------------------
  function readStored() {
    try {
      const raw = localStorage.getItem(STORAGE_KEY);
      if (!raw) return null;
      const parsed = JSON.parse(raw);
      if (parsed && Array.isArray(parsed.problems) && parsed.problems.length) return parsed;
    } catch (e) { /* storage can be unavailable on file:// in some browsers */ }
    return null;
  }
  let memoryDataset = null;
  function activeProblems() {
    if (memoryDataset) return memoryDataset.problems.map((p) => Object.assign({}, p, { custom: true }));
    const st = readStored();
    if (st) return st.problems.map((p) => Object.assign({}, p, { custom: true }));
    return BUILTIN.slice();
  }
  function datasetMeta() {
    const st = memoryDataset || readStored();
    if (st) return { custom: true, sourceName: st.sourceName || "Uploaded CSV", savedAt: st.savedAt, count: st.problems.length, persisted: !!readStored() && !memoryDataset };
    return { custom: false, sourceName: "Built-in dataset (accounting_dataset.csv)", count: BUILTIN.length };
  }
  function storeDataset(problems, sourceName) {
    const payload = { sourceName, savedAt: new Date().toISOString(), problems };
    try {
      localStorage.setItem(STORAGE_KEY, JSON.stringify(payload));
      memoryDataset = null;
      return true;
    } catch (e) { memoryDataset = payload; return false; }
  }
  function clearStored() { memoryDataset = null; try { localStorage.removeItem(STORAGE_KEY); } catch (e) { /* ignore */ } }
  function findProblem(id, list) {
    return (list || activeProblems()).find((p) => p.id === id) || BUILTIN.find((p) => p.id === id) || null;
  }

  // -------------------------------------------------------------------------
  // Toasts
  // -------------------------------------------------------------------------
  function toast(message, type, timeout) {
    type = type || "success";
    let stack = $(".toast-stack");
    if (!stack) { stack = document.createElement("div"); stack.className = "toast-stack"; stack.setAttribute("aria-live", "polite"); document.body.appendChild(stack); }
    const node = document.createElement("div");
    node.className = "toast " + type;
    node.innerHTML = "<span>" + esc(message) + "</span><button class=\"toast-close\" type=\"button\" aria-label=\"Dismiss\">×</button>";
    node.querySelector("button").addEventListener("click", () => node.remove());
    stack.appendChild(node);
    setTimeout(() => { if (node.parentNode) node.remove(); }, timeout || 4800);
  }

  // -------------------------------------------------------------------------
  // CSV parsing / writing (handles quoted JSON cells, escaped quotes, CRLF)
  // -------------------------------------------------------------------------
  function parseCSV(text) {
    text = String(text || "").replace(/^\uFEFF/, "");
    const rows = []; let row = [], field = "", inQuotes = false;
    for (let i = 0; i < text.length; i++) {
      const c = text[i];
      if (inQuotes) {
        if (c === '"') { if (text[i + 1] === '"') { field += '"'; i++; } else inQuotes = false; }
        else field += c;
      } else if (c === '"') inQuotes = true;
      else if (c === ",") { row.push(field); field = ""; }
      else if (c === "\n") { row.push(field); rows.push(row); row = []; field = ""; }
      else if (c === "\r") { /* ignore; CRLF handled by the \n */ }
      else field += c;
    }
    if (inQuotes) throw new Error("The CSV has an unterminated quoted cell. Check for a missing double quote.");
    if (field.length || row.length) { row.push(field); rows.push(row); }
    return rows.filter((r) => r.some((cell) => String(cell).trim() !== ""));
  }
  function rowsToObjects(rows) {
    const headers = rows[0].map((h) => String(h).trim());
    return rows.slice(1).map((r) => {
      const o = {};
      headers.forEach((h, i) => { if (h) o[h] = r[i] !== undefined ? String(r[i]) : ""; });
      return o;
    });
  }
  function csvCell(value) {
    const s = value === null || value === undefined ? "" : String(value);
    return /[",\n\r]/.test(s) ? '"' + s.replace(/"/g, '""') + '"' : s;
  }
  function toCSV(headers, rows) {
    return [headers.map(csvCell).join(",")].concat(rows.map((r) => headers.map((h) => csvCell(r[h])).join(","))).join("\r\n") + "\r\n";
  }
  function describeAdjustment(adj) {
    const label = Engine.ADJUSTMENT_LABELS[adj.type] || adj.type;
    const bits = [];
    if (adj.label) bits.push(adj.label);
    if (adj.amount !== undefined && adj.amount !== "") bits.push(money(adj.amount));
    if (adj.rate !== undefined && adj.rate !== "") bits.push("@" + adj.rate + "%" + (adj.months ? " for " + adj.months + " months" : ""));
    return label + (bits.length ? ": " + bits.join(" · ") : "") + ".";
  }
  function parseDatasetCSV(text) {
    const rows = parseCSV(text);
    if (rows.length < 2) throw new Error("The CSV needs a header row and at least one problem row.");
    const objs = rowsToObjects(rows);
    const required = ["id", "title", "trial_balance_json", "adjustments_json"];
    const missing = required.filter((k) => !(k in objs[0]));
    if (missing.length) throw new Error("Missing required column(s): " + missing.join(", ") + ". Download the sample CSV to see the expected schema.");
    const problems = [], errors = [], seen = new Set();
    objs.forEach((o, idx) => {
      const id = (o.id || "ROW" + (idx + 1)).trim();
      try {
        if (!String(o.title || "").trim()) throw new Error("title is empty");
        if (seen.has(id)) throw new Error("duplicate id '" + id + "'");
        let tb, adj;
        try { tb = JSON.parse(o.trial_balance_json || "[]"); } catch (e) { throw new Error("trial_balance_json is not valid JSON"); }
        try { adj = JSON.parse(o.adjustments_json || "[]"); } catch (e) { throw new Error("adjustments_json is not valid JSON"); }
        const proprietor = String(o.proprietor || "").trim();
        const solution = Engine.calculate(tb, adj, { proprietor });
        const concepts = String(o.concepts || "").split("|").map((s) => s.trim()).filter(Boolean);
        let adjText = String(o.adjustment_text || "").trim() ? String(o.adjustment_text).split("||").map((s) => s.trim()).filter(Boolean) : adj.map(describeAdjustment);
        seen.add(id);
        problems.push({
          id, title: String(o.title).trim(), business: String(o.business || proprietor || "Sole proprietor").trim(),
          proprietor, periodEnd: String(o.period_end || "").trim(), currency: String(o.currency || "INR").trim(),
          difficulty: normDiff(o.difficulty), topic: String(o.topic || "Final Accounts").trim(),
          source: String(o.source || "Uploaded CSV").trim(), concepts, scenario: String(o.scenario || "").trim(),
          adjustmentText: adjText, trialBalance: tb, adjustments: adj, solution, summary: solution.summary, custom: true
        });
      } catch (err) {
        errors.push({ id, message: err.message || String(err) });
      }
    });
    if (!problems.length) {
      const e = new Error("No valid problems were found. " + errors.slice(0, 2).map((x) => x.id + ": " + x.message).join(" · "));
      e.details = errors; throw e;
    }
    return { problems, errors };
  }
  function parseTrialBalanceCSV(text) {
    const rows = parseCSV(text);
    if (rows.length < 2) throw new Error("The trial balance CSV needs a header row and at least one account row.");
    const objs = rowsToObjects(rows);
    const missing = ["account", "debit", "credit", "group"].filter((k) => !(k in objs[0]));
    if (missing.length) throw new Error("Missing required column(s): " + missing.join(", ") + ". Use account, debit, credit, group and optional role.");
    const out = [];
    objs.forEach((o, idx) => {
      if (!String(o.account || "").trim()) return;
      out.push({ account: String(o.account).trim(), debit: String(o.debit || "").replace(/,/g, "").trim(),
        credit: String(o.credit || "").replace(/,/g, "").trim(), group: String(o.group || "").trim(),
        role: String(o.role || "").trim(), _rowId: "tb_" + Date.now().toString(36) + "_" + idx });
    });
    if (!out.length) throw new Error("No account rows were found in the CSV.");
    return out;
  }
  function downloadText(filename, text, mime) {
    const blob = new Blob([text], { type: (mime || "text/csv") + ";charset=utf-8" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a"); a.href = url; a.download = filename; document.body.appendChild(a); a.click();
    setTimeout(() => { URL.revokeObjectURL(url); a.remove(); }, 300);
  }
  function readFileText(file) {
    return new Promise((resolve, reject) => {
      if (!file) { reject(new Error("No file selected.")); return; }
      if (file.size > 8 * 1024 * 1024) { reject(new Error("That file is larger than 8 MB. Split it into smaller CSV files.")); return; }
      const reader = new FileReader();
      reader.onload = () => resolve(String(reader.result || ""));
      reader.onerror = () => reject(new Error("The file could not be read."));
      reader.readAsText(file);
    });
  }
  function wireDropzone(zone, input, onFile) {
    if (!zone || !input) return;
    zone.addEventListener("click", (e) => { if (e.target !== input) input.click(); });
    zone.addEventListener("keydown", (e) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); input.click(); } });
    input.addEventListener("change", () => { const f = input.files && input.files[0]; if (f) onFile(f, input); });
    ["dragenter", "dragover"].forEach((ev) => zone.addEventListener(ev, (e) => { e.preventDefault(); zone.classList.add("dragover"); }));
    ["dragleave", "drop"].forEach((ev) => zone.addEventListener(ev, (e) => { e.preventDefault(); zone.classList.remove("dragover"); }));
    zone.addEventListener("drop", (e) => { const f = e.dataTransfer && e.dataTransfer.files && e.dataTransfer.files[0]; if (f) onFile(f, input); });
  }

  // -------------------------------------------------------------------------
  // Worked-solution renderers (used by the calculator, previews and modal)
  // -------------------------------------------------------------------------
  function ledgerLineHTML(line) {
    const hasSubs = Array.isArray(line.sub_lines) && line.sub_lines.length > 0;
    const hint = line.hint ? "<span class=\"line-hint\">" + esc(line.hint) + "</span>" : "";
    let html = "";
    if (line.amount === 0 && hasSubs) {
      html += "<div class=\"ledger-row main\"><div><span>" + esc(line.label) + "</span>" + hint + "</div><div class=\"amt\"></div></div>";
    } else {
      html += "<div class=\"ledger-row main" + (line.category === "balancing" ? " balance" : "") + "\"><div><span>" + esc(line.label) + "</span>" + hint + "</div><div class=\"amt\">" + money(line.amount) + "</div></div>";
    }
    if (hasSubs) {
      line.sub_lines.forEach((s) => {
        html += "<div class=\"ledger-row sub" + (s.amount < 0 ? " neg" : "") + "\"><div>" + esc(s.label) + "</div><div class=\"amt\">" + signedAmount(s.amount) + "</div></div>";
      });
      html += "<div class=\"ledger-row net\"><div></div><div class=\"amt\">" + money(line.net) + "</div></div>";
    }
    return html;
  }
  function tSideHTML(heading, drcr, lines, total) {
    return "<div class=\"t-side\"><div class=\"t-side-head\"><span>" + (drcr ? "<span class=\"dr-cr\">" + esc(drcr) + "</span> " : "") + esc(heading) +
      "</span><span>Amount (₹)</span></div>" + lines.map(ledgerLineHTML).join("") +
      "<div class=\"ledger-total\"><span>Total</span><span class=\"amt\">" + money(total) + "</span></div></div>";
  }
  function sheetHTML(o) {
    return "<section class=\"sheet card\"><div class=\"sheet-head\"><div><h3>" + esc(o.title) + "</h3><p class=\"sheet-sub\">" +
      esc(o.subtitle) + "</p></div><span class=\"sheet-stamp\">✓ " + esc(o.stamp || "Balanced") + "</span></div>" +
      "<div class=\"t-account\">" + o.left + o.right + "</div><div class=\"sheet-foot\"><span>" + o.footLeft +
      "</span><span>" + o.footRight + "</span></div></section>";
  }
  function statementsHTML(problem, solution) {
    const s = solution.summary, period = problem.periodEnd || "";
    const trading = sheetHTML({
      title: "Trading Account", subtitle: "for the year ended " + period, stamp: "Gross profit " + money(solution.trading.gross_profit),
      left: tSideHTML("Particulars", "Dr.", solution.trading.debit, solution.trading.total_debit),
      right: tSideHTML("Particulars", "Cr.", solution.trading.credit, solution.trading.total_credit),
      footLeft: "Gross profit carried to Profit & Loss A/c: <b>" + money(solution.trading.gross_profit) + "</b>",
      footRight: "Sales: " + money(s.sales) + " · GP margin " + pct(s.gross_margin)
    });
    const pnl = sheetHTML({
      title: "Profit & Loss Account", subtitle: "for the year ended " + period, stamp: "Net profit " + money(solution.profitAndLoss.net_profit),
      left: tSideHTML("Particulars", "Dr.", solution.profitAndLoss.debit, solution.profitAndLoss.total_debit),
      right: tSideHTML("Particulars", "Cr.", solution.profitAndLoss.credit, solution.profitAndLoss.total_credit),
      footLeft: "Net profit transferred to Capital A/c: <b>" + money(solution.profitAndLoss.net_profit) + "</b>",
      footRight: s.net_profit < 0 ? "Net loss for the year" : "Net profit margin " + pct(s.net_margin)
    });
    const bs = sheetHTML({
      title: "Balance Sheet", subtitle: "as at " + period, stamp: "Total " + money(solution.balanceSheet.total),
      left: tSideHTML("Liabilities", "", solution.balanceSheet.liabilities, solution.balanceSheet.total_liabilities),
      right: tSideHTML("Assets", "", solution.balanceSheet.assets, solution.balanceSheet.total_assets),
      footLeft: "Capital and liabilities: <b>" + money(solution.balanceSheet.total_liabilities) + "</b>",
      footRight: "Assets: <b>" + money(solution.balanceSheet.total_assets) + "</b> · Difference ₹0"
    });
    return trading + pnl + bs;
  }
  function metricCardsHTML(problem, solution) {
    const s = solution.summary;
    return "<div class=\"metric-grid\">" +
      "<div class=\"metric-card accent\"><div class=\"k\">Gross profit</div><div class=\"v\">" + money(s.gross_profit) + "</div><div class=\"s\">GP margin " + pct(s.gross_margin) + "</div></div>" +
      "<div class=\"metric-card\"><div class=\"k\">Net profit</div><div class=\"v\">" + money(s.net_profit) + "</div><div class=\"s\">NP margin " + pct(s.net_margin) + "</div></div>" +
      "<div class=\"metric-card\"><div class=\"k\">Balance sheet total</div><div class=\"v\">" + money(s.balance_sheet_total) + "</div><div class=\"s\">Assets = equity + liabilities</div></div>" +
      "<div class=\"metric-card\"><div class=\"k\">Current ratio</div><div class=\"v\">" + (s.current_ratio === null ? "—" : Number(s.current_ratio).toFixed(2) + "×") + "</div><div class=\"s\">" + money(s.current_assets) + " ÷ " + money(s.current_liabilities) + "</div></div>" +
      "</div>";
  }
  function notesHTML(solution) {
    const notes = solution.workingNotes || [];
    if (!notes.length) return "<div class=\"card card-pad muted\">No year-end adjustments were required for this problem. The statements follow directly from the trial balance.</div>";
    return "<div class=\"notes-grid\">" + notes.map((n, i) =>
      "<div class=\"note-card\"><span class=\"note-num\">" + (i + 1) + "</span><div><h4>" + esc(n.title) + "</h4><p>" + esc(n.body) + "</p></div></div>"
    ).join("") + "</div>";
  }
  function trialBalanceHTML(tb) {
    const rows = tb.map((e) => {
      const dr = Number(e.debit) || 0, cr = Number(e.credit) || 0;
      return "<tr><td>" + esc(e.account) + "</td><td class=\"num\">" + (dr ? money(dr) : "—") + "</td><td class=\"num\">" + (cr ? money(cr) : "—") + "</td></tr>";
    }).join("");
    const drTotal = tb.reduce((s, e) => s + (Number(e.debit) || 0), 0);
    const crTotal = tb.reduce((s, e) => s + (Number(e.credit) || 0), 0);
    return "<table class=\"tb-question\"><thead><tr><th>Particulars</th><th class=\"num\">Debit</th><th class=\"num\">Credit</th></tr></thead><tbody>" + rows +
      "</tbody><tfoot><tr><td>Total</td><td class=\"num\">" + money(drTotal) + "</td><td class=\"num\">" + money(crTotal) + "</td></tr></tfoot></table>";
  }
  function adjustmentsListHTML(problem) {
    const items = (problem.adjustmentText && problem.adjustmentText.length) ? problem.adjustmentText : (problem.adjustments || []).map(describeAdjustment);
    return "<ol class=\"adjustment-list\">" + items.map((t) => "<li>" + esc(t) + "</li>").join("") + "</ol>";
  }
  function chartsMountHTML(id) { return "<div class=\"chart-grid\" id=\"" + id + "\"></div>"; }

  // Shared modal
  let modalNode = null;
  function closeModal() { if (modalNode) { modalNode.remove(); modalNode = null; document.body.style.overflow = ""; } }
  function openModal(opts) {
    closeModal();
    document.body.style.overflow = "hidden";
    const wrap = document.createElement("div");
    wrap.className = "modal-backdrop";
    wrap.innerHTML = "<div class=\"modal\" role=\"dialog\" aria-modal=\"true\" aria-label=\"" + esc(opts.title) + "\">" +
      "<div class=\"modal-head\"><div>" + (opts.eyebrow ? "<div class=\"eyebrow no-rule\">" + esc(opts.eyebrow) + "</div>" : "") +
      "<h3>" + esc(opts.title) + "</h3>" + (opts.sub ? "<div class=\"small muted\" style=\"margin-top:4px\">" + esc(opts.sub) + "</div>" : "") +
      "</div><button class=\"close-btn\" type=\"button\" aria-label=\"Close\">×</button></div>" +
      "<div class=\"modal-body\">" + (opts.html || "") + "</div></div>";
    wrap.addEventListener("click", (e) => { if (e.target === wrap) closeModal(); });
    wrap.querySelector(".close-btn").addEventListener("click", closeModal);
    document.body.appendChild(wrap); modalNode = wrap;
    const first = wrap.querySelector("button, a, input"); if (first) first.focus();
  }
  document.addEventListener("keydown", (e) => { if (e.key === "Escape") closeModal(); });

  function initNav() {
    const toggle = $(".nav-toggle"), links = $(".nav-links");
    if (!toggle || !links) return;
    const sidebarBody = $(".sidebar-body");
    const isOpen = () => links.classList.contains("open");
    function setOpen(open) {
      links.classList.toggle("open", open);
      if (sidebarBody) sidebarBody.classList.toggle("menu-open", open);
      document.body.classList.toggle("nav-open", open);
      toggle.setAttribute("aria-expanded", open ? "true" : "false");
    }
    toggle.addEventListener("click", (e) => { e.stopPropagation(); setOpen(!isOpen()); });
    document.addEventListener("click", (e) => {
      if (!isOpen()) return;
      if (links.contains(e.target) || toggle.contains(e.target) || (sidebarBody && sidebarBody.contains(e.target))) return;
      setOpen(false);
    });
    document.addEventListener("keydown", (e) => { if (e.key === "Escape" && isOpen()) { setOpen(false); toggle.focus(); } });
    $$("a", links).forEach((a) => a.addEventListener("click", () => setOpen(false)));
  }

  // -------------------------------------------------------------------------
  // Browse: search, filters, sort, pagination, upload & custom preview
  // -------------------------------------------------------------------------
  function initBrowse() {
    const tableBody = $("#problemTableBody");
    if (!tableBody) return;
    const state = { page: 1, pageSize: 4, search: "", difficulty: "all", topic: "all", concept: "all", sort: "order" };
    const presetQuery = (new URLSearchParams(window.location.search).get("q") || "").trim().slice(0, 80);
    if (presetQuery) state.search = presetQuery;
    const elSearch = $("#searchInput"), elDiff = $("#difficultyFilter"), elTopic = $("#topicFilter");
    const elConcept = $("#conceptFilter"), elSort = $("#sortSelect"), elPageSize = $("#pageSizeSelect");
    const elStats = $("#browseStats"), elCount = $("#resultCount"), elPager = $("#pagination");
    const elStatus = $("#datasetStatus"), elMessages = $("#uploadMessages");
    const problemUrl = (p) => BASE + "problems/" + encodeURIComponent(p.id) + ".html";
    const calcUrl = (p) => BASE + "calculator.html?problem=" + encodeURIComponent(p.id);

    function showMessage(type, title, items) {
      if (!elMessages) return;
      if (!type) { elMessages.innerHTML = ""; return; }
      const list = items && items.length ? "<ul>" + items.slice(0, 8).map((x) => "<li>" + esc(x) + "</li>").join("") + "</ul>" : "";
      elMessages.innerHTML = "<div class=\"alert alert-" + type + "\"><div><strong>" + esc(title) + "</strong>" + list + "</div></div>";
    }
    function renderStatus() {
      if (!elStatus) return;
      const meta = datasetMeta();
      if (!meta.custom) {
        elStatus.innerHTML = "<div class=\"dataset-status\"><div class=\"status-main\"><span class=\"dot\"></span><div><strong>" + esc(meta.sourceName) +
          "</strong> <span class=\"muted\">· " + meta.count + " problems · pre-generated from the CSV by build.py</span></div></div><a class=\"link-arrow\" href=\"" + BASE + "calculator.html\">Open calculator</a></div>";
        return;
      }
      const note = meta.persisted === false ? "in memory for this page only (dataset too large for browser storage)" :
        "saved in this browser" + (meta.savedAt ? " · " + fmtSaved(meta.savedAt) : "");
      elStatus.innerHTML = "<div class=\"dataset-status custom\"><div class=\"status-main\"><span class=\"dot dot-amber\"></span><div><strong>" + esc(meta.sourceName) +
        "</strong> <span class=\"muted\">· " + meta.count + " uploaded problem" + (meta.count === 1 ? "" : "s") + " · " + esc(note) +
        "</span></div></div><button class=\"btn btn-outline btn-sm\" id=\"resetDatasetBtn\" type=\"button\">Reset to built-in</button></div>";
    }
    function fillSelect(select, values, allLabel, current) {
      if (!select) return;
      select.innerHTML = "<option value=\"all\">" + esc(allLabel) + "</option>" + values.map((v) => "<option value=\"" + esc(v) + "\">" + esc(v) + "</option>").join("");
      select.value = values.includes(current) ? current : "all";
    }
    function syncFilterOptions(problems) {
      const topics = Array.from(new Set(problems.map((p) => p.topic).filter(Boolean))).sort();
      const concepts = Array.from(new Set(problems.flatMap((p) => p.concepts || []))).sort();
      fillSelect(elTopic, topics, "All topics", state.topic);
      fillSelect(elConcept, concepts, "All concepts", state.concept);
      if (!topics.includes(state.topic)) state.topic = "all";
      if (!concepts.includes(state.concept)) state.concept = "all";
      if (elDiff) elDiff.value = ["easy", "medium", "hard"].includes(state.difficulty) ? state.difficulty : "all";
      if (elSort) elSort.value = state.sort;
      if (elPageSize) elPageSize.value = String(state.pageSize);
    }
    function syncControls() {
      if (elSearch) elSearch.value = state.search;
      if (elDiff) elDiff.value = state.difficulty;
      if (elSort) elSort.value = state.sort;
      if (elPageSize) elPageSize.value = String(state.pageSize);
    }
    function filtered(problems) {
      const q = state.search.trim().toLowerCase();
      const order = new Map(problems.map((p, i) => [p.id, i]));
      const out = problems.filter((p) => {
        if (state.difficulty !== "all" && String(p.difficulty).toLowerCase() !== state.difficulty) return false;
        if (state.topic !== "all" && p.topic !== state.topic) return false;
        if (state.concept !== "all" && !(p.concepts || []).includes(state.concept)) return false;
        if (q) {
          const hay = [p.id, p.title, p.business, p.proprietor, p.topic, p.source, p.difficulty, (p.concepts || []).join(" ")].join(" ").toLowerCase();
          if (!hay.includes(q)) return false;
        }
        return true;
      });
      const cmp = {
        order: (a, b) => order.get(a.id) - order.get(b.id),
        title: (a, b) => a.title.localeCompare(b.title),
        net_profit: (a, b) => b.summary.net_profit - a.summary.net_profit,
        net_margin: (a, b) => b.summary.net_margin - a.summary.net_margin,
        gross_profit: (a, b) => b.summary.gross_profit - a.summary.gross_profit,
        sales: (a, b) => b.summary.sales - a.summary.sales,
        balance_sheet_total: (a, b) => b.summary.balance_sheet_total - a.summary.balance_sheet_total,
      };
      return out.sort(cmp[state.sort] || cmp.order);
    }
    function renderStats(problems) {
      if (!elStats) return;
      const n = problems.length;
      const avgMargin = n ? problems.reduce((s, p) => s + (Number(p.summary.net_margin) || 0), 0) / n : 0;
      const adjCount = problems.reduce((s, p) => s + (p.adjustments || []).length, 0);
      const balanced = problems.filter((p) => Math.abs((p.summary.total_debit || 0) - (p.summary.total_credit || 0)) <= 0.005).length;
      elStats.innerHTML =
        "<div class=\"mini-stat card\"><div class=\"k\">Problems in view</div><div class=\"v\">" + n + "</div><div class=\"d\">Trial balance + solution in each</div></div>" +
        "<div class=\"mini-stat card\"><div class=\"k\">Average net margin</div><div class=\"v\">" + pct(avgMargin) + "</div><div class=\"d\">Mean of each problem's NP / sales</div></div>" +
        "<div class=\"mini-stat card\"><div class=\"k\">Structured adjustments</div><div class=\"v\">" + adjCount + "</div><div class=\"d\">Auto-applied by the engine</div></div>" +
        "<div class=\"mini-stat card\"><div class=\"k\">Balanced balance sheets</div><div class=\"v\">" + balanced + " / " + n + "</div><div class=\"d\">Every statement ties to the paisa</div></div>";
    }
    function openPreview(p) {
      const html = "<div class=\"stack\">" +
        "<div class=\"alert alert-info\"><div><strong>Calculated live in your browser.</strong> This problem came from an uploaded CSV, so it has no pre-generated page. Use the calculator to edit it further or export its trial balance.</div></div>" +
        metricCardsHTML(p, p.solution) +
        "<div class=\"statement-stack\">" + statementsHTML(p, p.solution) + "</div>" +
        "<div><div class=\"section-head\" style=\"margin-bottom:14px\"><div><div class=\"eyebrow\">Working notes</div><h2 style=\"font-size:1.6rem;margin-top:6px\">How the numbers were built</h2></div></div>" + notesHTML(p.solution) + "</div>" +
        "<div class=\"row row-wrap\"><a class=\"btn btn-primary\" href=\"" + calcUrl(p) + "\">Open in calculator</a><button class=\"btn btn-outline\" type=\"button\" data-close-modal>Close preview</button></div>" +
        "</div>";
      openModal({ eyebrow: "Uploaded problem · " + p.id, title: p.title, sub: [p.business, p.periodEnd].filter(Boolean).join(" · "), html });
      $$("[data-close-modal]").forEach((b) => b.addEventListener("click", closeModal));
    }
    function rowHTML(p, idx) {
      const s = p.summary, isCustom = !!p.custom;
      const titleLink = isCustom
        ? "<a href=\"#\" data-preview=\"" + esc(p.id) + "\">" + esc(p.title) + "</a>"
        : "<a href=\"" + problemUrl(p) + "\">" + esc(p.title) + "</a>";
      const actions = isCustom
        ? "<button class=\"btn btn-soft btn-sm\" type=\"button\" data-preview=\"" + esc(p.id) + "\">Preview</button><a class=\"btn btn-outline btn-sm\" href=\"" + calcUrl(p) + "\">Calc</a>"
        : "<a class=\"btn btn-soft btn-sm\" href=\"" + problemUrl(p) + "\">View solution</a><a class=\"btn btn-outline btn-sm\" href=\"" + calcUrl(p) + "\">Calc</a>";
      const profitCls = (v) => (v < 0 ? "profit-neg" : "profit-pos");
      return "<tr>" +
        "<td class=\"title-cell\"><div class=\"row\" style=\"gap:8px;align-items:flex-start\"><span class=\"faint small mono\" style=\"padding-top:3px\">" + String(idx + 1).padStart(2, "0") + "</span><div>" + titleLink +
        "<div class=\"meta\"><span class=\"id-chip\">" + esc(p.id) + "</span><span>" + esc(p.business) + "</span><span>·</span><span>" + esc(p.periodEnd) + "</span></div></div></div></td>" +
        "<td><span class=\"pill " + diffClass(p.difficulty) + "\">" + esc(p.difficulty) + "</span><div class=\"tiny faint\" style=\"margin-top:4px\">" + esc(p.topic) + "</div></td>" +
        "<td class=\"num\">" + money(s.sales) + "</td>" +
        "<td class=\"num " + profitCls(s.gross_profit) + "\">" + money(s.gross_profit) + "</td>" +
        "<td class=\"num " + profitCls(s.net_profit) + "\">" + money(s.net_profit) + "</td>" +
        "<td class=\"num\"><span class=\"margin-pill\">" + pct(s.net_margin) + "</span></td>" +
        "<td><div class=\"cell-actions\">" + actions + "</div></td></tr>";
    }
    function renderPager(total, pages) {
      if (!elPager) return;
      const start = total ? (state.page - 1) * state.pageSize + 1 : 0;
      const end = Math.min(total, state.page * state.pageSize);
      let nums = "";
      const addBtn = (n) => { nums += "<button class=\"page-btn" + (n === state.page ? " active" : "") + "\" type=\"button\" data-page=\"" + n + "\" aria-label=\"Page " + n + "\">" + n + "</button>"; };
      if (pages <= 7) { for (let i = 1; i <= pages; i++) addBtn(i); }
      else {
        addBtn(1);
        if (state.page > 4) nums += "<span class=\"faint small\">…</span>";
        for (let i = Math.max(2, state.page - 1); i <= Math.min(pages - 1, state.page + 1); i++) addBtn(i);
        if (state.page < pages - 3) nums += "<span class=\"faint small\">…</span>";
        addBtn(pages);
      }
      elPager.innerHTML = "<div class=\"small muted\">Showing <b>" + start + "–" + end + "</b> of <b>" + total + "</b> problem" + (total === 1 ? "" : "s") + "</div>" +
        "<div class=\"page-btns\"><button class=\"page-btn\" type=\"button\" data-page=\"prev\"" + (state.page <= 1 ? " disabled" : "") + " aria-label=\"Previous page\">←</button>" + nums +
        "<button class=\"page-btn\" type=\"button\" data-page=\"next\"" + (state.page >= pages ? " disabled" : "") + " aria-label=\"Next page\">→</button></div>";
    }
    function renderTable(problems) {
      const all = filtered(problems);
      const pages = Math.max(1, Math.ceil(all.length / state.pageSize));
      if (state.page > pages) state.page = pages;
      if (state.page < 1) state.page = 1;
      const slice = all.slice((state.page - 1) * state.pageSize, state.page * state.pageSize);
      if (elCount) elCount.textContent = all.length === problems.length ? problems.length + " problems · all shown" : all.length + " of " + problems.length + " problems match your filters";
      if (!all.length) {
        tableBody.innerHTML = "<tr><td colspan=\"7\"><div class=\"empty-state\"><span class=\"emoji\">🔎</span><h3>No problems match those filters</h3><p>Try a different keyword, difficulty or concept — or clear the filters to see the full dataset.</p><button class=\"btn btn-primary btn-sm\" type=\"button\" id=\"emptyClearBtn\">Clear filters</button></div></td></tr>";
        const b = $("#emptyClearBtn"); if (b) b.addEventListener("click", clearFilters);
      } else {
        tableBody.innerHTML = slice.map((p) => rowHTML(p, problems.indexOf(p))).join("");
      }
      renderPager(all.length, pages);
    }
    function clearFilters() {
      state.search = ""; state.difficulty = "all"; state.topic = "all"; state.concept = "all"; state.sort = "order"; state.page = 1;
      syncControls(); renderAll();
    }
    function renderAll() {
      const problems = activeProblems();
      syncFilterOptions(problems);
      renderStatus();
      renderStats(problems);
      renderTable(problems);
    }
    // filter events
    if (elSearch) elSearch.addEventListener("input", debounce(() => { state.search = elSearch.value; state.page = 1; renderTable(activeProblems()); }, 110));
    if (elDiff) elDiff.addEventListener("change", () => { state.difficulty = elDiff.value; state.page = 1; renderTable(activeProblems()); });
    if (elTopic) elTopic.addEventListener("change", () => { state.topic = elTopic.value; state.page = 1; renderTable(activeProblems()); });
    if (elConcept) elConcept.addEventListener("change", () => { state.concept = elConcept.value; state.page = 1; renderTable(activeProblems()); });
    if (elSort) elSort.addEventListener("change", () => { state.sort = elSort.value; state.page = 1; renderTable(activeProblems()); });
    if (elPageSize) elPageSize.addEventListener("change", () => { const v = elPageSize.value; state.pageSize = v === "all" ? 9999 : Number(v) || 4; state.page = 1; renderTable(activeProblems()); });
    const clearBtn = $("#clearFiltersBtn"); if (clearBtn) clearBtn.addEventListener("click", clearFilters);
    // table actions & pagination (delegated)
    tableBody.addEventListener("click", (e) => {
      const prev = e.target.closest("[data-preview]");
      if (prev) {
        e.preventDefault();
        const p = activeProblems().find((x) => x.id === prev.getAttribute("data-preview"));
        if (p) openPreview(p);
      }
    });
    if (elPager) elPager.addEventListener("click", (e) => {
      const btn = e.target.closest("[data-page]"); if (!btn || btn.disabled) return;
      const v = btn.getAttribute("data-page");
      if (v === "prev") state.page -= 1; else if (v === "next") state.page += 1; else state.page = Number(v) || 1;
      renderTable(activeProblems());
      const table = $(".table-card"); if (table) table.scrollIntoView({ behavior: "smooth", block: "nearest" });
    });
    if (elStatus) elStatus.addEventListener("click", (e) => {
      if (e.target.closest("#resetDatasetBtn")) {
        clearStored(); state.page = 1; state.difficulty = "all"; state.topic = "all"; state.concept = "all"; state.search = ""; state.sort = "order";
        syncControls(); showMessage(null); renderAll(); toast("Restored the built-in dataset.", "success");
      }
    });
    // upload
    const fileInput = $("#datasetFileInput"), zone = $("#uploadZone");
    function handleFile(file, input) {
      readFileText(file).then((text) => {
        const parsed = parseDatasetCSV(text);
        const persisted = storeDataset(parsed.problems, file.name);
        state.search = ""; state.difficulty = "all"; state.topic = "all"; state.concept = "all"; state.sort = "order"; state.page = 1;
        syncControls(); renderAll();
        if (parsed.errors.length) {
          showMessage("warning", "Loaded " + parsed.problems.length + " problem" + (parsed.problems.length === 1 ? "" : "s") + " from " + file.name + "; skipped " + parsed.errors.length + " row" + (parsed.errors.length === 1 ? "" : "s") + ".",
            parsed.errors.map((x) => x.id + ": " + x.message));
          toast("Loaded " + parsed.problems.length + " problems; " + parsed.errors.length + " row(s) skipped.", "warn", 6000);
        } else {
          showMessage("success", "Loaded " + parsed.problems.length + " problem" + (parsed.problems.length === 1 ? "" : "s") + " from " + file.name + ". " + (persisted ? "Saved in this browser for Browse, Insights and Calculator." : "Dataset is large, so it is kept in memory for this page only."), []);
          toast("Dataset loaded — " + parsed.problems.length + " problem" + (parsed.problems.length === 1 ? "" : "s") + " recalculated.", "success");
        }
      }).catch((err) => {
        const details = err.details ? err.details.map((x) => x.id + ": " + x.message) : [];
        showMessage("error", "Could not load " + file.name + ": " + (err.message || "unknown error"), details);
        toast("Upload failed — check the CSV format.", "error");
      }).finally(() => { if (input) input.value = ""; });
    }
    wireDropzone(zone, fileInput, handleFile);
    syncControls();
    renderAll();
  }

  // -------------------------------------------------------------------------
  // Auto-calculator: editable trial balance + adjustments, live statements
  // -------------------------------------------------------------------------
  function initCalculator() {
    const tbBody = $("#tbBody");
    if (!tbBody) return;
    const tbTotals = $("#tbTotals"), adjList = $("#adjList"), calcOutput = $("#calcOutput");
    const exampleSelect = $("#calcExample"), adjTypeSelect = $("#adjTypeSelect");
    let rows = [], adjustments = [], currentProblem = null, seq = 0;

    const inputVal = (v) => (v === undefined || v === null || v === "" || Number(v) === 0) ? "" : String(v);
    const rawVal = (v) => (v === undefined || v === null) ? "" : String(v);
    function parseInputNum(v) { const n = Number(String(v === undefined || v === null ? "" : v).replace(/[,₹\s]/g, "")); return isFinite(n) ? n : 0; }
    function targetsFor(groups) {
      return rows.filter((r) => r.account && r.account.trim() && groups.includes(r.group))
        .map((r) => ({ key: r.role || Engine.slug(r.account), label: r.account.trim(), group: r.group }));
    }
    function engineTB() {
      return rows.map((r) => ({ account: String(r.account || "").trim(), debit: r.debit === "" || r.debit === undefined ? 0 : r.debit,
        credit: r.credit === "" || r.credit === undefined ? 0 : r.credit, group: r.group, role: r.role || "" }));
    }
    function defaultAdjustment(type) {
      if (type === "outstanding_expense" || type === "prepaid_expense") {
        const t = targetsFor(["direct_expense", "expense"]); return { type, target: t.length ? t[0].key : "", amount: "", label: "" };
      }
      if (type === "depreciation") {
        const t = targetsFor(["fixed_asset"]); return { type, target: t.length ? t[0].key : "", rate: 10, months: 12 };
      }
      if (type === "credit_purchase") {
        const a = targetsFor(["fixed_asset"]), l = targetsFor(["current_liability"]);
        return { type, target: a.length ? a[0].key : "", liability: l.length ? l[0].key : "", amount: "", rate: 10, months: 12, label: "" };
      }
      if (type === "provision_for_doubtful_debts") return { type, rate: 5 };
      if (type === "manager_commission") return { type, rate: 10 };
      if (type === "accrued_income") {
        const t = targetsFor(["other_income"]); return { type, target: t.length ? t[0].key : "", amount: "", label: "" };
      }
      return { type, amount: "" };
    }

    // ---- trial balance editor --------------------------------------------
    function groupOptions(selected) {
      return Object.keys(Engine.GROUP_LABELS).map((k) => "<option value=\"" + k + "\"" + (k === selected ? " selected" : "") + ">" + esc(Engine.GROUP_LABELS[k]) + "</option>").join("");
    }
    function renderTB() {
      tbBody.innerHTML = rows.map((r, idx) =>
        "<tr data-rowid=\"" + esc(r._rowId) + "\">" +
        "<td><input class=\"input account-input\" data-field=\"account\" value=\"" + esc(r.account || "") + "\" placeholder=\"Account name\" aria-label=\"Account name, row " + (idx + 1) + "\" autocomplete=\"off\"></td>" +
        "<td class=\"num-input\"><input class=\"input\" style=\"text-align:right\" data-field=\"debit\" value=\"" + esc(inputVal(r.debit)) + "\" inputmode=\"decimal\" placeholder=\"0\" aria-label=\"Debit, row " + (idx + 1) + "\"></td>" +
        "<td class=\"num-input\"><input class=\"input\" style=\"text-align:right\" data-field=\"credit\" value=\"" + esc(inputVal(r.credit)) + "\" inputmode=\"decimal\" placeholder=\"0\" aria-label=\"Credit, row " + (idx + 1) + "\"></td>" +
        "<td class=\"group-cell\"><select class=\"select\" data-field=\"group\" title=\"" + esc(Engine.GROUP_LABELS[r.group] || "") + "\" aria-label=\"Group, row " + (idx + 1) + "\">" + groupOptions(r.group) + "</select></td>" +
        "<td><button class=\"row-del\" type=\"button\" data-row-del title=\"Remove this row\" aria-label=\"Remove row " + (idx + 1) + "\">×</button></td></tr>"
      ).join("");
      if (!rows.length) tbBody.innerHTML = "<tr><td colspan=\"5\" class=\"muted small\" style=\"padding:18px;text-align:center\">No rows yet. Add a trial balance row to begin.</td></tr>";
    }
    function updateTotals() {
      if (!tbTotals) return;
      const dr = rows.reduce((s, r) => s + parseInputNum(r.debit), 0);
      const cr = rows.reduce((s, r) => s + parseInputNum(r.credit), 0);
      const diff = Engine.r2(dr - cr), ok = Math.abs(diff) <= 0.005;
      tbTotals.innerHTML = "<span>Total debit <b>" + money(dr) + "</b></span><span>Total credit <b>" + money(cr) + "</b></span>" +
        "<span class=\"balance-chip " + (ok ? "ok" : "bad") + "\">" + (ok ? "✓ Balanced" : "Out of balance by " + money(Math.abs(diff))) + "</span>";
    }
    tbBody.addEventListener("input", (e) => {
      const el = e.target.closest("[data-field]"); if (!el) return;
      const tr = el.closest("tr[data-rowid]"); const row = rows.find((r) => r._rowId === tr.getAttribute("data-rowid")); if (!row) return;
      const field = el.getAttribute("data-field"); if (field === "group") return;
      row[field] = el.value; if (field === "account") refreshAdjTargets(); recalc();
    });
    tbBody.addEventListener("change", (e) => {
      const el = e.target.closest("[data-field]"); if (!el || el.getAttribute("data-field") !== "group") return;
      const tr = el.closest("tr[data-rowid]"); const row = rows.find((r) => r._rowId === tr.getAttribute("data-rowid")); if (!row) return;
      row.group = el.value; el.title = Engine.GROUP_LABELS[el.value] || ""; refreshAdjTargets(); recalc();
    });
    tbBody.addEventListener("click", (e) => {
      const del = e.target.closest("[data-row-del]"); if (!del) return;
      const tr = del.closest("tr[data-rowid]"); const id = tr.getAttribute("data-rowid");
      rows = rows.filter((r) => r._rowId !== id); renderTB(); refreshAdjTargets(); recalc();
    });
    const addRowBtn = $("#tbAddRowBtn");
    if (addRowBtn) addRowBtn.addEventListener("click", () => {
      const id = "tb_new_" + (++seq);
      rows.push({ _rowId: id, account: "", debit: "", credit: "", group: "expense", role: "" });
      renderTB(); refreshAdjTargets(); recalc();
      const input = tbBody.querySelector("tr[data-rowid=\"" + id + "\"] .account-input"); if (input) input.focus();
    });

    // ---- adjustments editor ----------------------------------------------
    function adjTypeOptions(selected) {
      return Engine.ADJUSTMENT_TYPES.map((t) => "<option value=\"" + t + "\"" + (t === selected ? " selected" : "") + ">" + esc(Engine.ADJUSTMENT_LABELS[t]) + "</option>").join("");
    }
    function textField(label, field, value, opts) {
      opts = opts || {};
      return "<div class=\"field" + (opts.full ? " full" : "") + "\"><label>" + esc(label) + "</label><input class=\"input\" type=\"" + (opts.type || "text") + "\" data-adj-field=\"" + field + "\" value=\"" + esc(rawVal(value)) + "\"" +
        (opts.placeholder ? " placeholder=\"" + esc(opts.placeholder) + "\"" : "") + (opts.extra || "") + "></div>";
    }
    function targetField(label, field, groups, value) {
      const opts = targetsFor(groups);
      if (value && !opts.some((o) => o.key === value)) opts.unshift({ key: value, label: "⚠ " + value + " (account not found)", group: "" });
      const options = opts.length ? opts.map((o) => "<option value=\"" + esc(o.key) + "\"" + (o.key === value ? " selected" : "") + ">" + esc(o.label) + "</option>").join("")
        : "<option value=\"\">No eligible account in the trial balance</option>";
      return "<div class=\"field full\"><label>" + esc(label) + "</label><select class=\"select\" data-adj-field=\"" + field + "\">" + options + "</select></div>";
    }
    function fieldsForAdj(a) {
      const help = (text) => "<div style=\"grid-column:1 / -1;font-size:.74rem;color:var(--ink-faint);line-height:1.5\">" + esc(text) + "</div>";
      const num = " step=\"any\" min=\"0\" inputmode=\"decimal\"";
      switch (a.type) {
        case "outstanding_expense":
          return targetField("Expense account", "target", ["direct_expense", "expense"], a.target) +
            textField("Amount (₹)", "amount", a.amount, { type: "number", placeholder: "e.g. 1000", extra: num }) +
            textField("Liability label", "label", a.label, { placeholder: "e.g. Outstanding Rent" });
        case "prepaid_expense":
          return targetField("Expense account", "target", ["direct_expense", "expense"], a.target) +
            textField("Amount (₹)", "amount", a.amount, { type: "number", placeholder: "e.g. 500", extra: num }) +
            textField("Asset label", "label", a.label, { placeholder: "e.g. Prepaid Insurance" });
        case "depreciation":
          return targetField("Fixed asset", "target", ["fixed_asset"], a.target) +
            textField("Rate (% p.a.)", "rate", a.rate, { type: "number", placeholder: "e.g. 10", extra: num }) +
            textField("Months (1–12)", "months", a.months, { type: "number", placeholder: "12", extra: " step=\"1\" min=\"1\" max=\"12\" inputmode=\"numeric\"" });
        case "credit_purchase":
          return targetField("Fixed asset purchased", "target", ["fixed_asset"], a.target) +
            targetField("Creditor / liability account", "liability", ["current_liability"], a.liability) +
            textField("Cost (₹)", "amount", a.amount, { type: "number", placeholder: "e.g. 800", extra: num }) +
            textField("Depreciation rate (% p.a.)", "rate", a.rate, { type: "number", placeholder: "0 or e.g. 10", extra: num }) +
            textField("Months held (1–12)", "months", a.months, { type: "number", placeholder: "12", extra: " step=\"1\" min=\"1\" max=\"12\" inputmode=\"numeric\"" }) +
            textField("Description", "label", a.label, { placeholder: "e.g. Purchased on 1.10.2015" });
        case "goods_for_personal_use":
          return textField("Cost of goods taken (₹)", "amount", a.amount, { type: "number", placeholder: "e.g. 220", extra: num, full: true }) +
            help("Deducted from Purchases in the Trading A/c and from Capital in the Balance Sheet.");
        case "provision_for_doubtful_debts":
          return textField("Rate (% of debtors)", "rate", a.rate, { type: "number", placeholder: "e.g. 5", extra: num, full: true }) +
            help("The new provision is applied to Sundry Debtors. Any old reserve and bad debts in the trial balance are adjusted automatically.");
        case "manager_commission":
          return textField("Rate (% of profit after commission)", "rate", a.rate, { type: "number", placeholder: "e.g. 10", extra: num, full: true }) +
            help("Commission = profit before commission × rate ÷ (100 + rate), rounded to the nearest rupee.");
        case "closing_stock":
          return textField("Closing stock (₹)", "amount", a.amount, { type: "number", placeholder: "e.g. 14000", extra: num, full: true }) +
            help("Use only when closing stock is not already included as a Stock row in the trial balance.");
        case "accrued_income":
          return targetField("Income account", "target", ["other_income"], a.target) +
            textField("Amount (₹)", "amount", a.amount, { type: "number", placeholder: "e.g. 1200", extra: num }) +
            textField("Asset label", "label", a.label, { placeholder: "e.g. Accrued Interest" });
        default:
          return "";
      }
    }
    function adjTargetGroups(a, field) {
      if (field === "target") {
        if (a.type === "outstanding_expense" || a.type === "prepaid_expense") return ["direct_expense", "expense"];
        if (a.type === "depreciation" || a.type === "credit_purchase") return ["fixed_asset"];
        if (a.type === "accrued_income") return ["other_income"];
      }
      if (field === "liability" && a.type === "credit_purchase") return ["current_liability"];
      return null;
    }
    // Keep adjustment account pickers in sync when trial-balance rows are added, renamed, regrouped or removed.
    function refreshAdjTargets() {
      if (!adjList) return;
      adjList.querySelectorAll(".adjustment-card").forEach((card) => {
        const idx = Number(card.getAttribute("data-adj-index"));
        const a = adjustments[idx]; if (!a) return;
        card.querySelectorAll("select[data-adj-field]").forEach((sel) => {
          const field = sel.getAttribute("data-adj-field");
          const groups = adjTargetGroups(a, field); if (!groups) return;
          const current = a[field] || "";
          const opts = targetsFor(groups);
          const valid = current && opts.some((o) => o.key === current);
          const list = (!valid && current ? [{ key: current, label: "⚠ " + current + " (account not found)" }] : []).concat(opts);
          let chosen = current;
          if (!current && opts.length) { chosen = opts[0].key; a[field] = chosen; }
          sel.innerHTML = list.length
            ? list.map((o) => "<option value=\"" + esc(o.key) + "\"" + (o.key === chosen ? " selected" : "") + ">" + esc(o.label) + "</option>").join("")
            : "<option value=\"\">No eligible account in the trial balance</option>";
          sel.value = list.length ? chosen : "";
        });
      });
    }
    function renderAdjustments() {
      if (!adjList) return;
      adjList.innerHTML = adjustments.length ? adjustments.map((a, i) =>
        "<div class=\"adjustment-card\" data-adj-index=\"" + i + "\"><div class=\"adj-head\"><span class=\"adj-index\">Adjustment " + String(i + 1).padStart(2, "0") +
        " · " + esc(Engine.ADJUSTMENT_LABELS[a.type] || a.type) + "</span><button class=\"adj-remove\" type=\"button\" data-adj-remove=\"" + i + "\" title=\"Remove adjustment\" aria-label=\"Remove adjustment " + (i + 1) + "\">×</button></div>" +
        "<div class=\"adj-fields\"><div class=\"field full\"><label>Type</label><select class=\"select\" data-adj-field=\"type\">" + adjTypeOptions(a.type) + "</select></div>" +
        fieldsForAdj(a) + "</div></div>"
      ).join("") : "<div class=\"adj-empty\"><p>No adjustments yet. Add year-end items such as outstanding expenses, depreciation, a provision for doubtful debts or manager's commission.</p><button class=\"btn btn-outline btn-sm\" type=\"button\" id=\"adjEmptyAdd\">Add your first adjustment</button></div>";
      const badge = $("#adjCount"); if (badge) badge.textContent = adjustments.length + (adjustments.length === 1 ? " item" : " items");
      const emptyAdd = $("#adjEmptyAdd"); if (emptyAdd) emptyAdd.addEventListener("click", addAdjustment);
      refreshAdjTargets();
    }
    function addAdjustment() {
      const sel = $("#adjTypeSelect"); const type = sel ? sel.value : "outstanding_expense";
      adjustments.push(defaultAdjustment(type)); renderAdjustments(); recalc();
      if (adjList) { const cards = adjList.querySelectorAll(".adjustment-card"); const last = cards[cards.length - 1]; if (last) last.scrollIntoView({ behavior: "smooth", block: "nearest" }); }
    }
    if (adjTypeSelect) {
      adjTypeSelect.innerHTML = adjTypeOptions("outstanding_expense");
      const addBtn = $("#adjAddBtn"); if (addBtn) addBtn.addEventListener("click", addAdjustment);
    }
    if (adjList) {
      adjList.addEventListener("input", (e) => {
        const el = e.target.closest("[data-adj-field]"); if (!el) return;
        const card = el.closest(".adjustment-card"); if (!card) return;
        const idx = Number(card.getAttribute("data-adj-index")); const field = el.getAttribute("data-adj-field");
        if (field === "type" || !adjustments[idx]) return;
        adjustments[idx][field] = el.value; recalc();
      });
      adjList.addEventListener("change", (e) => {
        const el = e.target.closest("[data-adj-field]"); if (!el) return;
        const card = el.closest(".adjustment-card"); if (!card) return;
        const idx = Number(card.getAttribute("data-adj-index")); const field = el.getAttribute("data-adj-field");
        if (field === "type") { adjustments[idx] = defaultAdjustment(el.value); renderAdjustments(); recalc(); }
        else if (el.tagName === "SELECT" && adjustments[idx]) { adjustments[idx][field] = el.value; recalc(); }
      });
      adjList.addEventListener("click", (e) => {
        const btn = e.target.closest("[data-adj-remove]"); if (!btn) return;
        adjustments.splice(Number(btn.getAttribute("data-adj-remove")), 1); renderAdjustments(); recalc();
      });
    }

    // ---- live calculation -------------------------------------------------
    function renderCalcError(message) {
      if (!calcOutput) return;
      calcOutput.innerHTML = "<div class=\"alert alert-error\"><div><strong>Can’t build the final accounts yet.</strong><div style=\"margin-top:4px\">" + esc(message) + "</div></div></div>" +
        "<div class=\"card calc-placeholder\"><h3>Waiting for valid inputs</h3><p>Fix the trial balance or adjustments and the statements will reappear automatically. Nothing is uploaded to a server — every calculation happens in this browser.</p></div>";
    }
    function recalc() {
      updateTotals();
      if (!calcOutput) return;
      try {
        const tb = engineTB();
        const proprietor = currentProblem ? currentProblem.proprietor : "";
        const solution = Engine.calculate(tb, adjustments, { proprietor });
        const ctx = { periodEnd: currentProblem ? currentProblem.periodEnd : "the current period", proprietor };
        const ctxLabel = currentProblem
          ? esc(currentProblem.id + " · " + currentProblem.title + (currentProblem.business ? " · " + currentProblem.business : ""))
          : "Custom trial balance";
        calcOutput.innerHTML =
          "<div class=\"calc-meta\"><span class=\"small muted\"><strong style=\"color:var(--ink)\">" + ctxLabel + "</strong> · live result as you edit</span><span class=\"pill pill-green\">✓ Statements balanced</span></div>" +
          metricCardsHTML(ctx, solution) +
          "<div class=\"statement-stack\">" + statementsHTML(ctx, solution) + "</div>" +
          "<section class=\"card calc-panel\"><div class=\"calc-section-head\"><div><h3>Visual read</h3><div class=\"small muted\">A quick picture of the numbers you just produced.</div></div></div><div class=\"calc-panel-body\"><div class=\"chart-grid\" id=\"calcCharts\"></div></div></section>" +
          "<section class=\"card calc-panel\"><div class=\"calc-section-head\"><div><h3>Working notes</h3><div class=\"small muted\">Formulas and double-entry logic generated from your adjustments.</div></div></div><div class=\"calc-panel-body\">" + notesHTML(solution) + "</div></section>";
        const charts = $("#calcCharts"); if (charts) renderChartsInto(charts, ctx, solution);
      } catch (err) {
        renderCalcError(err && err.message ? err.message : String(err));
      }
    }

    // ---- loading, examples & CSV import/export ----------------------------
    function toRow(e) {
      const d = Number(e.debit) || 0, c = Number(e.credit) || 0;
      return { _rowId: "tb_row_" + (++seq), account: String(e.account || ""), debit: d === 0 ? "" : d, credit: c === 0 ? "" : c,
        group: e.group || "expense", role: e.role || "" };
    }
    function loadProblem(p) {
      if (!p) return;
      currentProblem = p;
      rows = (p.trialBalance || []).map(toRow);
      adjustments = (p.adjustments || []).map((a) => Object.assign({}, a));
      renderTB(); renderAdjustments(); recalc();
    }
    function populateExamples(wantedId) {
      if (!exampleSelect) return;
      const probs = activeProblems();
      exampleSelect.innerHTML = probs.map((p) => "<option value=\"" + esc(p.id) + "\">" + esc(p.id) + " · " + esc(p.title) + (p.custom ? " (uploaded)" : "") + "</option>").join("") +
        "<option value=\"__custom\">Custom / uploaded trial balance</option>";
      const ids = Array.from(exampleSelect.options).map((o) => o.value);
      exampleSelect.value = wantedId && ids.includes(wantedId) ? wantedId : (probs[0] ? probs[0].id : "__custom");
    }
    const initialParams = new URLSearchParams(window.location.search);
    const wantedId = initialParams.get("problem");
    const initialList = activeProblems();
    let initial = (wantedId && initialList.find((p) => p.id === wantedId)) || initialList.find((p) => p.id === "IL12") || initialList[0] || null;
    populateExamples(initial ? initial.id : "__custom");
    if (initial) loadProblem(initial);
    else { rows = []; adjustments = []; renderTB(); renderAdjustments(); recalc(); }
    if (wantedId && (!initial || initial.id !== wantedId)) toast("Problem '" + wantedId + "' is not in the active dataset — loaded a default example instead.", "warn", 5200);

    if (exampleSelect) exampleSelect.addEventListener("change", () => {
      if (exampleSelect.value === "__custom") return;
      const p = activeProblems().find((x) => x.id === exampleSelect.value);
      if (p) { loadProblem(p); toast("Loaded “" + p.title + "”.", "success", 2600); }
    });
    const resetBtn = $("#calcResetBtn");
    if (resetBtn) resetBtn.addEventListener("click", () => {
      if (currentProblem) { loadProblem(currentProblem); toast("Restored “" + currentProblem.title + "” to its original values.", "success", 2800); return; }
      const first = activeProblems()[0]; if (first) { populateExamples(first.id); loadProblem(first); toast("Loaded “" + first.title + "”.", "success", 2600); }
    });
    const tbUpload = $("#tbUploadBtn"), tbInput = $("#tbFileInput"), tbDownload = $("#tbDownloadBtn");
    if (tbUpload && tbInput) tbUpload.addEventListener("click", () => { tbInput.value = ""; tbInput.click(); });
    if (tbInput) tbInput.addEventListener("change", () => {
      const f = tbInput.files && tbInput.files[0]; if (!f) return;
      readFileText(f).then((text) => {
        const loaded = parseTrialBalanceCSV(text);
        rows = loaded; adjustments = []; currentProblem = null;
        renderTB(); renderAdjustments();
        if (exampleSelect) {
          if (!Array.from(exampleSelect.options).some((o) => o.value === "__custom")) {
            const o = document.createElement("option"); o.value = "__custom"; o.textContent = "Custom / uploaded trial balance"; exampleSelect.appendChild(o);
          }
          exampleSelect.value = "__custom";
        }
        recalc();
        toast("Trial balance loaded (" + loaded.length + " rows). Adjustments cleared — add any year-end items on the left.", "success", 5200);
      }).catch((err) => toast("Could not load the trial balance CSV: " + (err.message || "unknown error"), "error", 6000))
        .finally(() => { tbInput.value = ""; });
    });
    if (tbDownload) tbDownload.addEventListener("click", () => {
      if (!rows.length) { toast("There are no trial balance rows to export yet.", "warn"); return; }
      const data = rows.map((r) => ({ account: String(r.account || "").trim(), debit: parseInputNum(r.debit) || "", credit: parseInputNum(r.credit) || "", group: r.group || "", role: r.role || "" }));
      const csv = toCSV(["account", "debit", "credit", "group", "role"], data);
      const name = "trial_balance_" + (currentProblem ? currentProblem.id : "custom") + ".csv";
      downloadText(name, csv, "text/csv");
      toast("Downloaded " + name + " — reuse it with the Upload trial balance CSV button.", "success", 4200);
    });
  }

  // -------------------------------------------------------------------------
  // SVG charts (no chart library)
  // -------------------------------------------------------------------------
  const PALETTE = [COLORS.amber, COLORS.green, COLORS.blue, COLORS.sand, COLORS.sky, COLORS.red];
  function niceMax(v) {
    if (!(v > 0)) return 1;
    const pow = Math.pow(10, Math.floor(Math.log10(v))), n = v / pow;
    let m;
    if (n <= 1) m = 1; else if (n <= 1.5) m = 1.5; else if (n <= 2) m = 2;
    else if (n <= 2.5) m = 2.5; else if (n <= 5) m = 5; else m = 10;
    return m * pow;
  }
  function emptyChart(message) { return "<div class=\"muted small\" style=\"padding:26px 8px;text-align:center\">" + esc(message) + "</div>"; }
  function svgOpen(w, h, label) { return "<svg viewBox=\"0 0 " + w + " " + h + "\" role=\"img\" aria-label=\"" + esc(label) + "\" style=\"width:100%;height:auto\">"; }

  function waterfallSVG(sol) {
    const s = sol.summary, sales = s.sales;
    if (!(sales > 0)) return emptyChart("Add sales to see the profit bridge.");
    const gp = s.gross_profit, np = s.net_profit;
    const steps = [
      { label: "Sales", from: 0, to: sales, kind: "total", color: COLORS.green, full: "Sales" },
      { label: "Direct costs", from: sales, to: gp, kind: "delta", color: gp <= sales ? COLORS.amber : COLORS.greenBright, full: "Direct costs (net)" },
      { label: "Gross profit", from: 0, to: gp, kind: "total", color: COLORS.greenBright, full: "Gross profit" },
      { label: "Expenses (net)", from: gp, to: np, kind: "delta", color: np <= gp ? COLORS.red : COLORS.greenBright, full: "Net expenses after other income" },
      { label: "Net profit", from: 0, to: np, kind: "total", color: COLORS.ink, full: "Net profit" }
    ];
    const lowRaw = Math.min(0, gp, np), highRaw = Math.max(0, sales, gp, np);
    const yMin = lowRaw < 0 ? -niceMax(-lowRaw) : 0, yMax = niceMax(highRaw);
    const W = 460, H = 258, left = 54, right = 10, top = 26, bottom = 42;
    const plotW = W - left - right, plotH = H - top - bottom, slot = plotW / steps.length, barW = Math.min(48, slot * 0.55);
    const y = (v) => top + (yMax - v) / (yMax - yMin) * plotH;
    let out = "";
    [yMax, (yMax + yMin) / 2, yMin].forEach((tick, i) => {
      const yy = y(tick);
      out += "<line x1=\"" + left + "\" y1=\"" + yy + "\" x2=\"" + (W - right) + "\" y2=\"" + yy + "\" stroke=\"#E6DAC6\" stroke-width=\"1\"/>";
      if (i === 0 || i === 2) out += "<text x=\"" + (left - 7) + "\" y=\"" + (yy + 3.5) + "\" text-anchor=\"end\" font-size=\"9.5\" fill=\"" + COLORS.faint + "\">" + compactMoney(tick) + "</text>";
    });
    out += "<line x1=\"" + left + "\" y1=\"" + y(0) + "\" x2=\"" + (W - right) + "\" y2=\"" + y(0) + "\" stroke=\"#A8977F\" stroke-width=\"1.2\"/>";
    steps.forEach((st, i) => {
      const x = left + i * slot + (slot - barW) / 2, cx = x + barW / 2;
      const y1 = y(Math.max(st.from, st.to)), y2 = y(Math.min(st.from, st.to));
      const h = Math.max(2, y2 - y1), yy = Math.min(y1, y2);
      const raw = st.kind === "total" ? st.to : st.to - st.from;
      const ty = yy - 7 >= 11 ? yy - 7 : y2 + 13;
      out += "<g class=\"chart-tip\"><title>" + esc(st.full + ": " + money(st.kind === "total" ? st.to : st.to - st.from)) + "</title>" +
        "<rect x=\"" + x + "\" y=\"" + yy + "\" width=\"" + barW + "\" height=\"" + h + "\" rx=\"5\" fill=\"" + st.color + "\"/>" +
        "<text x=\"" + cx + "\" y=\"" + ty + "\" text-anchor=\"middle\" font-size=\"10\" font-weight=\"700\" fill=\"" + COLORS.ink + "\">" + compactMoney(raw) + "</text>" +
        "<text x=\"" + cx + "\" y=\"" + (H - 22) + "\" text-anchor=\"middle\" font-size=\"10\" fill=\"" + COLORS.ink + "\">" + esc(st.label) + "</text></g>";
      if (i < steps.length - 1) {
        const ny = y(st.to);
        out += "<line x1=\"" + (x + barW) + "\" y1=\"" + ny + "\" x2=\"" + (x + slot) + "\" y2=\"" + ny + "\" stroke=\"#E6DAC6\" stroke-width=\"1\" stroke-dasharray=\"3 3\"/>";
      }
    });
    return svgOpen(W, H, "Profit bridge from sales to net profit") + out + "</svg>";
  }

  function hbarSVG(items, opts) {
    opts = opts || {};
    if (!items.length) return emptyChart(opts.emptyText || "Nothing to chart yet.");
    const width = opts.width || 380, rowH = opts.rowH || 28, top = 4, left = opts.labelWidth || 148, right = opts.rightPad || 58;
    const max = Math.max.apply(null, items.map((i) => Math.abs(i.value)).concat([1]));
    const barW = width - left - right, height = top + items.length * rowH + 4;
    let out = "";
    items.forEach((it, i) => {
      const y = top + i * rowH, w = Math.max(3, barW * Math.abs(it.value) / max), color = it.color || PALETTE[i % PALETTE.length];
      out += "<g class=\"chart-tip\"><title>" + esc(it.title || (it.label + ": " + it.value)) + "</title>" +
        "<text x=\"0\" y=\"" + (y + 15) + "\" font-size=\"10.5\" fill=\"" + COLORS.ink + "\">" + esc(truncate(it.label, opts.labelChars || 24)) + "</text>" +
        "<rect x=\"" + left + "\" y=\"" + (y + 4) + "\" width=\"" + barW + "\" height=\"15\" rx=\"5\" fill=\"#F4EEE2\"/>" +
        "<rect x=\"" + left + "\" y=\"" + (y + 4) + "\" width=\"" + w + "\" height=\"15\" rx=\"5\" fill=\"" + color + "\"/>" +
        "<text x=\"" + (left + barW + 7) + "\" y=\"" + (y + 16) + "\" font-size=\"10.5\" font-weight=\"700\" fill=\"" + COLORS.ink + "\">" + esc(opts.valueFmt ? opts.valueFmt(it.value) : it.value) + "</text></g>";
    });
    return svgOpen(width, height, opts.aria || "Horizontal bar chart") + out + "</svg>";
  }

  function expenseBarsSVG(sol) {
    const lines = sol.profitAndLoss.debit.filter((l) => l.category !== "balancing" && l.net > 0).sort((a, b) => b.net - a.net);
    if (!lines.length) return emptyChart("No Profit & Loss expenses to break down.");
    const items = lines.slice(0, 5).map((l, i) => ({ label: l.label.replace(/^To\s+/i, ""), value: l.net, color: PALETTE[i % PALETTE.length], title: l.label.replace(/^To\s+/i, "") + ": " + money(l.net) }));
    if (lines.length > 5) {
      const rest = lines.slice(5), total = rest.reduce((s, l) => s + l.net, 0);
      items.push({ label: "Other expenses (" + rest.length + ")", value: total, color: COLORS.sand, title: rest.map((l) => l.label.replace(/^To\s+/i, "")).join(", ") + ": " + money(total) });
    }
    return hbarSVG(items, { width: 380, labelWidth: 146, rightPad: 58, rowH: 28, valueFmt: compactMoney, aria: "Profit and loss expenses by size", emptyText: "No Profit & Loss expenses to break down." });
  }

  function donutHTML(sol, side) {
    side = side === "liabilities" ? "liabilities" : "assets";
    const mix = side === "assets" ? sol.summary.asset_mix : sol.summary.liability_mix;
    const defs = side === "assets"
      ? [{ key: "fixed_asset", label: "Fixed assets", color: COLORS.green }, { key: "investment", label: "Investments", color: COLORS.amber }, { key: "current_asset", label: "Current assets", color: COLORS.blue }]
      : [{ key: "equity", label: "Capital / equity", color: COLORS.green }, { key: "liability", label: "Liabilities", color: COLORS.blue }];
    const segments = defs.map((d) => ({ label: d.label, color: d.color, value: Number(mix[d.key]) || 0 })).filter((d) => d.value > 0);
    const total = segments.reduce((s, d) => s + d.value, 0);
    if (!(total > 0)) return emptyChart("No balance sheet data to show.");
    const r = 60, circ = 2 * Math.PI * r, cx = 95, cy = 95;
    let offset = 0, circles = "<circle cx=\"95\" cy=\"95\" r=\"" + r + "\" fill=\"none\" stroke=\"#F4EEE2\" stroke-width=\"22\"/>";
    segments.forEach((d) => {
      const dash = circ * d.value / total;
      circles += "<circle class=\"chart-tip\" cx=\"95\" cy=\"95\" r=\"" + r + "\" fill=\"none\" stroke=\"" + d.color + "\" stroke-width=\"22\" stroke-dasharray=\"" + dash.toFixed(2) + " " + (circ - dash).toFixed(2) + "\" stroke-dashoffset=\"" + (-offset).toFixed(2) + "\" transform=\"rotate(-90 95 95)\"><title>" + esc(d.label + ": " + money(d.value) + " (" + pct(d.value / total * 100) + ")") + "</title></circle>";
      offset += dash;
    });
    const svg = "<svg viewBox=\"0 0 190 190\" style=\"width:100%;max-width:190px;height:auto;display:block;margin:0 auto\" role=\"img\" aria-label=\"" + esc((side === "assets" ? "Asset" : "Capital and liability") + " composition") + "\">" + circles +
      "<text x=\"95\" y=\"89\" text-anchor=\"middle\" font-size=\"9\" letter-spacing=\"1\" fill=\"" + COLORS.faint + "\">" + (side === "assets" ? "TOTAL ASSETS" : "TOTAL") + "</text>" +
      "<text x=\"95\" y=\"111\" text-anchor=\"middle\" font-size=\"19\" font-weight=\"700\" font-family=\"DM Sans, Segoe UI, sans-serif\" fill=\"" + COLORS.ink + "\">" + compactMoney(total) + "</text></svg>";
    const legend = segments.map((d) =>
      "<div class=\"donut-legend-row\"><i style=\"background:" + d.color + "\"></i><span>" + esc(d.label) + " <span class=\"faint\">· " + pct(d.value / total * 100) + "</span></span><b>" + compactMoney(d.value) + "</b></div>"
    ).join("");
    return "<div class=\"donut-wrap\"><div class=\"donut-svg-wrap\">" + svg + "</div><div class=\"donut-legend\">" + legend + "</div></div>";
  }

  function renderChartsInto(container, problem, solution) {
    if (!container) return;
    const s = solution.summary;
    container.innerHTML =
      "<div class=\"chart-card card\"><div class=\"chart-head\"><div><h4>From sales to net profit</h4><div class=\"chart-sub\">How each layer adds to — or takes from — the top line.</div></div></div><div class=\"chart-box\">" + waterfallSVG(solution) + "</div></div>" +
      "<div class=\"chart-card card\"><div class=\"chart-head\"><div><h4>Where expenses go</h4><div class=\"chart-sub\">Profit & Loss charges, largest first.</div></div></div><div class=\"chart-box\">" + expenseBarsSVG(solution) + "</div></div>" +
      "<div class=\"chart-card card\"><div class=\"chart-head\"><div><h4>Balance sheet mix</h4><div class=\"chart-sub\">What the business owns · total " + money(s.balance_sheet_total) + ".</div></div></div><div class=\"chart-box\">" + donutHTML(solution, "assets") + "</div></div>";
  }
  function initStaticCharts() {
    $$("[data-chart-problem]").forEach((el) => {
      if (el.getAttribute("data-chart-ready") === "1") return;
      const p = BUILTIN.find((x) => x.id === el.getAttribute("data-chart-problem"));
      if (!p || !p.solution) return;
      el.setAttribute("data-chart-ready", "1");
      renderChartsInto(el, p, p.solution);
    });
  }

  // -------------------------------------------------------------------------
  // Insights dashboard
  // -------------------------------------------------------------------------
  function groupedBarsHTML(problems, series, opts) {
    opts = opts || {};
    if (!problems.length) return emptyChart("No problems in the active dataset yet.");
    const values = [];
    problems.forEach((p) => series.forEach((se) => values.push(Number(se.get(p)) || 0)));
    if (!values.some((v) => v !== 0)) return emptyChart("Nothing to plot yet.");
    const rawMax = Math.max(0, ...values), rawMin = Math.min(0, ...values);
    const yMax = opts.yMax || niceMax(rawMax || 1);
    const yMin = rawMin < 0 ? -niceMax(-rawMin) : 0;
    const W = opts.width || 760, H = 304, left = 58, right = 14, top = 24, bottom = 48;
    const plotW = W - left - right, plotH = H - top - bottom;
    const y = (v) => top + (yMax - v) / (yMax - yMin || 1) * plotH;
    const slot = plotW / problems.length;
    const groupW = Math.min(slot * 0.68, series.length * 26);
    const barW = Math.max(4, groupW / series.length - 2);
    let out = "";
    for (let i = 0; i <= 4; i++) {
      const tick = yMin + (yMax - yMin) * i / 4, yy = y(tick);
      out += "<line x1=\"" + left + "\" y1=\"" + yy + "\" x2=\"" + (W - right) + "\" y2=\"" + yy + "\" stroke=\"" + (Math.abs(tick) < 1e-9 ? "#A8977F" : "#E6DAC6") + "\" stroke-width=\"" + (Math.abs(tick) < 1e-9 ? "1.2" : "1") + "\"/>";
      out += "<text x=\"" + (left - 8) + "\" y=\"" + (yy + 3.5) + "\" text-anchor=\"end\" font-size=\"9.5\" fill=\"" + COLORS.faint + "\">" + esc(opts.valueFmt ? opts.valueFmt(tick) : compactMoney(tick)) + "</text>";
    }
    problems.forEach((p, i) => {
      const cx = left + slot * i + slot / 2;
      const startX = cx - (series.length * (barW + 2) - 2) / 2;
      series.forEach((se, j) => {
        const v = Number(se.get(p)) || 0;
        const y0 = y(0), yv = y(v), topY = Math.min(y0, yv), h = Math.max(2, Math.abs(yv - y0));
        const x = startX + j * (barW + 2);
        out += "<g class=\"chart-tip\"><title>" + esc(p.id + " · " + se.label + ": " + (opts.tipFmt ? opts.tipFmt(v) : money(v))) + "</title>" +
          "<rect x=\"" + x + "\" y=\"" + topY + "\" width=\"" + barW + "\" height=\"" + h + "\" rx=\"3\" fill=\"" + se.color + "\"/></g>";
      });
      out += "<text x=\"" + cx + "\" y=\"" + (H - 24) + "\" text-anchor=\"middle\" font-size=\"10.5\" font-weight=\"700\" fill=\"" + COLORS.ink + "\">" + esc(truncate(p.id, 10)) + "</text>";
    });
    const legend = "<div class=\"chart-legend\">" + series.map((se) => "<span><i style=\"background:" + se.color + "\"></i>" + esc(se.label) + "</span>").join("") + "</div>";
    return legend + "<svg viewBox=\"0 0 " + W + " " + H + "\" role=\"img\" aria-label=\"" + esc(opts.aria || "Bar chart") + "\" style=\"width:100%;height:auto\">" + out + "</svg>";
  }
  function initInsights() {
    const root = $("#insightsApp");
    if (!root) return;
    const empty = $("#insightsEmpty"), content = $("#insightsContent"), statsEl = $("#insightStats");
    const profitEl = $("#profitChart"), marginEl = $("#marginChart");
    const donutEl = $("#donutChart"), donutProblem = $("#donutProblem"), donutSide = $("#donutSide");
    const adjustEl = $("#adjustChart"), diffEl = $("#difficultyChart"), conceptEl = $("#conceptChart");
    const statusEl = $("#insightsStatus");
    if (statusEl) {
      const meta = datasetMeta();
      statusEl.innerHTML = meta.custom
        ? "Showing your uploaded dataset <strong>" + esc(meta.sourceName) + "</strong> (" + meta.count + " problem" + (meta.count === 1 ? "" : "s") + ") from this browser. <a href=\"" + BASE + "browse.html\">Manage or reset it in Browse</a>."
        : "Charts are drawn from the built-in CSV dataset. Upload your own dataset on the <a href=\"" + BASE + "browse.html\">Browse page</a> and these charts update automatically.";
    }
    function draw() {
      const problems = activeProblems().filter((p) => p.solution && p.summary);
      if (!problems.length || !content) { if (empty) empty.classList.remove("hidden"); if (content) content.classList.add("hidden"); return; }
      if (empty) empty.classList.add("hidden"); content.classList.remove("hidden");
      if (statsEl) {
        const totalSales = problems.reduce((s, p) => s + p.summary.sales, 0);
        const best = problems.slice().sort((a, b) => b.summary.net_margin - a.summary.net_margin)[0];
        const avg = problems.reduce((s, p) => s + p.summary.net_margin, 0) / problems.length;
        const balanced = problems.filter((p) => Math.abs((p.summary.total_debit || 0) - (p.summary.total_credit || 0)) < 0.005 && p.solution && p.solution.balanceSheet && Math.abs((p.solution.balanceSheet.total_assets || 0) - (p.solution.balanceSheet.total_liabilities || 0)) < 0.005).length;
        statsEl.innerHTML =
          "<div class=\"mini-stat card\"><div class=\"k\">Combined sales</div><div class=\"v\">" + compactMoney(totalSales) + "</div><div class=\"d\">Across " + problems.length + " problem" + (problems.length === 1 ? "" : "s") + "</div></div>" +
          "<div class=\"mini-stat card\"><div class=\"k\">Average net margin</div><div class=\"v\">" + pct(avg) + "</div><div class=\"d\">Net profit ÷ sales</div></div>" +
          "<div class=\"mini-stat card\"><div class=\"k\">Highest net margin</div><div class=\"v\">" + pct(best.summary.net_margin) + "</div><div class=\"d\">" + esc(best.id + " · " + best.title) + "</div></div>" +
          "<div class=\"mini-stat card\"><div class=\"k\">Balanced statements</div><div class=\"v\">" + balanced + " / " + problems.length + "</div><div class=\"d\">Assets tie to equity + liabilities</div></div>";
      }
      if (profitEl) profitEl.innerHTML = groupedBarsHTML(problems, [
        { label: "Sales", color: COLORS.sky, get: (p) => p.summary.sales },
        { label: "Gross profit", color: COLORS.green, get: (p) => p.summary.gross_profit },
        { label: "Net profit", color: COLORS.amber, get: (p) => p.summary.net_profit }
      ], { aria: "Sales, gross profit and net profit by problem", tipFmt: money });
      if (marginEl) marginEl.innerHTML = groupedBarsHTML(problems, [
        { label: "Gross margin", color: COLORS.greenBright, get: (p) => p.summary.gross_margin },
        { label: "Net margin", color: COLORS.amber, get: (p) => p.summary.net_margin }
      ], { aria: "Gross and net margin by problem", yMax: 100, valueFmt: (v) => pct(v), tipFmt: (v) => pct(v) });

      // donut chart with selects
      const currentId = donutProblem && donutProblem.value ? donutProblem.value : problems[0].id;
      if (donutProblem) {
        donutProblem.innerHTML = problems.map((p) => "<option value=\"" + esc(p.id) + "\">" + esc(p.id + " · " + p.title) + "</option>").join("");
        donutProblem.value = problems.some((p) => p.id === currentId) ? currentId : problems[0].id;
      }
      const chosen = problems.find((p) => p.id === (donutProblem ? donutProblem.value : currentId)) || problems[0];
      const side = donutSide && donutSide.value === "liabilities" ? "liabilities" : "assets";
      if (donutEl) {
        donutEl.innerHTML = donutHTML(chosen.solution, side);
        const sub = $("#donutSub");
        if (sub) sub.textContent = chosen.id + " · " + chosen.title + " · " + (side === "assets" ? "assets" : "capital & liabilities") + " · total " + money(chosen.summary.balance_sheet_total);
      }
      // adjustments
      if (adjustEl) {
        const counts = new Map();
        problems.forEach((p) => (p.adjustments || []).forEach((a) => counts.set(a.type, (counts.get(a.type) || 0) + 1)));
        const labels = Engine.ADJUSTMENT_LABELS;
        const items = Array.from(counts.entries()).sort((a, b) => b[1] - a[1]).map(([type, count], i) => ({ label: labels[type] || type, value: count, color: PALETTE[i % PALETTE.length], title: (labels[type] || type) + ": used " + count + " time" + (count === 1 ? "" : "s") }));
        adjustEl.innerHTML = items.length ? hbarSVG(items, { width: 460, labelWidth: 215, rightPad: 34, rowH: 30, valueFmt: (v) => v + "×", aria: "Adjustment types used across the dataset" }) : emptyChart("No structured adjustments in this dataset.");
      }
      if (diffEl) {
        const order = ["easy", "medium", "hard"];
        const colors = { easy: "#4C7A34", medium: COLORS.amber, hard: COLORS.red };
        const counts = order.map((d) => ({ d, n: problems.filter((p) => String(p.difficulty).toLowerCase() === d).length })).filter((x) => x.n > 0);
        const items = counts.map((x) => ({ label: titleCase(x.d), value: x.n, color: colors[x.d], title: titleCase(x.d) + ": " + x.n + " problem" + (x.n === 1 ? "" : "s") }));
        diffEl.innerHTML = items.length ? hbarSVG(items, { width: 380, labelWidth: 80, rightPad: 42, rowH: 30, valueFmt: (v) => v + " problem" + (v === 1 ? "" : "s"), aria: "Difficulty mix" }) : emptyChart("No difficulty labels found.");
      }
      if (conceptEl) {
        const counts = new Map();
        problems.forEach((p) => (p.concepts || []).forEach((c) => counts.set(c, (counts.get(c) || 0) + 1)));
        const items = Array.from(counts.entries()).sort((a, b) => b[1] - a[1] || a[0].localeCompare(b[0])).slice(0, 8).map(([c, n], i) => ({ label: c, value: n, color: PALETTE[(i + 1) % PALETTE.length], title: c + ": appears in " + n + " problem" + (n === 1 ? "" : "s") }));
        conceptEl.innerHTML = items.length ? hbarSVG(items, { width: 380, labelWidth: 150, rightPad: 42, rowH: 28, valueFmt: (v) => v + " problem" + (v === 1 ? "" : "s"), aria: "Concepts covered" }) : emptyChart("No concept tags in this dataset.");
      }
    }
    if (donutProblem) donutProblem.addEventListener("change", draw);
    if (donutSide) donutSide.addEventListener("change", draw);
    draw();
  }

  // -------------------------------------------------------------------------
  // Problem page: show / hide worked solution
  // -------------------------------------------------------------------------
  function initProblemPage() {
    const toggle = $("#toggleAnswersBtn"), reveal = $("#revealAnswersBtn");
    const body = $("#solutionBody"), peek = $("#answerPeek");
    if (!toggle || !body) return;
    function setHidden(hidden) {
      body.classList.toggle("is-hidden", hidden);
      if (peek) peek.classList.toggle("hidden", !hidden);
      toggle.textContent = hidden ? "Show solution" : "Hide solution";
      toggle.setAttribute("aria-expanded", hidden ? "false" : "true");
    }
    toggle.addEventListener("click", () => {
      const hidden = !body.classList.contains("is-hidden");
      setHidden(hidden);
      if (hidden) { const target = $("#solution"); if (target) target.scrollIntoView({ behavior: "smooth", block: "start" }); }
    });
    if (reveal) reveal.addEventListener("click", () => setHidden(false));
  }

  // -------------------------------------------------------------------------
  // Boot
  // -------------------------------------------------------------------------
  initNav();
  initBrowse();
  initCalculator();
  initInsights();
  initStaticCharts();
  initProblemPage();
})();
