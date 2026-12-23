"""Four-page technical note. Reads reports/results.json and reports/business.json."""
import json

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import Image, PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table

d = "/usr/share/fonts/truetype/dejavu/"
pdfmetrics.registerFont(TTFont("S", d + "DejaVuSans.ttf"))
pdfmetrics.registerFont(TTFont("B", d + "DejaVuSans-Bold.ttf"))
pdfmetrics.registerFontFamily("S", normal="S", bold="B", italic="S", boldItalic="B")
import os

os.makedirs("docs/out", exist_ok=True)
R = json.load(open("reports/results.json"))
BZ = json.load(open("reports/business.json"))
NAVY, BLUE, PALE, RED = map(colors.HexColor, ("#0B1533", "#1F6FEB", "#F2F5FC", "#B42318"))
P = ParagraphStyle("p", fontName="S", fontSize=9, leading=12.2, spaceAfter=4)
C = ParagraphStyle("c", parent=P, fontSize=8, leading=10, spaceAfter=0)
H1 = ParagraphStyle("h1", fontName="B", fontSize=13.5, leading=17, textColor=NAVY, spaceAfter=5)
H2 = ParagraphStyle("h2", fontName="B", fontSize=10, leading=13, textColor=BLUE, spaceBefore=4, spaceAfter=3)
story = []
p = lambda t, s=P: story.append(Paragraph(t, s))
h = lambda t: p(t, H2)
pct = lambda v: f"{100 * v:.1f}%"
lakh = lambda v: f"{v / 1e5:.2f}"
W = A4[0] - 30 * mm


