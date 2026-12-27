#!/usr/bin/env python3
"""Optional browser audit for the generated Fakru Uddin Papon portfolio + accounting lab (Chrome DevTools Protocol).

Requirements (development only): Google Chrome, Python packages `requests` and
`websockets`. This is not needed to build or use the site.

Usage:
    python tools/browser_audit.py
"""
from __future__ import annotations

import base64
import json
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SITE = ROOT / "site"
CHROME = Path(r"C:\Program Files\Google\Chrome\Application\chrome.exe")
PORT = 9333
TMP = Path(tempfile.gettempdir()) / "opencode"
SHOTS = TMP / "shots"


class CDP:
    def __init__(self, ws):
        self.ws = ws
        self.next_id = 0
        self.events = []
        self.errors = []

    def _handle(self, msg):
        if msg.get("id") is None:
            self.events.append(msg)
            method = msg.get("method")
            params = msg.get("params", {})
            if method == "Runtime.exceptionThrown":
                d = params.get("exceptionDetails", {})
                desc = d.get("exception", {}).get("description") or d.get("text") or "exception"
                self.errors.append("Runtime exception: " + desc)
            elif method == "Log.entryAdded":
                e = params.get("entry", {})
                if e.get("level") == "error":
                    self.errors.append("Log error: " + (e.get("text") or "") + " " + (e.get("url") or ""))
            elif method == "Runtime.consoleAPICalled" and params.get("type") == "error":
                self.errors.append("console.error: " + " ".join(str(a.get("value", "")) for a in params.get("args", [])))

    def send(self, method, params=None, timeout=20):
        self.next_id += 1
        mid = self.next_id
        self.ws.send(json.dumps({"id": mid, "method": method, "params": params or {}}))
        end = time.time() + timeout
        while time.time() < end:
            msg = json.loads(self.ws.recv(timeout=max(0.1, end - time.time())))
            self._handle(msg)
            if msg.get("id") == mid:
                if "error" in msg:
                    raise RuntimeError(f"{method}: {msg['error']}")
                return msg.get("result", {})
        raise TimeoutError(f"{method} timed out")

    def wait_event(self, name, timeout=15):
        for i, ev in enumerate(self.events):
            if ev.get("method") == name:
                return self.events.pop(i)
        end = time.time() + timeout
        while time.time() < end:
            msg = json.loads(self.ws.recv(timeout=max(0.1, end - time.time())))
            self._handle(msg)
            if msg.get("method") == name:
                return msg
        raise TimeoutError(f"Event {name} timed out")

    def navigate(self, path: Path, wait=0.6):
        # Drop queued events from earlier pages so the load wait applies to this navigation.
        self.events.clear()
        res = self.send("Page.navigate", {"url": path.resolve().as_uri()})
        if res.get("errorText"):
            raise RuntimeError(f"Navigation to {path.name} failed: {res['errorText']}")
        self.wait_event("Page.loadEventFired")
        time.sleep(wait)

    def evaluate(self, expression):
        res = self.send("Runtime.evaluate", {"expression": expression, "awaitPromise": True,
                                             "returnByValue": True, "userGesture": True})
        if "exceptionDetails" in res:
            d = res["exceptionDetails"]
            desc = d.get("exception", {}).get("description") or d.get("text") or "evaluation failed"
            raise RuntimeError(f"JS evaluation failed: {desc}\nExpression: {expression[:400]}")
        return res.get("result", {}).get("value")

    def viewport(self, width, height, mobile=False):
        self.send("Emulation.setDeviceMetricsOverride", {"width": width, "height": height,
                                                         "deviceScaleFactor": 1, "mobile": mobile})

    def screenshot(self, name, full=False):
        SHOTS.mkdir(parents=True, exist_ok=True)
        params = {"format": "png", "captureBeyondViewport": full}
        if full:
            metrics = self.send("Page.getLayoutMetrics")["cssContentSize"]
            params["clip"] = {"x": 0, "y": 0, "width": metrics["width"], "height": metrics["height"], "scale": 1}
        data = self.send("Page.captureScreenshot", params, timeout=40)["data"]
        path = SHOTS / name
        path.write_bytes(base64.b64decode(data))
        return str(path)


