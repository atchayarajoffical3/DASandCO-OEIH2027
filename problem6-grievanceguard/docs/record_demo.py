"""Record a captioned demo of the running app (synthetic data).  python docs/record_demo.py CASE_ID"""
import sys
import time

from playwright.sync_api import sync_playwright

CID, URL, W, H = sys.argv[1], "http://localhost:8599", 1600, 900
CARD = """([title, lines, note]) => { let d=document.getElementById('card'); if(!d){d=document.createElement('div');d.id='card';document.body.appendChild(d);}
d.style.cssText='position:fixed;inset:0;z-index:1000001;background:#0B1533;color:#fff;font-family:Arial,sans-serif;padding:110px 120px';
d.innerHTML='<div style="font-size:60px;font-weight:700">'+title+'</div>'+lines.map(l=>'<div style="font-size:31px;margin-top:34px;color:#E8EEFB;line-height:1.4">'+l+'</div>').join('')+'<div style="position:absolute;bottom:60px;font-size:22px;color:#00B8D9">'+note+'</div>'; }"""
CAP = """t => { document.getElementById('card')?.remove(); let d=document.getElementById('cap'); if(!d){d=document.createElement('div');d.id='cap';document.body.appendChild(d);}
d.style.cssText='position:fixed;left:330px;right:40px;bottom:24px;z-index:1000000;background:rgba(11,21,51,.96);color:#fff;font:25px/1.4 Arial,sans-serif;padding:18px 26px;border-radius:12px;pointer-events:none';
d.textContent=t; }"""


def idle(p):
    p.wait_for_timeout(700)
    for _ in range(240):
        if not p.locator('[data-testid="stStatusWidget"], [data-testid="stSpinner"]').count():
            break
        p.wait_for_timeout(250)
    p.wait_for_timeout(500)


def signin(p):
    p.get_by_label("User name").fill("demo_officer")
    p.get_by_label("Password", exact=True).fill("Demo-only-pass-2027")
    p.get_by_role("button", name="Sign in").click()
    idle(p)
    idle(p)


def nav(p, name):
    p.evaluate("document.getElementById('cap')?.remove()")
    p.locator('[data-testid="stSidebar"]').get_by_text(name, exact=True).click()
    idle(p)


def say(p, text, secs):
    p.evaluate(CAP, text)
    p.wait_for_timeout(int(secs * 1000))


def scroll(p, dy, secs=1.5):
    p.mouse.move(900, 450)
    for _ in range(20):
        p.mouse.wheel(0, dy / 20)
        p.wait_for_timeout(int(secs * 50))


def pick(p, cid):
    p.locator('[data-testid="stSelectbox"]').first.click()
    p.keyboard.type(cid)
    p.keyboard.press("Enter")
    idle(p)


with sync_playwright() as pw:
    b = pw.chromium.launch()
    # Warm the server caches so the recording has no long loading screens.
    w = b.new_page(viewport={"width": W, "height": H})
    w.goto(URL)
    idle(w)
    signin(w)
    for n in ("Action Queue", "Spike Detection", "Recurrence Intelligence", "Model Performance", "Data Validation"):
        nav(w, n)
    w.close()

    ctx = b.new_context(viewport={"width": W, "height": H}, record_video_dir="/tmp/vid", record_video_size={"width": W, "height": H})
    start = time.time()
    p = ctx.new_page()
    p.goto(URL)
    idle(p)
    p.evaluate(CARD, ["GrievanceGuard AI", ["Predictive consumer grievance intelligence and preventive resolution", "Problem 6: Consumer Grievance Intelligence System", "Team DAS &amp; CO · Bannari Amman Institute of Technology"], "Odisha Energy Innovation Hackathon 2027 · Stage 2 prototype demo"])
    trim = time.time() - start
    p.wait_for_timeout(8000)
    p.evaluate(CARD, ["The problem", ["Power-supply complaints carry restoration time limits.", "Licensee-reported figures for FY 2023-24 show about 8% of resolved fuse-off, line-breakdown and transformer complaints closed late.", "Our aim: show officers which open complaint is likely to slip while there is still time to act."], "Source: OERC-published Guaranteed Standards performance 2023-24"])
    p.wait_for_timeout(12000)
    p.evaluate("document.getElementById('card').remove()")
    say(p, "Only authorised users can sign in. All data in this demo is synthetic, not utility data.", 4)
    signin(p)
    say(p, "Overview: open complaints, those past target, high-risk cases not yet late, and safety wording.", 9)
    nav(p, "Data Validation")
    say(p, "Every file is checked first. Bad rows are counted, and open complaints are never treated as resolved.", 6)
    scroll(p, 500)
    p.wait_for_timeout(2500)
    nav(p, "Action Queue")
    say(p, "The daily action queue: safety wording first, then cases that can still be saved, ranked by risk, then overdue cases.", 11)
    say(p, "Every row carries its reasons, and the officer can download the queue.", 6)
    nav(p, "Explainable Risk")
    pick(p, CID)
    say(p, "For one complaint that is not yet late: its predicted risk, time used and the main reasons.", 8)
    scroll(p, 420)
    say(p, "Bars show what raises or lowers the model's score. They explain the model, not the root cause.", 8)
    nav(p, "Officer Response Center")
    pick(p, CID)
    say(p, "The officer stays in control and can accept or override the suggestion.", 5)
    p.get_by_text("Override", exact=True).click()
    box = p.get_by_label("Action taken or reason")
    box.scroll_into_view_if_needed()
    say(p, "An override needs a written reason.", 2)
    box.press_sequentially("Consumer confirmed supply restored; verifying with section crew", delay=55)
    p.get_by_role("button", name="Record decision").click()
    idle(p)
    scroll(p, 500)
    say(p, "The decision is logged for audit. The complaint itself is never closed automatically.", 7)
    nav(p, "Spike Detection")
    say(p, "Unusual complaint volume by area and category. An alert is a statistical signal, not a confirmed fault.", 9)
    nav(p, "Recurrence Intelligence")
    say(p, "Recently closed complaints ranked by the chance of returning within 14 days. This model is still weak.", 8)
    nav(p, "Model Performance")
    say(p, "Models are tested on a later time period than they were trained on, against simple baselines.", 6)
    scroll(p, 430)
    say(p, "Synthetic test: 22.6% of late cases caught in the top 10% of the queue, against 20.1% for oldest-first.", 10)
    nav(p, "System Health")
    say(p, "System health: audit-chain integrity, officer decisions and input drift.", 6)
    p.evaluate("document.getElementById('cap').remove()")
    p.evaluate(CARD, ["What is done, and what comes next", ["Working: validation, risk ranking, reasons, spike alerts, officer review and audit log.", "Not yet done: validation on real utility data. All results shown are synthetic.", "Next: run the same protocol on the challenge data, then a shadow pilot in one division.", "From grievance reporting to grievance prevention."], "Team DAS &amp; CO"])
    p.wait_for_timeout(12000)
    path = p.video.path()
    ctx.close()
    b.close()
print(path, f"{trim:.2f}")
