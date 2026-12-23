const pptxgen = require("pptxgenjs");
const fs = require("fs");
const { applyTheme } = require(process.env.SKILL + "/scripts/apply_theme.js");
const R = JSON.parse(fs.readFileSync("reports/results.json"));
const B = JSON.parse(fs.readFileSync("reports/business.json"));
const THEME = { name: "GridGuard", headFontFace: "Calibri", bodyFontFace: "Calibri",
  colors: { dk1: "1B2438", lt1: "FFFFFF", dk2: "0B1533", lt2: "F2F5FC", accent1: "1F6FEB", accent2: "7C5CFC",
    accent3: "00B8D9", accent4: "B42318", accent5: "12805C", accent6: "8A94A8", hlink: "1F6FEB", folHlink: "7C5CFC" } };
const pres = new pptxgen();
pres.layout = "LAYOUT_WIDE";
pres.theme = { headFontFace: "Calibri", bodyFontFace: "Calibri" };
pres.title = "GrievanceGuard AI - Stage 2";
pres.author = "Team DAS & CO";
const C = pres.SchemeColor;
const NAVY = C.text2, BLUE = C.accent1, PURPLE = C.accent2, CYAN = C.accent3, RED = C.accent4,
  GREEN = C.accent5, GREY = C.accent6, PALE = C.background2, WHITE = C.background1, INK = C.text1;

const footer = [{ text: { text: "Team DAS & CO  ·  GrievanceGuard AI  ·  Problem 6",
  options: { x: 0.6, y: 7.08, w: 7, h: 0.28, fontSize: 10, color: GREY, margin: 0 } } }];
pres.defineSlideMaster({ title: "CONTENT", background: { color: "FFFFFF" }, objects: [
  { placeholder: { options: { name: "title", type: "title", x: 0.6, y: 0.35, w: 12.1, h: 0.8, fontSize: 30, bold: true, color: NAVY, margin: 0, align: "left", valign: "middle" }, text: "" } },
  ...footer], slideNumber: { x: 12.2, y: 7.05, w: 0.6, h: 0.3, fontSize: 10, color: "8A94A8" } });
pres.defineSlideMaster({ title: "DARK", background: { color: "0B1533" }, objects: [
  { placeholder: { options: { name: "title", type: "title", x: 0.8, y: 1.2, w: 11.7, h: 1.2, fontSize: 54, bold: true, color: WHITE, margin: 0, align: "left" }, text: "" } }] });

const text = (s, t, x, y, w, h, o = {}) => s.addText(t, { x, y, w, h, margin: 0, fontSize: 15, color: INK, valign: "top", isTextBox: true, ...o });
const box = (s, x, y, w, h, fill = PALE, line) => s.addShape(pres.ShapeType.roundRect, { x, y, w, h, fill: { color: fill }, line: line ? { color: line, width: 1.25 } : { type: "none" }, rectRadius: 0.08 });
const card = (s, x, y, w, h, head, body, o = {}) => {
  box(s, x, y, w, h, o.fill || PALE, o.line);
  text(s, head, x + 0.2, y + 0.16, w - 0.4, o.hh || 0.35, { fontSize: o.hs || 17, bold: true, color: o.hc || NAVY });
  text(s, body, x + 0.2, y + 0.16 + (o.hh || 0.35) + 0.08, w - 0.4, h - (o.hh || 0.35) - 0.34, { fontSize: o.bs || 14, color: o.bc || INK });
};
const num = (s, n, x, y, color = BLUE) => s.addText(String(n), { shape: pres.ShapeType.ellipse, x, y, w: 0.42, h: 0.42, fill: { color }, color: WHITE, fontSize: 14, bold: true, align: "center", valign: "middle", margin: 0 });
const arrow = (s, x, y, w, h, o = {}) => s.addShape(pres.ShapeType.line, { x, y, w, h, line: { color: GREY, width: 1.75, endArrowType: "triangle" }, ...o });
const table = (s, rows, x, y, w, colW, o = {}) => s.addTable(rows.map((r, i) => r.map((c, j) => ({ text: String(c), options: {
  bold: i === 0 || (o.boldCol && j === 0), color: i === 0 ? WHITE : INK, fill: { color: i === 0 ? NAVY : (i % 2 ? WHITE : PALE) } } }))),
  { x, y, w, colW, fontSize: o.fs || 13, border: { type: "solid", pt: 0.5, color: "D5DBE8" }, margin: 0.07, valign: "middle", rowH: o.rowH || 0.4 });
