"""
Build the tagged dataset from the cleaned dataset (rule-based themes + features + sentiment).

Output:
  - 02_Analysis/outputs/tagged_lafc_data.csv

Usage (from project root):
  .\\.venv\\Scripts\\python.exe 02_Analysis\\build_tagged_dataset.py
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from run_stage4 import main  # noqa: E402


if __name__ == "__main__":
    try:
        main()
    except PermissionError as e:
        raise PermissionError(
            "Cannot write tagged output CSV. Close `02_Analysis/outputs/tagged_lafc_data.csv` (Excel/preview) and rerun."
        ) from e

