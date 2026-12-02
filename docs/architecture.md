# System Architecture

Architecture overview for the **Supplier Selection Decision Support System (DSS)** (`IT094IU` — Information System Management, HCMIU).

## 1. Why This Is a Semi-Structured DSS

Selecting a supplier for a retail restock order involves conflicting business criteria (unit price vs. delivery lead time vs. defect rate vs. historical reliability) and qualitative judgment (geographic dispatch hub and net payment terms). Unlike a standard CRUD inventory tool or a static BI dashboard, this system combines:

- **Quantitative Multi-Criteria Scoring (WSM / SAW)** with interactive **What-If** parameter sensitivity.
- **Non-Compensatory `IF–THEN` Screening Rules** that prevent an artificially low price from hiding unacceptable defect rates, missed deadlines, budget overruns, or low reliability.
- **Human-in-the-Loop Context** exposing qualitative supplier attributes (`region`, `payment_terms_days`) alongside plain-language explanations.

## 2. Classic 4-Component DSS Mapping

| DSS Subsystem | Folder | DSS Type | Responsibility |
| :--- | :--- | :--- | :--- |
| **Data Management** | `src/data_management/` | **Type 2 — Relational DB** | SQLite schema initialization, CSV validation and seeding, and 4-table `INNER JOIN` candidate retrieval |
| **Model Management** | `src/model_management/` | **Type 1 — Spreadsheet / What-If** | Bulk-discounted total order cost, Min–Max normalization (`0–100`), weight auto-normalization, WSM scoring, and What-If pipeline |
| **Knowledge Base** | `src/knowledge_base/` | **Type 3 — Light Expert System** | Non-compensatory `IF–THEN` compliance screening, status precedence resolution, in-budget fallback lookup, and plain-language explanations |
| **User Interface (Dialog)** | `src/ui/` | **Dialog Layer** | Interactive Streamlit dashboard, Altair trade-off charts, CLI summary runner, and 4-scenario verification script |

## 3. System Data Flow

```mermaid
flowchart LR
    RawCSV["Raw Datasets (data/raw/*.csv)"] --> Seeder["Validator & Seeder (src/data_management/)"]
    Seeder --> SQLiteDB["SQLite Database (data/processed/supplier_dss.db)"]
    SQLiteDB --> Repo["4-Table JOIN Repository (src/data_management/repository.py)"]
    Repo --> ModelMgmt["Model Management: WSM & What-If (src/model_management/)"]
    ModelMgmt --> Knowledge["Knowledge Base: IF-THEN Rules & Explainer (src/knowledge_base/)"]
    UI["Streamlit UI / Dialog (src/ui/app.py)"] -- "What-If Parameters (Weights, Qty, Budget, Max Days, Strict Deadline)" --> ModelMgmt
    ModelMgmt -- "Scored, Screened & Explained Result" --> UI
```

## 4. Source Module Guide (`src/`)

Each subsystem boundary is kept decoupled so storage, quantitative scoring, screening rules, or the frontend can evolve independently:

### `src/data_management/`
- `database.py`: Opens SQLite connections with `PRAGMA foreign_keys = ON` and executes [data/schema/schema.sql](../data/schema/schema.sql).
- `validator.py`: Validates CSV schemas, non-empty strings, integer/float types, primary-key uniqueness, foreign-key integrity, and numeric domain ranges before seeding.
- `seed_database.py`: Reads `data/raw/*.csv`, runs validation, initializes the database, and bulk-inserts all rows in a single transaction.
- `repository.py`: Exposes `list_products()` and `get_supplier_candidates(product_id)` via a parameterized 4-table `INNER JOIN`.

### `src/model_management/`
- `presets.py`: Defines the 4 scenario weight presets (`Balanced`, `Cost-Focused`, `Urgent Restock`, `Quality-First`) and `normalize_weights()` (including all-zero fallback to equal `25%` weights).
- `wsm_scorer.py`: Computes bulk discounts, `total_cost`, composite `raw_reliability`, `0–100` Min–Max normalized scores, and ranked WSM totals (`score_supplier_candidates()`).
- `what_if_pipeline.py`: Defines `WhatIfScenario` and `WhatIfEvaluationResult`, orchestrating `score_supplier_candidates()` → `screen_supplier_candidates()` → `generate_recommendation_explanation()` inside `evaluate_what_if_scenario()`.

### `src/knowledge_base/`
- `rule_engine.py`: Defines `ScreeningRulesConfig`, the 4 `IF–THEN` screening rules (`evaluate_supplier_rules()`), `Rejected > Caution > Recommended` precedence (`resolve_compliance_status()`), compliant recommendation selection, and best in-budget alternative lookup.
- `explainer.py`: Generates structured English explanations (`RecommendationExplanation`) detailing why the recommended supplier ranked #1, whether a bulk discount applied, and why cheaper or higher-WSM candidates were bypassed or flagged.

### `src/ui/`
- `app.py`: Interactive Streamlit dashboard (`streamlit run src/ui/app.py`) with sidebar What-If sliders, preset buttons, budget cap toggle, `Strict Deadline` toggle, and threshold controls.
- `components.py`: Pure presentation helpers for KPI metric cards, color-coded comparison tables, and Altair charts (stacked weighted score breakdown and cost vs. WSM score scatter plot).
- `cli.py`: Minimal terminal runner (`python -m src.ui.cli`) printing ranked supplier tables and summaries.
- `verify_scenarios.py`: End-to-end 4-scenario CLI verification script (`python -m src.ui.verify_scenarios`).

## 5. Relational Database Overview

The SQLite database uses 4 linked tables defined in [data/schema/schema.sql](../data/schema/schema.sql) and documented in full in [data/schema/erd.md](../data/schema/erd.md):

| Table | Key Columns | Purpose |
| :--- | :--- | :--- |
| `products` | `product_id` (PK), `name`, `category`, `unit` | Retail SKU catalog |
| `suppliers` | `supplier_id` (PK), `name`, `region`, `payment_terms_days`, `reliability_rating` | Supplier profile, rating (`1–5`), and qualitative contract terms |
| `supplier_products` | `supplier_product_id` (PK), `product_id` (FK), `supplier_id` (FK), `unit_price`, `shipping_cost`, `bulk_discount_pct`, `discount_min_qty`, `lead_time_days` | Per-product supplier RFQ terms and bulk-discount thresholds |
| `delivery_history` | `history_id` (PK), `supplier_id` (FK), `total_orders`, `on_time_orders`, `defect_rate_pct` | Historical fulfillment and QC defect metrics |

## 6. Tech Stack & Design Trade-Offs

| Component | Chosen Option | Alternative Considered | Rationale |
| :--- | :--- | :--- | :--- |
| **Language** | Python 3.13 | Node.js / TypeScript | Single language across data ingestion, Pandas modeling, rule engine, and UI |
| **Storage** | SQLite (`sqlite3`) | PostgreSQL / MySQL | Built into Python, zero server setup, portable schema and reproducible CSV seeding |
| **UI & Charts** | Streamlit + Pandas + Altair | FastAPI + React | Rapid interactive What-If controls and data visualization while keeping business logic decoupled from `src/ui/` |
| **Verification** | Scenario CLI + Interactive UI | Automated test suite | Direct verification of all 4 core procurement scenarios via `src/ui/verify_scenarios.py` and the Streamlit dashboard |
