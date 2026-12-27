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

  initSkillTabs();
  initCopyEmail();
  initPrintResume();
  initNotifications();
  initSmoothAnchors();
})();