def table(rows, widths):
    head = ParagraphStyle("th", parent=C, fontName="B", textColor=colors.white)
    data = [[Paragraph(str(c), head if i == 0 else C) for c in r] for i, r in enumerate(rows)]
    story.append(Table(data, colWidths=[W * w for w in widths], style=[
        ("BACKGROUND", (0, 0), (-1, 0), NAVY), ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, PALE]),
        ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#D5DBE8")), ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), 2.5), ("BOTTOMPADDING", (0, 0), (-1, -1), 3)]))
    story.append(Spacer(1, 5))


# ---- page 1
p("GrievanceGuard AI: Technical Note", H1)
p("Team DAS &amp; CO · Bannari Amman Institute of Technology · Odisha Energy Innovation Hackathon 2027 · Problem 6: Consumer Grievance Intelligence System")
h("Problem")
p("Restoration complaints carry time limits (for example, 6 h urban and 24 h rural for a normal fuse-off). OERC-published, licensee-reported figures for FY 2023-24 show 140,607 of 1.76 million fuse-off, line-breakdown and transformer complaints closed beyond the standard (8.0%), mostly at TPWODL (15.5%) and TPCODL (5.4%). Officers need to know which open complaint is likely to slip while action can still change the outcome.")
h("Solution summary")
p("The Grievance Risk Intelligence Engine (GRIE) suggests a category and office, re-scores each open complaint for lateness, flags likely repeats and unusual volume, and presents an explained queue to an officer. It never closes a complaint or dispatches a crew.")
h("Architecture")
table([["Stage", "What it does"], ["Ingestion and validation", "CSV with a column-mapping file; drops unreadable closing times, duplicate IDs and closures before filing, and reports counts"],
       ["As-of features", "Built only from records and outcomes known at the prediction time"],
       ["Models", "Late risk and repeat: logistic regression vs LightGBM; isotonic calibration. Spikes: statistical test. Text: TF-IDF + logistic regression"],
       ["GRIE queue", "Band 1 safety wording; band 2 not yet late, by risk; band 3 overdue. Reason codes on each"],
       ["Review and audit", "Accept or override, record outcome; SQLite with hash-chained log"]], [0.24, 0.76])
h("Data inputs")
p("Essential: complaint ID, created time, closed time (blank if open), category, area. Optional: feeder or DT, urban/rural, masked consumer reference, complaint text, office. <b>This is the team's working schema; the official data dictionary was not available when this note was prepared.</b>")
h("Features")
p("Time limit and share already used; hour, weekday, month; open backlog (area and total); arrivals in 24 h; similar complaints on the same unit in 7 days; 90-day smoothed late rates by category and area from outcomes already known. Repeat model: lateness at closure, prior complaints on the same reference, unit activity in 30 days.")
h("Targets and prediction times")
table([["Task", "Label", "Prediction time"], ["Late", "Not closed by created time + limit", "At filing and at 25, 50, 75% of the limit, only while open"],
       ["Repeat", "Same reference (else unit) and category within 14 days of closure", "At closure"],
       ["Spike", "Daily count improbable under a negative-binomial baseline, FDR 1%", "End of each day"]], [0.12, 0.52, 0.36])
p("Time limits for fuse-off, line breakdown and transformer failure follow the OERC-approved Complaint Handling Procedure. Voltage, meter and billing limits are placeholders. All must be checked against current regulations (OERC published a draft revision in 2025). The risk score is not an official SLA classification.")
story.append(PageBreak())

# ---- page 2
p("Experimental design and results", H1)
if R["synthetic"]:
    p("<b>All results on this page come from SYNTHETIC data generated by the team. They verify the code and protocol and are not evidence of performance on challenge or utility data.</b>", ParagraphStyle("w", parent=P, textColor=RED))
v = R["data"]
p(f"<b>Data used:</b> {v['rows_used']:,} complaints, {v['first_created'][:10]} to {v['extract_time'][:10]}, {v['open_complaints']} still open; 8 areas, 6 categories. The generator builds in area load, season, night-time delay, injected spikes and follow-up complaints, so models can only recover patterns we put there.")
p(f"<b>Split (by filing date):</b> train before {R['val_start']}, validation to {R['test_start']}, test to {R['test_end']}. Training rows whose outcome was not yet known at a boundary are removed. Model choice, calibration and thresholds use validation only. <b>Censoring:</b> only complaints whose deadline has passed are labelled, so quick closures and breaches are equally observable; open cases are scored from snapshots taken while they were open. Full survival modelling was not needed for a fixed-deadline target.")
h(f"Late risk at filing (test n = {R['delay']['test_n']:,}; {pct(R['delay']['positive_rate'])} late)")
table([["Method", "PR-AUC", "ROC-AUC", "Precision", "Recall", "F1", "Brier"]] + [[k] + [f"{m[x]:.3f}" for x in ("pr_auc", "roc_auc", "precision", "recall", "f1", "brier")] for k, m in R["delay"]["at_filing"].items()], [0.34] + [0.11] * 6)
p("Selected on validation: " + R["delay"]["chosen"] + ". Brier scores for the three listed methods are uncalibrated; the application uses the calibrated model.")
h(f"Queue replay: {R['replay_info']['snapshots']} snapshots, every 6 h, top 10% of open not-yet-late cases")
table([["Ranking", "Recall@10% (95% CI, day bootstrap)", "Precision@10%"]] + [[k, f"{pct(m['recall_at_10'])} ({pct(m['ci'][0])} to {pct(m['ci'][1])})", pct(m["precision_at_10"])] for k, m in R["replay"].items()], [0.3, 0.45, 0.25])
p("The replay scores the late-risk model's ranking on its own. The safety-wording band placed above it in the application is a rule and is not part of this measurement.")
story.append(Table([[Image("reports/replay.png", W * 0.55, W * 0.55 * 4 / 6.4), Image("reports/calibration.png", W * 0.39, W * 0.39 * 4 / 4.6)]]))
rr, sp = R["recurrence"], R["spikes"]
h("Repeat and spike results")
p("Repeat (test n = {:,}, rate {}): ".format(rr["test_n"], pct(rr["positive_rate"])) + "; ".join(f"{k} PR-AUC {m['pr_auc']:.3f}, recall@10% {pct(m['recall_at_10'])}" for k, m in rr["results"].items()) + ".")
p("Spikes: " + "; ".join(f"{k} found {m['detected']}/{m['injected']} injected events with {m['alerts']} alerts" for k, m in sp.items()) + ". Five test events are too few for a firm conclusion. Text classification runs, but its accuracy on templated synthetic text is meaningless and is not reported.")
h("Limitations")
p(f"Lift over oldest-first is {R['replay']['GRIE model']['recall_at_10'] / R['replay']['Oldest-first']['recall_at_10']:.2f}×, below the Stage 1 target of 1.5×. The repeat model is weak. Flag rates differ sharply by area (see page 4). No field validation; no weather, outage or network data.")
story.append(PageBreak())

# ---- page 3
p("Business case and scalability", H1)
p("<b>Illustrative projections built on team assumptions. Nothing here is measured revenue or saving.</b>")
a, dr, k = BZ["assumptions"], BZ["drivers"], BZ["base"]
table([["Annual benefit per circle at full adoption", "Assumption and calculation", "₹ lakh"],
       ["Manual triage time (DISCOM)", "8 h/week × 52 × ₹300/h", lakh(dr["triage"])],
       ["Repeat field handling (DISCOM)", "2,500 repeat visits avoided × ₹200", lakh(dr["repeats"])],
       ["Compensation paid (DISCOM)", "60,000 complaints × 8% late × 10% avoided × ₹100 × 50% paid", lakh(dr["compensation"])]], [0.32, 0.56, 0.12])
p("The items do not overlap: triage is desk time, repeats are field visits, compensation is a cash payment. Sources: team estimates carried from Stage 1 (hours, repeats, unit cost); the rest are new planning assumptions to be measured in the pilot. Consumer time and energy effects are not priced.")
h("Cost to build and run")
table([["Item", "Assumed cost"], ["MVP and pilot set-up (6-8 weeks)", "₹1.00 lakh cash; student team time not costed (about ₹3 lakh if 5 people × 2 months × ₹30,000)"],
       ["Licence per circle per year", "₹2.50 lakh, covering hosting (about ₹0.60 lakh, one CPU server), maintenance and support"],
       ["Integration, once per new circle", "₹1.50 lakh"], ["DISCOM staff time and training", "₹0.25 lakh per circle per year"]], [0.34, 0.66])
h("Cash flow, DISCOM view (₹ lakh); adoption 50% in a circle's first year, 80% second, 100% third")
table([["", "Pilot", "Year 1 (1 circle)", "Year 2 (2)", "Year 3 (3)"]] + [[n] + [lakh(x) for x in k[key]] for n, key in (("Benefit", "benefit"), ("Cost", "cost"), ("Net", "net"))], [0.24, 0.19, 0.19, 0.19, 0.19])
p(f"ROI = (total benefits − total costs) / total costs = <b>{pct(k['roi'])}</b>. IRR (rate giving zero NPV on the net series) = <b>{pct(k['irr'])}</b>. Payback from cumulative net cash = <b>{k['payback_years']:.1f} years</b> after the pilot.")
table([["Sensitivity: share of assumed benefit", "ROI", "IRR", "Payback"], ["50%", pct(BZ["low"]["roi"]), "none", "not reached"],
       ["100%", pct(k["roi"]), pct(k["irr"]), f"{k['payback_years']:.1f} yr"], ["150%", pct(BZ["high"]["roi"]), pct(BZ["high"]["irr"]), f"{BZ['high']['payback_years']:.1f} yr"]], [0.4, 0.2, 0.2, 0.2])
p(f"Break-even needs about {pct(BZ['breakeven_share'])} of the assumed benefit. The margin is thin, so the pilot measures repeat visits and triage time before any paid roll-out. Stage 1 showed a 200% three-year ROI; this version is lower because it prices the licence and integration to the buyer and phases adoption.")
h("Supplier view (₹ lakh)")
vd = BZ["vendor"]
table([["", "Pilot", "Year 1", "Year 2", "Year 3"]] + [[n] + [lakh(x) for x in vd[key]] for n, key in (("Fees received", "revenue"), ("Delivery cost", "cost"), ("Net", "net"))], [0.24, 0.19, 0.19, 0.19, 0.19])
p("Support staffing of ₹3-5 lakh a year is a lean assumption for a small team and excludes tax and sales cost.")
h("Buyer, adoption and scale")
p("Buyer: DISCOM customer-service or IT head. Daily users: complaint-cell and section officers. Path: one division in shadow mode, then one circle, multiple circles, DISCOM-wide. Each step needs: agreed baseline, measured lift over the existing queue, acceptable alert load, area check and officer feedback. Scaling adds per-circle calibration, an API to the complaint system and a managed database in place of SQLite.")
story.append(PageBreak())

# ---- page 4
p("Security, privacy, responsible AI and reproducibility", H1)
h("Security and privacy")
table([["Implemented in the prototype", "Required before a pilot"],
       ["Login with PBKDF2-SHA256 hashes; no default password", "Utility single sign-on; TLS"],
       ["Officer, manager and auditor roles for decisions, training and audit view (all signed-in users can view cases)", "Least-privilege views and area-level access"],
       ["Hash-chained audit log; a broken chain is shown", "Off-host log copy (a full rewrite would otherwise pass)"],
       ["Uploads kept in memory; data path set by environment variable", "Encryption at rest, retention and deletion schedule"],
       ["No external AI or web calls on complaint data", "Independent security test"]], [0.55, 0.45])
p("Do not commit challenge data or model files trained on it (both are git-ignored), show only aggregates in public material, and follow the organisers' deletion instructions. The prototype is for local use and must not be exposed to the internet as it stands.")
h("Responsible AI and explainability")
p("LightGBM TreeSHAP contributions are turned into reason codes; they describe the model, not the cause of a delay. Safety wording is a keyword rule that will miss some cases, so it supplements and never replaces call handling. Area check, top 10% of filing-time risk (synthetic):")
table([["Area", "n", "Late share", "Flagged", "Recall"]] + [[s["area"], s["n"], pct(s["late_rate"]), pct(s["flagged_share"]), pct(s["recall"])] for s in R["by_area"]], [0.2] * 5)
p("Areas with fewer late cases receive far fewer flags. A pilot should agree a minimum review quota per area and monitor drift; neither quota nor automatic retraining is implemented.")
h("Third-party components and licences")
p("Python (PSF); pandas, NumPy, scikit-learn, SciPy (BSD-3); LightGBM (MIT); Streamlit (Apache-2.0); Plotly (MIT); Matplotlib (PSF-based); joblib (BSD-3); ReportLab (BSD); PptxGenJS (MIT); DejaVu fonts (Bitstream Vera licence). Project code: MIT.")
h("AI tools used")
p("Claude (Anthropic) was used to draft the code, synthetic-data generator, evaluation, presentation and this note. No challenge data was provided to it. The team must review and be able to explain all of it.")
h("Requirements and reproduction")
p("Python 3.11 or later, 2 CPU cores, 4 GB RAM; no GPU. In the source folder:<br/><font name='B'>pip install -r requirements.txt<br/>./reproduce.sh</font> (synthetic) or <font name='B'>./reproduce.sh /path/complaints.csv</font><br/><font name='B'>python manage.py add-user NAME officer</font>, then <font name='B'>streamlit run app.py</font><br/>Seeds are fixed; small numeric differences are possible across library versions. Load only model files you created yourself (joblib can execute code).")
h("Known limitations")
p("Official schema, dictionary and Stage 2 guide unverified; synthetic evaluation only; placeholder time limits for three categories; repeat grain falls back to feeder or area without a consumer reference; login throttling is per browser session only; English keyword safety rule; the held-out-area test proposed in Stage 1 has not been run.")


def footer(c, doc):
    c.setFont("S", 7)
    c.setFillColor(colors.HexColor("#8A94A8"))
    c.drawString(15 * mm, 8 * mm, "GrievanceGuard AI · Team DAS & CO")
    c.drawRightString(A4[0] - 15 * mm, 8 * mm, f"{doc.page} / 4")


SimpleDocTemplate("docs/out/DAS_AND_CO_GrievanceGuard_AI_Technical_Note.pdf", pagesize=A4, leftMargin=15 * mm,
                  rightMargin=15 * mm, topMargin=12 * mm, bottomMargin=13 * mm,
                  title="GrievanceGuard AI Technical Note", author="Team DAS & CO").build(story, onFirstPage=footer, onLaterPages=footer)
