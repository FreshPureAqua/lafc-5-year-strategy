"""
LEGACY WRAPPER (kept for compatibility).

Prefer running:
  `02_Analysis/create_tag_review_sample.py`

Stage 5 runner: create a manual validation sample for feedback tagging.

Output:
  - 02_Analysis/outputs/feedback_tag_review_sample.csv

Usage (from project root):
  .\\.venv\\Scripts\\python.exe 02_Analysis\\run_stage5.py
"""

from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from pipeline.paths import (  # noqa: E402
    OUTPUT_FEEDBACK_TAG_REVIEW_SAMPLE_CSV,
    OUTPUT_TAGGED_LAFC_DATA_CSV,
)


def main(sample_n: int = 50, random_state: int = 42) -> None:
    tagged = pd.read_csv(OUTPUT_TAGGED_LAFC_DATA_CSV, parse_dates=["survey_date", "response_date"])

    tag_cols = [c for c in tagged.columns if c.startswith("tag__")]
    feature_cols = [c for c in tagged.columns if c.startswith("feature__")]

    base_cols = [
        "survey_date",
        "response_date",
        "total_spend",
        "spend_segment",
        "seating_location",
        "lafc_member",
        "feedback",
        "matched_categories",
    ]
    cols = [c for c in base_cols if c in tagged.columns] + feature_cols + tag_cols

    sample_n = min(sample_n, len(tagged))
    sample = tagged[cols].sample(sample_n, random_state=random_state).reset_index(drop=True)

    try:
        sample.to_csv(OUTPUT_FEEDBACK_TAG_REVIEW_SAMPLE_CSV, index=False)
    except PermissionError:
        tmp = OUTPUT_FEEDBACK_TAG_REVIEW_SAMPLE_CSV.with_name(
            OUTPUT_FEEDBACK_TAG_REVIEW_SAMPLE_CSV.stem + "_tmp.csv"
        )
        sample.to_csv(tmp, index=False)
        print(f"WARNING: Could not overwrite (file open). Wrote: {tmp}")
        return

    print(f"Input: {OUTPUT_TAGGED_LAFC_DATA_CSV}")
    print(f"Output: {OUTPUT_FEEDBACK_TAG_REVIEW_SAMPLE_CSV}")
    print(f"Sample rows: {len(sample)} (random_state={random_state})")
    print("\nPreview:")
    print(sample[["feedback", "matched_categories"]].head(10).to_string(index=False))


if __name__ == "__main__":
    main()