const source = (s, t) => text(s, t, 0.6, 6.72, 12.1, 0.3, { fontSize: 10, color: GREY });
const slide = (title) => { const s = pres.addSlide({ masterName: "CONTENT" }); s.addText(title, { placeholder: "title" }); return s; };
const png = (f) => { const b = fs.readFileSync(f); return [b.readUInt32BE(16), b.readUInt32BE(20)]; };
const shot = (s, f, x, y, w, maxH, cropFrac) => {
  const [pw, ph] = png(f); const full = w * ph / pw; const h = Math.min(full, maxH);
  s.addImage({ path: f, x, y, w, h: full, sizing: { type: "crop", x: 0, y: 0, w, h }, altText: "Screenshot of the prototype, synthetic data" });
  s.addShape(pres.ShapeType.rect, { x, y, w, h, fill: { type: "none" }, line: { color: "D5DBE8", width: 1 } });
  return h;
};
const pct = (v) => (100 * v).toFixed(1) + "%";
const L = (v) => "₹" + (v / 1e5).toFixed(2) + " L";

// 1 cover
let s = pres.addSlide({ masterName: "DARK" });
s.addText("GrievanceGuard AI", { placeholder: "title" });
text(s, "Predictive Consumer Grievance Intelligence and Preventive Resolution Platform", 0.8, 2.5, 11, 0.5, { fontSize: 22, color: CYAN });
text(s, "See which complaints are heading past their deadline while there is still time to act.", 0.8, 3.15, 11, 0.5, { fontSize: 18, color: WHITE, italic: true });
text(s, "Odisha Energy Innovation Hackathon 2027  ·  Stage 2  ·  Problem 6: Consumer Grievance Intelligence System", 0.8, 4.35, 11.7, 0.35, { fontSize: 15, color: "B8C4E0" });
const team = ["Atchayaraj M|Team Leader", "Gnana Siva Yadhav S|Member", "Pitchumani P|Member", "Jaya Prakash S|Member", "Sanjeevi A|Member"];
team.forEach((t, i) => { const [n, r] = t.split("|"); const x = 0.8 + i * 2.37;
  box(s, x, 5.0, 2.22, 0.95, "17264D"); text(s, n, x + 0.14, 5.15, 1.98, 0.35, { fontSize: 14, bold: true, color: WHITE }); text(s, r, x + 0.14, 5.52, 1.98, 0.3, { fontSize: 12, color: CYAN }); });
text(s, "Team DAS & CO  ·  Students  ·  Bannari Amman Institute of Technology", 0.8, 6.4, 11.7, 0.35, { fontSize: 14, color: WHITE });

// 2 problem
s = slide("Missed restoration deadlines are concentrated and visible");
text(s, "Share of resolved supply complaints closed beyond the standard, FY 2023-24", 0.6, 1.35, 6.6, 0.3, { fontSize: 14, bold: true, color: NAVY });
s.addChart(pres.ChartType.bar, [{ name: "Beyond time limit", labels: ["TPWODL", "TPCODL", "TPSODL", "TPNODL"], values: [15.5, 5.4, 0.0, 0.0] }],
  { x: 0.6, y: 1.7, w: 6.6, h: 3.55, barDir: "col", chartColors: [THEME.colors.accent1], showValue: true, dataLabelPosition: "outEnd", dataLabelFormatCode: '0.0"%"', dataLabelFontSize: 13,
    valAxisHidden: true, valGridLine: { style: "none" }, catAxisLabelFontSize: 13, showLegend: false, altText: "TPWODL 15.5%, TPCODL 5.4%, TPSODL and TPNODL about 0%" });
text(s, "140,607 of 1.76 million fuse-off, line-breakdown and transformer complaints closed late (8.0%). Figures are licensee-reported, and reporting practice may differ between DISCOMs.", 0.6, 5.4, 6.6, 0.8, { fontSize: 13 });
[["Consumers", "Wait without power and complain again."], ["Complaint-cell officers", "Choose among open cases with different time limits."],
 ["Field engineers", "Need to know which job to take next."], ["DISCOM management", "Needs to see a likely miss before it happens."]].forEach(([h, b], i) =>
  card(s, 7.7, 1.35 + i * 1.27, 5.03, 1.12, h, b));
