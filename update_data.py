"""OPTIONAL: download the newest FRED data to replace the bundled files.

You do NOT need this to run the project. run_all.py uses the files already in data/fred/.
Run it only if you want data newer than the bundled copy (Oct 2026):

    python update_data.py

It needs an internet connection. No API key is required. If a download fails,
the old file is kept, so run_all.py still works.
"""
from io import StringIO
from pathlib import Path
import urllib.request

import pandas as pd

from src.data_loader import FRED_DIR, FRED_SERIES

URL = "https://fred.stlouisfed.org/graph/fredgraph.csv?id={sid}&cosd=2015-01-01"


def main():
    for sid in FRED_SERIES:
        try:
            with urllib.request.urlopen(URL.format(sid=sid), timeout=30) as r:
                text = r.read().decode("utf-8")
            df = pd.read_csv(StringIO(text))
            if df.shape[1] != 2 or len(df) < 24:
                raise ValueError(f"unexpected format ({df.shape})")
            df.columns = ["observation_date", sid]
            df.to_csv(FRED_DIR / f"{sid}.csv", index=False)
            print(f"updated {sid}: {len(df)} rows, last {df['observation_date'].iloc[-1]}")
        except Exception as e:  # keep the bundled file on any failure
            print(f"kept bundled {sid} (download failed: {e})")


if __name__ == "__main__":
    main()
