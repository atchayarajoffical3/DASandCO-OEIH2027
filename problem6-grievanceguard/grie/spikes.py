"""Unusual daily volume per area and category. A statistical alert, not a confirmed incident."""
import numpy as np
import pandas as pd
from scipy import stats


def daily_counts(df):
    d = df.assign(date=df.created_at.dt.normalize())
    t = d.pivot_table(index="date", columns=["area", "category"], values="complaint_id", aggfunc="count")
    return t.reindex(pd.date_range(d.date.min(), d.date.max())).fillna(0)


def detect(df, window=28, q=0.01, min_count=6):
    """Negative-binomial tail test against the previous `window` days, with
    Benjamini-Hochberg control across all series tested on the same day."""
    counts = daily_counts(df)
    hist = counts.shift(1).rolling(window)
    mean = hist.mean().clip(lower=0.3)
    var = np.maximum(hist.var(), mean * 1.05)
    # Network-wide load factor, so a statewide storm does not alert every series at once.
    total = counts.sum(axis=1)
    load = (total / total.shift(1).rolling(window).mean()).clip(lower=1.0, upper=2.5)
    mu = mean.mul(load, axis=0)
    size = mean ** 2 / (var - mean)
    p = pd.DataFrame(stats.nbinom.sf(counts.values - 1, size.values, (size / (size + mu)).values),
                     index=counts.index, columns=counts.columns)
    alerts = []
    for date in counts.index[window:]:
        pv = p.loc[date].dropna().sort_values()
        m = len(pv)
        passed = np.flatnonzero(pv.values <= q * np.arange(1, m + 1) / m)
        if not len(passed):
            continue
        for key in pv.index[: passed.max() + 1]:
            n = counts.at[date, key]
            if n >= min_count:
                alerts.append(dict(date=date, area=key[0], category=key[1], count=int(n),
                                   expected=round(float(mu.at[date, key]), 1), p_value=float(pv[key])))
    return pd.DataFrame(alerts, columns=["date", "area", "category", "count", "expected", "p_value"])


def naive_detect(df, window=28, min_count=6):
    counts = daily_counts(df)
    mean = counts.shift(1).rolling(window).mean()
    hit = (counts > 2 * mean) & (counts >= min_count) & mean.notna()
    s = hit.stack(["area", "category"], future_stack=True)
    return s[s].index.to_frame(index=False).set_axis(["date", "area", "category"], axis=1)


def score(alerts, truth, start):
    truth = truth[truth.date >= start]
    alerts = alerts[alerts.date >= start]
    keys = set(zip(alerts.date, alerts.area, alerts.category))
    true_keys = set(zip(truth.date, truth.area, truth.category))
    hit = len(keys & true_keys)
    weeks = max((alerts.date.max() - start).days / 7, 1) if len(alerts) else 1
    return dict(injected=len(true_keys), detected=hit, alerts=len(keys),
                recall=hit / max(len(true_keys), 1), precision=hit / max(len(keys), 1),
                unmatched_alerts_per_week=(len(keys) - hit) / weeks)