source(s, "Source: OERC-published Guaranteed Standards performance 2023-24 (tpcentralodisha.com), furnished by licensees on affidavit. Totals computed by the team.");

// 3 gap
s = slide("Today's simple methods rank by age or clock, not by risk");
table(s, [["Approach", "What it does well", "What it cannot tell an officer"],
  ["Oldest-first queue", "Fair and easy to explain", "A 20-hour fuse-off may matter more than a 4-day billing query"],
  ["Least-time-left queue", "Respects different time limits", "Which cases will actually slip, given area load and history"],
  ["Static dashboard", "Shows counts after the fact", "What to do next, and why"],
  ["Manual follow-up", "Uses local knowledge", "Scales poorly when a storm multiplies volume"],
  ["Manual pattern spotting", "Catches obvious clusters", "Whether a rise is unusual or ordinary for that area"]], 0.6, 1.45, 12.1, [2.9, 3.4, 5.8], { fs: 15, rowH: 0.62, boldCol: true });
box(s, 0.6, 5.5, 12.1, 0.95, NAVY);
text(s, "The gap: no forward-looking estimate, per open complaint, of the chance it misses its target, with a reason an officer can check.", 0.9, 5.7, 11.5, 0.6, { fontSize: 18, color: WHITE, bold: true });
source(s, "These are generic methods used as baselines. We have not audited any DISCOM's internal system.");

// 4 innovation
s = slide("GRIE: one risk engine from complaint to reviewed action");
[["Classify and route", "Suggests category and office from complaint text. Low confidence goes to a person."],
 ["Late-risk model", "Re-scores each open complaint as its clock runs."],
 ["Repeat signatures", "Flags closures likely to come back within 14 days."],
 ["Spike detector", "Separates unusual volume from normal load."]].forEach(([h, b], i) => {
  const x = 0.6 + i * 3.07; num(s, i + 1, x, 1.4); card(s, x, 1.95, 2.88, 1.85, h, b, { bs: 14 });
  arrow(s, x + 1.44, 3.87, 0, 0.42); });
box(s, 0.6, 4.35, 12.1, 0.85, NAVY);
text(s, "Explainable action queue: safety wording first, then preventable cases by risk, then overdue", 0.8, 4.6, 11.7, 0.4, { fontSize: 19, bold: true, color: WHITE, align: "center" });
arrow(s, 6.65, 5.25, 0, 0.35);
card(s, 0.6, 5.65, 5.9, 1.2, "Officer decides", "Accepts or overrides with a reason. Nothing is closed or dispatched automatically.");
card(s, 6.8, 5.65, 5.9, 1.2, "Outcome recorded", "Decisions and results are logged for audit and later retraining.");

// 5 architecture
s = slide("End-to-end architecture inside the utility's boundary");
s.addShape(pres.ShapeType.rect, { x: 0.45, y: 1.35, w: 12.4, h: 4.55, fill: { type: "none" }, line: { color: BLUE, width: 1.5, dashType: "dash" } });
text(s, "UTILITY-CONTROLLED SERVER  ·  masked data only  ·  no external AI calls", 0.7, 1.45, 9, 0.3, { fontSize: 12, bold: true, color: BLUE });
const flow = (row, y, items, color) => items.forEach(([h, b], i) => { const x = 0.7 + i * 3.05;
  box(s, x, y, 2.6, 1.15, PALE, color); text(s, h, x + 0.14, y + 0.12, 2.32, 0.34, { fontSize: 15, bold: true, color: NAVY });
  text(s, b, x + 0.14, y + 0.48, 2.32, 0.62, { fontSize: 12 }); });
