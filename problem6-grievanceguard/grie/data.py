"""Loading, column mapping, validation and response-target assignment."""
import json
import os
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
CONFIG = Path(os.getenv("GRIE_CONFIG", ROOT / "config"))


def load_config():
    return (json.loads((CONFIG / "schema.json").read_text()),
            json.loads((CONFIG / "sla.json").read_text()))


def load(path_or_buffer):
    """Read a CSV and return (frame, validation_report). Raises ValueError on unusable input."""
    schema, sla = load_config()
    raw = pd.read_csv(path_or_buffer, dtype=str)
    mapping = {src: name for name, src in schema["columns"].items() if src and src in raw.columns}
    df = raw[list(mapping)].rename(columns=mapping)
    missing = [c for c in schema["required"] if c not in df.columns]
    if missing:
        raise ValueError(f"Missing required fields {missing}. Edit config/schema.json to map your columns.")
    report = {"rows_read": len(df), "missing_values": {c: int(df[c].isna().sum()) for c in df.columns}}
    for c in ("created_at", "closed_at"):
        parsed = pd.to_datetime(df[c], errors="coerce", format="mixed")
        report[f"unparseable_{c}"] = int((parsed.isna() & df[c].notna()).sum())
        # An unreadable closing time must not be silently treated as "still open".
        if c == "closed_at":
            df = df[~(parsed.isna() & df[c].notna())]
            parsed = parsed.loc[df.index]
        df[c] = parsed
    before = len(df)
    df = df.dropna(subset=["complaint_id", "created_at", "category", "area"])
    report["dropped_missing_key"] = before - len(df)
    before = len(df)
    df = df.drop_duplicates("complaint_id")
    report["dropped_duplicate_id"] = before - len(df)
    bad = df.closed_at.notna() & (df.closed_at < df.created_at)
    report["dropped_closed_before_created"] = int(bad.sum())
    df = df[~bad]
    if df.empty:
        raise ValueError("No usable rows after validation.")
    for c, default in (("unit", None), ("urban_rural", "rural"), ("consumer_ref", None),
                       ("text", None), ("office", None)):
        if c not in df.columns:
            df[c] = default
    df["unit"] = df["unit"].fillna(df["area"])
    df["urban"] = df.urban_rural.fillna("rural").str.lower().str.startswith("u").astype(int)
    unknown = sorted(set(df.category) - set(sla["targets_hours"]))
    report["categories_without_target"] = unknown
    df["target_h"] = [
        sla["targets_hours"].get(c, {}).get("urban" if u else "rural", sla["default_hours"])
        for c, u in zip(df.category, df.urban)]
    df = df.sort_values("created_at", kind="stable").reset_index(drop=True)
    df["deadline"] = df.created_at + pd.to_timedelta(df.target_h, unit="h")
    # Data extract time = latest event seen. Outcomes after it are unknown (censored).
    extract = max(df.created_at.max(), df.closed_at.max() if df.closed_at.notna().any() else df.created_at.max())
    df.attrs["extract"] = extract
    words = "|".join(sla["safety_keywords"])
    df["safety"] = df.text.fillna("").str.lower().str.contains(words).astype(int)
    report.update(rows_used=len(df), open_complaints=int(df.closed_at.isna().sum()),
                  first_created=str(df.created_at.min()), extract_time=str(extract),
                  has_consumer_ref=bool(df.consumer_ref.notna().any()),
                  has_text=bool(df.text.notna().any()), has_office=bool(df.office.notna().any()))
    return df, report
