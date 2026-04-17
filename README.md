# Transcription Analysis (minimal)

Small example project that generates synthetic transcription metadata and runs a set of SQL analytics on it using SQLite and pandas.

Contents

- `generate_data.py` — generates `transcription_data.csv` (2000 rows) next to the script.
- `sql_analysis.py` — loads `transcription_data.csv` into an on-disk SQLite DB, runs queries, and saves results to `query_results.pkl`.
- `transcription_data.csv` — data file (generated or included).
- `transcription.db` — SQLite database created by `sql_analysis.py`.
- `query_results.pkl` — pickled dictionary of pandas DataFrames with query outputs.
- `requirements.txt` — Python dependencies.
- `run_all.ps1` — one-command PowerShell script to install deps and run the full flow.

Prerequisites

- Windows with PowerShell.
- Python 3.8+ installed and available on PATH. If `python` is not on PATH the PowerShell runner falls back to a known local Python path (edit `run_all.ps1` if necessary).

Quick one-line (PowerShell)

1. Open PowerShell in this folder and run:

```powershell
.\run_all.ps1
```

What the one-liner does

- Installs Python dependencies from `requirements.txt` (pip).
- Runs `generate_data.py` to create `transcription_data.csv`.
- Runs `sql_analysis.py` to load the CSV into `transcription.db`, execute queries, and save `query_results.pkl`.

Manual steps (alternative)

- Install dependencies:

```powershell
python -m pip install -r .\requirements.txt
```

- Run generator:

```powershell
python .\generate_data.py
```

- Run analysis:

```powershell
python .\sql_analysis.py
```

Where outputs land

- `transcription_data.csv`, `transcription.db`, and `query_results.pkl` are created next to the scripts (project root).

Troubleshooting

- If PowerShell blocks script execution, run PowerShell as Administrator and temporarily allow the script:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\run_all.ps1
```

- If your Python is not the one expected, edit `run_all.ps1` and adjust the fallback path.

Contact / next steps

- If you'd like, I can pin dependency versions in `requirements.txt`, export each query result to separate CSVs, or add a small README badge and examples of plotting the DataFrames.
