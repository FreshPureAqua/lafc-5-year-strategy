"""
LEGACY WRAPPER (kept for compatibility).

Prefer running:
  `02_Analysis/build_tagged_dataset.py`

Stage 4 runner: tag cleaned feedback into business categories.

Usage (from project root):
  .\\.venv\\Scripts\\python.exe 02_Analysis\\run_stage4.py
"""

from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from pipeline.paths import OUTPUT_CLEANED_LAFC_DATA_CSV, OUTPUT_TAGGED_LAFC_DATA_CSV  # noqa: E402
from pipeline.tag_feedback import print_tag_summary, tag_feedback_dataframe  # noqa: E402


def main() -> None:
    cleaned = pd.read_csv(OUTPUT_CLEANED_LAFC_DATA_CSV, parse_dates=["survey_date", "response_date"])
    tagged = tag_feedback_dataframe(cleaned)
    tagged.to_csv(OUTPUT_TAGGED_LAFC_DATA_CSV, index=False)

    print(f"Input: {OUTPUT_CLEANED_LAFC_DATA_CSV}")
    print(f"Output: {OUTPUT_TAGGED_LAFC_DATA_CSV}")
    print(f"Rows: {len(tagged)}  Cols: {len(tagged.columns)}")
    print()
    print_tag_summary(tagged)

    print("\nRandom sample (25):")
    sample = tagged[["feedback", "matched_categories"]].sample(25, random_state=42)
    print(sample.to_string(index=False))


if __name__ == "__main__":
    main()

