"""Write the ranked officer queue.  python predict.py --data ... --now "2026-06-01 09:00" """
import argparse

import joblib

from grie.data import load
from grie.engine import action_queue

p = argparse.ArgumentParser()
p.add_argument("--data", required=True)
p.add_argument("--model", default="artifacts/model.joblib")
p.add_argument("--now")
p.add_argument("--out", default="reports/queue.csv")
a = p.parse_args()
df, _ = load(a.data)
q = action_queue(df, joblib.load(a.model), a.now)
q.to_csv(a.out, index=False)
print(q.head(10).to_string(index=False) if len(q) else "No open complaints at that time.")
