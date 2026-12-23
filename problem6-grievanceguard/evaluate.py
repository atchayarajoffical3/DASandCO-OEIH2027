"""Held-out test evaluation and daily-queue replay.  python evaluate.py --data ... [--synthetic]"""
import argparse
import json
from pathlib import Path

import joblib
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.metrics import (average_precision_score, brier_score_loss, confusion_matrix,
                             precision_recall_curve, precision_recall_fscore_support, roc_auc_score)

from grie import features as F
from grie import spikes as S
from grie.data import load

p = argparse.ArgumentParser()
p.add_argument("--data", required=True)
p.add_argument("--model", default="artifacts/model.joblib")
p.add_argument("--out", default="reports")
p.add_argument("--truth", help="CSV of known spike days (synthetic tests only)")
p.add_argument("--synthetic", action="store_true", help="stamp all outputs as synthetic")
a = p.parse_args()
out = Path(a.out)
out.mkdir(exist_ok=True)
df, report = load(a.data)
b = joblib.load(a.model)
test_start = b["test_start"]
STAMP = "SYNTHETIC DATA - pipeline test only" if a.synthetic else "Challenge data, held-out test"


def metrics(y, prob, thr):
    pred = prob >= thr
    pr, rc, f1, _ = precision_recall_fscore_support(y, pred, average="binary", zero_division=0)
    k = int(np.ceil(0.1 * len(y)))
    top = np.argsort(-prob, kind="stable")[:k]
    return dict(pr_auc=average_precision_score(y, prob), roc_auc=roc_auc_score(y, prob),
                brier=brier_score_loss(y, np.clip(prob, 0, 1)), precision=pr, recall=rc, f1=f1,
                precision_at_10=float(y[top].mean()), recall_at_10=float(y[top].sum() / y.sum()),
                threshold=float(thr), confusion=confusion_matrix(y, pred).tolist())


def best_threshold(y, prob):
    pr, rc, th = precision_recall_curve(y, prob)
    f = 2 * pr * rc / np.maximum(pr + rc, 1e-9)
    return float(th[np.argmax(f[:-1])])


res = dict(stamp=STAMP, synthetic=a.synthetic, data=report, sizes=b["sizes"],
           val_start=str(b["val_start"].date()), test_start=str(test_start.date()),
           test_end=str(df.created_at.max().date()))

# ---------- 1. Delay risk at filing time ----------
meta = F.landmark_rows(df)
val = meta[(meta.created >= b["val_start"]) & (meta.created < test_start) & (meta.known < test_start)]
te = meta[(meta.created >= test_start)]
xv = F.delay_features(df, val.row.values, val.t)
xt = F.delay_features(df, te.row.values, te.t)
m = b["delay"]
thr = best_threshold(val.y.values, m.predict(xv))
filing, vfiling = (te.frac == 0).values, (val.frac == 0).values
y = te.y.values[filing]
models = {
    "Category-area historical rate": (xt.hist_breach_cat_area.values[filing],
                                      best_threshold(val.y.values[vfiling], xv.hist_breach_cat_area.values[vfiling])),
    "Logistic regression": (m.raw(xt[filing], "logistic_regression"),
                            best_threshold(val.y.values[vfiling], m.raw(xv[vfiling], "logistic_regression"))),
    "LightGBM": (m.raw(xt[filing], "lightgbm"),
                 best_threshold(val.y.values[vfiling], m.raw(xv[vfiling], "lightgbm")))}
res["delay"] = dict(chosen=m.chosen, val_scores=m.val_scores, test_n=int(filing.sum()),
                    positive_rate=float(y.mean()),
                    at_filing={k: metrics(y, v, t) for k, (v, t) in models.items()},
                    all_landmarks=metrics(te.y.values, m.predict(xt), thr))
prob = m.predict(xt[filing])
bins = pd.qcut(prob, 10, duplicates="drop")
cal = pd.DataFrame({"p": prob, "y": y, "b": bins}).groupby("b", observed=True)[["p", "y"]].mean()
res["delay"]["calibration"] = cal.round(4).values.tolist()

# ---------- 2. Queue replay: every 6 h, rank open, not-yet-late complaints ----------
created, closed, deadline = [np.asarray(df[c], "datetime64[ns]") for c in ("created_at", "closed_at", "deadline")]
label, _ = F.breach_outcomes(df)
snaps = pd.date_range(test_start.ceil("D"), df.created_at.max(), freq="6h")
rows, times, sid = [], [], []
for i, s in enumerate(snaps):
    t = np.datetime64(s, "ns")
    ok = np.flatnonzero((created <= t) & (np.isnat(closed) | (closed > t)) & (deadline > t)
                        & (deadline < np.datetime64(df.attrs["extract"], "ns")) & (label >= 0))
    rows.append(ok)
    times.append(np.repeat(t, len(ok)))
    sid.append(np.repeat(i, len(ok)))
