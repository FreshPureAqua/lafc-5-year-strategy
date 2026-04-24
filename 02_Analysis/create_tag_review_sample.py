"""
Create a manual review sample CSV for validating theme tagging.

Output:
  - 02_Analysis/outputs/feedback_tag_review_sample.csv

Usage (from project root):
  .\\.venv\\Scripts\\python.exe 02_Analysis\\create_tag_review_sample.py
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from run_stage5 import main  # noqa: E402


if __name__ == "__main__":
    main()

