"""Runs the Selenium suite and builds a self-contained HTML report (with screenshots) + CSV.

Examples:
    python run_tests.py                      # Chrome, visible browser
    python run_tests.py --headless           # no browser window
    python run_tests.py --browser edge       # chrome | edge | firefox
    python run_tests.py --slow 0.6 --open    # slow motion for demos, open report afterwards
"""
import argparse
import csv
import html
import os
import re
import sys
import time
import unittest
import webbrowser
from datetime import datetime

import config

ICON = {"PASS": "[PASS]", "FAIL": "[FAIL]", "ERROR": "[ERR ]", "SKIP": "[SKIP]"}


class ReportResult(unittest.TestResult):
    def __init__(self):
        super().__init__()
        self.rows, self._status, self._msg, self._t0 = [], "PASS", "", 0

    def startTest(self, test):
        super().startTest(test)
        self._status, self._msg, self._t0 = "PASS", "", time.time()

    def addFailure(self, test, err):
        super().addFailure(test, err)
        self._status, self._msg = "FAIL", str(err[1])

    def addError(self, test, err):
        super().addError(test, err)
        self._status, self._msg = "ERROR", f"{err[0].__name__}: {str(err[1]).strip()[:400]}"

    def addSkip(self, test, reason):
        super().addSkip(test, reason)
        self._status, self._msg = "SKIP", reason

    def stopTest(self, test):                      # runs after tearDown, so the screenshot exists
        super().stopTest(test)
        name = test._testMethodName
        tc = re.match(r"test_(tc\d+)", name).group(1).upper()
        title = (test.shortDescription() or name).strip()
        row = dict(id=tc, title=title, status=self._status, secs=round(time.time() - self._t0, 2),
                   message=self._msg, shot=getattr(test, "shot_b64", ""))
        self.rows.append(row)
        print(f"  {ICON[row['status']]} {tc}  {title}  ({row['secs']}s)")
        if self._msg:
            print(f"         -> {self._msg}")


TEMPLATE = """<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Test Report | Student Registration Form</title><style>
:root{--ink:#0F1B3D;--bg:#EEF1F6;--card:#fff;--line:#D8DEEB;--muted:#5B6785;--ok:#0E9F8E;--bad:#C93A3F;--warn:#E09F00;--acc:#F5B700}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);font:15px/1.5 'Segoe UI',system-ui,sans-serif}
header{background:var(--ink);color:#fff;padding:40px 6vw 80px}header h1{margin:0 0 6px;font-size:2rem;letter-spacing:-.02em}header p{margin:0;color:#B9C4E4}
main{padding:0 6vw 60px;margin-top:-52px}
.top{display:grid;grid-template-columns:200px 1fr;gap:20px;margin-bottom:22px}
.panel{background:var(--card);border-radius:16px;padding:22px;box-shadow:0 6px 24px rgba(15,27,61,.08)}
.donut{width:150px;height:150px;border-radius:50%;margin:auto;display:grid;place-items:center;background:conic-gradient(var(--ok) 0 __P__%,var(--bad) __P__% 100%)}
.donut b{width:106px;height:106px;border-radius:50%;background:var(--card);display:grid;place-items:center;font-size:1.8rem}
.stats{display:grid;grid-template-columns:repeat(auto-fit,minmax(130px,1fr));gap:14px}
.stat small{color:var(--muted);display:block}.stat strong{font-size:1.7rem}
.bar{display:flex;gap:10px;margin:22px 0 12px;flex-wrap:wrap}
.bar button{border:1.5px solid var(--line);background:var(--card);padding:8px 18px;border-radius:999px;font:inherit;font-weight:600;cursor:pointer;color:var(--ink)}
.bar button.on{background:var(--ink);color:#fff;border-color:var(--ink)}
details{background:var(--card);border-radius:12px;margin-bottom:8px;box-shadow:0 2px 10px rgba(15,27,61,.05)}
summary{display:grid;grid-template-columns:64px 1fr 80px 74px;gap:12px;align-items:center;padding:14px 18px;cursor:pointer;list-style:none}
summary::-webkit-details-marker{display:none}
.id{font-weight:800}.t{color:var(--muted);text-align:right}
.badge{padding:3px 10px;border-radius:999px;font-size:.78rem;font-weight:800;text-align:center;color:#fff}
.PASS{background:var(--ok)}.FAIL,.ERROR{background:var(--bad)}.SKIP{background:var(--warn)}
.det{padding:4px 18px 18px;border-top:1px solid var(--line)}
.det pre{background:#FFF1F1;color:#8B1E22;padding:12px;border-radius:8px;white-space:pre-wrap;margin:12px 0}
.det img{width:100%;max-width:760px;border:1px solid var(--line);border-radius:10px;margin-top:10px}
footer{color:var(--muted);text-align:center;padding:10px}
@media(max-width:700px){.top{grid-template-columns:1fr}summary{grid-template-columns:52px 1fr 64px}.t{display:none}}
</style></head><body>
<header><h1>Student Registration Form &mdash; Test Report</h1><p>Automated with Selenium WebDriver &middot; __WHEN__ &middot; __BROWSER__</p></header>
<main>
<div class="top"><div class="panel"><div class="donut"><b>__P__%</b></div></div>
<div class="panel stats">
<div class="stat"><small>Total tests</small><strong>__TOTAL__</strong></div>
<div class="stat"><small>Passed</small><strong style="color:var(--ok)">__PASS__</strong></div>
<div class="stat"><small>Failed / errors</small><strong style="color:var(--bad)">__FAIL__</strong></div>
<div class="stat"><small>Duration</small><strong>__DUR__s</strong></div></div></div>
<div class="bar"><button class="on" data-f="all">All</button><button data-f="PASS">Passed</button><button data-f="BAD">Failed</button></div>
__ROWS__
</main><footer>Click a test to see its result details and the browser screenshot taken at the end of the test.</footer>
<script>document.querySelectorAll('.bar button').forEach(b=>b.onclick=()=>{document.querySelectorAll('.bar button').forEach(x=>x.classList.remove('on'));b.classList.add('on');
document.querySelectorAll('details').forEach(d=>{const s=d.dataset.s;d.style.display=b.dataset.f==='all'||(b.dataset.f==='PASS'&&s==='PASS')||(b.dataset.f==='BAD'&&(s==='FAIL'||s==='ERROR'))?'':'none'})});</script>
</body></html>"""


