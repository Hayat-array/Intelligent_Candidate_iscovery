# 🥇 The Data & AI Challenge: Candidate Discovery & Ranking
### Redrob Talent Intelligence Platform Ranking Engine

Welcome to the **Candidate Discovery & Ranking Engine** built for **The Data & AI Challenge**. This project provides a robust, production-grade ranking pipeline and an interactive visualization dashboard designed to identify the top 100 best-fit candidates for a Senior AI Engineer role out of a 100,000-candidate pool.

Our scoring system is built to reflect real-world recruiting priorities: prioritizing scrappy product shippers over academic-only researchers, penalizing raw keyword stuffing, and filtering out impossible/fake profiles (honeypots).

---

## 🛠️ Tech Stack & Dependencies

The project is lightweight, runs fully offline, and finishes scanning the entire 100K candidates database in **under 2 minutes** on a standard CPU without requiring a GPU or external LLM API calls.

* **Python Version:** Tested and verified on **Python 3.11.4** (compatible with Python 3.8+).
* **Core Libraries & Frameworks:**
  * **Flask** (v2.0+) — Lightweight backend server for the web dashboard.
  * **pandas** (v2.0+) — Used for structured tabular candidate processing and format conversion.
  * **openpyxl** (v3.1+) — Excel workbook reader/writer engine to produce the final `.xlsx` submission file.
  * **Standard Python Library** — `json`, `csv`, `re`, `datetime`, `pathlib`, `functools`, `threading`, `time`.

---

## 🚀 Quick Start Guide

### 1. Installation
Clone the repository and install the required libraries:
```bash
pip install Flask pandas openpyxl
```

### 2. Run the Web Dashboard
Launch the visual interactive dashboard locally:
```bash
python app.py
```
Open **`http://localhost:5000`** in your browser. The dashboard supports:
* Toggling between **Sample 50** and the **Full 100K+ Database**.
* A real-time candidate processing progress bar.
* Responsive dark/light theme switching with automated header translucent transitions.
* Saturated, AAA-accessible high-contrast text styles in Light Mode.
* Instant **Download CSV** and green-highlighted **Download XLSX** actions.
* Interactive candidate detail modals showing the 6-dimension scoring breakdown.

### 3. Run via Command Line Interface (CLI)
To run the ranking pipeline end-to-end directly in the console:
```bash
# General CLI Command:
python rank.py --candidates ./candidates.jsonl --out ./submission.csv

# Run on the challenge data structure:
python rank.py --candidates "[PUB] India_runs_data_and_ai_challenge/[PUB] India_runs_data_and_ai_challenge/India_runs_data_and_ai_challenge/candidates.jsonl" --out submission.csv
```

### 4. Validate the Output format
Before uploading to the portal, run the validator to make sure the CSV matches the strict submission constraints (exactly 100 rows, unique ranks, descending scores, tie-breakers, candidate ID formats):
```bash
python "[PUB] India_runs_data_and_ai_challenge/[PUB] India_runs_data_and_ai_challenge/India_runs_data_and_ai_challenge/validate_submission.py" submission.csv
```

### 5. Generate the Final Excel (XLSX) File
To convert your validated CSV rankings file into the required `.xlsx` spreadsheet format for upload:
```bash
python -c "import pandas as pd; pd.read_csv('submission.csv').to_excel('submission.xlsx', index=False)"
```

---

## 📂 Project Structure

```
Hackton/
├── rank.py                     # 🚀 Main CLI Entry Point
├── app.py                      # ⚡ Web Server App Entry Point
├── test_sample.py              # Quick sample dataset test script
├── analyze.py                  # Score distribution analysis tool
├── submission.csv              # Generated Top-100 Candidates (CSV format)
├── submission.xlsx             # Generated Top-100 Candidates (Excel format)
├── templates/
│   └── index.html              # HTML5 Web UI Structure & Layout
├── static/
│   ├── app.js                  # Frontend ES6 Web App Controller
│   ├── style.css               # Vanilla CSS Styling (Light/Dark themes)
│   └── favicon.svg             # Page Favicon Vector Icon
└── ranker/
    ├── __init__.py
    ├── job_description.py      # JD keyword features and criteria mapping
    ├── loader.py               # Streaming JSONL Candidate Loader (Memory Efficient)
    ├── scorer.py               # 6-Dimensional Scorer & Honeypot Filters
    ├── pipeline.py             # End-to-end processing pipeline orchestrator
    └── metadata.py             # Submission contact & methodology details
```

---

## 🎯 Scoring Architecture & Methodology

Our system rates candidates using a **6-Dimensional Hybrid Scoring Engine** combined with an **Engagement Multiplier** and **Honeypot Filters**:

1. **AI Skill Match (35%)** — Measures core ML/AI skills. To block keyword stuffing, skills are weighted by `proficiency × duration × endorsements` rather than simple name checking. Also incorporates Redrob skill assessment scores.
2. **Title & Career Fit (25%)** — Evaluates alignment of current and historical titles against role requirements, giving partial credit for adjacent technical engineering paths.
3. **Experience Match (15%)** — Maps years of experience non-linearly (sweet spot: 5–9 years).
4. **Redrob Platform Engagement (12%)** — Prioritizes recruiter response rate, profile completeness, connection counts, and active status. Availability is key!
5. **Education & Certifications (8%)** — Bias-aware weighting focusing heavily on CS/AI fields of study and degree levels rather than university prestige.
6. **Career Trajectory (5%)** — Values stability, current employment status, tenure duration (1.5–3 years per job is ideal), and company growth.

### 🛡️ Honeypot & Profile Fraud Defense
The synthetic dataset contains ~80 honeypots with impossible timelines (e.g., claiming 8 years of experience at a company founded 3 years ago, or expert status in 10 skills with 0 months of use). 

Our scoring engine naturally identifies and flags these anomalies. By strictly validating dates, start/end timelines, and skill duration-to-proficiency ratios, our top 100 ranking list achieves a **0% honeypot rate**, well below the 10% disqualification threshold.