flow(0, 1.9, [["1 Ingestion", "CSV upload, column mapping file"], ["2 Validation", "Dates, duplicates, missing keys, report"], ["3 As-of features", "Only facts known at prediction time"], ["4 Models", "LightGBM vs logistic, calibrated"]], BLUE);
[0, 1, 2].forEach(i => arrow(s, 3.33 + i * 3.05, 2.47, 0.39, 0));
arrow(s, 11.15, 3.08, 0, 0.42);
flow(1, 3.55, [["8 Outcome and audit", "SQLite, hash-chained log"], ["7 Officer review", "Accept or override"], ["6 Action queue", "Bands and reason codes"], ["5 GRIE", "Risk, repeats, spikes, safety rule"]], PURPLE);
[0, 1, 2].forEach(i => arrow(s, 3.33 + i * 3.05, 4.12, 0.39, 0, { flipH: true }));
card(s, 0.7, 4.85, 5.7, 0.9, "Security controls", "Login, three roles, PBKDF2 password hashes, audit chain", { hs: 14, bs: 12, hh: 0.24 });
card(s, 6.65, 4.85, 5.95, 0.9, "Model evaluation", "Chronological split, baselines, queue replay, area check", { hs: 14, bs: 12, hh: 0.24 });
text(s, "Data in: the utility's complaint export. Data out: a ranked queue and aggregate reports. TLS, single sign-on and encryption at rest are proposed for the pilot and are not in the prototype.", 0.6, 6.1, 12.1, 0.6, { fontSize: 13 });

// 6 data
s = slide("Data: five essential fields, everything else optional");
table(s, [["Field", "Needed?", "Used for"], ["Complaint ID", "Essential", "Deduplication, audit"], ["Created time", "Essential", "Age, seasonality, split"],
  ["Closed time (blank if open)", "Essential", "Labels; open cases"], ["Category", "Essential", "Time limit, history"], ["Area", "Essential", "Load, history, spikes"],
  ["Feeder or DT", "Optional", "Repeat signatures"], ["Urban or rural", "Optional", "Time limit (else rural)"], ["Masked consumer ref", "Optional", "Same-consumer repeats"], ["Text, office", "Optional", "Classify and route"]],
  0.6, 1.4, 6.6, [2.6, 1.3, 2.7], { fs: 13, rowH: 0.43 });
card(s, 7.5, 1.4, 5.2, 1.55, "Quality rules", "Unreadable closing times are dropped, never read as open. Duplicate IDs and closures before filing are removed and counted.");
card(s, 7.5, 3.1, 5.2, 1.55, "Features at time t", "Share of time used, open backlog, 24 h arrivals, similar complaints in 7 days, late rates from outcomes already known.");
card(s, 7.5, 4.8, 5.2, 1.55, "Targets", "Late: still open after the time limit. Repeat: new complaint, same reference and category, within 14 days of closure.");
source(s, "Field list is the team's working schema. It must be checked against the official data dictionary and mapped in config/schema.json.");

// 7 models
s = slide("Small models, strict time order, open cases handled");
table(s, [["Task", "Predicts, and when", "Model", "Baseline"],
  ["Late risk", "Misses time limit; at filing and at 25, 50, 75% of the limit", "LightGBM or logistic, picked on validation; isotonic calibration", "Oldest-first, least-time-left, historical rate"],
  ["Repeat", "Returns within 14 days; at closure", "Same selection rule", "Area historical rate"],
  ["Spike", "Unusual daily count per area and category", "Negative-binomial tail test with false-discovery control", "Twice the 28-day mean"],
  ["Classify, route", "Category from text; office from category", "TF-IDF + logistic regression; lookup", "Manual triage"]], 0.6, 1.4, 12.1, [1.7, 3.9, 3.7, 2.8], { fs: 13, rowH: 0.66, boldCol: true });
[["No leakage", "History uses only outcomes known before t. A unit test deletes the future and checks features are unchanged."],
 ["Open complaints", "Training keeps only complaints whose deadline has passed, then learns from snapshots while each was still open."],
 ["Imbalance", "Judged on PR-AUC and top-10% recall. Threshold set on validation. No synthetic oversampling."],
 ["Explanations", "Per-case TreeSHAP values from LightGBM, turned into plain reason codes."]].forEach(([h, b], i) =>
  card(s, 0.6 + i * 3.07, 5.0, 2.88, 1.85, h, b, { bs: 13 }));

