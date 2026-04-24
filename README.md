## LAFC Fan Feedback — Cleaning + Tagging Pipeline

This repository contains a small, rule-based pipeline to clean fan feedback survey data and tag each comment into business themes (no heavy NLP).

### Project structure
- `01_Data/`: **local only** raw dataset files (ignored by git)
- `02_Analysis/`:
  - `pipeline/`: cleaning + tagging code
  - `build_cleaned_dataset.py`: build the cleaned dataset (`cleaned_lafc_data.csv`)
  - `build_tagged_dataset.py`: tag feedback into themes/features/sentiment (`tagged_lafc_data.csv`)
  - `create_tag_review_sample.py`: generate a review sample CSV (`feedback_tag_review_sample.csv`)
  - `run_stages.py`, `run_stage4.py`, `run_stage5.py`: legacy wrappers (kept for compatibility)
  - `01_raw_audit.ipynb`: raw dataset inspection (Stage 1)
  - `02_tagged_review.ipynb`: tagged dataset inspection / QA (Stages 4–5)
- `03_Presentation/`, `04_Business_Plan/`, `05_Dashboard/`: project deliverables

### Setup
Create and activate a virtual environment, then install requirements:

```bash
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

### Run the pipeline
From the project root:

```bash
# Stage 2 + Stage 3: clean + spend segmentation
.\.venv\Scripts\python.exe 02_Analysis\build_cleaned_dataset.py

# Stage 4: theme tagging + features + sentiment
.\.venv\Scripts\python.exe 02_Analysis\build_tagged_dataset.py

# Stage 5: manual review sample (50 rows)
.\.venv\Scripts\python.exe 02_Analysis\create_tag_review_sample.py
```

Outputs are written to `02_Analysis/outputs/` and are **not committed** (they can be regenerated at any time).

### Notes
- If you get a Windows `PermissionError` when writing outputs, close the CSV in Excel and rerun.
- Update keyword rules in `02_Analysis/pipeline/tag_feedback.py` and rerun Stage 4/5 to refresh tags and the review sample.

