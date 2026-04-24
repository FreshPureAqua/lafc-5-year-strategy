"""Central paths for the LAFC analysis pipeline."""

from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = PROJECT_ROOT / "01_Data"
OUTPUT_DIR = PROJECT_ROOT / "02_Analysis" / "outputs"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

# --- Input: assignment raw survey (only source the cleaner reads) ---
ANALYST_PROJECT_DATASET_XLSX = DATA_DIR / "analyst_project_dataset.xlsx"
ANALYST_PROJECT_DATASET_CSV = DATA_DIR / "analyst_project_dataset.csv"

# --- Output: cleaned rows (CSV for Tableau / BI; pipeline never reads this as input) ---
OUTPUT_CLEANED_LAFC_DATA_CSV = OUTPUT_DIR / "cleaned_lafc_data.csv"

# --- Output: tagged rows (Stage 4) ---
OUTPUT_TAGGED_LAFC_DATA_CSV = OUTPUT_DIR / "tagged_lafc_data.csv"

# --- Output: manual review sample (Stage 5) ---
OUTPUT_FEEDBACK_TAG_REVIEW_SAMPLE_CSV = OUTPUT_DIR / "feedback_tag_review_sample.csv"


def resolve_analyst_project_dataset_path() -> Path:
    """Pick analyst_project_dataset under 01_Data/: CSV first if present, else Excel.

    CSV is plain text (easy to diff); Excel matches the usual assignment attachment.
    If you only keep one file, that one is used.
    """
    if ANALYST_PROJECT_DATASET_CSV.is_file():
        return ANALYST_PROJECT_DATASET_CSV
    if ANALYST_PROJECT_DATASET_XLSX.is_file():
        return ANALYST_PROJECT_DATASET_XLSX
    raise FileNotFoundError(
        f"Neither {ANALYST_PROJECT_DATASET_XLSX} nor {ANALYST_PROJECT_DATASET_CSV} exists. "
        "Add analyst_project_dataset under 01_Data/."
    )