// 8 results
s = slide(R.synthetic ? "Pipeline verified on synthetic data; real results pending" : "Held-out results against baselines");
box(s, 0.6, 1.25, 12.1, 0.5, R.synthetic ? "FDEBE9" : PALE);
text(s, R.synthetic ? "SYNTHETIC DATA. These numbers show the code and protocol work. They are not performance on challenge or utility data." : R.stamp, 0.8, 1.35, 11.7, 0.32, { fontSize: 15, bold: true, color: R.synthetic ? RED : NAVY });
const rk = ["GRIE model", "Oldest-first", "Least time left", "Historical rate"];
text(s, "Late cases caught in top 10% of the queue", 0.6, 1.92, 5.2, 0.3, { fontSize: 14, bold: true, color: NAVY });
s.addChart(pres.ChartType.bar, [{ name: "Recall@10%", labels: rk, values: rk.map(k => +(100 * R.replay[k].recall_at_10).toFixed(1)) }],
  { x: 0.6, y: 2.22, w: 5.2, h: 2.75, barDir: "bar", catAxisOrientation: "maxMin", chartColors: [THEME.colors.accent1], showValue: true, dataLabelPosition: "outEnd", dataLabelFormatCode: '0.0"%"', dataLabelFontSize: 12,
    valAxisHidden: true, valAxisMinVal: 0, valGridLine: { style: "none" }, catAxisLabelFontSize: 12, showLegend: false, altText: "Recall at top 10 percent by ranking method" });
const D = R.delay.at_filing;
table(s, [["At filing", "PR-AUC", "ROC-AUC", "Precision", "Recall", "F1"], ...Object.entries(D).map(([k, v]) =>
  [k.replace("Category-area historical rate", "Historical rate"), v.pr_auc.toFixed(3), v.roc_auc.toFixed(3), v.precision.toFixed(3), v.recall.toFixed(3), v.f1.toFixed(3)])],
  6.1, 2.0, 6.6, [2.1, 0.9, 0.9, 1.0, 0.85, 0.85], { fs: 12, rowH: 0.36 });
const cm = D[R.delay.chosen === "lightgbm" ? "LightGBM" : "Logistic regression"].confusion;
table(s, [["Chosen model", "Flagged", "Not flagged"], ["Was late", cm[1][1], cm[1][0]], ["On time", cm[0][1], cm[0][0]]], 6.1, 3.72, 4.2, [1.8, 1.2, 1.2], { fs: 12, rowH: 0.34, boldCol: true });
const g = R.replay["GRIE model"], o = R.replay["Oldest-first"];
text(s, `Lift over oldest-first: ${(g.recall_at_10 / o.recall_at_10).toFixed(2)}×. Our Stage 1 target of 1.5× is not met here.`, 0.6, 5.1, 12.1, 0.3, { fontSize: 15, bold: true, color: NAVY });
const rr = R.recurrence.results, sp = R.spikes;
text(s, [
  { text: `Split by filing date: validation from ${R.val_start}, test ${R.test_start} to ${R.test_end}; ${R.delay.test_n.toLocaleString("en-IN")} test complaints, ${pct(R.delay.positive_rate)} late. Replay: ${R.replay_info.snapshots} snapshots, every 6 h; 95% interval for GRIE ${pct(g.ci[0])} to ${pct(g.ci[1])}.`, options: { breakLine: true } },
  { text: `Repeat model PR-AUC ${rr.LightGBM.pr_auc.toFixed(3)} against ${rr["Area historical rate"].pr_auc.toFixed(3)} for the area rate (weak but above baseline).`, options: { breakLine: true } },
  ...(sp ? [{ text: `Spikes: ${sp["GRIE detector"].detected}/${sp["GRIE detector"].injected} injected events found with ${sp["GRIE detector"].alerts} alerts; the 2× rule needed ${sp["Naive 2x rule"].alerts}. Only ${sp["GRIE detector"].injected} events, so read with care.` }] : [])],
  0.6, 5.52, 12.1, 1.3, { fontSize: 13, paraSpaceAfter: 5 });

// 9 prototype
s = slide("Working prototype: the officer's workflow");
["Load permitted data", "Validate records", "Score open cases", "Rank the queue", "Read the reasons", "Record a decision", "Track the outcome"].forEach((t, i) => {
  const x = 0.6 + i * 1.75; num(s, i + 1, x, 1.3); text(s, t, x, 1.8, 1.6, 0.5, { fontSize: 13, bold: true, color: NAVY }); });
