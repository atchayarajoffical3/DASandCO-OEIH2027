"""SYNTHETIC complaint generator for pipeline testing and demonstration only.

Nothing produced here describes any real utility. Scores obtained on it show that the
code works; they say nothing about performance on challenge data.
"""
import numpy as np
import pandas as pd

from .data import load_config

CATS = ["FUSE_OFF", "LINE_BREAKDOWN", "DT_FAILURE", "VOLTAGE", "METER", "BILLING"]
CAT_P = [0.42, 0.22, 0.06, 0.10, 0.08, 0.12]
OFFICE = {"FUSE_OFF": "Section crew", "LINE_BREAKDOWN": "Section crew", "DT_FAILURE": "Subdivision",
          "VOLTAGE": "Subdivision", "METER": "Meter lab", "BILLING": "Billing office"}
TEXT = {"FUSE_OFF": ["fuse blown no supply", "house dark since fuse went", "spark at fuse box"],
        "LINE_BREAKDOWN": ["line down no power", "snapped conductor on road", "pole line broken"],
        "DT_FAILURE": ["transformer burnt", "transformer not working in village", "transformer oil fire"],
        "VOLTAGE": ["low voltage motor not running", "voltage fluctuation damaging fan", "dim lights"],
        "METER": ["meter display blank", "meter running fast", "meter needs testing"],
        "BILLING": ["bill amount too high", "wrong reading on bill", "payment not reflected"]}


def generate(seed=42, days=540, per_day=55, n_spikes=40):
    rng = np.random.default_rng(seed)
    _, sla = load_config()
    start = pd.Timestamp("2025-01-01")
    areas = [f"Area-{i:02d}" for i in range(1, 9)]
    area_slow = dict(zip(areas, [0.8, 0.9, 1.0, 1.0, 1.1, 1.2, 1.35, 1.5]))
    urban = dict(zip(areas, [1, 1, 1, 0, 0, 0, 0, 0]))
    spikes = [(int(rng.integers(60, days - 5)), rng.choice(areas), rng.choice(CATS[:3])) for _ in range(n_spikes)]
    rows = []
    cid = 0
    backlog = {a: 0.0 for a in areas}
    for d in range(days):
        date = start + pd.Timedelta(days=d)
        monsoon = date.month in (6, 7, 8, 9)
        storm = monsoon and rng.random() < 0.08
        base = per_day * (1.35 if monsoon else 1.0) * (1.6 if storm else 1.0)
        batch = [(rng.choice(areas), rng.choice(CATS, p=CAT_P)) for _ in range(rng.poisson(base))]
        for sd, a, c in spikes:
            if sd == d:
                batch += [(a, c)] * int(rng.integers(8, 25))
        today = {a: 0 for a in areas}
        for a, _ in batch:
            today[a] += 1
        for a in areas:
            backlog[a] = 0.55 * backlog[a] + 0.45 * today[a]
        for a, c in batch:
            hour = int(np.clip(rng.normal(14, 5), 0, 23))
            created = date + pd.Timedelta(hours=hour, minutes=int(rng.integers(60)))
            ur = "urban" if urban[a] else "rural"
            target = sla["targets_hours"][c][ur]
            load = max(backlog[a] / (per_day / 8), 0.5)
            night = 1.35 if hour >= 18 else 1.0
            median = 0.34 * target * area_slow[a] * load ** 0.75 * night * (1.25 if monsoon else 1.0)
            hours = float(median * rng.lognormal(0, 0.65))
            cid += 1
            rows.append(dict(complaint_id=f"SYN{cid:06d}", created_at=created,
                             closed_at=created + pd.Timedelta(hours=hours), category=c, area=a,
                             feeder=f"{a}-F{int(rng.integers(1, 6))}", urban_rural=ur,
                             consumer_ref=f"C{int(rng.integers(1, 400000)):06d}",
                             text=str(rng.choice(TEXT[c])), office=OFFICE[c], _slow=hours > target))
    df = pd.DataFrame(rows)
    # Follow-up complaints: more likely after late closure, in slow areas and for fault categories.
    p = 0.04 + 0.12 * df._slow + 0.06 * df.category.isin(["VOLTAGE", "DT_FAILURE", "METER"]) \
        + 0.05 * (df.area.map(area_slow) > 1.15)
    again = df[rng.random(len(df)) < p].copy()
    gap = pd.to_timedelta(rng.uniform(0.2, 12, len(again)), unit="D")
    dur = again.closed_at - again.created_at
    again["created_at"] = (again.closed_at + gap).dt.floor("min")
    again["closed_at"] = again.created_at + dur * rng.lognormal(0, 0.3, len(again))
    again["complaint_id"] = [f"SYNR{i:06d}" for i in range(len(again))]
    df = pd.concat([df, again]).drop(columns="_slow")
    end = start + pd.Timedelta(days=days)
    df = df[df.created_at < end].copy()
    df.loc[df.closed_at >= end, "closed_at"] = pd.NaT
    df["closed_at"] = df.closed_at.dt.floor("min")
    truth = pd.DataFrame([(start + pd.Timedelta(days=d), a, c) for d, a, c in spikes],
                         columns=["date", "area", "category"])
    return df.sort_values("created_at").reset_index(drop=True), truth
