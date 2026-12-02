# Decision Support System (DSS)

Team final project for **Information System Management (`IT094IU`)** — International University, VNU-HCM (HCMIU).

## Project Overview

| Field | Details |
| :--- | :--- |
| **Course** | Information System Management (`IT094IU`) — HCMIU |
| **Business Domain** | Supplier Selection & Procurement (Retail SME) |
| **Tech Stack** | Python 3.13, SQLite, Pandas, Streamlit, Altair |

## Key Capabilities

- **4-Subsystem DSS Architecture:** Separates relational storage (`data_management`), quantitative scoring (`model_management`), non-compensatory screening rules (`knowledge_base`), and interactive visualization (`ui`).
- **Weighted Sum Model (WSM) & What-If Analysis:** Evaluates supplier quotes across Cost, Lead Time, Quality, and Reliability with bulk-discount thresholds, 4 presets (`Balanced`, `Cost-Focused`, `Urgent Restock`, `Quality-First`), and auto-normalizing sliders.
- **4 `IF–THEN` Screening Rules & Auto-Explanations:** Flags `Poor Quality Risk`, `Late Delivery Risk` (with a `Strict Deadline` toggle), `Over Budget` (with automatic best in-budget fallback), and `Low Reliability Risk`, then generates plain-language explanations for every ranking.

## Documentation

Read in this order to understand the codebase quickly:

| Document | Description |
| :--- | :--- |
| [System Architecture](docs/architecture.md) | 4-component DSS mapping, Mermaid data flow diagram, and module-by-module `src/` guide |
| [Decision Model & Rules](docs/decision-model.md) | Step-by-step cost, Min–Max normalization, WSM formulas, `IF–THEN` rules, and 4 demo scenarios |
| [ERD & Data Dictionary](data/schema/erd.md) | SQLite 4-table schema (`products`, `suppliers`, `supplier_products`, `delivery_history`) and column rules |

## Project Structure

```text
decision-support-system/
├── docs/                           # Team documentation (architecture & decision model)
│   ├── architecture.md             # 4-subsystem DSS overview, data flow, and src/ guide
│   └── decision-model.md           # Scoring formulas, IF-THEN screening rules, and scenarios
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
