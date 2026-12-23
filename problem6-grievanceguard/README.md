# GrievanceGuard AI

Predictive consumer grievance intelligence for electricity distribution (Problem 6, Team DAS & CO).

**Status:** working prototype, evaluated on synthetic data only. Not yet run on challenge data.

## Install
    python -m venv .venv && source .venv/bin/activate      # Windows: .venv\Scripts\activate
    pip install -r requirements.txt

## Run on synthetic data
    ./reproduce.sh
On Windows without bash, run in order:

    python make_data.py
    python train.py --data data_synthetic/complaints.csv
    python evaluate.py --data data_synthetic/complaints.csv --truth data_synthetic/injected_spikes.csv --synthetic
    python predict.py --data data_synthetic/complaints.csv

## Open the application
    python manage.py add-user officer1 officer
    python manage.py add-user manager1 manager
    streamlit run app.py

## Run on the challenge dataset (on your own computer)
1. Keep the CSV **outside** this folder. Do not upload it to any AI service or repository.
2. Edit `config/schema.json` so the right-hand names match the official columns.
3. Edit `config/sla.json`: category codes must match the data; check every time limit.
4. `./reproduce.sh /path/complaints.csv`
5. `python docs/build_note.py` and `bash docs/build_deck.sh` (needs Node with pptxgenjs, LibreOffice and `SKILL` for the theme helper), or copy the new numbers from `reports/evaluation_report.md` into slide 8 and note page 2 by hand.
6. **Rewrite the written conclusions.** Slide 8 text about lift and the Stage 1 target, and note pages 2 and 4 wording, describe the synthetic run.
7. Set the app's data path: `export GRIE_DATA=/path/complaints.csv`.

If the file has no `closed_at`-style field, lateness cannot be learned. A status column alone needs a closing timestamp.

## Test
    python -m pytest -q tests

## Layout
`grie/` pipeline · `app.py` console (12 modules) · `train.py`, `evaluate.py`, `predict.py` · `business.py` financial assumptions · `tests/` · `docs/` deck, note and demo builders.

## Cautions
Local prototype: no TLS or single sign-on. Model files are Python pickles; load only your own. Keep the GitHub repository private.