rows, times, sid = map(np.concatenate, (rows, times, sid))
xr = F.delay_features(df, rows, times)
yr = label[rows]
age = (times - created[rows]) / np.timedelta64(1, "h")
rankers = {"Oldest-first": age, "Least time left": -xr.hours_left.values,
           "Historical rate": xr.hist_breach_cat_area.values, "GRIE model": m.raw(xr)}
tab = pd.DataFrame({"s": sid, "y": yr, **rankers})
per = {k: [] for k in rankers}
pos, size = [], []
for _, g in tab.groupby("s"):
    k = int(np.ceil(0.1 * len(g)))
    pos.append(g.y.sum())
    size.append(k)
    for name in rankers:
        per[name].append(g.sort_values(name, ascending=False, kind="stable").y.iloc[:k].sum())
pos, size = np.array(pos), np.array(size)
per = {k: np.array(v) for k, v in per.items()}
# Bootstrap whole days, because snapshots within a day are dependent.
day = np.array([s.date() for s in snaps])[np.unique(sid)]
_, di = np.unique(day, return_inverse=True)
rng = np.random.default_rng(0)
draws = [np.concatenate([np.flatnonzero(di == d) for d in rng.integers(0, di.max() + 1, di.max() + 1)])
         for _ in range(500)]
res["replay"] = {}
for name, v in per.items():
    boot = [v[i].sum() / pos[i].sum() for i in draws]
    res["replay"][name] = dict(recall_at_10=float(v.sum() / pos.sum()), precision_at_10=float(v.sum() / size.sum()),
                               ci=[float(np.percentile(boot, 2.5)), float(np.percentile(boot, 97.5))])
res["replay_info"] = dict(snapshots=int(len(pos)), ranked_rows=int(len(rows)), base_rate=float(yr.mean()))

# ---------- 3. Recurrence ----------
if b["recur"]:
    rec = F.recurrence_table(df, b["window_days"])
    lag = pd.Timedelta(days=b["window_days"])
    rv = rec[rec.mature & (rec.t >= b["val_start"]) & (rec.t + lag < test_start)]
    rt = rec[rec.mature & (rec.t >= test_start)]
    past = rec[rec.mature & (rec.t + lag < test_start)]
    area_rate = past.groupby("area").y.mean()
    r = b["recur"]
    cands = {"Area historical rate": (rv.area.map(area_rate).values, rt.area.map(area_rate).values),
             "Logistic regression": (r.raw(rv, "logistic_regression"), r.raw(rt, "logistic_regression")),
             "LightGBM": (r.raw(rv, "lightgbm"), r.raw(rt, "lightgbm"))}
    res["recurrence"] = dict(grain=rec.attrs["grain"], window_days=b["window_days"], chosen=r.chosen,
                             test_n=len(rt), positive_rate=float(rt.y.mean()),
                             results={k: metrics(rt.y.values, pt, best_threshold(rv.y.values, pv))
                                      for k, (pv, pt) in cands.items()})

# ---------- 4. Spikes ----------
if a.truth:
    truth = pd.read_csv(a.truth, parse_dates=["date"])
    res["spikes"] = {"Naive 2x rule": S.score(S.naive_detect(df), truth, test_start),
                     "GRIE detector": S.score(S.detect(df), truth, test_start)}
else:
    al = S.detect(df)
    res["spikes_unlabelled"] = dict(alerts_in_test=int((al.date >= test_start).sum()))
res["text"] = b.get("text", {}).get("metrics", {})

# ---------- 5. Segment check and importance ----------
seg = pd.DataFrame({"area": xt.area.values[filing], "y": y, "p": prob})
seg["flag"] = seg.p >= np.quantile(prob, 0.9)
res["by_area"] = [dict(area=k, n=int(len(g)), late_rate=float(g.y.mean()), flagged_share=float(g.flag.mean()),
                       recall=float((g.flag & (g.y == 1)).sum() / max(g.y.sum(), 1)))
                  for k, g in seg.groupby("area")]
sample = xt.sample(min(3000, len(xt)), random_state=0).reset_index(drop=True)
imp = m.contributions(sample).abs().mean().sort_values(ascending=False)
res["importance"] = imp.round(4).to_dict()
(out / "results.json").write_text(json.dumps(res, indent=2, default=float))

# ---------- Charts ----------
NAVY, BLUE, PURPLE, GREY = "#0B1533", "#1F6FEB", "#7C5CFC", "#9AA5B8"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 13, "axes.spines.top": False,
                     "axes.spines.right": False, "axes.edgecolor": GREY, "text.color": NAVY,
                     "axes.labelcolor": NAVY, "xtick.color": NAVY, "ytick.color": NAVY})


