"""Load and clean the bundled data files into analysis-ready tables."""
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
FRED_DIR = DATA / "fred"
OTHER_DIR = DATA / "other"

# FRED series used in the project and what they mean (see data/data_dictionary.md)
FRED_SERIES = {
    "TLMFGCON": "constr_mfg_nsa",       # Manufacturing construction spending, $M per month, not seasonally adjusted
    "TLMFGCONS": "constr_mfg_saar",     # Manufacturing construction spending, $M, seasonally adjusted annual rate
    "TLNRESCONS": "constr_nonres_saar",  # All nonresidential construction, $M, seasonally adjusted annual rate
    "IPG3344S": "ip_semis",             # Industrial production index, semiconductors & components (2022=100)
    "CES3133440001": "jobs_semis",      # Employees, semiconductor & electronic components, thousands
    "GS10": "treasury_10y",             # 10-year Treasury yield, percent
}


def _read_fred_csv(path: Path) -> pd.Series:
    """Read a FRED CSV. Works with both the 'observation_date' and older 'DATE' headers."""
    df = pd.read_csv(path)
    date_col = df.columns[0]
    value_col = df.columns[1]
    df[date_col] = pd.to_datetime(df[date_col])
    # FRED marks missing values with "." -> coerce to NaN
    df[value_col] = pd.to_numeric(df[value_col], errors="coerce")
    return df.set_index(date_col)[value_col]


def load_monthly() -> pd.DataFrame:
    """Return one monthly table with every FRED series as a column."""
    cols = {}
    for series_id, name in FRED_SERIES.items():
        path = FRED_DIR / f"{series_id}.csv"
        if not path.exists():
            raise FileNotFoundError(
                f"Missing data file: {path}. Make sure the data/ folder sits next to run_all.py."
            )
        cols[name] = _read_fred_csv(path)
    df = pd.DataFrame(cols).sort_index()
    df.index.name = "date"
    df = df[df.index >= "2015-01-01"]
    # Nonresidential construction excluding manufacturing: a control that does not contain the outcome
    df["constr_nonres_ex_mfg_saar"] = df["constr_nonres_saar"] - df["constr_mfg_saar"]
    return df


def load_other() -> dict:
    """Return the small hand-built tables (each row cites its source)."""
    return {
        "us_share": pd.read_csv(OTHER_DIR / "us_capacity_share.csv"),
        "regional": pd.read_csv(OTHER_DIR / "regional_capacity_semi.csv"),
        "projects": pd.read_csv(OTHER_DIR / "us_fab_projects_crs.csv"),
        "policy": pd.read_csv(OTHER_DIR / "policy_events.csv", parse_dates=["date"]),
        "news": pd.read_csv(OTHER_DIR / "fab_news_sample.csv", parse_dates=["date"]),
    }


def validate(df: pd.DataFrame) -> list:
    """Basic data checks. Returns a list of human-readable messages."""
    msgs = []
    for col in df.columns:
        s = df[col].dropna()
        msgs.append(f"{col}: {len(s)} months, {s.index.min():%Y-%m} to {s.index.max():%Y-%m}")
        if (s <= 0).any() and col != "treasury_10y":
            msgs.append(f"  WARNING: {col} has zero or negative values")
    gaps = df.index.to_series().diff().dt.days.gt(31).sum()
    msgs.append(f"Gaps in monthly dates: {gaps}")
    return msgs