text(s, "Action queue", 0.6, 2.45, 6.3, 0.3, { fontSize: 14, bold: true, color: NAVY });
shot(s, "reports/screens/queue_c.png", 0.6, 2.8, 6.3, 3.75);
text(s, "Officer response center", 7.2, 2.45, 5.5, 0.3, { fontSize: 14, bold: true, color: NAVY });
shot(s, "reports/screens/officer_c.png", 7.2, 2.8, 5.5, 3.75);
source(s, "Cropped screenshots of the Streamlit prototype running on synthetic data (twelve modules, login required).");

// 10 differentiation
s = slide("More than a dashboard: it predicts, explains and waits");
shot(s, "reports/screens/explain_c.png", 0.6, 1.4, 5.7, 5.25);
table(s, [["Reactive workflow", "GrievanceGuard"], ["Act when a case is late or escalated", "Rank open cases before the deadline"], ["One age column", "Time used, backlog, history, load"], ["Counts on a chart", "Alert only when statistically unusual"], ["Unexplained priority", "Reasons on every case"], ["Automated or ad hoc", "Officer accepts or overrides, logged"]],
  6.6, 1.4, 6.1, [2.8, 3.3], { fs: 13, rowH: 0.46 });
card(s, 6.6, 4.35, 6.1, 1.3, "What we think is distinctive", "Re-scoring open complaints against their own time limit, judged by replaying the queue against least-time-left as well as oldest-first.", { fill: "EEEBFF" });
card(s, 6.6, 5.75, 6.1, 1.05, "Standard parts, stated as such", "LightGBM, TreeSHAP, TF-IDF, anomaly tests, login and dashboards.");

// 11 impact
const dr = B.drivers;
s = slide("Impact for one circle, with every assumption shown");
table(s, [["Benefit per year (assumed)", "Calculation", "Value"],
  ["Less manual triage", "8 h/week × 52 × ₹300/h", L(dr.triage)],
  ["Fewer repeat visits", "2,500 avoided × ₹200", L(dr.repeats)],
  ["Less compensation paid", "60,000 × 8% late × 10% avoided × ₹100 × 50% paid", L(dr.compensation)],
  ["Total at full adoption", "Separate items, no overlap", L(dr.triage + dr.repeats + dr.compensation)]], 0.6, 1.45, 12.1, [3.2, 6.9, 2.0], { fs: 14, rowH: 0.52, boldCol: true });
text(s, "Beneficiary is the DISCOM; consumers gain shorter waits, which we have not priced. Volume, hours, unit costs and reductions are team estimates to be measured in the pilot. No energy (MWh) saving is claimed.", 0.6, 4.2, 12.1, 0.6, { fontSize: 14 });
[["One division", "Shadow mode: scores shown, nothing changes"], ["One circle", "Officers use the queue; measure against baseline"], ["Multiple circles", "Per-circle calibration and area checks"], ["DISCOM-wide", "Integration with complaint system"]].forEach(([h, b], i) => {
  const x = 0.6 + i * 3.07; card(s, x, 5.1, 2.75, 1.6, h, b, { fill: i === 3 ? "EEEBFF" : PALE });
  if (i < 3) arrow(s, x + 2.77, 5.9, 0.28, 0); });

// 12 business
const k = B.base;
s = slide("Business case: viable only if the savings are real");
table(s, [["₹ lakh (DISCOM view)", "Pilot", "Year 1", "Year 2", "Year 3"], ["Circles", "-", 1, 2, 3],
  ["Benefit", ...k.benefit.map(v => (v / 1e5).toFixed(2))], ["Cost", ...k.cost.map(v => (v / 1e5).toFixed(2))], ["Net cash flow", ...k.net.map(v => (v / 1e5).toFixed(2))]],
  0.6, 1.4, 7.9, [2.7, 1.3, 1.3, 1.3, 1.3], { fs: 14, rowH: 0.46, boldCol: true });
[["ROI (pilot + 3 yr)", pct(k.roi)], ["IRR", pct(k.irr)], ["Payback", k.payback_years.toFixed(1) + " yr"]].forEach(([h, v], i) => {
  const y = 1.4 + i * 0.8; box(s, 8.8, y, 3.9, 0.7); text(s, h, 9.0, y + 0.22, 1.8, 0.3, { fontSize: 13 }); text(s, v, 10.8, y + 0.12, 1.75, 0.5, { fontSize: 24, bold: true, color: BLUE, align: "right" }); });