def save(fig, name):
    fig.text(0.99, 0.01, STAMP, ha="right", va="bottom", fontsize=9,
             color="#B42318" if a.synthetic else GREY, weight="bold")
    fig.tight_layout(rect=(0, 0.04, 1, 1))
    fig.savefig(out / name, dpi=200)
    plt.close(fig)


fig, ax = plt.subplots(figsize=(6.4, 4))
names = list(res["replay"])
vals = [res["replay"][n]["recall_at_10"] for n in names]
bars = ax.barh(names[::-1], vals[::-1], color=[BLUE if n == "GRIE model" else GREY for n in names[::-1]])
ax.bar_label(bars, labels=[f"{v:.1%}" for v in vals[::-1]], padding=4)
ax.set_xlim(0, max(vals) * 1.2)
ax.set_xlabel("Late cases caught in top 10% of queue")
save(fig, "replay.png")
fig, ax = plt.subplots(figsize=(5.4, 4))
for (name, (v, _)), c in zip(models.items(), [GREY, PURPLE, BLUE]):
    pr, rc, _ = precision_recall_curve(y, v)
    ax.plot(rc, pr, color=c, lw=2.2, label=name)
ax.axhline(y.mean(), color=GREY, ls=":", lw=1)
ax.set_xlabel("Recall")
ax.set_ylabel("Precision")
ax.set_ylim(0, 1.02)
ax.legend(frameon=False, fontsize=10)
save(fig, "pr_curve.png")
fig, ax = plt.subplots(figsize=(4.6, 4))
lim = float(max(cal.p.max(), cal.y.max())) * 1.08
ax.plot([0, lim], [0, lim], color=GREY, ls="--", lw=1)
ax.plot(cal.p, cal.y, "o-", color=BLUE, lw=2)
ax.set_xlabel("Predicted risk")
ax.set_ylabel("Observed late share")
save(fig, "calibration.png")

# ---------- Markdown report ----------
L = [f"# Model evaluation report\n\n**{STAMP}**\n",
     f"Rows used: {report['rows_used']:,}. Validation from {res['val_start']}, test {res['test_start']} to {res['test_end']}.",
     f"Training rows (landmarked): {b['sizes']['delay_train']:,}; validation: {b['sizes']['delay_val']:,}.\n",
     f"## Delay risk at filing (test n={res['delay']['test_n']:,}, late share {res['delay']['positive_rate']:.1%})\n",
     "| Method | PR-AUC | ROC-AUC | Precision | Recall | F1 | Brier |", "|---|---|---|---|---|---|---|"]
for k, v in res["delay"]["at_filing"].items():
    L.append(f"| {k} | {v['pr_auc']:.3f} | {v['roc_auc']:.3f} | {v['precision']:.3f} | {v['recall']:.3f} | {v['f1']:.3f} | {v['brier']:.3f} |")
L.append(f"\nChosen on validation: {res['delay']['chosen']}. Brier for baseline and raw models is on uncalibrated scores.\n")
L += [f"## Queue replay ({res['replay_info']['snapshots']} snapshots, 6-hourly)\n",
      "| Ranking | Recall@10% (95% CI) | Precision@10% |", "|---|---|---|"]
for k, v in res["replay"].items():
    L.append(f"| {k} | {v['recall_at_10']:.1%} ({v['ci'][0]:.1%} to {v['ci'][1]:.1%}) | {v['precision_at_10']:.1%} |")
if "recurrence" in res:
    rr = res["recurrence"]
    L += [f"\n## Recurrence within {rr['window_days']} days, {rr['grain']} (test n={rr['test_n']:,}, rate {rr['positive_rate']:.1%})\n",
          "| Method | PR-AUC | Recall@10% | Precision@10% |", "|---|---|---|---|"]
    for k, v in rr["results"].items():
        L.append(f"| {k} | {v['pr_auc']:.3f} | {v['recall_at_10']:.1%} | {v['precision_at_10']:.1%} |")
if "spikes" in res:
    L += ["\n## Spike detection against injected events\n", "| Method | Detected | Alerts | Unmatched alerts / week |", "|---|---|---|---|"]
    for k, v in res["spikes"].items():
        L.append(f"| {k} | {v['detected']}/{v['injected']} | {v['alerts']} | {v['unmatched_alerts_per_week']:.1f} |")
L += ["\n## By area (top 10% flag)\n", "| Area | n | Late share | Flagged | Recall |", "|---|---|---|---|---|"]
for s in res["by_area"]:
    L.append(f"| {s['area']} | {s['n']} | {s['late_rate']:.1%} | {s['flagged_share']:.1%} | {s['recall']:.1%} |")
(out / "evaluation_report.md").write_text("\n".join(L) + "\n")
print("\n".join(L))
