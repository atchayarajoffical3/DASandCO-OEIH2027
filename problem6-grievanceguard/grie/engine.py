"""Grievance Risk Intelligence Engine: training bundle and the officer queue."""
import numpy as np
import pandas as pd

from . import features as F
from .data import load_config
from .models import RiskModel, reason_codes
from .spikes import detect


def time_cuts(df, train=0.70, val=0.15):
    a, b = df.created_at.min(), df.created_at.max()
    span = b - a
    return a + span * train, a + span * (train + val)


def train_bundle(df):
    """Train on the past only. Rows whose label was not yet known at a boundary are excluded."""
    _, sla = load_config()
    val_start, test_start = time_cuts(df)
    meta = F.landmark_rows(df)
    tr = meta[(meta.created < val_start) & (meta.known < val_start)]
    va = meta[(meta.created >= val_start) & (meta.created < test_start) & (meta.known < test_start)]
    if tr.y.nunique() < 2 or va.y.nunique() < 2:
        raise ValueError("Train or validation period contains only one outcome class.")
    x_tr, x_va = F.delay_features(df, tr.row.values, tr.t), F.delay_features(df, va.row.values, va.t)
    delay = RiskModel(F.DELAY_CAT, F.DELAY_NUM).fit(x_tr, tr.y.values, x_va, va.y.values)

    window = sla["recurrence_window_days"]
    rec = F.recurrence_table(df, window)
    lag = pd.Timedelta(days=window)
    r_tr = rec[rec.mature & (rec.t + lag < val_start)]
    r_va = rec[rec.mature & (rec.t >= val_start) & (rec.t + lag < test_start)]
    recur = None
    if r_tr.y.nunique() == 2 and r_va.y.nunique() == 2:
        recur = RiskModel(F.RECUR_CAT, F.RECUR_NUM).fit(r_tr, r_tr.y.values, r_va, r_va.y.values)
    sizes = dict(delay_train=len(tr), delay_val=len(va), recur_train=len(r_tr), recur_val=len(r_va))
    return dict(delay=delay, recur=recur, val_start=val_start, test_start=test_start,
                window_days=window, sizes=sizes)


def action_queue(df, bundle, now=None):
    """Rank complaints open at `now`. Nothing here closes, dispatches or decides."""
    now = pd.Timestamp(now or df.attrs["extract"])
    past = df[df.created_at <= now].copy().reset_index(drop=True)
    past.loc[past.closed_at > now, "closed_at"] = pd.NaT
    past.attrs["extract"] = now
    rows = np.flatnonzero(past.closed_at.isna())
    if not len(rows):
        return pd.DataFrame()
    x = F.delay_features(past, rows, np.repeat(np.datetime64(now, "ns"), len(rows)))
    q = past.iloc[rows][["complaint_id", "category", "area", "unit", "created_at", "deadline",
                         "target_h", "safety"]].reset_index(drop=True)
    q["risk"] = bundle["delay"].predict(x)
    q["age_h"] = (now - q.created_at).dt.total_seconds() / 3600
    q["overdue"] = (now > q.deadline).astype(int)
    q.loc[q.overdue == 1, "risk"] = 1.0  # already late: a fact, not a prediction
    reasons = reason_codes(bundle["delay"], x)
    alerts = detect(past)
    recent = set() if alerts.empty else {(a.area, a.category) for a in
                                         alerts[alerts.date >= now.normalize() - pd.Timedelta(days=1)].itertuples()}
    q["spike"] = [int((a, c) in recent) for a, c in zip(q.area, q.category)]
    notes = []
    for i, r in enumerate(q.itertuples()):
        n = list(reasons[i])
        if r.overdue:
            n = [f"already {r.age_h - r.target_h:.0f} h past target"]
        if r.spike:
            n.append("unusual volume for this area and category")
        if r.safety:
            n.insert(0, "SAFETY wording: verify immediately")
        notes.append("; ".join(n))
    q["reasons"] = notes
    # Lexicographic and transparent: safety, then not-yet-late by risk (still preventable), then overdue.
    q["band"] = np.select([q.safety == 1, q.overdue == 0], ["1 Safety check", "2 Preventable"], "3 Overdue")
    q = q.sort_values(["band", "risk", "age_h"], ascending=[True, False, False]).reset_index(drop=True)
    q.insert(0, "rank", range(1, len(q) + 1))
    return q
