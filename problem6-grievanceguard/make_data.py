"""Write a SYNTHETIC dataset (and the injected-spike answer key) for testing."""
import argparse
from pathlib import Path

from grie.synth import generate

p = argparse.ArgumentParser()
p.add_argument("--out", default="data_synthetic")
p.add_argument("--seed", type=int, default=42)
a = p.parse_args()
out = Path(a.out)
out.mkdir(parents=True, exist_ok=True)
df, truth = generate(a.seed)
df.to_csv(out / "complaints.csv", index=False)
truth.to_csv(out / "injected_spikes.csv", index=False)
print(f"SYNTHETIC: wrote {len(df)} complaints to {out}/complaints.csv")
