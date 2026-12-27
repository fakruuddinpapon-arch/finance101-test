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

  initSkillTabs();
  initCertTabs();
  initCertThumbFallback();
  initCopyEmail();
  initPrintResume();
  initNotifications();
  initSmoothAnchors();
  initInvoiceDemo();
})();
