"""
LAFC survey cleaning — pandas normalization + rule-based filters (no ML).

Stages implemented here (per project brief):
  - Stage 1: Load & audit raw data shape/quality
  - Stage 2: Clean core fields and write `02_Analysis/outputs/cleaned_lafc_data.csv`

Notes:
  - The pipeline reads the assignment raw survey (`01_Data/analyst_project_dataset.*`).
  - The pipeline writes a single cleaned CSV output and never reads it back as input.
"""

from __future__ import annotations

import re
import unicodedata
from pathlib import Path

import pandas as pd

from .paths import OUTPUT_CLEANED_LAFC_DATA_CSV, resolve_analyst_project_dataset_path

REQUIRED_COLUMNS = {
    "survey_date",
    "response_date",
    "total_spend",
    "seating_location",
    "lafc_member",
    "feedback",
}

# Whole-row matches only; normalize_feedback_key() lowercases + NFKC + trims ends before lookup.
PLACEHOLDER_FEEDBACK = frozenset(
    (
        "", "n", "no", "nope", "nah", "none", "n/a", "na", r"n\a", "nil", "null", "nothing", "nada",
        "zero", "zip", "nan", "-", "--", "---", ".", "..", "...", "n.a", "n.a.", "na.", "no.", "none.",
        "nope.", "not applicable", "not app", "idk", "dunno", "same", "same.", ".)", ":)", ":(", "lol",
        "fine", "naur", "no thank you", "no thanks", "o", "nope :)" 
    )
)

def to_snake_case(name: str) -> str:
    """Convert a column/header string into snake_case."""
    name = str(name).strip()
    name = re.sub(r"[^\w]+", "_", name, flags=re.UNICODE)
    name = re.sub(r"([a-z0-9])([A-Z])", r"\1_\2", name)
    name = name.strip("_").lower()
    return name

def load_raw_survey(path: Path | str | None = None) -> pd.DataFrame:
    """Load the raw survey file (CSV/XLSX) and standardize headers to snake_case.

    Returns the raw dataframe (no cleaning besides consistent column names).
    """
    path = Path(path) if path is not None else resolve_analyst_project_dataset_path()
    if path.suffix.lower() in (".xlsx", ".xlsm", ".xls"):
        try:
            df = pd.read_excel(path, sheet_name="data", engine="openpyxl")
        except ValueError:
            df = pd.read_excel(path, sheet_name=0, engine="openpyxl")
    else:
        df = pd.read_csv(path)

    df = df.copy()
    df.columns = [to_snake_case(c) for c in df.columns]
    missing = REQUIRED_COLUMNS - set(df.columns)
    if missing:
        raise ValueError(f"Missing required columns: {sorted(missing)}; columns present: {sorted(df.columns)}")
    return df


def fix_common_text_encoding(s: pd.Series) -> pd.Series:
    """Fix common mojibake/encoding artifacts in text fields."""
    out = s.astype(str)
    for bad, good in (
        ("Ã¢â‚¬Â¦Ã¢â‚¬Â¦", "……"),
        ("Ã¢â‚¬Â¦", "…"),
        ("â€™", "'"),
        ("â€œ", '"'),
        ("â€", '"'),
        ("â€˜", "'"),
        ("â€”", "-"),
        ("â€“", "-"),
    ):
        out = out.str.replace(bad, good, regex=False)
    return out


def normalize_feedback_key(text: str) -> str:
    """Normalize feedback for comparisons (lowercase, unicode normalize, trim punctuation)."""
    t = unicodedata.normalize("NFKC", text)
    t = " ".join(t.strip().split())
    return t.lower().strip('.,!?;:\'"''""()[]')


def is_non_informative_feedback(text) -> bool:
    """Return True if feedback is empty/placeholder/emoji-only, so it should be dropped."""
    if text is None or pd.isna(text):
        return True
    raw = str(text).strip()
    if not raw:
        return True

    key = normalize_feedback_key(raw)
    if key in PLACEHOLDER_FEEDBACK:
        return True

    compact = re.sub(r"[\s/\-]+", "", key)
    if compact in {"na", "n"} and len(raw) <= 6:
        return True

    if not re.search(r"[a-zA-Z0-9]", raw):
        # emoji-only / punctuation-only / symbols-only
        return True

    return False


def clean_lafc_member(series: pd.Series) -> pd.Series:
    """Standardize `lafc_member` into `yes` / `no` / `unknown`."""
    def norm(x) -> str:
        if pd.isna(x) or str(x).strip() == "":
            return "unknown"
        v = str(x).strip().lower()
        if v in {"yes", "y", "true", "t", "1"}:
            return "yes"
        if v in {"no", "n", "false", "f", "0"}:
            return "no"
        return "unknown"

    return series.map(norm).astype("string")


def clean_seating_location(series: pd.Series) -> pd.Series:
    """Standardize `seating_location` into a small set of consistent categories."""
    def norm(x) -> str:
        if pd.isna(x) or str(x).strip() == "":
            return "unknown"
        v = str(x).strip().lower()
        v = re.sub(r"\s+", " ", v)

        # Standardize to: general / floor/pit / supporters / premium / unknown
        if "general" in v:
            return "general"
        if "floor" in v or "pit" in v:
            return "floor/pit"
        if "support" in v:
            return "supporters"
        if "premium" in v or "vip" in v:
            return "premium"
        return "unknown"

    return series.map(norm).astype("string")


