"""Train and save models.  python train.py --data path/to/complaints.csv"""
import argparse
from pathlib import Path

import joblib

from grie.data import load
from grie.engine import train_bundle
from grie.text import train_text

p = argparse.ArgumentParser()
p.add_argument("--data", required=True)
p.add_argument("--model", default="artifacts/model.joblib")
a = p.parse_args()
df, report = load(a.data)
bundle = train_bundle(df)
bundle["text"] = train_text(df, bundle["val_start"], bundle["test_start"])
bundle["validation_report"] = report
Path(a.model).parent.mkdir(parents=True, exist_ok=True)
joblib.dump(bundle, a.model)
print("Delay model:", bundle["delay"].chosen, bundle["delay"].val_scores)
if bundle["recur"]:
    print("Recurrence model:", bundle["recur"].chosen, bundle["recur"].val_scores)
print("Sizes:", bundle["sizes"], "\nSaved", a.model)
