# Decision Support System (DSS)

Team final project for **Information System Management (`IT094IU`)** — International University, VNU-HCM (HCMIU).

## Project Overview

| Field | Details |
| :--- | :--- |
| **Course** | Information System Management (`IT094IU`) — HCMIU |
| **Business Domain** | Supplier Selection & Procurement (Retail SME) |
| **Tech Stack** | Python 3.13, SQLite, Pandas, Streamlit |

## Project Structure

```text
decision-support-system/
├── docs/                           # Project documentation and architecture specs
├── data/                           # Datasets and schema definitions
│   ├── raw/                        # Original source datasets (CSV, Excel, JSON)
│   ├── processed/                  # Cleaned and transformed datasets
│   └── schema/                     # ERD, table definitions, and data dictionary
├── src/                            # Application source code
│   ├── data_management/            # Data ingestion, validation, storage, and queries
│   ├── model_management/           # Analytical, scoring, forecasting, and what-if models
│   ├── knowledge_base/             # Business rules, thresholds, and constraints
│   └── ui/                         # User interface and interactive decision views
├── tests/                          # Unit and integration tests
├── deliverables/                   # Final submission artifacts
│   ├── report/                     # Final project report
│   ├── slides/                     # Presentation deck
│   └── demo/                       # Demo materials and sample outputs
├── .gitignore
└── README.md
```

## Setup & Usage

1. Create and activate the virtual environment, then install dependencies:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

2. Initialize and seed the local SQLite database (`data/processed/supplier_dss.db`):

```powershell
python -m src.data_management.seed_database
```

3. Run the 4-scenario CLI verification (optional):

```powershell
python -m src.ui.verify_scenarios
```

4. Launch the interactive Streamlit dashboard:

```powershell
streamlit run src/ui/app.py
```

## Deliverables

- `deliverables/report/` — Final project report
- `deliverables/slides/` — Presentation slides
- `deliverables/demo/` — Demo scripts, screenshots, or walkthrough assets

## Team

| Member | Student ID | Role |
| :--- | :--- | :--- |
| TBD | TBD | TBD |
