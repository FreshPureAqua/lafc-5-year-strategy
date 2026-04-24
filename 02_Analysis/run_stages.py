"""
LEGACY WRAPPER (kept for compatibility).

Prefer running:
  `02_Analysis/build_cleaned_dataset.py`

This script builds the single cleaned dataset (writes `outputs/cleaned_lafc_data.csv`).

Usage from project root:
  .\\.venv\\Scripts\\python.exe 02_Analysis\\run_stages.py
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from pipeline.clean_dataset import run  # noqa: E402


if __name__ == "__main__":
    run()