def build_report(rows, browser, duration):
    total = len(rows)
    passed = sum(r["status"] == "PASS" for r in rows)
    pct = round(100 * passed / total) if total else 0
    parts = []
    for r in rows:
        msg = f"<pre>{html.escape(r['message'])}</pre>" if r["message"] else "<p>All assertions passed.</p>"
        img = f'<img alt="screenshot" src="data:image/png;base64,{r["shot"]}">' if r["shot"] else ""
        parts.append(f'<details data-s="{r["status"]}"><summary><span class="id">{r["id"]}</span><span>{html.escape(r["title"])}</span>'
                     f'<span class="t">{r["secs"]}s</span><span class="badge {r["status"]}">{r["status"]}</span></summary><div class="det">{msg}{img}</div></details>')
    out = TEMPLATE
    for k, v in {"__P__": pct, "__TOTAL__": total, "__PASS__": passed, "__FAIL__": total - passed, "__DUR__": round(duration, 1),
                 "__WHEN__": datetime.now().strftime("%d %b %Y, %H:%M"), "__BROWSER__": html.escape(browser), "__ROWS__": "\n".join(parts)}.items():
        out = out.replace(k, str(v))
    return out


def main():
    ap = argparse.ArgumentParser(description="Run Selenium tests for the Student Registration Form")
    ap.add_argument("--browser", default="chrome", choices=["chrome", "edge", "firefox"])
    ap.add_argument("--headless", action="store_true", help="run without opening a browser window")
    ap.add_argument("--slow", type=float, default=0, help="pause (seconds) after each action, for demos")
    ap.add_argument("--open", action="store_true", help="open the HTML report when finished")
    a = ap.parse_args()
    os.environ.update(BROWSER=a.browser, HEADLESS="1" if a.headless else "0", SLOW=str(a.slow))

    import test_registration                          # imported after env vars are set
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(test_registration.StudentRegistrationTests)
    print(f"\nRunning {suite.countTestCases()} test cases in {a.browser.title()}...\n")
    result, start = ReportResult(), time.time()
    suite.run(result)
    duration = time.time() - start

    config.REPORT_DIR.mkdir(exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    browser = test_registration.StudentRegistrationTests.browser_info
    page = build_report(result.rows, browser, duration)
    for name in (f"report_{stamp}.html", "latest_report.html"):
        (config.REPORT_DIR / name).write_text(page, encoding="utf-8")
    with open(config.REPORT_DIR / "latest_results.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["ID", "Title", "Status", "Seconds", "Message"])
        w.writerows([[r["id"], r["title"], r["status"], r["secs"], r["message"]] for r in result.rows])

    passed = sum(r["status"] == "PASS" for r in result.rows)
    print(f"\nResult: {passed}/{len(result.rows)} passed in {duration:.1f}s")
    print(f"Report: {config.REPORT_DIR / 'latest_report.html'}")
    if a.open:
        webbrowser.open((config.REPORT_DIR / "latest_report.html").as_uri())
    sys.exit(0 if passed == len(result.rows) else 1)


if __name__ == "__main__":
    main()
