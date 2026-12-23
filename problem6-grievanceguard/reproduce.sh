#!/usr/bin/env bash
# Synthetic end-to-end run.  For challenge data:  ./reproduce.sh /path/outside/repo/complaints.csv
set -euo pipefail
cd "$(dirname "$0")"
if [ $# -eq 0 ]; then
  python make_data.py
  python train.py --data data_synthetic/complaints.csv
  python evaluate.py --data data_synthetic/complaints.csv --truth data_synthetic/injected_spikes.csv --synthetic
  python predict.py --data data_synthetic/complaints.csv
else
  python train.py --data "$1"
  python evaluate.py --data "$1"
  python predict.py --data "$1"
fi
