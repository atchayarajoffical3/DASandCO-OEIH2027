"""As-of feature construction. Every value is computable at the prediction time t."""
import numpy as np
import pandas as pd

DAY = np.timedelta64(1, "D")
DELAY_CAT = ["category", "area"]
DELAY_NUM = ["urban", "target_h", "hour", "dow", "month", "safety", "elapsed_frac", "hours_left",
             "open_area", "open_all", "arrivals_area_24h", "same_cat_unit_7d",
             "hist_breach_cat_area", "hist_breach_cat"]
RECUR_CAT = ["category", "area"]
RECUR_NUM = ["urban", "month", "ratio_to_target", "late", "consumer_prior_60d", "unit_cat_30d"]


def _ns(x):
    return np.asarray(x, dtype="datetime64[ns]")


def _group_times(keys, times):
    out = {}
    for k, t in zip(keys, times):
        if not np.isnat(t):
            out.setdefault(k, []).append(t)
    return {k: np.sort(np.array(v)) for k, v in out.items()}


def _count_between(groups, keys, lo, hi):
    """Events per key with lo <= time < hi."""
    res = np.zeros(len(keys))
    idx = pd.Series(range(len(keys))).groupby(pd.Series(keys)).indices
    for k, rows in idx.items():
        arr = groups.get(k)
        if arr is None:
            continue
        res[rows] = arr.searchsorted(hi[rows], "left") - arr.searchsorted(lo[rows], "left")
    return res


def _asof_rate(keys_hist, known_at, label, keys_q, t, window_days=90, prior=0.1, weight=20):
    """Smoothed breach rate using only outcomes already known before t."""
    every = _group_times(keys_hist, known_at)
    pos = _group_times([k for k, y in zip(keys_hist, label) if y], known_at[label.astype(bool)])
    lo = t - window_days * DAY
    n = _count_between(every, keys_q, lo, t)
    k = _count_between(pos, keys_q, lo, t)
    return (k + prior * weight) / (n + weight)


def breach_outcomes(df):
    """label, time the label became known. NaT/-1 where not yet observable."""
    extract = np.datetime64(df.attrs["extract"], "ns")
    closed, deadline = _ns(df.closed_at), _ns(df.deadline)
    on_time = ~np.isnat(closed) & (closed <= deadline)
    late = ~on_time & (deadline < extract)
    label = np.where(late, 1, np.where(on_time, 0, -1))
    known = np.where(late, deadline, np.where(on_time, closed, np.datetime64("NaT", "ns")))
    return label, known


def delay_features(df, rows, t):
    """Features for complaints df.iloc[rows] evaluated at times t."""
    t = _ns(t)
    q = df.iloc[rows].reset_index(drop=True)
    created, closed = _ns(df.created_at), _ns(df.closed_at)
    q_created = _ns(q.created_at)
    all_c = np.sort(created)
    all_x = np.sort(closed[~np.isnat(closed)])
    area_c = _group_times(df.area, created)
    area_x = _group_times(df.area, closed)
    unit_cat = list(df.unit + "|" + df.category)
    uc = _group_times(unit_cat, created)
    label, known = breach_outcomes(df)
    m = label >= 0
    far = t - 100000 * DAY
    out = q[["category", "area", "urban", "target_h", "safety"]].copy()
    out["hour"] = q.created_at.dt.hour
    out["dow"] = q.created_at.dt.dayofweek
    out["month"] = q.created_at.dt.month
    elapsed = (t - q_created) / np.timedelta64(1, "h")
    out["elapsed_frac"] = elapsed / q.target_h.values
    out["hours_left"] = q.target_h.values - elapsed
    areas = list(q.area)
    out["open_area"] = _count_between(area_c, areas, far, t) - _count_between(area_x, areas, far, t)
    out["open_all"] = all_c.searchsorted(t) - all_x.searchsorted(t)
    out["arrivals_area_24h"] = _count_between(area_c, areas, t - DAY, t)
    out["same_cat_unit_7d"] = _count_between(uc, list(q.unit + "|" + q.category), q_created - 7 * DAY, q_created)
    ca = np.array(list(df.category + "|" + df.area))
    out["hist_breach_cat_area"] = _asof_rate(ca[m], known[m], label[m], list(q.category + "|" + q.area), t)
    cat = df.category.values.astype(str)
    out["hist_breach_cat"] = _asof_rate(cat[m], known[m], label[m], list(q.category), t)
    return out[DELAY_CAT + DELAY_NUM]


def landmark_rows(df, fracs=(0.0, 0.25, 0.5, 0.75)):
    """Training rows: each complaint seen at several ages while still open (landmarking).

    Only complaints whose deadline has passed the data extract are used, so early
    closures and breaches are equally observable (no censoring bias).
    """
    label, known = breach_outcomes(df)
    extract = np.datetime64(df.attrs["extract"], "ns")
    created, closed, deadline = _ns(df.created_at), _ns(df.closed_at), _ns(df.deadline)
    rows, times, frac_used = [], [], []
    for f in fracs:
        t = created + (df.target_h.values * f * 3600e9).astype("timedelta64[ns]")
        ok = (deadline < extract) & (label >= 0) & (np.isnat(closed) | (closed > t))
        rows.append(np.flatnonzero(ok))
        times.append(t[ok])
        frac_used.append(np.full(ok.sum(), f))
    rows, times = np.concatenate(rows), np.concatenate(times)
    meta = pd.DataFrame({"row": rows, "t": times, "frac": np.concatenate(frac_used),
                         "y": label[rows], "known": known[rows],
                         "created": created[rows]})
    return meta


def recurrence_table(df, window_days):
    """One row per closed complaint; prediction time = closure."""
    extract = np.datetime64(df.attrs["extract"], "ns")
    by_consumer = bool(df.consumer_ref.notna().any())
    key = (df.consumer_ref.fillna("?" + df.complaint_id) if by_consumer else df.unit) + "|" + df.category
    created, closed = _ns(df.created_at), _ns(df.closed_at)
    groups = _group_times(key, created)
    closed_rows = np.flatnonzero(~np.isnat(closed))
    c = closed[closed_rows]
    keys = list(key.iloc[closed_rows])
    later = _count_between(groups, keys, c + np.timedelta64(1, "ns"), c + window_days * DAY)
    q = df.iloc[closed_rows].reset_index(drop=True)
    out = q[["category", "area", "urban"]].copy()
    out["month"] = pd.DatetimeIndex(c).month
    ratio = (c - created[closed_rows]) / np.timedelta64(1, "h") / q.target_h.values
    out["ratio_to_target"] = ratio
    out["late"] = (ratio > 1).astype(int)
    out["consumer_prior_60d"] = _count_between(groups, keys, created[closed_rows] - 60 * DAY, created[closed_rows])
    unit_cat = list(df.unit + "|" + df.category)
    out["unit_cat_30d"] = _count_between(_group_times(unit_cat, created), list(q.unit + "|" + q.category),
                                         c - 30 * DAY, c)
    out["y"] = (later > 0).astype(int)
    out["t"] = c
    out["row"] = closed_rows
    out["mature"] = c + window_days * DAY <= extract
    out.attrs["grain"] = "same consumer reference and category" if by_consumer else "same unit and category"
    return out