table(s, [["Benefits achieved", "ROI", "Payback"], ["50% of assumed", pct(B.low.roi), "Not reached"], ["100%", pct(k.roi), k.payback_years.toFixed(1) + " yr"], ["150%", pct(B.high.roi), B.high.payback_years.toFixed(1) + " yr"]], 0.6, 3.95, 5.6, [2.6, 1.5, 1.5], { fs: 13, rowH: 0.38 });
text(s, `Break-even needs about ${Math.round(100 * B.breakeven_share)}% of the assumed benefit, so the pilot must measure it first.`, 0.6, 5.65, 5.6, 0.6, { fontSize: 13, bold: true, color: RED });
card(s, 6.45, 3.95, 6.25, 2.6, "Model and costs", "Buyer: DISCOM IT or customer-service head. Users: complaint cell and section officers.\nLicence ₹2.5 L per circle per year, including hosting (about ₹0.6 L) and support.\nIntegration ₹1.5 L once per circle; staff time ₹0.25 L per circle per year.\nMVP: 6 to 8 weeks, about ₹1 L cash, team time not costed.", { bs: 13 });
source(s, "Illustrative projections, not measured savings or revenue. ROI = (benefits − costs) / costs. IRR from the net series. Payback from cumulative net cash. Lower than our Stage 1 estimate after pricing licence and ramp-up.");

// 13 security
s = slide("Security, privacy and responsible AI");
const col = (x, head, items, color) => { box(s, x, 1.4, 3.9, 5.3); text(s, head, x + 0.25, 1.65, 3.4, 0.4, { fontSize: 19, bold: true, color });
  text(s, items.map((t, i) => ({ text: t, options: { bullet: true, breakLine: i < items.length - 1 } })), x + 0.25, 2.25, 3.45, 4.2, { fontSize: 14, paraSpaceAfter: 10 }); };
col(0.6, "In the prototype", ["Challenge data stays outside the repository", "Login with salted password hashes", "Officer, manager and auditor roles", "Hash-chained audit log", "Uploads held in memory", "No external AI or web calls with data", "Override needs a written reason"], GREEN);
col(4.7, "Model safeguards", ["Reason codes on every case", "No auto-closure or dispatch", "Safety wording goes to a person first", "Recall and flag rate checked by area", "Category drift shown in System Health", "Spike alerts labelled as unconfirmed"], BLUE);
col(8.8, "Before a pilot", ["Utility single sign-on and TLS", "Encryption at rest and backups", "Retention and deletion schedule", "Independent security test", "Area fairness limit agreed with utility", "Retraining and rollback rules"], PURPLE);

// 14 roadmap
s = pres.addSlide({ masterName: "DARK" });
text(s, "Roadmap", 0.8, 0.5, 6, 0.6, { fontSize: 30, bold: true, color: WHITE });
[["Now", "Prototype on synthetic data; protocol and tests"], ["Next", "Run on challenge data; fix schema and time limits"], ["Months 1-2", "Shadow pilot in one division"], ["Months 3-6", "Officer use in one circle; measure benefit"], ["Later", "Integration, weather and outage feeds, Odia text"]].forEach(([h, b], i) => {
  const x = 0.8 + i * 2.37; num(s, i + 1, x, 1.45, CYAN); box(s, x, 2.05, 2.22, 1.75, "17264D"); text(s, h, x + 0.16, 2.2, 1.9, 0.35, { fontSize: 16, bold: true, color: CYAN }); text(s, b, x + 0.16, 2.65, 1.9, 1.05, { fontSize: 13, color: WHITE }); });
text(s, "From grievance reporting to grievance prevention: helping electricity utilities identify risk earlier and act more intelligently.", 0.8, 4.45, 11.5, 1.2, { fontSize: 30, bold: true, color: WHITE });
text(s, "Team DAS & CO  ·  Bannari Amman Institute of Technology\nAtchayaraj M · Gnana Siva Yadhav S · Pitchumani P · Jaya Prakash S · Sanjeevi A", 0.8, 6.0, 11.5, 0.8, { fontSize: 15, color: "B8C4E0" });

(async () => { const out = "docs/out/DAS_AND_CO_GrievanceGuard_AI_Stage2_Final.pptx";
  await pres.writeFile({ fileName: out }); await applyTheme(out, THEME); })();