def main():
    if not CHROME.exists():
        sys.exit(f"Chrome not found at {CHROME}")
    try:
        import requests
        from websockets.sync.client import connect
    except Exception as exc:  # noqa: BLE001
        sys.exit(f"Audit needs requests and websockets: {exc}")

    profile = TMP / "chrome-audit-profile"
    shutil.rmtree(profile, ignore_errors=True)
    shutil.rmtree(SHOTS, ignore_errors=True)
    proc = subprocess.Popen([
        str(CHROME), "--headless=new", "--disable-gpu", "--no-sandbox", f"--remote-debugging-port={PORT}",
        "--remote-allow-origins=*", f"--user-data-dir={profile}", "--allow-file-access-from-files",
        "--window-size=1440,1000", "--no-first-run", "--no-default-browser-check", "about:blank",
    ], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    checks = []

    def check(name, cond, detail=""):
        checks.append((name, bool(cond), str(detail)))
        print(("PASS " if cond else "FAIL ") + name + (("  — " + str(detail)[:220]) if (detail and not cond) else ""))

    try:
        base = f"http://127.0.0.1:{PORT}"
        for _ in range(80):
            try:
                req = requests.get(base + "/json/version", timeout=1)
                if req.ok:
                    break
            except Exception:  # noqa: BLE001
                time.sleep(0.25)
        else:
            sys.exit("Chrome DevTools endpoint did not start")
        targets = requests.get(base + "/json/list", timeout=5).json()
        page = next(t for t in targets if t["type"] == "page")
        with connect(page["webSocketDebuggerUrl"], max_size=64 * 1024 * 1024) as ws:
            c = CDP(ws)
            for method in ("Page.enable", "Runtime.enable", "Log.enable"):
                c.send(method)

            # ----------------------------------------------------------- desktop shots + basics
            c.viewport(1440, 1000)
            c.navigate(SITE / "browse.html")
            c.evaluate("localStorage.removeItem('ledgerlab.dataset.v1')")
            c.navigate(SITE / "browse.html", wait=0.4)
            c.navigate(SITE / "index.html")

            base_font = c.evaluate("getComputedStyle(document.body).fontFamily")
            check("index boots with shared CSS", "DM Sans" in base_font or "Segoe UI" in base_font, base_font)
            check("index has header + footer", c.evaluate("!!document.querySelector('.site-header') && !!document.querySelector('.site-footer')"))
            portfolio = c.evaluate("""(() => ({
              title: document.title,
              ids: ['home','about','education','coursework','iimb-course','skills','projects','analytics','ai-automation','creative','vision','resume','contact','studio'].filter(id => !!document.getElementById(id)),
              bodyText: document.body.innerText,
              projects: [...document.querySelectorAll('.project-card h3')].map(x => x.textContent.trim()),
              resumeLinks: [...document.querySelectorAll('a[download]')].map(a => a.getAttribute('href')),
              portrait: (() => { const i = document.querySelector('.pf-portrait'); return i ? {src: i.getAttribute('src'), w: i.naturalWidth, done: i.complete} : null; })(),
              socials: ['https://www.instagram.com/paponfrombd/', 'https://www.facebook.com/paponfrombd',
                        'https://www.youtube.com/@paponfrombd'].map(u => [...document.querySelectorAll('a[href="' + u + '"]')].length),
              paponFromBd: document.body.innerText.includes('Papon From BD'),
              overflow: document.documentElement.scrollWidth - document.documentElement.clientWidth,
            }))()""")
            check("portfolio sections render with personal title", "Fakru Uddin Papon" in portfolio["title"] and len(portfolio["ids"]) == 14,
                  {"title": portfolio["title"], "ids": portfolio["ids"]})
            bio_ok = all(s in portfolio["bodyText"] for s in (
                "B.Com (Hons.) Student at Banaras Hindu University",
                "Banaras Hindu University (BHU)",
                "Indian Institute of Management Bangalore (IIMB)",
                "THINK GLOBALLY, BUILD INTERNATIONALLY",
                "Think Globally. Create Fearlessly. Innovate Continuously. Build Beyond Borders.",
                "Let's connect, exchange ideas, and create opportunities together!",
                "International Business Networking", "Creative Freelance Projects",
                "Graphic Designer", "Photo & Video Ads",
            )) and not any(s in portfolio["bodyText"] for s in (
                "Third Year Student", "Third-year", "Bachelor's in Accounting", "Academic Projects Only"))
            check("updated bio, education, coursework, vision and open-to copy render (no old claims)", bio_ok)
            body_low = portfolio["bodyText"].lower()
            coursework_ok = all(s.lower() in body_low for s in (
                "Semester-wise BHU coursework", "32 papers", "100 credits",
                "Semester 1", "July 2024", "Semester 5", "July 2026",
                "COMMJ11", "COMSE11", "Financial Accounting", "Business Entrepreneurship",
                "Specialised Accounting", "Advanced Accountancy", "Advanced Company Accounts",
                "Business Statistics", "Marketing Strategy", "Internship",
                "SWAYAM", "8-week course", "AI in Bookkeeping and Tax", "RPA and AI",
                "Fathom, Digits, Canopy, Karbon, AI and Keeper", "GPT and API",
                "Week 8", "Ethical and Practical Considerations in AI for Accounting",
            ))
            check("BHU semester-wise coursework and IIMB SWAYAM 8-week syllabus render", coursework_ok)
            expected_projects = {"PAPON LedgerWorks", "STAR GREEN HEAVEN", "AI in Accounting",
                                 "Financial Data Analytics", "Creative Design Portfolio", "Photography & Video Editing"}
            check("all six portfolio projects are listed", expected_projects.issubset(set(portfolio["projects"])), portfolio["projects"])
            check("resume PDF + analytics assets are linked as downloads",
                  "assets/Fakru_Uddin_Papon_Resume.pdf" in portfolio["resumeLinks"]
                  and "assets/analytics_demo.py" in portfolio["resumeLinks"]
                  and "assets/analytics/sample_financials.csv" in portfolio["resumeLinks"], portfolio["resumeLinks"])
            check("HD profile portrait loads in the hero",
                  portfolio["portrait"] is not None and portfolio["portrait"]["src"] == "assets/profile.jpg"
                  and portfolio["portrait"]["done"] and portfolio["portrait"]["w"] == 1176, portfolio["portrait"])
            check("Instagram, Facebook and YouTube links for Papon From BD appear in hero, contact and footer",
                  all(n >= 3 for n in portfolio["socials"]) and portfolio["paponFromBd"], portfolio["socials"])
            check("desktop index has no horizontal overflow", portfolio["overflow"] <= 1, portfolio["overflow"])

            tabs = c.evaluate("""(() => {
              const all = [...document.querySelectorAll('[data-skill-tab]')];
              const target = document.querySelector('[data-skill-tab="programming"]');
              target.click();
              const panel = document.querySelector('[data-skill-panel="programming"]');
              const visiblePanels = [...document.querySelectorAll('[data-skill-panel]')].filter(p => !p.hidden).length;
              return {count: all.length, selected: target.getAttribute('aria-selected'),
                      hidden: panel.hidden, visiblePanels, text: panel.innerText,
                      allText: [...document.querySelectorAll('[data-skill-panel]')].map(p => p.innerText).join(' '),
                      activeTabs: document.querySelectorAll('.skill-tab.active').length};
            })()""")
            check("skills dashboard tabs switch panels and include Python, Excel, Power BI, NLP and RPA",
                  tabs["count"] == 4 and tabs["selected"] == "true" and not tabs["hidden"] and tabs["visiblePanels"] == 1
                  and tabs["activeTabs"] == 1
                  and all(s in tabs["text"] for s in ("NumPy", "Matplotlib", "Matplotlib Pyplot (plt)", "Pandas", "Google Sheets",
                                                       "Microsoft Excel", "Power BI", "Machine Learning", "Natural Language Processing (NLP)"))
                  and "Robotic Process Automation (RPA)" in tabs["allText"], tabs)
            charts = c.evaluate("""(async () => {
              const imgs = [...document.querySelectorAll('.analytics-chart img')];
              const last = imgs[imgs.length - 1];
              if (last) last.scrollIntoView({block: 'center'});
              for (let i = 0; i < 50; i++) {
                if (imgs.every(img => img.complete)) break;
                await new Promise(r => setTimeout(r, 100));
              }
              return imgs.map(i => ({src: i.getAttribute('src'), w: i.naturalWidth, done: i.complete}));
            })()""")
            check("Matplotlib analytics charts load as real images",
                  len(charts) == 3 and all(ch["done"] and ch["w"] > 0 for ch in charts), charts)
            copy_test = c.evaluate("""(async () => {
              const btn = document.getElementById('copyEmailBtn');
              btn.click();
              await new Promise(r => setTimeout(r, 150));
              return {status: document.getElementById('copyStatus').textContent, label: btn.textContent};
            })()""")
            check("copy-email button gives feedback", bool(copy_test["status"].strip()), copy_test)
            print("shot:", c.screenshot("01-index-desktop.png", full=True))

            c.navigate(SITE / "browse.html")
            state = c.evaluate("""(() => ({
              rows: document.querySelectorAll('#problemTableBody tr').length,
              count: document.getElementById('resultCount').textContent,
              pager: document.getElementById('pagination').innerText,
              stats: document.querySelectorAll('#browseStats .mini-stat').length,
              status: document.getElementById('datasetStatus').innerText,
            }))()""")
            check("browse lists 7 built-in problems (4 on first page)", state["rows"] == 4 and "7 problems" in state["count"], state)
            check("browse stats + status rendered", state["stats"] == 4 and "Built-in dataset" in state["status"], state)
            print("shot:", c.screenshot("02-browse-desktop.png", full=True))

            # pagination
            c.evaluate("document.querySelector('#pagination [data-page=\"2\"]').click()")
            p2 = c.evaluate("({rows: document.querySelectorAll('#problemTableBody tr').length, pager: document.getElementById('pagination').innerText, text: document.querySelector('#problemTableBody').innerText})")
            check("pagination page 2 shows remaining 3 problems", p2["rows"] == 3 and "Showing 5–7 of 7 problems" in p2["pager"], p2)

            # search + filters
            c.evaluate("""(() => { const i = document.getElementById('searchInput'); i.value = 'commission'; i.dispatchEvent(new Event('input', {bubbles:true})); })()""")
            time.sleep(0.3)
            s1 = c.evaluate("({rows: document.querySelectorAll('#problemTableBody tr').length, text: document.querySelector('#problemTableBody').innerText})")
            check("search 'commission' finds 3 problems", s1["rows"] == 3 and all(x in s1["text"] for x in ("IL12", "PS02", "PS05")), s1)
            c.evaluate("""(() => { const i = document.getElementById('searchInput'); i.value = ''; i.dispatchEvent(new Event('input', {bubbles:true})); const d = document.getElementById('difficultyFilter'); d.value = 'easy'; d.dispatchEvent(new Event('change', {bubbles:true})); })()""")
            time.sleep(0.3)
            s2 = c.evaluate("({rows: document.querySelectorAll('#problemTableBody tr').length, count: document.getElementById('resultCount').textContent, text: document.querySelector('#problemTableBody').innerText, ids: [...document.querySelectorAll('#problemTableBody .id-chip')].map(x=>x.textContent)})")
            check("difficulty=easy returns all 7 problems", s2["rows"] == 4 and "7 problems" in s2["count"], s2)
            c.evaluate("""(() => { const f = document.getElementById('conceptFilter'); f.value = "Manager's Commission"; f.dispatchEvent(new Event('change', {bubbles:true})); })()""")
            time.sleep(0.2)
            s3 = c.evaluate("({ids: [...document.querySelectorAll('#problemTableBody .id-chip')].map(x=>x.textContent), count: document.getElementById('resultCount').textContent})")
            check("concept filter narrows further", s3["ids"] == ["IL12", "PS02", "PS05"], s3)
            c.evaluate("document.getElementById('clearFiltersBtn').click()")
            check("clear filters restores all 7 (4 rows on page 1)", c.evaluate("document.querySelectorAll('#problemTableBody tr').length") == 4)

            # empty state
            c.evaluate("""(() => { const i = document.getElementById('searchInput'); i.value = 'zzzz-nothing'; i.dispatchEvent(new Event('input', {bubbles:true})); })()""")
            time.sleep(0.3)
            check("empty search shows empty state", c.evaluate("document.getElementById('problemTableBody').innerText").find("No problems match") >= 0)
            c.evaluate("document.getElementById('clearFiltersBtn').click()")

            # ----------------------------------------------------------- dataset upload (valid)
            upload_js = """(async () => {
              const p = ACCOUNTING_DATA.problems[0];
              const headers = ['id','title','business','proprietor','period_end','difficulty','topic','source','concepts','scenario','adjustment_text','trial_balance_json','adjustments_json'];
              const row = ['UP01','Uploaded Test — ' + p.title,'Uploaded Test Works',p.proprietor,p.periodEnd,'Medium','Uploaded CSV','Browser upload',p.concepts.join('|'),'A tiny uploaded dataset used to audit uploads and live calculation.', p.adjustmentText.join('||'), JSON.stringify(p.trialBalance), JSON.stringify(p.adjustments)];
              const cell = (v) => { const s = String(v ?? ''); return /[",\\n\\r]/.test(s) ? '"' + s.replace(/"/g, '""') + '"' : s; };
              const csv = [headers, row].map(r => r.map(cell).join(',')).join('\\r\\n') + '\\r\\n';
              const dt = new DataTransfer(); dt.items.add(new File([csv], 'tiny-upload.csv', {type:'text/csv'}));
              const input = document.getElementById('datasetFileInput'); input.files = dt.files;
              input.dispatchEvent(new Event('change', {bubbles:true}));
              await new Promise(r => setTimeout(r, 500));
              return {
                status: document.getElementById('datasetStatus').innerText,
                msg: document.getElementById('uploadMessages').innerText,
                rows: document.querySelectorAll('#problemTableBody tr').length,
                text: document.getElementById('problemTableBody').innerText,
                stored: localStorage.getItem('ledgerlab.dataset.v1') ? JSON.parse(localStorage.getItem('ledgerlab.dataset.v1')).problems.length : 0,
                stats: document.getElementById('browseStats').innerText,
                toasts: [...document.querySelectorAll('.toast')].map(t => t.innerText),
              };
            })()"""
            up = c.evaluate(upload_js)
            check("valid dataset upload parses quoted JSON and loads 1 problem", up["rows"] == 1 and "UP01" in up["text"] and up["stored"] == 1, up)
            check("upload fires once (single toast, singular message)", len(up["toasts"]) == 1 and "Dataset loaded — 1 problem recalculated." in up["toasts"][0], up["toasts"])
            check("upload success message + custom status shown", "Loaded 1 problem" in up["msg"] and "tiny-upload.csv" in up["status"] and "1 uploaded problem" in up["status"], up)

            # preview modal
            c.evaluate("document.querySelector('[data-preview]').click()")
            time.sleep(0.2)
            modal = c.evaluate("({open: !!document.querySelector('.modal'), text: document.querySelector('.modal') ? document.querySelector('.modal').innerText : '', sheets: document.querySelectorAll('.modal .sheet').length})")
            check("uploaded problem preview opens modal with 3 statements", modal["open"] and modal["sheets"] == 3 and "Gross profit" in modal["text"], modal)
            print("shot:", c.screenshot("03-upload-preview-modal.png"))
            c.evaluate("document.querySelector('.modal .close-btn').click()")

            # persistence across pages
            c.navigate(SITE / "insights.html")
            ins_custom = c.evaluate("({status: document.getElementById('insightsStatus').innerText, stats: document.getElementById('insightStats').innerText, options: document.querySelectorAll('#donutProblem option').length, svgs: document.querySelectorAll('#insightsContent svg').length})")
            check("uploaded dataset persists to Insights", "Showing your uploaded dataset" in ins_custom["status"] and "tiny-upload.csv" in ins_custom["status"] and "(1 problem)" in ins_custom["status"], ins_custom)
            check("insights renders charts from uploaded dataset (1 problem)", ins_custom["options"] == 1 and ins_custom["svgs"] >= 4 and "Across 1 problem" in ins_custom["stats"], ins_custom)
            c.navigate(SITE / "calculator.html")
            calc_custom = c.evaluate("({val: document.getElementById('calcExample').value, out: document.getElementById('calcOutput').innerText, rows: document.querySelectorAll('#tbBody tr').length})")
            check("calculator defaults to uploaded dataset problem", calc_custom["val"] == "UP01" and "Uploaded Test" in calc_custom["out"] and "₹3,318" in calc_custom["out"], {"val": calc_custom["val"], "head": calc_custom["out"][:160]})
            c.navigate(SITE / "browse.html")
            c.evaluate("document.getElementById('resetDatasetBtn').click()")
            time.sleep(0.2)
            reset = c.evaluate("({status: document.getElementById('datasetStatus').innerText, count: document.getElementById('resultCount').textContent, stored: localStorage.getItem('ledgerlab.dataset.v1')})")
            check("reset restores built-in dataset and clears storage", "Built-in dataset" in reset["status"] and reset["stored"] is None and "7 problems" in reset["count"], reset)

            # invalid upload error
            c.evaluate("""(async () => {
              const csv = 'id,title,trial_balance_json,adjustments_json\\nBAD01,Broken row,\"{not json}\",[]\\n';
              const dt = new DataTransfer(); dt.items.add(new File([csv], 'broken.csv', {type:'text/csv'}));
              const input = document.getElementById('datasetFileInput'); input.files = dt.files;
              input.dispatchEvent(new Event('change', {bubbles:true}));
              await new Promise(r => setTimeout(r, 400));
            })()""")
            bad = c.evaluate("({msg: document.getElementById('uploadMessages').innerText, cls: document.querySelector('#uploadMessages .alert') ? document.querySelector('#uploadMessages .alert').className : '', count: document.getElementById('resultCount').textContent})")
            check("invalid upload shows error and keeps built-in data", "alert-error" in bad["cls"] and "trial_balance_json is not valid JSON" in bad["msg"] and "7 problems" in bad["count"], bad)

            # ----------------------------------------------------------- problem page
            c.navigate(SITE / "problems" / "IL12.html")
            prob = c.evaluate("""(() => ({
              title: document.querySelector('h1').textContent,
              stats: [...document.querySelectorAll('.side-stat .v')].map(x => x.textContent),
              tbRows: document.querySelectorAll('.tb-question tbody tr').length,
              adjs: document.querySelectorAll('.adjustment-list li').length,
              sheets: [...document.querySelectorAll('#solutionBody .sheet h3')].map(x => x.textContent),
              chartSvg: document.querySelectorAll('[data-chart-problem] svg').length,
              donutCircles: document.querySelectorAll('[data-chart-problem] .donut-wrap svg circle').length,
              notes: document.querySelectorAll('.note-card').length,
              bodyVisible: !document.getElementById('solutionBody').classList.contains('is-hidden'),
            }))()""")
            check("IL12 page shows question, 7 textbook adjustments and 21 TB rows", prob["tbRows"] == 21 and prob["adjs"] == 7, prob)
            check("IL12 statements + charts + notes rendered", prob["sheets"] == ["Trading Account", "Profit & Loss Account", "Balance Sheet"] and prob["chartSvg"] == 3 and prob["notes"] == 10 and prob["donutCircles"] >= 3, prob)
            check("IL12 side stats match textbook totals", all(x in prob["stats"] for x in ("₹31,882", "₹5,544", "₹3,318", "₹11,512")), prob["stats"])
            print("shot:", c.screenshot("04-problem-il12-desktop.png", full=True))

            # toggle hide / reveal
            c.evaluate("document.getElementById('toggleAnswersBtn').click()")
            hid = c.evaluate("({hidden: document.getElementById('solutionBody').classList.contains('is-hidden'), peek: !document.getElementById('answerPeek').classList.contains('hidden'), label: document.getElementById('toggleAnswersBtn').textContent})")
            check("hide solution hides statements and shows reveal card", hid["hidden"] and hid["peek"] and hid["label"] == "Show solution", hid)
            c.evaluate("document.getElementById('revealAnswersBtn').click()")
            rev = c.evaluate("({hidden: document.getElementById('solutionBody').classList.contains('is-hidden'), peek: document.getElementById('answerPeek').classList.contains('hidden'), charts: document.querySelectorAll('[data-chart-problem] svg').length})")
            check("reveal solution restores statements and charts persist", (not rev["hidden"]) and rev["peek"] and rev["charts"] == 3, rev)

            # ----------------------------------------------------------- insights page (built-in)
            c.navigate(SITE / "insights.html")
            ins = c.evaluate("""(() => ({
              stats: document.getElementById('insightStats').innerText,
              profitSvg: !!document.querySelector('#profitChart svg'),
              marginSvg: !!document.querySelector('#marginChart svg'),
              donutSvg: !!document.querySelector('#donutChart svg'),
              donutCircles: document.querySelectorAll('#donutChart svg circle').length,
              donutLabel: document.querySelector('#donutChart svg') ? document.querySelector('#donutChart svg').getAttribute('aria-label') : '',
              adjustSvg: !!document.querySelector('#adjustChart svg'),
              diffSvg: !!document.querySelector('#difficultyChart svg'),
              conceptSvg: !!document.querySelector('#conceptChart svg'),
              options: [...document.querySelectorAll('#donutProblem option')].map(o => o.value),
              status: document.getElementById('insightsStatus').innerText,
              bars: document.querySelectorAll('#profitChart rect').length,
            }))()""")
            check("insights draws all six charts for built-in dataset", all(ins[k] for k in ("profitSvg", "marginSvg", "donutSvg", "adjustSvg", "diffSvg", "conceptSvg")), ins)
            check("insights donut renders arc segments with a clean aria-label", ins["donutCircles"] >= 3 and ins["donutLabel"] == "Asset composition", {"circles": ins["donutCircles"], "label": ins["donutLabel"]})
            check("insights donut selector lists all 7 problems", len(ins["options"]) == 7, ins["options"])
            before = c.evaluate("document.getElementById('donutChart').innerText + document.getElementById('donutSub').textContent")
            c.evaluate("""(() => { const p = document.getElementById('donutProblem'); p.value = 'PS05'; p.dispatchEvent(new Event('change', {bubbles:true})); const s = document.getElementById('donutSide'); s.value = 'liabilities'; s.dispatchEvent(new Event('change', {bubbles:true})); })()""")
            after = c.evaluate("({donut: document.getElementById('donutChart').innerText, sub: document.getElementById('donutSub').textContent, legend: document.getElementById('donutChart').innerText, circles: document.querySelectorAll('#donutChart svg circle').length, label: document.querySelector('#donutChart svg').getAttribute('aria-label')})")
            check("donut controls switch problem and liabilities side", "PS05" in after["sub"] and "Capital / equity" in after["legend"] and after["circles"] == 3 and after["label"] == "Capital and liability composition", after)
            print("shot:", c.screenshot("05-insights-desktop.png", full=True))
            c.navigate(SITE / "browse.html")
            print("shot:", c.screenshot("02-browse-desktop.png", full=True))

            # ----------------------------------------------------------- calculator
            c.navigate(SITE / "calculator.html")
            calc = c.evaluate("""(() => ({
              val: document.getElementById('calcExample').value,
              rows: document.querySelectorAll('#tbBody tr').length,
              metrics: [...document.querySelectorAll('#calcOutput .metric-card .v')].map(x => x.textContent),
              totals: document.getElementById('tbTotals').innerText,
              sheets: document.querySelectorAll('#calcOutput .sheet').length,
              charts: document.querySelectorAll('#calcCharts svg').length,
              adj: document.getElementById('adjCount').textContent,
              notes: document.querySelectorAll('#calcOutput .note-card').length,
            }))()""")
            check("calculator loads IL12 by default with 21 rows / 10 adjustments", calc["val"] == "IL12" and calc["rows"] == 21 and calc["adj"] == "10 items", calc)
            check("calculator initially matches textbook: NP 3,318 / GP 5,544", calc["metrics"][:3] == ["₹5,544", "₹3,318", "₹11,512"] and calc["sheets"] == 3 and calc["charts"] == 3, calc)
            check("calculator TB totals balanced at 31,882", "₹31,882" in calc["totals"] and "Balanced" in calc["totals"], calc["totals"])
            print("shot:", c.screenshot("06-calculator-desktop.png", full=True))

            # edit two rows to keep TB balanced: Bank Dr +100, Sales Cr +100
            edit = c.evaluate("""(() => {
              const findRow = (name) => [...document.querySelectorAll('#tbBody tr')].find(tr => tr.querySelector('[data-field="account"]').value === name);
              const setField = (name, field, value) => { const el = findRow(name).querySelector('[data-field="' + field + '"]'); el.value = value; el.dispatchEvent(new Event('input', {bubbles:true})); };
              setField('Bank', 'debit', '1700');
              setField('Sales', 'credit', '24100');
              return {
                metrics: [...document.querySelectorAll('#calcOutput .metric-card .v')].map(x => x.textContent),
                totals: document.getElementById('tbTotals').innerText,
                sheets: document.getElementById('calcOutput').innerText,
              };
            })()""")
            check("live edit (Bank +100, Sales +100) gives GP 5,644 and NP 3,409", edit["metrics"][:3] == ["₹5,644", "₹3,409", "₹11,612"], edit["metrics"])
            check("edited TB still balanced at 31,982", "₹31,982" in edit["totals"] and "Balanced" in edit["totals"], edit["totals"])
            check("live statements contain commission 341", "341" in edit["sheets"].replace(",", "") or "₹341" in edit["sheets"], edit["sheets"][-300:])

            # add an accrued income adjustment: 100 on Dividend and Interest
            c.evaluate("""(() => {
              const sel = document.getElementById('adjTypeSelect'); sel.value = 'accrued_income';
              document.getElementById('adjAddBtn').click();
              const card = document.querySelector('#adjList .adjustment-card:last-child');
              const set = (field, value) => { const el = card.querySelector('[data-adj-field="' + field + '"]'); el.value = value; el.dispatchEvent(new Event('input', {bubbles:true})); };
              set('amount', '100'); set('label', 'Accrued Dividend');
            })()""")
            time.sleep(0.15)
            adj_add = c.evaluate("({metrics: [...document.querySelectorAll('#calcOutput .metric-card .v')].map(x => x.textContent), adj: document.getElementById('adjCount').textContent, notes: document.querySelectorAll('#calcOutput .note-card').length, out: document.getElementById('calcOutput').innerText})")
            check("adding accrued income (100) updates NP to 3,500 and BS to 11,712", adj_add["adj"] == "11 items" and adj_add["metrics"][:3] == ["₹5,644", "₹3,500", "₹11,712"], adj_add["metrics"])
            check("new adjustment adds a working note", "Accrued Dividend" in adj_add["out"] or "Accrued income" in adj_add["out"], adj_add["out"][-250:])

            # incomplete new adjustment displays a friendly error (not a crash)
            c.evaluate("""(() => { document.getElementById('adjTypeSelect').value = 'outstanding_expense'; document.getElementById('adjAddBtn').click(); })()""")
            time.sleep(0.2)
            err_state = c.evaluate("({err: document.querySelector('#calcOutput .alert-error') ? document.querySelector('#calcOutput .alert-error').innerText : '', adj: document.getElementById('adjCount').textContent})")
            check("incomplete adjustment shows inline error instead of crashing", bool(err_state["err"]) and err_state["adj"] == "12 items", err_state)
            c.evaluate("document.querySelector('#adjList .adjustment-card:last-child [data-adj-remove]').click()")
            time.sleep(0.15)
            back = c.evaluate("[...document.querySelectorAll('#calcOutput .metric-card .v')].map(x => x.textContent)")
            check("removing incomplete adjustment restores live result", back[:3] == ["₹5,644", "₹3,500", "₹11,712"], back)
            # remove accrued income and reset
            c.evaluate("document.querySelector('#adjList .adjustment-card:last-child [data-adj-remove]').click()")
            c.evaluate("document.getElementById('calcResetBtn').click()")
            time.sleep(0.2)
            reset_metrics = c.evaluate("({metrics: [...document.querySelectorAll('#calcOutput .metric-card .v')].map(x => x.textContent), adj: document.getElementById('adjCount').textContent, rows: document.querySelectorAll('#tbBody tr').length})")
            check("reset restores original IL12 calculator values", reset_metrics["metrics"][:3] == ["₹5,544", "₹3,318", "₹11,512"] and reset_metrics["adj"] == "10 items", reset_metrics)

            # switch example -> PS04 (uses closing_stock)
            c.evaluate("""(() => { const s = document.getElementById('calcExample'); s.value = 'PS04'; s.dispatchEvent(new Event('change', {bubbles:true})); })()""")
            time.sleep(0.25)
            ps04 = c.evaluate("({metrics: [...document.querySelectorAll('#calcOutput .metric-card .v')].map(x => x.textContent), adj: document.getElementById('adjCount').textContent, rows: document.querySelectorAll('#tbBody tr').length})")
            check("switching example to PS04 gives GP 75,000 / NP 47,100 / BS 99,100", ps04["metrics"][:3] == ["₹75,000", "₹47,100", "₹99,100"], ps04)

            # upload trial balance CSV (template)
            template = (ROOT / "data" / "upload_trial_balance_template.csv").read_text(encoding="utf-8")
            tb_up = c.evaluate("""(async () => {
              const csv = %s;
              const dt = new DataTransfer(); dt.items.add(new File([csv], 'template.csv', {type:'text/csv'}));
              const input = document.getElementById('tbFileInput'); input.files = dt.files;
              input.dispatchEvent(new Event('change', {bubbles:true}));
              await new Promise(r => setTimeout(r, 500));
              return {
                rows: document.querySelectorAll('#tbBody tr').length,
                val: document.getElementById('calcExample').value,
                metrics: [...document.querySelectorAll('#calcOutput .metric-card .v')].map(x => x.textContent),
                totals: document.getElementById('tbTotals').innerText,
                adj: document.getElementById('adjCount').textContent,
                opt: [...document.getElementById('calcExample').options].map(o => o.value),
              };
            })()""" % json.dumps(template))
            check("trial balance CSV upload replaces rows and clears adjustments", tb_up["rows"] == 12 and tb_up["val"] == "__custom" and tb_up["adj"] == "0 items", tb_up)
            check("uploaded trial balance calculates GP 30,000 / NP 12,000 / BS 50,000", tb_up["metrics"][:3] == ["₹30,000", "₹12,000", "₹50,000"] and "Balanced" in tb_up["totals"], tb_up)

            # wrong-side group error explains the fix: "Extra income" entered as Cash / bank
            wrong = c.evaluate("""(() => {
              document.getElementById('tbAddRowBtn').click();
              const tr = document.querySelector('#tbBody tr:last-child');
              const set = (field, value, evt) => { const el = tr.querySelector('[data-field="' + field + '"]'); el.value = value; el.dispatchEvent(new Event(evt, {bubbles:true})); };
              set('account', 'Extra income', 'input');
              set('credit', '5000', 'input');
              set('group', 'cash_bank', 'change');
              return {
                err: document.querySelector('#calcOutput .alert-error') ? document.querySelector('#calcOutput .alert-error').innerText : '',
                totals: document.getElementById('tbTotals').innerText,
              };
            })()""")
            check("wrong-side group error tells the user which credit groups to pick",
                  "only accepts a Debit balance" in wrong["err"] and "change the group to Other income (P&L)" in wrong["err"] and "Out of balance by ₹5,000" in wrong["totals"], wrong)

            fixed = c.evaluate("""(() => {
              const tr = document.querySelector('#tbBody tr:last-child');
              const sel = tr.querySelector('[data-field="group"]');
              sel.value = 'other_income'; sel.dispatchEvent(new Event('change', {bubbles:true}));
              return {
                err: document.querySelector('#calcOutput .alert-error') ? document.querySelector('#calcOutput .alert-error').innerText : '',
                totals: document.getElementById('tbTotals').innerText,
              };
            })()""")
            check("changing that row's group to Other income clears the side error", "only accepts a Debit balance" not in fixed["err"] and "out of balance" in fixed["err"] and "Out of balance by ₹5,000" in fixed["totals"], fixed)

            balanced = c.evaluate("""(() => {
              document.getElementById('tbAddRowBtn').click();
              const tr = document.querySelector('#tbBody tr:last-child');
              const set = (field, value, evt) => { const el = tr.querySelector('[data-field="' + field + '"]'); el.value = value; el.dispatchEvent(new Event(evt, {bubbles:true})); };
              set('account', 'Cash in Hand', 'input');
              set('debit', '5000', 'input');
              set('group', 'cash_bank', 'change');
              return {
                err: document.querySelector('#calcOutput .alert-error') ? document.querySelector('#calcOutput .alert-error').innerText : '',
                metrics: [...document.querySelectorAll('#calcOutput .metric-card .v')].map(x => x.textContent),
                totals: document.getElementById('tbTotals').innerText,
                out: document.getElementById('calcOutput').innerText,
              };
            })()""")
            check("matching debit entry balances TB at 1,33,000; Extra income lifts NP to 17,000 / BS 55,000",
                  not balanced["err"] and balanced["metrics"][:3] == ["₹30,000", "₹17,000", "₹55,000"]
                  and "Balanced" in balanced["totals"] and "₹1,33,000" in balanced["totals"] and "By Extra income" in balanced["out"],
                  {"err": balanced["err"], "metrics": balanced["metrics"], "totals": balanced["totals"]})

            # outstanding-expense adjustment with no eligible expense account in the TB
            regrouped = c.evaluate("""(() => {
              let changed = 0;
              document.querySelectorAll('#tbBody tr').forEach((tr) => {
                const acc = tr.querySelector('[data-field="account"]').value;
                if (['Wages', 'Carriage', 'Salaries', 'Rent'].includes(acc)) {
                  const sel = tr.querySelector('[data-field="group"]'); sel.value = 'current_asset';
                  sel.dispatchEvent(new Event('change', {bubbles:true})); changed++;
                }
              });
              return changed;
            })()""")
            no_exp = c.evaluate("""(() => {
              const typeSel = document.getElementById('adjTypeSelect'); typeSel.value = 'outstanding_expense';
              document.getElementById('adjAddBtn').click();
              const card = document.querySelector('#adjList .adjustment-card:last-child');
              const targetSel = card.querySelector('[data-adj-field="target"]');
              return {
                err: document.querySelector('#calcOutput .alert-error') ? document.querySelector('#calcOutput .alert-error').innerText : '',
                options: [...targetSel.options].map(o => o.textContent),
                value: targetSel.value,
                adj: document.getElementById('adjCount').textContent,
              };
            })()""")
            check("outstanding expense with no expense account explains which Group is needed",
                  regrouped == 4 and no_exp["adj"] == "1 item" and no_exp["options"] == ["No eligible account in the trial balance"]
                  and "Adjustment 1 (Outstanding expense): choose an expense account from the trial balance" in no_exp["err"]
                  and "its Group must be Direct expense (Trading A/c) or Indirect expense (P&L)" in no_exp["err"], {"regrouped": regrouped, **no_exp})

            relinked = c.evaluate("""(() => {
              const tr = [...document.querySelectorAll('#tbBody tr')].find(r => r.querySelector('[data-field="account"]').value === 'Rent');
              const sel = tr.querySelector('[data-field="group"]'); sel.value = 'expense'; sel.dispatchEvent(new Event('change', {bubbles:true}));
              const card = document.querySelector('#adjList .adjustment-card:last-child');
              const targetSel = card.querySelector('[data-adj-field="target"]');
              return {
                err: document.querySelector('#calcOutput .alert-error') ? document.querySelector('#calcOutput .alert-error').innerText : '',
                options: [...targetSel.options].map(o => o.textContent),
                value: targetSel.value,
              };
            })()""")
            check("regrouping Rent as an expense auto-links the adjustment's account dropdown",
                  relinked["options"] == ["Rent"] and relinked["value"] == "rent"
                  and "choose an expense account" not in relinked["err"] and "amount must be greater than zero" in relinked["err"], relinked)

            expense_fixed = c.evaluate("""(() => {
              const card = document.querySelector('#adjList .adjustment-card:last-child');
              const set = (field, value) => { const el = card.querySelector('[data-adj-field="' + field + '"]'); el.value = value; el.dispatchEvent(new Event('input', {bubbles:true})); };
              set('amount', '500'); set('label', 'Outstanding Rent');
              return {
                err: document.querySelector('#calcOutput .alert-error') ? document.querySelector('#calcOutput .alert-error').innerText : '',
                metrics: [...document.querySelectorAll('#calcOutput .metric-card .v')].map(x => x.textContent),
                totals: document.getElementById('tbTotals').innerText,
                out: document.getElementById('calcOutput').innerText,
              };
            })()""")
            check("entering the outstanding rent (500) builds statements: GP 40,000 / NP 38,500 / BS 77,000",
                  not expense_fixed["err"] and expense_fixed["metrics"][:3] == ["₹40,000", "₹38,500", "₹77,000"]
                  and "Balanced" in expense_fixed["totals"] and "Outstanding Rent" in expense_fixed["out"],
                  {"err": expense_fixed["err"], "metrics": expense_fixed["metrics"]})

            # ----------------------------------------------------------- mobile layout
            c.navigate(SITE / "index.html")
            c.viewport(390, 844, mobile=True)
            c.navigate(SITE / "index.html")
            mob = c.evaluate("({sw: document.documentElement.scrollWidth, cw: document.documentElement.clientWidth, toggle: getComputedStyle(document.querySelector('.nav-toggle')).display})")
            check("mobile index has no horizontal overflow and shows nav toggle", mob["sw"] <= mob["cw"] + 1 and mob["toggle"] != "none", mob)
            c.evaluate("document.querySelector('.nav-toggle').click()")
            navopen = c.evaluate("({open: document.querySelector('.nav-links').classList.contains('open'), display: getComputedStyle(document.querySelector('.nav-links')).display})")
            check("mobile nav menu opens", navopen["open"] and navopen["display"] == "flex", navopen)
            print("shot:", c.screenshot("07-index-mobile.png"))
            c.evaluate("document.querySelector('.nav-toggle').click()")
            c.evaluate("window.scrollTo(0, 780)")
            time.sleep(0.2)
            print("shot:", c.screenshot("08-index-mobile-mid.png"))

            for rel in ("resume.html", "browse.html", "problems/IL12.html", "calculator.html", "insights.html"):
                c.navigate(SITE / rel, wait=0.8)
                m = c.evaluate("({sw: document.documentElement.scrollWidth, cw: document.documentElement.clientWidth})")
                check(f"mobile {rel} has no page-level horizontal overflow", m["sw"] <= m["cw"] + 1, m)
                if rel == "resume.html":
                    resume_state = c.evaluate("""({title: document.title, printBtn: !!document.getElementById('printResumeBtn'),
                      pdf: !!document.querySelector('a[download][href$="Fakru_Uddin_Papon_Resume.pdf"]'),
                      projects: document.querySelectorAll('.resume-item').length})""")
                    check("resume page renders printable resume + PDF download",
                          "Resume" in resume_state["title"] and resume_state["printBtn"] and resume_state["pdf"]
                          and resume_state["projects"] >= 6, resume_state)
                    print("shot:", c.screenshot("11-mobile-resume.png"))
                else:
                    name = "09-mobile-" + rel.replace("/", "-").replace(".html", "") + ".png"
                    print("shot:", c.screenshot(name))
                if rel == "browse.html":
                    c.evaluate("document.getElementById('library').scrollIntoView()")
                    time.sleep(0.2)
                    print("shot:", c.screenshot("10-mobile-browse-library.png"))

            c.viewport(1440, 1000)
            c.navigate(SITE / "insights.html")
            print("shot:", c.screenshot("05-insights-desktop.png", full=True))

            if c.errors:
                check("no uncaught JavaScript errors or console errors", False, " | ".join(c.errors[:5]))
            else:
                check("no uncaught JavaScript errors or console errors", True)
    finally:
        subprocess.run(["taskkill", "/F", "/T", "/PID", str(proc.pid)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        shutil.rmtree(profile, ignore_errors=True)

    failed = [c for c in checks if not c[1]]
    print("\n%d checks, %d passed, %d failed" % (len(checks), len(checks) - len(failed), len(failed)))
    print("Screenshots:", SHOTS)
    if failed:
        for name, _, detail in failed:
            print("FAILED:", name, "->", detail[:400])
        sys.exit(1)


if __name__ == "__main__":
    main()
