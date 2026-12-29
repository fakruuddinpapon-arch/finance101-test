/* Fakru Uddin Papon portfolio enhancements: skill tabs + copy-email interaction. */
(function () {
  "use strict";

  const $ = (sel, root) => (root || document).querySelector(sel);
  const $$ = (sel, root) => Array.from((root || document).querySelectorAll(sel));

  function initSkillTabs() {
    const tabs = $$("[data-skill-tab]");
    const panels = $$("[data-skill-panel]");
    if (!tabs.length || !panels.length) return;

    function activate(tab) {
      const key = tab.getAttribute("data-skill-tab");
      tabs.forEach((t) => {
        const on = t === tab;
        t.classList.toggle("active", on);
        t.setAttribute("aria-selected", on ? "true" : "false");
        t.setAttribute("tabindex", on ? "0" : "-1");
      });
      panels.forEach((panel) => {
        const show = panel.getAttribute("data-skill-panel") === key;
        panel.classList.toggle("active", show);
        if (show) panel.removeAttribute("hidden");
        else panel.setAttribute("hidden", "");
      });
    }

    tabs.forEach((tab, index) => {
      tab.addEventListener("click", () => activate(tab));
      tab.addEventListener("keydown", (event) => {
        if (event.key !== "ArrowRight" && event.key !== "ArrowLeft" && event.key !== "Home" && event.key !== "End") return;
        event.preventDefault();
        let next = index;
        if (event.key === "ArrowRight") next = (index + 1) % tabs.length;
        if (event.key === "ArrowLeft") next = (index - 1 + tabs.length) % tabs.length;
        if (event.key === "Home") next = 0;
        if (event.key === "End") next = tabs.length - 1;
        tabs[next].focus();
        activate(tabs[next]);
      });
    });

    const initial = tabs.find((t) => t.classList.contains("active")) || tabs[0];
    activate(initial);
  }

  function initCertTabs() {
    const tabs = $$("[data-cert-tab]");
    const panels = $$("[data-cert-panel]");
    if (!tabs.length || !panels.length) return;

    function activate(tab) {
      const key = tab.getAttribute("data-cert-tab");
      tabs.forEach((t) => {
        const on = t === tab;
        t.classList.toggle("active", on);
        t.setAttribute("aria-selected", on ? "true" : "false");
        t.setAttribute("tabindex", on ? "0" : "-1");
      });
      panels.forEach((panel) => {
        const show = panel.getAttribute("data-cert-panel") === key;
        panel.classList.toggle("active", show);
        if (show) panel.removeAttribute("hidden");
        else panel.setAttribute("hidden", "");
      });
    }

    tabs.forEach((tab, index) => {
      tab.addEventListener("click", () => activate(tab));
      tab.addEventListener("keydown", (event) => {
        if (event.key !== "ArrowRight" && event.key !== "ArrowLeft" && event.key !== "Home" && event.key !== "End") return;
        event.preventDefault();
        let next = index;
        if (event.key === "ArrowRight") next = (index + 1) % tabs.length;
        if (event.key === "ArrowLeft") next = (index - 1 + tabs.length) % tabs.length;
        if (event.key === "Home") next = 0;
        if (event.key === "End") next = tabs.length - 1;
        tabs[next].focus();
        activate(tabs[next]);
      });
    });

    const initial = tabs.find((t) => t.classList.contains("active")) || tabs[0];
    activate(initial);
  }

  function initCertThumbFallback() {
    $$(".cert-thumb img").forEach((img) => {
      const fail = () => {
        const wrap = img.closest(".cert-thumb");
        if (!wrap) return;
        wrap.classList.add("cert-thumb-doc");
        wrap.textContent = "Thumbnail unavailable";
      };
      if (img.complete && img.naturalWidth === 0) fail();
      else img.addEventListener("error", fail, { once: true });
    });
  }

  function initCopyEmail() {
    const btn = $("#copyEmailBtn");
    const status = $("#copyStatus");
    if (!btn) return;
    const email = btn.getAttribute("data-email") || "fakruuddinpapon@gmail.com";

    function announce(message) {
      if (status) status.textContent = message;
      const original = btn.getAttribute("data-label") || btn.textContent;
      btn.setAttribute("data-label", original);
      btn.textContent = message;
      window.setTimeout(() => { btn.textContent = original; }, 2200);
    }

    btn.addEventListener("click", async () => {
      try {
        if (navigator.clipboard && window.isSecureContext) {
          await navigator.clipboard.writeText(email);
        } else {
          const input = document.createElement("textarea");
          input.value = email;
          input.setAttribute("readonly", "");
          input.style.position = "fixed";
          input.style.opacity = "0";
          document.body.appendChild(input);
          input.select();
          document.execCommand("copy");
          document.body.removeChild(input);
        }
        announce("Email copied");
      } catch (error) {
        announce("Copy failed — use the email link");
      }
    });
  }

  function initSmoothAnchors() {
    $$('a[href^="#"]').forEach((link) => {
      link.addEventListener("click", () => {
        const target = document.getElementById(link.getAttribute("href").slice(1));
        if (target) target.setAttribute("tabindex", "-1");
      });
    });
  }

  function initPrintResume() {
    const btn = $("#printResumeBtn");
    if (btn) btn.addEventListener("click", () => window.print());
  }

  function initNotifications() {
    const btn = $("#notifBtn"), panel = $("#notifPanel");
    if (!btn || !panel) return;
    const badge = $("#notifBadge"), mark = $("#notifMarkRead");
    function setOpen(open) {
      panel.hidden = !open;
      btn.setAttribute("aria-expanded", open ? "true" : "false");
    }
    btn.addEventListener("click", (event) => {
      event.stopPropagation();
      setOpen(panel.hidden);
    });
    document.addEventListener("click", (event) => {
      if (panel.hidden) return;
      if (panel.contains(event.target) || btn.contains(event.target)) return;
      setOpen(false);
    });
    document.addEventListener("keydown", (event) => {
      if (event.key === "Escape" && !panel.hidden) { setOpen(false); btn.focus(); }
    });
    if (mark) mark.addEventListener("click", () => {
      $$(".notif-item.unread", panel).forEach((item) => item.classList.remove("unread"));
      if (badge) badge.classList.add("hidden");
      btn.setAttribute("aria-label", "Notifications — all caught up");
      mark.textContent = "All caught up";
      mark.disabled = true;
    });
  }

  // -------------------------------------------------------------------------
  // Invoice processing demo (invoice-processing.html)
  // Validation mirrors validate_invoices() in build.py.
  // -------------------------------------------------------------------------
  function initInvoiceDemo() {
    const root = $("#invoiceDemo");
    if (!root) return;
    const zone = $("#invoiceUploadZone");
    const input = $("#invoiceFileInput");
    const resetBtn = $("#invoiceResetBtn");
    const tbody = $("#invoiceTableBody");
    const statsEl = $("#invoiceStats");
    const statusEl = $("#invoiceStatus");
    const messages = $("#invoiceMessages");
    if (!zone || !input || !tbody || !statsEl || !statusEl || !messages) return;

    const REQUIRED = ["invoice_no", "date", "vendor", "amount", "tax", "total"];
    const LARGE_THRESHOLD = 100000;
    const MAX_BYTES = 1024 * 1024;
    const MAX_ROWS = 500;
    const initialBody = tbody.innerHTML;
    const initialStats = statsEl.innerHTML;
    const initialStatus = statusEl.textContent;
    const alertIcon = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="9"/><path d="M12 11v5"/><path d="M12 7.5h.01"/></svg>';

    const escapeHtml = (value) => String(value === null || value === undefined ? "" : value)
      .replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;").replace(/'/g, "&#39;");

    function parseCsv(text) {
      const source = String(text || "").replace(/^\uFEFF/, "");
      const rows = [];
      let row = [];
      let field = "";
      let inQuotes = false;
      for (let i = 0; i < source.length; i += 1) {
        const ch = source[i];
        if (inQuotes) {
          if (ch === '"') {
            if (source[i + 1] === '"') { field += '"'; i += 1; }
            else inQuotes = false;
          } else field += ch;
        } else if (ch === '"') inQuotes = true;
        else if (ch === ",") { row.push(field); field = ""; }
        else if (ch === "\n" || ch === "\r") {
          if (ch === "\r" && source[i + 1] === "\n") i += 1;
          row.push(field); field = "";
          rows.push(row); row = [];
        } else field += ch;
      }
      if (field.length || row.length) { row.push(field); rows.push(row); }
      return rows.filter((r) => r.some((cell) => String(cell).trim() !== ""));
    }

    function parseAmount(value) {
      const text = String(value === null || value === undefined ? "" : value).trim()
        .replace(/,/g, "").replace(/[₹\s]/g, "");
      if (!text) return null;
      const number = Number(text);
      return Number.isFinite(number) ? number : null;
    }

    function validateInvoices(records) {
      const counts = {};
      records.forEach((r) => {
        const key = String(r.invoice_no || "").trim().toLowerCase();
        if (key) counts[key] = (counts[key] || 0) + 1;
      });
      return records.map((raw) => {
        const invoiceNo = String(raw.invoice_no || "").trim();
        const date = String(raw.date || "").trim();
        const vendor = String(raw.vendor || "").trim();
        const amount = parseAmount(raw.amount);
        const tax = parseAmount(raw.tax);
        const total = parseAmount(raw.total);
        const flags = [];
        const missing = [];
        const invalid = [];
        if (!invoiceNo) missing.push("invoice_no");
        if (!date) missing.push("date");
        if (!vendor) missing.push("vendor");
        [["amount", amount, raw.amount], ["tax", tax, raw.tax], ["total", total, raw.total]].forEach(([name, parsed, original]) => {
          if (!String(original === null || original === undefined ? "" : original).trim()) missing.push(name);
          else if (parsed === null) invalid.push(name);
        });
        if (missing.length) flags.push("Missing field: " + missing.join(", "));
        if (invalid.length) flags.push("Invalid number: " + invalid.join(", "));
        const key = invoiceNo.toLowerCase();
        if (key && counts[key] > 1) flags.push("Duplicate invoice number (" + counts[key] + "×)");
        if (amount !== null && tax !== null && total !== null) {
          const expected = amount + tax;
          if (Math.abs(total - expected) > 0.005) flags.push("Total ≠ amount + tax (expected " + expected.toFixed(2) + ")");
        }
        if (total !== null && total >= LARGE_THRESHOLD) flags.push("Unusually large amount (≥ ₹1,00,000)");
        return { invoice_no: invoiceNo, date, vendor, amount, tax, total, flags };
      });
    }

    function formatMoney(value) {
      return "₹" + value.toLocaleString("en-IN", { maximumFractionDigits: 2 });
    }

    function summary(results) {
      const total = results.length;
      const clean = results.filter((r) => !r.flags.length).length;
      return {
        total, clean, flagged: total - clean,
        issues: results.reduce((sum, r) => sum + r.flags.length, 0),
      };
    }

    function statsHtml(results) {
      const s = summary(results);
      const cards = [
        ["Invoices checked", s.total, "Rows read from the CSV"],
        ["Clean rows", s.clean, "No flags raised"],
        ["Flagged rows", s.flagged, "Need a closer look"],
        ["Flags raised", s.issues, "Across all rules"],
      ];
      return cards.map(([k, v, d]) =>
        '<div class="mini-stat card"><div class="k">' + escapeHtml(k) + '</div><div class="v">' + v +
        '</div><div class="d">' + escapeHtml(d) + '</div></div>').join("");
    }

    function rowsHtml(results) {
      const textCell = (value) => value ? escapeHtml(value) : '<span class="inv-missing">Missing</span>';
      const moneyCell = (value) => value === null
        ? '<td class="num inv-missing">—</td>'
        : '<td class="num">' + escapeHtml(formatMoney(value)) + '</td>';
      return results.map((r) => {
        const cls = r.flags.length ? ' class="inv-row-flagged"' : "";
        const flags = r.flags.length
          ? '<div class="flag-list">' + r.flags.map((f) => '<span class="flag-pill flag-bad">' + escapeHtml(f) + '</span>').join("") + '</div>'
          : '<span class="flag-pill flag-ok">OK — no issues</span>';
        return '<tr' + cls + '><td>' + textCell(r.invoice_no) + '</td><td>' + textCell(r.date) + '</td><td>' +
          textCell(r.vendor) + '</td>' + moneyCell(r.amount) + moneyCell(r.tax) + moneyCell(r.total) +
          '<td>' + flags + '</td></tr>';
      }).join("");
    }

    function showMessage(type, text) {
      messages.innerHTML = "";
      if (!text) return;
      const box = document.createElement("div");
      box.className = "alert alert-" + type;
      box.innerHTML = alertIcon;
      const span = document.createElement("span");
      span.textContent = text;
      box.appendChild(span);
      messages.appendChild(box);
    }

    function handleFile(file) {
      if (!file) return;
      if (file.size > MAX_BYTES) {
        showMessage("error", "That file is larger than 1 MB. Split it into smaller CSV files and try again.");
        input.value = "";
        return;
      }
      const reader = new FileReader();
      reader.onerror = () => {
        showMessage("error", "The file could not be read. Please try again.");
        input.value = "";
      };
      reader.onload = () => {
        const rows = parseCsv(String(reader.result || ""));
        if (rows.length < 2) {
          showMessage("error", "CSV needs a header row and at least one invoice row.");
          input.value = "";
          return;
        }
        const header = rows[0].map((h) => String(h || "").trim().toLowerCase());
        const missingCols = REQUIRED.filter((c) => header.indexOf(c) === -1);
        if (missingCols.length) {
          showMessage("error", "Missing column(s): " + missingCols.join(", ") + ". Expected header: invoice_no, date, vendor, amount, tax, total.");
          input.value = "";
          return;
        }
        const dataRows = rows.slice(1);
        if (!dataRows.length) {
          showMessage("error", "No invoice rows found under the header.");
          input.value = "";
          return;
        }
        if (dataRows.length > MAX_ROWS) {
          showMessage("error", "Too many rows — this demo handles up to " + MAX_ROWS + " invoices at a time.");
          input.value = "";
          return;
        }
        const records = dataRows.map((r) => {
          const rec = {};
          REQUIRED.forEach((c) => { rec[c] = r[header.indexOf(c)] || ""; });
          return rec;
        });
        const results = validateInvoices(records);
        const s = summary(results);
        tbody.innerHTML = rowsHtml(results);
        statsEl.innerHTML = statsHtml(results);
        statusEl.textContent = "Showing " + file.name + " — " + s.total + " invoice" + (s.total === 1 ? "" : "s") + " checked.";
        showMessage("success", "Loaded " + file.name + " — " + s.total + " invoice" + (s.total === 1 ? "" : "s") +
          " checked, " + s.flagged + " flagged, " + s.issues + " flag" + (s.issues === 1 ? "" : "s") + " raised.");
        input.value = "";
      };
      reader.readAsText(file);
    }

    zone.addEventListener("click", (e) => { if (e.target !== input) input.click(); });
    zone.addEventListener("keydown", (e) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); input.click(); } });
    input.addEventListener("change", () => { const f = input.files && input.files[0]; if (f) handleFile(f); });
    ["dragenter", "dragover"].forEach((ev) => zone.addEventListener(ev, (e) => { e.preventDefault(); zone.classList.add("dragover"); }));
    ["dragleave", "drop"].forEach((ev) => zone.addEventListener(ev, (e) => { e.preventDefault(); zone.classList.remove("dragover"); }));
    zone.addEventListener("drop", (e) => {
      const f = e.dataTransfer && e.dataTransfer.files && e.dataTransfer.files[0];
      if (f) handleFile(f);
    });
    if (resetBtn) resetBtn.addEventListener("click", () => {
      tbody.innerHTML = initialBody;
      statsEl.innerHTML = initialStats;
      statusEl.textContent = initialStatus;
      input.value = "";
      showMessage("info", "Reset to the built-in sample data — all rows are made up.");
    });
  }

  // -------------------------------------------------------------------------
  // Shared helpers for the rule-based browser demos
  // (Python equivalents live in build.py so server-rendered sample results
  //  and browser-uploaded results follow exactly the same rules.)
  // -------------------------------------------------------------------------
  const DEMO_ALERT_ICON = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="9"/><path d="M12 11v5"/><path d="M12 7.5h.01"/></svg>';
  const DEMO_MAX_BYTES = 1024 * 1024;
  const DEMO_MAX_ROWS = 500;
  const INVOICE_FIELDS = ["invoice_no", "date", "vendor", "amount", "tax", "total"];
  const FRAUD_FIELDS = ["payment_id", "date", "vendor", "invoice_no", "amount"];
  const COMPLIANCE_FIELDS = ["invoice_no", "date", "vendor", "gstin", "taxable_value", "tax_rate", "tax", "total"];
  const DEFAULT_TAX_RATES = [0, 5, 12, 18, 28];
  const LARGE_INVOICE_LIMIT = 100000;
  const MAD_SCALE = 0.6745;
  const MAD_Z_LIMIT = 3.5;
  const ROUND_MIN = 10000;
  const ROUND_STEP = 10000;
  const GSTIN_RE = /^[0-9]{2}[A-Z]{5}[0-9]{4}[A-Z][1-9A-Z]Z[0-9A-Z]$/;

  const demoEscape = (value) => String(value === null || value === undefined ? "" : value)
    .replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;").replace(/'/g, "&#39;");

  const demoText = (value) => String(value === null || value === undefined ? "" : value).trim();

  function demoParseCsv(text) {
    const source = String(text || "").replace(/^\uFEFF/, "");
    const rows = [];
    let row = [];
    let field = "";
    let inQuotes = false;
    for (let i = 0; i < source.length; i += 1) {
      const ch = source[i];
      if (inQuotes) {
        if (ch === '"') {
          if (source[i + 1] === '"') { field += '"'; i += 1; }
          else inQuotes = false;
        } else field += ch;
      } else if (ch === '"') inQuotes = true;
      else if (ch === ",") { row.push(field); field = ""; }
      else if (ch === "\n" || ch === "\r") {
        if (ch === "\r" && source[i + 1] === "\n") i += 1;
        row.push(field); field = "";
        rows.push(row); row = [];
      } else field += ch;
    }
    if (field.length || row.length) { row.push(field); rows.push(row); }
    return rows.filter((r) => r.some((cell) => String(cell).trim() !== ""));
  }

  function demoParseNumber(value) {
    const text = String(value === null || value === undefined ? "" : value).trim()
      .replace(/,/g, "").replace(/₹/g, "").replace(/\u20b9/g, "").trim();
    if (!text) return null;
    const number = Number(text);
    return Number.isFinite(number) ? number : null;
  }

  function demoFormatMoney(value) {
    const number = Number(value);
    const abs = Math.abs(number).toLocaleString("en-IN", { maximumFractionDigits: 2 });
    return (number < 0 ? "\u2212₹" : "₹") + abs;
  }

  function demoFmtNum(value) {
    return String(Number(Number(value).toFixed(4)));
  }

  function demoFmtPlain(value) {
    return Number(value).toFixed(2);
  }

  function demoRatesText(rates) {
    return rates.map((r) => demoFmtNum(r)).join(", ");
  }

  function demoMedian(values) {
    const ordered = values.slice().sort((a, b) => a - b);
    const mid = Math.floor(ordered.length / 2);
    return ordered.length % 2 ? ordered[mid] : (ordered[mid - 1] + ordered[mid]) / 2;
  }

  function demoParseIsoDate(text) {
    const raw = demoText(text);
    const match = /^(\d{4})-(\d{2})-(\d{2})$/.exec(raw);
    if (!match) return null;
    const year = Number(match[1]), month = Number(match[2]), day = Number(match[3]);
    const dt = new Date(Date.UTC(year, month - 1, day));
    if (dt.getUTCFullYear() !== year || dt.getUTCMonth() !== month - 1 || dt.getUTCDate() !== day) return null;
    return dt;
  }

  function demoAlert(container, type, text) {
    if (!container) return;
    container.innerHTML = "";
    if (!text) return;
    const box = document.createElement("div");
    box.className = "alert alert-" + type;
    box.innerHTML = DEMO_ALERT_ICON;
    const span = document.createElement("span");
    span.textContent = text;
    box.appendChild(span);
    container.appendChild(box);
  }

  function demoCsvCell(value) {
    const text = value === null || value === undefined ? "" : String(value);
    return /[",\n\r]/.test(text) ? '"' + text.replace(/"/g, '""') + '"' : text;
  }

  function demoDownloadCsv(filename, rows) {
    const csv = "\uFEFF" + rows.map((r) => r.map(demoCsvCell).join(",")).join("\r\n") + "\r\n";
    const blob = new Blob([csv], { type: "text/csv;charset=utf-8" });
    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = url;
    link.download = filename;
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
    window.setTimeout(() => URL.revokeObjectURL(url), 1000);
  }

  function demoReadEmbedded(id) {
    const el = document.getElementById(id);
    if (!el) return "";
    try { return JSON.parse(el.textContent || '""'); } catch (error) { return ""; }
  }

  function demoReadTextFile(file, onText, onError) {
    if (!file) return;
    if (file.size > DEMO_MAX_BYTES) {
      onError("That file is larger than 1 MB. Split it into smaller files and try again.");
      return;
    }
    const reader = new FileReader();
    reader.onerror = () => onError("The file could not be read. Please try again.");
    reader.onload = () => onText(String(reader.result || ""), file.name);
    reader.readAsText(file);
  }

  function demoParseCsvRecords(rows, required, expectedLine) {
    if (rows.length < 2) {
      return { records: null, error: "CSV needs a header row and at least one data row." };
    }
    const header = rows[0].map((h) => String(h || "").trim().toLowerCase());
    const missingCols = required.filter((c) => header.indexOf(c) === -1);
    if (missingCols.length) {
      return {
        records: null,
        error: "Missing column(s): " + missingCols.join(", ") + ". Expected header: " + expectedLine + ".",
      };
    }
    const dataRows = rows.slice(1);
    if (!dataRows.length) return { records: null, error: "No data rows found under the header." };
    if (dataRows.length > DEMO_MAX_ROWS) {
      return { records: null, error: "Too many rows — this demo handles up to " + DEMO_MAX_ROWS + " rows at a time." };
    }
    const records = dataRows.map((r) => {
      const rec = {};
      required.forEach((c) => { rec[c] = r[header.indexOf(c)] || ""; });
      return rec;
    });
    return { records, error: "" };
  }

  function demoWireDropzone(zone, input, onFile) {
    if (!zone || !input) return;
    zone.addEventListener("click", (e) => { if (e.target !== input) input.click(); });
    zone.addEventListener("keydown", (e) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); input.click(); } });
    input.addEventListener("change", () => {
      const f = input.files && input.files[0];
      if (f) onFile(f);
      input.value = "";
    });
    ["dragenter", "dragover"].forEach((ev) => zone.addEventListener(ev, (e) => { e.preventDefault(); zone.classList.add("dragover"); }));
    ["dragleave", "drop"].forEach((ev) => zone.addEventListener(ev, (e) => { e.preventDefault(); zone.classList.remove("dragover"); }));
    zone.addEventListener("drop", (e) => {
      const f = e.dataTransfer && e.dataTransfer.files && e.dataTransfer.files[0];
      if (f) onFile(f);
    });
  }

  function demoFlagPills(flags, okText) {
    if (!flags || !flags.length) {
      return '<span class="flag-pill flag-ok">' + demoEscape(okText || "OK — no issues") + '</span>';
    }
    return '<div class="flag-list">' + flags.map((f) =>
      '<span class="flag-pill flag-bad">' + demoEscape(f) + '</span>').join("") + '</div>';
  }

  function demoTextCell(value) {
    return value ? demoEscape(value) : '<span class="inv-missing">Missing</span>';
  }

  function demoMoneyCell(value) {
    return value === null || value === undefined
      ? '<td class="num inv-missing">—</td>'
      : '<td class="num">' + demoEscape(demoFormatMoney(value)) + '</td>';
  }

  function demoStatsHtml(cards) {
    return cards.map(([k, v, d]) =>
      '<div class="mini-stat card"><div class="k">' + demoEscape(k) + '</div><div class="v">' +
      demoEscape(v) + '</div><div class="d">' + demoEscape(d) + '</div></div>').join("");
  }

  // ----- shared validators (mirror build.py) -----
  function validateInvoicesShared(records) {
    const cleaned = records.map((raw) => {
      const inv = {};
      INVOICE_FIELDS.forEach((col) => { inv[col] = demoText(raw[col]); });
      return inv;
    });
    const counts = {};
    cleaned.forEach((inv) => {
      const key = inv.invoice_no.toLowerCase();
      if (key) counts[key] = (counts[key] || 0) + 1;
    });
    return cleaned.map((inv) => {
      const flags = [];
      const missing = [];
      ["invoice_no", "date", "vendor"].forEach((col) => { if (!inv[col]) missing.push(col); });
      const amount = demoParseNumber(inv.amount);
      const tax = demoParseNumber(inv.tax);
      const total = demoParseNumber(inv.total);
      const invalid = [];
      [["amount", amount, inv.amount], ["tax", tax, inv.tax], ["total", total, inv.total]].forEach(([name, parsed, raw]) => {
        if (!raw) missing.push(name);
        else if (parsed === null) invalid.push(name);
      });
      if (missing.length) flags.push("Missing field: " + missing.join(", "));
      if (invalid.length) flags.push("Invalid number: " + invalid.join(", "));
      const key = inv.invoice_no.toLowerCase();
      if (key && counts[key] > 1) flags.push("Duplicate invoice number (" + counts[key] + "×)");
      if (amount !== null && tax !== null && total !== null) {
        const expected = amount + tax;
        if (Math.abs(total - expected) > 0.005) {
          flags.push("Total ≠ amount + tax (expected " + expected.toFixed(2) + ")");
        }
      }
      if (total !== null && total >= LARGE_INVOICE_LIMIT) flags.push("Unusually large amount (≥ ₹1,00,000)");
      return { invoice_no: inv.invoice_no, date: inv.date, vendor: inv.vendor, amount, tax, total, flags };
    });
  }

  function detectFraudShared(records) {
    const cleaned = records.map((raw) => {
      const row = {};
      FRAUD_FIELDS.forEach((col) => { row[col] = demoText(raw[col]); });
      return row;
    });
    const parsed = cleaned.map((row) => {
      const amountRaw = row.amount;
      let amount = demoParseNumber(amountRaw);
      let amountFlag = "";
      if (!amountRaw) { amountFlag = "Missing amount"; amount = null; }
      else if (amount === null || amount < 0) { amountFlag = "Invalid amount: " + amountRaw; amount = null; }
      return { row, amount, amountFlag };
    });
    const validAmounts = parsed.filter((p) => p.amount !== null).map((p) => p.amount);
    const med = validAmounts.length ? demoMedian(validAmounts) : null;
    let mad = validAmounts.length ? demoMedian(validAmounts.map((a) => Math.abs(a - med))) : null;
    if (mad !== null && mad === 0) {
      mad = validAmounts.reduce((sum, a) => sum + Math.abs(a - med), 0) / validAmounts.length;
    }
    const counts = {};
    parsed.forEach((p) => {
      const inv = p.row.invoice_no.toLowerCase();
      p.dupKey = inv && p.amount !== null ? inv + "|" + p.amount.toFixed(2) : "";
      if (p.dupKey) counts[p.dupKey] = (counts[p.dupKey] || 0) + 1;
    });
    return parsed.map((p) => {
      const row = p.row;
      const amount = p.amount;
      const flags = [];
      if (p.dupKey && counts[p.dupKey] > 1) {
        flags.push("Duplicate payment: invoice " + row.invoice_no + ", amount " + demoFmtPlain(amount) + " (" + counts[p.dupKey] + "×)");
      }
      if (amount !== null && med !== null && mad !== null && validAmounts.length >= 3 && mad > 0 && amount > med) {
        const z = MAD_SCALE * (amount - med) / mad;
        if (z > MAD_Z_LIMIT) {
          flags.push("Unusually large amount: robust z = " + z.toFixed(2) +
            " (median " + demoFmtPlain(med) + ", MAD " + demoFmtPlain(mad) + ")");
        }
      }
      if (amount !== null && amount >= ROUND_MIN && Math.abs(amount % ROUND_STEP) < 1e-6) {
        flags.push("Large round amount: " + demoFmtPlain(amount) + " is a multiple of " + ROUND_STEP +
          " (≥ " + ROUND_MIN + ")");
      }
      const dateText = row.date;
      if (dateText) {
        const iso = demoParseIsoDate(dateText);
        if (iso === null) flags.push("Invalid date: " + dateText + " (use YYYY-MM-DD)");
        else if (iso.getUTCDay() === 0) flags.push("Sunday entry: " + dateText + " falls on a Sunday");
      } else flags.push("Missing date");
      if (p.amountFlag) flags.push(p.amountFlag);
      return { payment_id: row.payment_id, date: row.date, vendor: row.vendor, invoice_no: row.invoice_no, amount, flags };
    });
  }

  function parseTaxRatesShared(text) {
    const raw = demoText(text);
    if (!raw) return { rates: null, error: "Enter at least one allowed tax rate, for example: 0, 5, 12, 18, 28." };
    const rates = [];
    const parts = raw.split(",");
    for (let i = 0; i < parts.length; i += 1) {
      const part = parts[i];
      const token = part.trim().replace(/%$/, "").trim();
      if (!token) continue;
      const value = Number(token);
      if (!Number.isFinite(value)) {
        return { rates: null, error: '"' + part.trim() + '" is not a number. Enter tax rates like 0, 5, 12, 18, 28.' };
      }
      if (value < 0 || value > 100) return { rates: null, error: "Tax rates must be numbers between 0 and 100." };
      rates.push(value);
    }
    if (!rates.length) return { rates: null, error: "Enter at least one allowed tax rate, for example: 0, 5, 12, 18, 28." };
    const unique = Array.from(new Set(rates)).sort((a, b) => a - b);
    return { rates: unique, error: "" };
  }

  function validateComplianceShared(records, allowedRates) {
    const rates = (allowedRates || DEFAULT_TAX_RATES).map((r) => Number(r));
    const label = demoRatesText(rates);
    const cleaned = records.map((raw) => {
      const inv = {};
      COMPLIANCE_FIELDS.forEach((col) => { inv[col] = demoText(raw[col]); });
      return inv;
    });
    const counts = {};
    cleaned.forEach((inv) => {
      const key = inv.invoice_no.toLowerCase();
      if (key) counts[key] = (counts[key] || 0) + 1;
    });
    return cleaned.map((inv) => {
      const flags = [];
      const missing = COMPLIANCE_FIELDS.filter((col) => !inv[col]);
      if (missing.length) flags.push("Missing field: " + missing.join(", "));
      const key = inv.invoice_no.toLowerCase();
      if (key && counts[key] > 1) flags.push("Duplicate invoice number (" + counts[key] + "×)");
      if (inv.date && demoParseIsoDate(inv.date) === null) flags.push("Invalid date: " + inv.date + " (use YYYY-MM-DD)");
      if (inv.gstin && !GSTIN_RE.test(inv.gstin.toUpperCase())) flags.push("Invalid GSTIN format: " + inv.gstin);
      let taxable = demoParseNumber(inv.taxable_value);
      let tax = demoParseNumber(inv.tax);
      let total = demoParseNumber(inv.total);
      let rate = demoParseNumber(inv.tax_rate);
      const invalid = [];
      [["taxable_value", taxable, inv.taxable_value], ["tax_rate", rate, inv.tax_rate],
       ["tax", tax, inv.tax], ["total", total, inv.total]].forEach(([name, value, raw]) => {
        if (raw && (value === null || value < 0)) invalid.push(name);
      });
      if (invalid.length) flags.push("Invalid number: " + invalid.join(", "));
      if (taxable !== null && taxable < 0) taxable = null;
      if (tax !== null && tax < 0) tax = null;
      if (total !== null && total < 0) total = null;
      if (rate !== null && rate >= 0) {
        const allowed = rates.some((r) => Math.abs(rate - r) < 1e-9);
        if (!allowed) flags.push("Tax rate " + demoFmtNum(rate) + "% is not in the allowed list (" + label + ")");
        if (taxable !== null && tax !== null) {
          const expectedTax = taxable * rate / 100;
          if (Math.abs(tax - expectedTax) > 0.01) {
            flags.push("Tax ≠ taxable value × rate (expected " + expectedTax.toFixed(2) + " at " + demoFmtNum(rate) + "%)");
          }
        }
      }
      if (taxable !== null && tax !== null && total !== null) {
        const expectedTotal = taxable + tax;
        if (Math.abs(total - expectedTotal) > 0.01) {
          flags.push("Total ≠ taxable value + tax (expected " + expectedTotal.toFixed(2) + ")");
        }
      }
      return {
        invoice_no: inv.invoice_no, date: inv.date, vendor: inv.vendor, gstin: inv.gstin,
        taxable_value: taxable, tax_rate: rate, tax, total, flags,
      };
    });
  }

  function runAllChecksShared(records) {
    const invoiceRows = records.map((r) => ({
      invoice_no: demoText(r.invoice_no), date: demoText(r.date), vendor: demoText(r.vendor),
      amount: demoText(r.taxable_value), tax: demoText(r.tax), total: demoText(r.total),
    }));
    const fraudRows = records.map((r) => ({
      payment_id: demoText(r.payment_id), date: demoText(r.date), vendor: demoText(r.vendor),
      invoice_no: demoText(r.invoice_no), amount: demoText(r.total),
    }));
    const complianceRows = records.map((r) => {
      const obj = {};
      COMPLIANCE_FIELDS.forEach((c) => { obj[c] = demoText(r[c]); });
      return obj;
    });
    const invoiceResults = validateInvoicesShared(invoiceRows);
    const complianceResults = validateComplianceShared(complianceRows, DEFAULT_TAX_RATES);
    const fraudResults = detectFraudShared(fraudRows);
    return records.map((_, i) => ({
      payment_id: fraudRows[i].payment_id,
      invoice_no: invoiceResults[i].invoice_no,
      date: invoiceResults[i].date,
      vendor: invoiceResults[i].vendor,
      total: invoiceResults[i].total,
      invoice_flags: invoiceResults[i].flags,
      compliance_flags: complianceResults[i].flags,
      fraud_flags: fraudResults[i].flags,
    }));
  }

  // -------------------------------------------------------------------------
  // Data entry automation demo (data-entry.html)
  // Mirrors parse_ledger_lines() in build.py.
  // -------------------------------------------------------------------------
  function initDataEntryDemo() {
    const root = $("#dataEntryDemo");
    if (!root) return;
    const input = $("#dataEntryInput");
    const zone = $("#dataEntryUploadZone");
    const fileInput = $("#dataEntryFileInput");
    const parseBtn = $("#dataEntryParseBtn");
    const resetBtn = $("#dataEntryResetBtn");
    const downloadBtn = $("#dataEntryDownloadBtn");
    const tbody = $("#dataEntryTableBody");
    const statsEl = $("#dataEntryStats");
    const statusEl = $("#dataEntryStatus");
    const messages = $("#dataEntryMessages");
    if (!input || !zone || !fileInput || !tbody || !statsEl || !statusEl || !messages) return;
    const initialText = input.value;
    const initialBody = tbody.innerHTML;
    const initialStats = statsEl.innerHTML;
    const initialStatus = statusEl.textContent;
    let currentResults = [];
    let currentSource = "sample";

    function parseEntryDate(text) {
      const raw = String(text || "").trim();
      if (!raw) return { iso: "", ok: false };
      let match = /^(\d{4})-(\d{2})-(\d{2})$/.exec(raw);
      let year, month, day;
      if (match) {
        year = Number(match[1]); month = Number(match[2]); day = Number(match[3]);
      } else {
        match = /^(\d{1,2})[/-](\d{1,2})[/-](\d{4})$/.exec(raw);
        if (!match) return { iso: "", ok: false };
        day = Number(match[1]); month = Number(match[2]); year = Number(match[3]);
      }
      const dt = new Date(Date.UTC(year, month - 1, day));
      if (dt.getUTCFullYear() !== year || dt.getUTCMonth() !== month - 1 || dt.getUTCDate() !== day) {
        return { iso: "", ok: false };
      }
      return {
        iso: String(year).padStart(4, "0") + "-" + String(month).padStart(2, "0") + "-" + String(day).padStart(2, "0"),
        ok: true,
      };
    }

    function parseEntryAmount(raw) {
      const text = String(raw === null || raw === undefined ? "" : raw).trim();
      const cleaned = text.replace(/,/g, "").replace(/₹/g, "").replace(/\u20b9/g, "").trim();
      if (!cleaned) return { amount: null, issue: "Missing amount" };
      const value = Number(cleaned);
      if (!Number.isFinite(value)) return { amount: null, issue: "Invalid amount: " + text };
      if (value < 0) return { amount: null, issue: "Negative amount: " + text };
      return { amount: value, issue: "" };
    }

    function parseLedgerLines(text) {
      const results = [];
      let lineNo = 0;
      String(text || "").split(/\r\n|\r|\n/).forEach((rawLine) => {
        const line = rawLine.trim();
        if (!line) return;
        lineNo += 1;
        let parts = line.split("|").map((p) => p.trim());
        const flags = [];
        if (parts.length < 4) {
          flags.push("Expected 4 fields: date | party | reference | amount");
          while (parts.length < 4) parts.push("");
        }
        const dateRaw = parts[0];
        const party = parts[1];
        const reference = parts[2];
        const amountRaw = parts.slice(3).join(" | ").trim();
        const parsedDate = parseEntryDate(dateRaw);
        if (!dateRaw) flags.push("Missing date");
        else if (!parsedDate.ok) flags.push("Invalid date: " + dateRaw);
        if (!party) flags.push("Missing party");
        if (!reference) flags.push("Missing reference");
        const parsedAmount = parseEntryAmount(amountRaw);
        if (parsedAmount.issue) flags.push(parsedAmount.issue);
        results.push({
          line: lineNo,
          date: parsedDate.ok ? parsedDate.iso : dateRaw,
          party, reference, amount: parsedAmount.amount, flags,
        });
      });
      return results;
    }

    function summary(results) {
      const total = results.length;
      const ready = results.filter((r) => !r.flags.length).length;
      return {
        total, ready, review: total - ready,
        issues: results.reduce((sum, r) => sum + r.flags.length, 0),
      };
    }

    function statsHtml(results) {
      const s = summary(results);
      return demoStatsHtml([
        ["Lines read", s.total, "Non-empty lines parsed"],
        ["Ready rows", s.ready, "Date, party, reference, amount"],
        ["Needs review", s.review, "Unclear rows kept visible"],
        ["Reasons raised", s.issues, "Across all checks"],
      ]);
    }

    function rowsHtml(results) {
      return results.map((r) => {
        const cls = r.flags.length ? ' class="inv-row-flagged"' : "";
        const status = r.flags.length
          ? '<span class="flag-pill flag-bad">Needs review</span>'
          : '<span class="flag-pill flag-ok">Ready</span>';
        const notes = r.flags.length
          ? '<div class="flag-list">' + r.flags.map((f) => '<span class="flag-pill flag-bad">' + demoEscape(f) + '</span>').join("") + '</div>'
          : '<span class="muted small">—</span>';
        return '<tr' + cls + '><td class="num">' + r.line + '</td><td>' + demoTextCell(r.date) + '</td><td>' +
          demoTextCell(r.party) + '</td><td>' + demoTextCell(r.reference) + '</td>' + demoMoneyCell(r.amount) +
          '<td>' + status + '</td><td>' + notes + '</td></tr>';
      }).join("");
    }

    function render(results) {
      tbody.innerHTML = rowsHtml(results);
      statsEl.innerHTML = statsHtml(results);
    }

    function parseAndShow(text, sourceKey, label, announceType, announceText) {
      const results = parseLedgerLines(text);
      if (!results.length) {
        demoAlert(messages, "error", "Add at least one non-empty ledger line, for example: 05/01/2026 | Sunrise Sample Traders | INV-2001 | 12,500.");
        return false;
      }
      if (results.length > DEMO_MAX_ROWS) {
        demoAlert(messages, "error", "Too many lines — this demo handles up to " + DEMO_MAX_ROWS + " lines at a time.");
        return false;
      }
      const s = summary(results);
      currentResults = results;
      currentSource = sourceKey;
      render(results);
      statusEl.textContent = label + " — " + s.total + " line" + (s.total === 1 ? "" : "s") + " parsed, " +
        s.ready + " ready, " + s.review + " need review.";
      if (announceType) demoAlert(messages, announceType, announceText(s));
      return true;
    }

    // Initialise state from the prefilled sample lines without touching the server-rendered markup.
    currentResults = parseLedgerLines(initialText);

    function handleFile(file) {
      demoReadTextFile(file, (text, name) => {
        const results = parseLedgerLines(text);
        if (!results.length) {
          demoAlert(messages, "error", "That file has no non-empty lines. Each line should use: date | party | reference | amount.");
          return;
        }
        if (results.length > DEMO_MAX_ROWS) {
          demoAlert(messages, "error", "Too many lines — this demo handles up to " + DEMO_MAX_ROWS + " lines at a time.");
          return;
        }
        input.value = text.replace(/\r\n/g, "\n").replace(/\r/g, "\n");
        parseAndShow(input.value, name, "Showing " + name, "success", (s) =>
          "Loaded " + name + " — " + s.total + " line" + (s.total === 1 ? "" : "s") + " parsed, " + s.review + " need review.");
      }, (error) => demoAlert(messages, "error", error));
    }

    demoWireDropzone(zone, fileInput, handleFile);
    if (parseBtn) parseBtn.addEventListener("click", () => {
      parseAndShow(input.value, "pasted", "Showing pasted lines", "success", (s) =>
        "Parsed " + s.total + " line" + (s.total === 1 ? "" : "s") + " — " + s.ready + " ready, " + s.review + " need review.");
    });
    if (resetBtn) resetBtn.addEventListener("click", () => {
      input.value = initialText;
      tbody.innerHTML = initialBody;
      statsEl.innerHTML = initialStats;
      statusEl.textContent = initialStatus;
      currentResults = parseLedgerLines(initialText);
      currentSource = "sample";
      demoAlert(messages, "info", "Reset to the built-in sample lines — all rows are made up.");
    });
    if (downloadBtn) downloadBtn.addEventListener("click", () => {
      if (!currentResults.length) {
        demoAlert(messages, "warning", "Nothing to download yet — parse at least one line first.");
        return;
      }
      const rows = [["line", "date", "party", "reference", "amount", "status", "issues"]];
      currentResults.forEach((r) => {
        rows.push([
          r.line, r.date, r.party, r.reference,
          r.amount === null ? "" : r.amount.toFixed(2),
          r.flags.length ? "Needs review" : "Ready",
          r.flags.join("; "),
        ]);
      });
      demoDownloadCsv("data-entry-results.csv", rows);
      demoAlert(messages, "success", "Downloaded data-entry-results.csv with " + currentResults.length + " parsed line(s).");
    });
  }

  // -------------------------------------------------------------------------
  // Financial forecasting demo (financial-forecasting.html)
  // Mirrors forecast_revenue() in build.py.
  // -------------------------------------------------------------------------
  function initForecastDemo() {
    const root = $("#forecastDemo");
    if (!root) return;
    const zone = $("#forecastUploadZone");
    const fileInput = $("#forecastFileInput");
    const resetBtn = $("#forecastResetBtn");
    const downloadBtn = $("#forecastDownloadBtn");
    const chartEl = $("#forecastChart");
    const tbody = $("#forecastTableBody");
    const statsEl = $("#forecastStats");
    const statusEl = $("#forecastStatus");
    const messages = $("#forecastMessages");
    if (!zone || !fileInput || !chartEl || !tbody || !statsEl || !statusEl || !messages) return;
    const REQUIRED = ["period", "revenue"];
    const HORIZON = 3;
    const BACKTEST = 3;
    const sampleCsv = demoReadEmbedded("forecastSampleCsv");
    const initialChart = chartEl.innerHTML;
    const initialBody = tbody.innerHTML;
    const initialStats = statsEl.innerHTML;
    const initialStatus = statusEl.textContent;
    let currentRes = null;

    function validateRevenueRows(records) {
      const series = [];
      const errors = [];
      records.forEach((row, idx) => {
        const n = idx + 1;
        const period = demoText(row.period);
        const revenueRaw = demoText(row.revenue);
        if (!period) errors.push("Row " + n + ": missing period.");
        const revenue = demoParseNumber(revenueRaw);
        if (!revenueRaw) errors.push("Row " + n + ": missing revenue.");
        else if (revenue === null) errors.push("Row " + n + ": revenue is not a number (" + revenueRaw + ").");
        else if (revenue < 0) errors.push("Row " + n + ": revenue cannot be negative (" + revenueRaw + ").");
        if (period && revenue !== null && revenue >= 0) series.push({ period, revenue });
      });
      return { series, errors };
    }

    function forecastPeriodLabels(periods) {
      const monthly = periods.every((p) => /^\d{4}-(0[1-9]|1[0-2])$/.test(p));
      if (monthly) {
        let year = Number(periods[periods.length - 1].slice(0, 4));
        let month = Number(periods[periods.length - 1].slice(5, 7));
        const labels = [];
        for (let k = 0; k < HORIZON; k += 1) {
          month += 1;
          if (month > 12) { month = 1; year += 1; }
          labels.push(String(year).padStart(4, "0") + "-" + String(month).padStart(2, "0"));
        }
        return labels;
      }
      const labels = [];
      for (let k = 0; k < HORIZON; k += 1) labels.push("Next " + (k + 1));
      return labels;
    }

    function computeForecast(series) {
      const n = series.length;
      const periods = series.map((r) => r.period);
      const history = series.map((r) => r.revenue);
      const meanX = (n - 1) / 2;
      const meanY = history.reduce((a, b) => a + b, 0) / n;
      let denom = 0, numer = 0;
      for (let x = 0; x < n; x += 1) {
        denom += (x - meanX) * (x - meanX);
        numer += (x - meanX) * (history[x] - meanY);
      }
      const slope = denom ? numer / denom : 0;
      const intercept = meanY - slope * meanX;
      const fitted = history.map((_, x) => intercept + slope * x);
      const forecastValues = [];
      for (let k = 0; k < HORIZON; k += 1) forecastValues.push(intercept + slope * (n + k));
      const window = Math.min(BACKTEST, n);
      const errors = [];
      for (let i = n - window; i < n; i += 1) errors.push(Math.abs(history[i] - fitted[i]));
      const mae = errors.reduce((a, b) => a + b, 0) / window;
      return {
        periods, history, fitted, errors, slope, intercept,
        forecastPeriods: forecastPeriodLabels(periods),
        forecastValues, window, mae, n,
      };
    }

    function axisMoney(value) {
      if (Math.abs(value) >= 1e5) return "₹" + (value / 1e5).toFixed(1) + "L";
      if (Math.abs(value) >= 1e3) return "₹" + (value / 1e3).toFixed(0) + "k";
      return "₹" + value.toFixed(0);
    }

    function chartSvg(res) {
      const W = 720, H = 270, padL = 68, padR = 18, padT = 18, padB = 42;
      const labels = res.periods.concat(res.forecastPeriods);
      const nHist = res.n;
      const total = nHist + res.forecastValues.length;
      const plotW = W - padL - padR;
      const plotH = H - padT - padB;
      const allVals = res.history.concat(res.forecastValues);
      let vmin = Math.min.apply(null, allVals), vmax = Math.max.apply(null, allVals);
      if (vmax === vmin) { vmin -= 1; vmax += 1; }
      const span = vmax - vmin;
      vmin = Math.max(0, vmin - span * 0.08);
      vmax = vmax + span * 0.08;
      const xAt = (i) => padL + plotW * i / (total - 1);
      const yAt = (v) => padT + plotH * (1 - (v - vmin) / (vmax - vmin));
      const f1 = (v) => Number(v).toFixed(1);
      const parts = ['<rect x="0" y="0" width="' + W + '" height="' + H + '" rx="12" fill="#FFFFFF"/>'];
      for (let k = 0; k < 4; k += 1) {
        const val = vmin + (vmax - vmin) * k / 3;
        const y = yAt(val);
        parts.push('<line x1="' + padL + '" y1="' + f1(y) + '" x2="' + (W - padR) + '" y2="' + f1(y) + '" stroke="#E6DAC6" stroke-width="1"/>');
        parts.push('<text x="' + (padL - 8) + '" y="' + f1(y + 3) + '" text-anchor="end" font-size="10" fill="#7D6C5A">' + demoEscape(axisMoney(val)) + '</text>');
      }
      const step = Math.max(1, Math.ceil(total / 8));
      const labelIdx = [];
      for (let i = 0; i < total; i += step) labelIdx.push(i);
      if (labelIdx.indexOf(total - 1) === -1) labelIdx.push(total - 1);
      labelIdx.forEach((i) => {
        parts.push('<text x="' + f1(xAt(i)) + '" y="' + (H - padB + 20) + '" text-anchor="middle" font-size="10" fill="#7D6C5A">' + demoEscape(labels[i]) + '</text>');
      });
      const divX = xAt(nHist - 1);
      parts.push('<line x1="' + f1(divX) + '" y1="' + padT + '" x2="' + f1(divX) + '" y2="' + (H - padB) + '" stroke="#D8C9B0" stroke-width="1" stroke-dasharray="3 4"/>');
      const trendPts = res.fitted.concat(res.forecastValues).map((v, i) => f1(xAt(i)) + "," + f1(yAt(v))).join(" ");
      parts.push('<polyline points="' + trendPts + '" fill="none" stroke="#B8860B" stroke-width="2.5" stroke-dasharray="6 5" stroke-linejoin="round" stroke-linecap="round"/>');
      const actualPts = res.history.map((v, i) => f1(xAt(i)) + "," + f1(yAt(v))).join(" ");
      parts.push('<polyline points="' + actualPts + '" fill="none" stroke="#306998" stroke-width="2.8" stroke-linejoin="round" stroke-linecap="round"/>');
      res.history.forEach((v, i) => {
        parts.push('<circle cx="' + f1(xAt(i)) + '" cy="' + f1(yAt(v)) + '" r="3.2" fill="#306998"/>');
      });
      res.forecastValues.forEach((v, k) => {
        const i = nHist + k;
        parts.push('<circle cx="' + f1(xAt(i)) + '" cy="' + f1(yAt(v)) + '" r="4.2" fill="#B8860B" stroke="#FFFFFF" stroke-width="1.5"/>');
      });
      const label = "Line chart of " + nHist + " actual periods and " + res.forecastValues.length + " forecast periods";
      return '<svg class="forecast-chart" viewBox="0 0 ' + W + ' ' + H + '" role="img" aria-label="' +
        demoEscape(label) + '" xmlns="http://www.w3.org/2000/svg"><title>' + demoEscape(label) + '</title>' +
        parts.join("") + '</svg>';
    }

    function statsHtml(res) {
      return demoStatsHtml([
        ["Periods", res.n, "Rows read from the CSV"],
        ["Latest actual", demoFormatMoney(res.history[res.n - 1]), res.periods[res.n - 1]],
        ["Next forecast", demoFormatMoney(res.forecastValues[0]), res.forecastPeriods[0]],
        ["Avg error (last 3)", demoFormatMoney(res.mae), "Mean absolute error vs trend"],
      ]);
    }

    function rowsHtml(res) {
      const rows = [];
      for (let i = 0; i < res.n; i += 1) {
        let err = "—";
        if (i >= res.n - res.window) err = demoFormatMoney(res.errors[i - (res.n - res.window)]);
        rows.push('<tr><td>' + demoEscape(res.periods[i]) + '</td><td><span class="flag-pill flag-ok">Actual</span></td>' +
          demoMoneyCell(res.history[i]) + demoMoneyCell(res.fitted[i]) +
          '<td class="num">' + demoEscape(err) + '</td></tr>');
      }
      res.forecastPeriods.forEach((label, k) => {
        const value = res.forecastValues[k];
        rows.push('<tr class="inv-row-forecast"><td>' + demoEscape(label) + '</td>' +
          '<td><span class="flag-pill flag-gold">Forecast</span></td>' +
          demoMoneyCell(value) + demoMoneyCell(value) + '<td class="num">—</td></tr>');
      });
      return rows.join("");
    }

    function slopeText(res) {
      return (res.slope >= 0 ? "+" : "") + demoFormatMoney(res.slope);
    }

    function statusText(res, prefix, madeUp) {
      return prefix + " — " + res.n + (madeUp ? " made-up periods. " : " periods. ") +
        "Trend " + slopeText(res) + " per period; next periods " + res.forecastPeriods[0] +
        " to " + res.forecastPeriods[res.forecastPeriods.length - 1] + ".";
    }

    function showResult(res, prefix, madeUp) {
      currentRes = res;
      chartEl.innerHTML = chartSvg(res);
      tbody.innerHTML = rowsHtml(res);
      statsEl.innerHTML = statsHtml(res);
      statusEl.textContent = statusText(res, prefix, madeUp);
    }

    function seriesFromCsv(text) {
      const rows = demoParseCsv(text);
      const parsed = demoParseCsvRecords(rows, REQUIRED, "period, revenue");
      if (parsed.error) return { error: parsed.error };
      const validated = validateRevenueRows(parsed.records);
      if (validated.errors.length) {
        const shown = validated.errors.slice(0, 4).join(" ");
        const more = validated.errors.length > 4 ? " (+" + (validated.errors.length - 4) + " more)" : "";
        return { error: "Could not forecast this file: " + shown + more };
      }
      if (validated.series.length < 3) {
        return { error: "At least 3 periods are needed to fit a trend and measure the last-3-period error." };
      }
      return { series: validated.series };
    }

    // Initialise state for CSV download without touching server-rendered markup.
    const initial = seriesFromCsv(sampleCsv);
    if (initial.series) currentRes = computeForecast(initial.series);

    function handleFile(file) {
      demoReadTextFile(file, (text, name) => {
        const parsed = seriesFromCsv(text);
        if (parsed.error) {
          demoAlert(messages, "error", parsed.error);
          return;
        }
        const res = computeForecast(parsed.series);
        showResult(res, "Showing " + name, false);
        demoAlert(messages, "success", "Loaded " + name + " — " + res.n + " periods, forecast for " +
          res.forecastPeriods[0] + " to " + res.forecastPeriods[res.forecastPeriods.length - 1] + ".");
      }, (error) => demoAlert(messages, "error", error));
    }

    demoWireDropzone(zone, fileInput, handleFile);
    if (resetBtn) resetBtn.addEventListener("click", () => {
      chartEl.innerHTML = initialChart;
      tbody.innerHTML = initialBody;
      statsEl.innerHTML = initialStats;
      statusEl.textContent = initialStatus;
      const state = seriesFromCsv(sampleCsv);
      currentRes = state.series ? computeForecast(state.series) : null;
      demoAlert(messages, "info", "Reset to the built-in sample data — all revenue figures are made up.");
    });
    if (downloadBtn) downloadBtn.addEventListener("click", () => {
      if (!currentRes) {
        demoAlert(messages, "warning", "Nothing to download yet — load a valid CSV first.");
        return;
      }
      const res = currentRes;
      const rows = [["period", "type", "revenue", "trend", "error"]];
      for (let i = 0; i < res.n; i += 1) {
        const err = i >= res.n - res.window ? res.errors[i - (res.n - res.window)].toFixed(2) : "";
        rows.push([res.periods[i], "actual", res.history[i].toFixed(2), res.fitted[i].toFixed(2), err]);
      }
      res.forecastPeriods.forEach((label, k) => {
        rows.push([label, "forecast", res.forecastValues[k].toFixed(2), res.forecastValues[k].toFixed(2), ""]);
      });
      demoDownloadCsv("financial-forecast-results.csv", rows);
      demoAlert(messages, "success", "Downloaded financial-forecast-results.csv with " + res.n + " actual and " +
        res.forecastPeriods.length + " forecast periods.");
    });
  }

  // -------------------------------------------------------------------------
  // Fraud and anomaly detection demo (fraud-detection.html)
  // Mirrors detect_fraud() in build.py.
  // -------------------------------------------------------------------------
  function initFraudDemo() {
    const root = $("#fraudDemo");
    if (!root) return;
    const zone = $("#fraudUploadZone");
    const fileInput = $("#fraudFileInput");
    const resetBtn = $("#fraudResetBtn");
    const downloadBtn = $("#fraudDownloadBtn");
    const tbody = $("#fraudTableBody");
    const statsEl = $("#fraudStats");
    const statusEl = $("#fraudStatus");
    const messages = $("#fraudMessages");
    if (!zone || !fileInput || !tbody || !statsEl || !statusEl || !messages) return;
    const REQUIRED = FRAUD_FIELDS;
    const sampleCsv = demoReadEmbedded("fraudSampleCsv");
    const initialBody = tbody.innerHTML;
    const initialStats = statsEl.innerHTML;
    const initialStatus = statusEl.textContent;
    let currentResults = [];

    function summary(results) {
      const total = results.length;
      const clean = results.filter((r) => !r.flags.length).length;
      return {
        total, clean, flagged: total - clean,
        issues: results.reduce((sum, r) => sum + r.flags.length, 0),
      };
    }

    function statsHtml(results) {
      const s = summary(results);
      return demoStatsHtml([
        ["Payments checked", s.total, "Rows read from the CSV"],
        ["Clean rows", s.clean, "No flags raised"],
        ["Flagged for review", s.flagged, "Check the source document"],
        ["Flags raised", s.issues, "Across all rules"],
      ]);
    }

    function rowsHtml(results) {
      return results.map((r) => {
        const cls = r.flags.length ? ' class="inv-row-flagged"' : "";
        return '<tr' + cls + '><td>' + demoTextCell(r.payment_id) + '</td><td>' + demoTextCell(r.date) +
          '</td><td>' + demoTextCell(r.vendor) + '</td><td>' + demoTextCell(r.invoice_no) + '</td>' +
          demoMoneyCell(r.amount) + '<td>' + demoFlagPills(r.flags) + '</td></tr>';
      }).join("");
    }

    function apply(records, prefix, announceType, announceText) {
      const results = detectFraudShared(records);
      currentResults = results;
      const s = summary(results);
      tbody.innerHTML = rowsHtml(results);
      statsEl.innerHTML = statsHtml(results);
      statusEl.textContent = prefix + " — " + s.total + " " + (prefix === "Showing built-in sample data" ? "made-up payments." : "payment" + (s.total === 1 ? "" : "s") + " checked.");
      if (announceType) demoAlert(messages, announceType, announceText(s));
    }

    const initialRows = demoParseCsv(sampleCsv);
    const initialParsed = demoParseCsvRecords(initialRows, REQUIRED, "payment_id, date, vendor, invoice_no, amount");
    if (!initialParsed.error) currentResults = detectFraudShared(initialParsed.records);

    function handleFile(file) {
      demoReadTextFile(file, (text, name) => {
        const parsed = demoParseCsvRecords(demoParseCsv(text), REQUIRED, "payment_id, date, vendor, invoice_no, amount");
        if (parsed.error) {
          demoAlert(messages, "error", parsed.error);
          return;
        }
        apply(parsed.records, "Showing " + name, "success", (s) =>
          "Loaded " + name + " — " + s.total + " payment" + (s.total === 1 ? "" : "s") + " checked, " +
          s.flagged + " flagged, " + s.issues + " flag" + (s.issues === 1 ? "" : "s") + " raised.");
      }, (error) => demoAlert(messages, "error", error));
    }

    demoWireDropzone(zone, fileInput, handleFile);
    if (resetBtn) resetBtn.addEventListener("click", () => {
      tbody.innerHTML = initialBody;
      statsEl.innerHTML = initialStats;
      statusEl.textContent = initialStatus;
      currentResults = initialParsed.error ? [] : detectFraudShared(initialParsed.records);
      demoAlert(messages, "info", "Reset to the built-in sample data — all payments are made up.");
    });
    if (downloadBtn) downloadBtn.addEventListener("click", () => {
      if (!currentResults.length) {
        demoAlert(messages, "warning", "Nothing to download yet — load a valid CSV first.");
        return;
      }
      const rows = [["payment_id", "date", "vendor", "invoice_no", "amount", "flags"]];
      currentResults.forEach((r) => {
        rows.push([
          r.payment_id, r.date, r.vendor, r.invoice_no,
          r.amount === null ? "" : r.amount.toFixed(2),
          r.flags.join("; "),
        ]);
      });
      demoDownloadCsv("fraud-detection-results.csv", rows);
      demoAlert(messages, "success", "Downloaded fraud-detection-results.csv with " + currentResults.length + " payment(s).");
    });
  }

  // -------------------------------------------------------------------------
  // Compliance checks demo (compliance-checks.html)
  // Mirrors validate_compliance() and parse_tax_rates() in build.py.
  // -------------------------------------------------------------------------
  function initComplianceDemo() {
    const root = $("#complianceDemo");
    if (!root) return;
    const zone = $("#complianceUploadZone");
    const fileInput = $("#complianceFileInput");
    const resetBtn = $("#complianceResetBtn");
    const downloadBtn = $("#complianceDownloadBtn");
    const ratesInput = $("#complianceRates");
    const ratesBtn = $("#complianceRatesBtn");
    const tbody = $("#complianceTableBody");
    const statsEl = $("#complianceStats");
    const statusEl = $("#complianceStatus");
    const messages = $("#complianceMessages");
    if (!zone || !fileInput || !tbody || !statsEl || !statusEl || !messages) return;
    const REQUIRED = COMPLIANCE_FIELDS;
    const sampleCsv = demoReadEmbedded("complianceSampleCsv");
    const initialBody = tbody.innerHTML;
    const initialStats = statsEl.innerHTML;
    const initialStatus = statusEl.textContent;
    const defaultRatesText = demoRatesText(DEFAULT_TAX_RATES);
    let currentRecords = [];
    let currentSource = null; // null = built-in sample
    let currentRates = DEFAULT_TAX_RATES.slice();
    let currentResults = [];

    function summary(results) {
      const total = results.length;
      const clean = results.filter((r) => !r.flags.length).length;
      return {
        total, clean, flagged: total - clean,
        issues: results.reduce((sum, r) => sum + r.flags.length, 0),
      };
    }

    function statsHtml(results) {
      const s = summary(results);
      return demoStatsHtml([
        ["Invoices checked", s.total, "Rows read from the CSV"],
        ["Clean rows", s.clean, "No compliance flags"],
        ["Flagged rows", s.flagged, "Need a closer look"],
        ["Flags raised", s.issues, "Across all rules"],
      ]);
    }

    function rateCell(rate) {
      if (rate === null || rate === undefined) return '<td class="num inv-missing">—</td>';
      return '<td class="num">' + demoEscape(demoFmtNum(rate)) + '%</td>';
    }

    function gstinCell(gstin) {
      return gstin ? '<td><span class="mono">' + demoEscape(gstin) + '</span></td>'
        : '<td><span class="inv-missing">Missing</span></td>';
    }

    function rowsHtml(results) {
      return results.map((r) => {
        const cls = r.flags.length ? ' class="inv-row-flagged"' : "";
        return '<tr' + cls + '><td>' + demoTextCell(r.invoice_no) + '</td><td>' + demoTextCell(r.date) +
          '</td><td>' + demoTextCell(r.vendor) + '</td>' + gstinCell(r.gstin) +
          demoMoneyCell(r.taxable_value) + rateCell(r.tax_rate) + demoMoneyCell(r.tax) +
          demoMoneyCell(r.total) + '<td>' + demoFlagPills(r.flags) + '</td></tr>';
      }).join("");
    }

    function statusFor(results) {
      const n = results.length;
      const tail = "Allowed tax rates: " + demoRatesText(currentRates) + ".";
      if (currentSource === null) {
        return "Showing built-in sample data — " + n + " made-up invoices. " + tail;
      }
      return "Showing " + currentSource + " — " + n + " invoice" + (n === 1 ? "" : "s") + " checked. " + tail;
    }

    function render(results) {
      currentResults = results;
      tbody.innerHTML = rowsHtml(results);
      statsEl.innerHTML = statsHtml(results);
      statusEl.textContent = statusFor(results);
    }

    const initialParsed = demoParseCsvRecords(demoParseCsv(sampleCsv), REQUIRED,
      "invoice_no, date, vendor, gstin, taxable_value, tax_rate, tax, total");
    if (initialParsed.error) {
      currentRecords = [];
    } else {
      currentRecords = initialParsed.records;
      currentResults = validateComplianceShared(currentRecords, currentRates);
    }

    function applyRates(rates, sourceLabel) {
      const results = validateComplianceShared(currentRecords, rates);
      render(results);
      return results;
    }

    function handleFile(file) {
      demoReadTextFile(file, (text, name) => {
        const parsed = demoParseCsvRecords(demoParseCsv(text), REQUIRED,
          "invoice_no, date, vendor, gstin, taxable_value, tax_rate, tax, total");
        if (parsed.error) {
          demoAlert(messages, "error", parsed.error);
          return;
        }
        currentRecords = parsed.records;
        currentSource = name;
        const results = applyRates(currentRates, "Showing " + name);
        const s = summary(results);
        demoAlert(messages, "success", "Loaded " + name + " — " + s.total + " invoice" + (s.total === 1 ? "" : "s") +
          " checked, " + s.flagged + " flagged, " + s.issues + " flag" + (s.issues === 1 ? "" : "s") + " raised.");
      }, (error) => demoAlert(messages, "error", error));
    }

    function handleApplyRates() {
      if (!ratesInput) return;
      const parsed = parseTaxRatesShared(ratesInput.value);
      if (parsed.error) {
        demoAlert(messages, "error", parsed.error);
        return;
      }
      currentRates = parsed.rates;
      ratesInput.value = demoRatesText(currentRates);
      const results = applyRates(currentRates, "");
      const s = summary(results);
      demoAlert(messages, "success", "Allowed tax rates updated to " + demoRatesText(currentRates) +
        " — results recalculated: " + s.flagged + " flagged, " + s.issues + " flag" + (s.issues === 1 ? "" : "s") + " raised.");
    }

    demoWireDropzone(zone, fileInput, handleFile);
    if (ratesBtn) ratesBtn.addEventListener("click", handleApplyRates);
    if (ratesInput) ratesInput.addEventListener("keydown", (e) => {
      if (e.key === "Enter") { e.preventDefault(); handleApplyRates(); }
    });
    if (resetBtn) resetBtn.addEventListener("click", () => {
      tbody.innerHTML = initialBody;
      statsEl.innerHTML = initialStats;
      statusEl.textContent = initialStatus;
      if (ratesInput) ratesInput.value = defaultRatesText;
      currentRates = DEFAULT_TAX_RATES.slice();
      currentSource = null;
      currentRecords = initialParsed.error ? [] : initialParsed.records;
      currentResults = initialParsed.error ? [] : validateComplianceShared(currentRecords, currentRates);
      demoAlert(messages, "info", "Reset to the built-in sample data and default tax rates — all invoices are made up.");
    });
    if (downloadBtn) downloadBtn.addEventListener("click", () => {
      if (!currentResults.length) {
        demoAlert(messages, "warning", "Nothing to download yet — load a valid CSV first.");
        return;
      }
      const rows = [COMPLIANCE_FIELDS.concat(["flags"])];
      currentResults.forEach((r) => {
        rows.push([
          r.invoice_no, r.date, r.vendor, r.gstin,
          r.taxable_value === null ? "" : r.taxable_value.toFixed(2),
          r.tax_rate === null ? "" : demoFmtNum(r.tax_rate),
          r.tax === null ? "" : r.tax.toFixed(2),
          r.total === null ? "" : r.total.toFixed(2),
          r.flags.join("; "),
        ]);
      });
      demoDownloadCsv("compliance-check-results.csv", rows);
      demoAlert(messages, "success", "Downloaded compliance-check-results.csv with " + currentResults.length + " invoice(s).");
    });
  }

  // -------------------------------------------------------------------------
  // Run all checks demo (run-all-checks.html)
  // Mirrors run_all_checks() in build.py.
  // -------------------------------------------------------------------------
  function initAllChecksDemo() {
    const root = $("#allChecksDemo");
    if (!root) return;
    const zone = $("#allChecksUploadZone");
    const fileInput = $("#allChecksFileInput");
    const resetBtn = $("#allChecksResetBtn");
    const downloadBtn = $("#allChecksDownloadBtn");
    const tbody = $("#allChecksTableBody");
    const statsEl = $("#allChecksStats");
    const enginesEl = $("#allChecksEngines");
    const statusEl = $("#allChecksStatus");
    const messages = $("#allChecksMessages");
    if (!zone || !fileInput || !tbody || !statsEl || !enginesEl || !statusEl || !messages) return;
    const REQUIRED = ["payment_id", "invoice_no", "date", "vendor", "gstin", "taxable_value", "tax_rate", "tax", "total"];
    const EXPECTED = "payment_id, invoice_no, date, vendor, gstin, taxable_value, tax_rate, tax, total";
    const sampleCsv = demoReadEmbedded("allChecksSampleCsv");
    const initialBody = tbody.innerHTML;
    const initialStats = statsEl.innerHTML;
    const initialEngines = enginesEl.innerHTML;
    const initialStatus = statusEl.textContent;
    let currentMerged = [];

    function summary(merged) {
      const total = merged.length;
      const clean = merged.filter((m) => !(m.invoice_flags.length || m.compliance_flags.length || m.fraud_flags.length)).length;
      const invFlags = merged.reduce((s, m) => s + m.invoice_flags.length, 0);
      const compFlags = merged.reduce((s, m) => s + m.compliance_flags.length, 0);
      const fraudFlags = merged.reduce((s, m) => s + m.fraud_flags.length, 0);
      return {
        total, clean, flagged: total - clean, issues: invFlags + compFlags + fraudFlags,
        invoice_flags: invFlags, compliance_flags: compFlags, fraud_flags: fraudFlags,
        invoice_rows: merged.filter((m) => m.invoice_flags.length).length,
        compliance_rows: merged.filter((m) => m.compliance_flags.length).length,
        fraud_rows: merged.filter((m) => m.fraud_flags.length).length,
      };
    }

    function statsHtml(merged) {
      const s = summary(merged);
      return demoStatsHtml([
        ["Rows checked", s.total, "Rows read from the combined CSV"],
        ["Clean across all checks", s.clean, "No flags from any engine"],
        ["Flagged rows", s.flagged, "At least one engine raised a flag"],
        ["Total flags", s.issues, "Across all three engines"],
      ]);
    }

    function enginesHtml(merged) {
      const s = summary(merged);
      return demoStatsHtml([
        ["Invoice processing", s.invoice_rows, s.invoice_flags + " flag(s) raised"],
        ["Compliance checks", s.compliance_rows, s.compliance_flags + " flag(s) raised"],
        ["Fraud & anomaly", s.fraud_rows, s.fraud_flags + " flag(s) raised"],
      ]);
    }

    function rowsHtml(merged) {
      return merged.map((m) => {
        const hasFlags = m.invoice_flags.length || m.compliance_flags.length || m.fraud_flags.length;
        const cls = hasFlags ? ' class="inv-row-flagged"' : "";
        return '<tr' + cls + '><td>' + demoTextCell(m.payment_id) + '</td><td>' + demoTextCell(m.invoice_no) +
          '</td><td>' + demoTextCell(m.date) + '</td><td>' + demoTextCell(m.vendor) + '</td>' +
          demoMoneyCell(m.total) +
          '<td>' + demoFlagPills(m.invoice_flags, "Clean") + '</td>' +
          '<td>' + demoFlagPills(m.compliance_flags, "Clean") + '</td>' +
          '<td>' + demoFlagPills(m.fraud_flags, "Clean") + '</td></tr>';
      }).join("");
    }

    function statusFor(merged, source) {
      const s = summary(merged);
      return source + " — " + s.total + " made-up invoices across 3 checks. Flagged rows: invoice processing " +
        s.invoice_rows + " · compliance checks " + s.compliance_rows + " · fraud & anomaly " + s.fraud_rows + ".";
    }

    function apply(records, source, announceType, announceText) {
      const merged = runAllChecksShared(records);
      currentMerged = merged;
      const s = summary(merged);
      tbody.innerHTML = rowsHtml(merged);
      statsEl.innerHTML = statsHtml(merged);
      enginesEl.innerHTML = enginesHtml(merged);
      statusEl.textContent = statusFor(merged, source);
      if (announceType) demoAlert(messages, announceType, announceText(s));
    }

    const initialParsed = demoParseCsvRecords(demoParseCsv(sampleCsv), REQUIRED, EXPECTED);
    if (!initialParsed.error) currentMerged = runAllChecksShared(initialParsed.records);

    function handleFile(file) {
      demoReadTextFile(file, (text, name) => {
        const parsed = demoParseCsvRecords(demoParseCsv(text), REQUIRED, EXPECTED);
        if (parsed.error) {
          demoAlert(messages, "error", parsed.error);
          return;
        }
        apply(parsed.records, "Showing " + name, "success", (s) =>
          "Loaded " + name + " — " + s.total + " invoice" + (s.total === 1 ? "" : "s") + " checked by all 3 engines, " +
          s.flagged + " flagged, " + s.issues + " flag" + (s.issues === 1 ? "" : "s") + " raised.");
      }, (error) => demoAlert(messages, "error", error));
    }

    demoWireDropzone(zone, fileInput, handleFile);
    if (resetBtn) resetBtn.addEventListener("click", () => {
      tbody.innerHTML = initialBody;
      statsEl.innerHTML = initialStats;
      enginesEl.innerHTML = initialEngines;
      statusEl.textContent = initialStatus;
      currentMerged = initialParsed.error ? [] : runAllChecksShared(initialParsed.records);
      demoAlert(messages, "info", "Reset to the built-in sample data — all invoices and payments are made up.");
    });
    if (downloadBtn) downloadBtn.addEventListener("click", () => {
      if (!currentMerged.length) {
        demoAlert(messages, "warning", "Nothing to download yet — load a valid CSV first.");
        return;
      }
      const rows = [["payment_id", "invoice_no", "date", "vendor", "total", "invoice_checks", "compliance_checks", "fraud_checks", "status"]];
      currentMerged.forEach((m) => {
        const hasFlags = m.invoice_flags.length || m.compliance_flags.length || m.fraud_flags.length;
        rows.push([
          m.payment_id, m.invoice_no, m.date, m.vendor,
          m.total === null ? "" : m.total.toFixed(2),
          m.invoice_flags.join("; "), m.compliance_flags.join("; "), m.fraud_flags.join("; "),
          hasFlags ? "Review" : "Clean",
        ]);
      });
      demoDownloadCsv("all-checks-results.csv", rows);
      demoAlert(messages, "success", "Downloaded all-checks-results.csv with " + currentMerged.length + " invoice(s).");
    });
  }

  initSkillTabs();
  initCertTabs();
  initCertThumbFallback();
  initCopyEmail();
  initPrintResume();
  initNotifications();
  initSmoothAnchors();
  initInvoiceDemo();
  initDataEntryDemo();
  initForecastDemo();
  initFraudDemo();
  initComplianceDemo();
  initAllChecksDemo();
})();