def clean_feedback(series: pd.Series) -> pd.Series:
    """Clean feedback text (fix encoding artifacts, lowercase, normalize whitespace)."""
    fb = series.fillna("").astype(str)
    fb = fix_common_text_encoding(fb)
    fb = fb.map(lambda x: unicodedata.normalize("NFKC", x))
    fb = fb.str.replace("\u00a0", " ", regex=False)  # nbsp
    fb = fb.str.strip()
    fb = fb.str.lower()
    fb = fb.str.replace(r"\s+", " ", regex=True)
    return fb.astype("string")


def create_spend_segment(total_spend: pd.Series) -> pd.Series:
    """Stage 3: segment spend into low/medium/high using spend tertiles.

    - Uses `qcut` on non-missing spend to create 3 roughly-equal sized buckets.
    - Missing spend is labeled `unknown`.
    - If the distribution doesn't support 3 quantile bins, falls back to 33%/67% quantiles.
    """
    s = pd.to_numeric(total_spend, errors="coerce")
    out = pd.Series("unknown", index=s.index, dtype="string")
    mask = s.notna()
    if not mask.any():
        return out

    try:
        out.loc[mask] = pd.qcut(
            s.loc[mask],
            q=3,
            labels=["low", "medium", "high"],
            duplicates="drop",
        ).astype("string")
        # If duplicates were dropped, qcut may produce NaN labels; fill using fallback.
        if out.loc[mask].isna().any():
            raise ValueError("qcut produced NaN labels")
        return out
    except Exception:
        q33, q67 = s.loc[mask].quantile([0.33, 0.67]).tolist()
        out.loc[mask & (s <= q33)] = "low"
        out.loc[mask & (s > q33) & (s <= q67)] = "medium"
        out.loc[mask & (s > q67)] = "high"
        return out


def build_clean_dataset(df: pd.DataFrame) -> pd.DataFrame:
    """Stage 2 (+ Stage 3): return a cleaned, analysis-ready dataframe.

    What this does:
    - Standardizes column names to snake_case.
    - Parses `survey_date` and `response_date` as datetimes and removes the time-of-day.
    - Parses `total_spend` as numeric (missing stays NaN).
    - Standardizes `lafc_member` to `yes` / `no` / `unknown`.
    - Standardizes `seating_location` to `general` / `floor/pit` / `supporters` / `premium` / `unknown`.
    - Cleans `feedback` text (fix encoding artifacts, lowercase, normalize whitespace).
    - Drops rows with empty / placeholder / non-informative feedback.
    - Adds `spend_segment` (low/medium/high/unknown) for quick segmentation.

    Output columns:
    `survey_date`, `response_date`, `total_spend`, `spend_segment`, `seating_location`, `lafc_member`, `feedback`
    """
    out = df.copy()

    # Standardize column names (Stage 2 requirement)
    out.columns = [to_snake_case(c) for c in out.columns]

    # Parse datetimes; then drop time component (Stage 2 requirement)
    out["survey_date"] = pd.to_datetime(out["survey_date"], errors="coerce").dt.floor("D")
    out["response_date"] = pd.to_datetime(out["response_date"], errors="coerce").dt.floor("D")

    # Prices/spend as numeric; missing stays NaN
    out["total_spend"] = pd.to_numeric(out["total_spend"], errors="coerce")
    out["spend_segment"] = create_spend_segment(out["total_spend"])

    # Member + seating standardization
    out["lafc_member"] = clean_lafc_member(out["lafc_member"])
    out["seating_location"] = clean_seating_location(out["seating_location"])

    # Feedback cleanup
    out["feedback"] = clean_feedback(out["feedback"])

    # Drop unusable feedback rows (Stage 2 requirement)
    out = out.loc[~out["feedback"].map(is_non_informative_feedback)].reset_index(drop=True)

    # Keep only requested Stage 2 columns
    keep = [
        "survey_date",
        "response_date",
        "total_spend",
        "spend_segment",
        "seating_location",
        "lafc_member",
        "feedback",
    ]
    out = out[keep].copy()
    return out


def run(
    raw_path: Path | str | None = None,
    out_path: Path | str | None = None,
    print_summary: bool = True,
) -> pd.DataFrame:
    """Run Stage 2 (cleaning) and write the cleaned CSV."""
    src = Path(raw_path) if raw_path is not None else resolve_analyst_project_dataset_path()
    dst = Path(out_path) if out_path is not None else OUTPUT_CLEANED_LAFC_DATA_CSV

    raw = load_raw_survey(src)
    cleaned = build_clean_dataset(raw)

    try:
        cleaned.to_csv(dst, index=False)
    except PermissionError as e:
        raise PermissionError(
            f"Cannot write {dst} — close the file in Excel or another app, then run again."
        ) from e

    if print_summary:
        print(f"Input: {src}")
        print(f"Raw rows: {len(raw)}  ->  Cleaned rows: {len(cleaned)}  (removed {len(raw) - len(cleaned)})")
        print(f"Output: {dst}")
        print("\nHead:")
        print(cleaned.head(3).to_string())

    return cleaned


if __name__ == "__main__":
    run()
