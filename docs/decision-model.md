# Decision Model & Screening Rules

Mathematical model, non-compensatory screening rules, and demo scenario reference for the **Supplier Selection DSS** (`src/model_management/` and `src/knowledge_base/`).

## 1. Quantitative Scoring Pipeline (`src/model_management/`)

For a selected `product_id` and `quantity`, candidate supplier rows joined from SQLite are evaluated in four steps.

### Step 1 — Estimated Total Order Cost

A supplier's bulk discount applies only when the requested order `quantity` meets or exceeds `discount_min_qty` (and `bulk_discount_pct > 0`):

$$\text{discount\_rate} = \begin{cases} \dfrac{\text{bulk\_discount\_pct}}{100} & \text{if } \text{quantity} \ge \text{discount\_min\_qty} \text{ and } \text{bulk\_discount\_pct} > 0 \\ 0 & \text{otherwise} \end{cases}$$

$$\text{total\_cost} = \text{unit\_price} \times \text{quantity} \times (1 - \text{discount\_rate}) + \text{shipping\_cost}$$

### Step 2 — Composite Reliability & Min–Max Normalization (`0–100`)

Before normalization, subjective vendor ratings and historical on-time delivery performance are combined equally into a `[0, 1]` reliability metric:

$$\text{raw\_reliability} = 0.5 \times \frac{\text{reliability\_rating}}{5} + 0.5 \times \frac{\text{on\_time\_orders}}{\text{total\_orders}}$$

Each criterion is then normalized to `0–100` across all candidate suppliers quoting the selected product:

- **Cost criteria (lower is better — `total_cost`, `lead_time_days`, `defect_rate_pct`):**

$$s = 100 \times \frac{\max - x}{\max - \min}$$

- **Benefit criterion (higher is better — `raw_reliability`):**

$$s = 100 \times \frac{x - \min}{\max - \min}$$

- **Tie edge case:** If $\max = \min$ (all candidates have the same value on a criterion), assign $s = 100$ to avoid division by zero.

### Step 3 — Weighted Sum Model (WSM / SAW) & Presets

$$\text{WSM Score} = w_{\text{cost}} s_{\text{cost}} + w_{\text{lead}} s_{\text{lead}} + w_{\text{quality}} s_{\text{quality}} + w_{\text{rel}} s_{\text{rel}}$$

- **Weight Auto-Normalization:** Users adjust 4 independent criterion sliders (`0–100`). Any non-negative slider combination is divided by the sum of the 4 sliders so the effective weights always total `100%`. If all 4 sliders are `0`, equal weights (`25.0%` each) are applied automatically.
- **Ranking Order:** Candidates are sorted descending by `weighted_score`, then ascending by `total_cost`, then ascending by `supplier_id`.

| Preset | Cost ($w_{\text{cost}}$) | Lead Time ($w_{\text{lead}}$) | Quality ($w_{\text{quality}}$) | Reliability ($w_{\text{rel}}$) |
| :--- | :---: | :---: | :---: | :---: |
| **Balanced** *(default)* | `35%` | `25%` | `25%` | `15%` |
| **Cost-Focused** | `55%` | `15%` | `20%` | `10%` |
| **Urgent Restock** | `15%` | `50%` | `20%` | `15%` |
| **Quality-First** | `15%` | `15%` | `45%` | `25%` |

## 2. Non-Compensatory `IF–THEN` Screening & Explanations (`src/knowledge_base/`)

Weighted Sum Models are **compensatory**: a very low price can mathematically offset a dangerously high defect rate or poor delivery reliability. Step 4 enforces hard business constraints on top of the WSM ranking.

### Screening Rules (`rule_engine.py`)

| Rule ID | Condition | Risk Flag | Default Severity | Notes |
| :--- | :--- | :--- | :--- | :--- |
| `R1_QUALITY` | `defect_rate_pct > max_defect_rate_pct` *(default `5.0%`)* | `Poor Quality Risk` | `Rejected` | Rejects suppliers above the acceptable defect ceiling |
| `R2_LEAD_TIME` | `lead_time_days > max_allowed_days` *(default `7` days)* | `Late Delivery Risk` | `Caution` (or `Rejected` if `Strict Deadline` is enabled) | Controlled by the sidebar `Strict Deadline` toggle |
| `R3_BUDGET` | `total_cost > budget_limit` *(when Budget Cap is enabled)* | `Over Budget` | `Rejected` | Triggers automatic lookup for the highest-ranked compliant supplier within budget |
| `R4_RELIABILITY` | `raw_reliability < min_reliability` *(default `75.0%`)* | `Low Reliability Risk` | `Rejected` | Rejects suppliers with weak combined rating and on-time history |

### Status Precedence & Recommendation Selection

1. Every triggered rule appends its flag and human-readable reason for that supplier.
2. Final compliance status per supplier follows strict precedence:
   $$\text{Rejected} > \text{Caution} > \text{Recommended}$$
   Suppliers with zero triggered flags receive `Recommended`.
3. **Final Recommendation Selection:** Among non-`Rejected` suppliers, `Recommended` candidates are preferred over `Caution` candidates, then ordered by lowest WSM rank (`1, 2, ...`). If every candidate is `Rejected`, the system reports `No Compliant Supplier Available`.

### Automatic Plain-Language Explanation (`explainer.py`)

For each What-If evaluation, `generate_recommendation_explanation()` produces:
- **`headline` & `primary_reason`:** Names the recommended supplier, rank, WSM score, top two weighted criterion strengths, total cost, lead time, and defect rate (or explains why all candidates were rejected).
- **`tradeoff_notes`:** Reports active bulk-discount savings, explains why a higher-WSM or cheaper supplier was bypassed or flagged, warns about `Caution` deliveries when `Strict Deadline` is off, and highlights the best in-budget compliant alternative when `Over Budget` rules trigger.

## 3. Built-In Demo Scenarios (`data/raw/*.csv`)

The seeded dataset covers 4 retail products (`P001`–`P004`, 5 supplier quotes each) designed to showcase all key DSS behaviors in both `python -m src.ui.verify_scenarios` and `streamlit run src/ui/app.py`:

| Scenario | Product | What-If Inputs | Observed Outcome |
| :--- | :--- | :--- | :--- |
| **1. Cheapest-Supplier Quality Trap** | `P001` — Wireless Barcode Scanner | `qty = 100`, `Balanced` (and extreme `80/5/10/5` cost weight) | `BudgetLink Supply` (`$4,080`) is cheapest (and WSM #1 at 80% cost weight), but is `Rejected` (`Poor Quality Risk`, `Late Delivery Risk`, `Low Reliability Risk`); `PrimeRetail Distributors` is `Recommended` |
| **2. Bulk-Discount Tipping Point** | `P002` — Thermal Receipt Paper Rolls | `Balanced`, `qty = 149` vs. `qty = 150` | At `149`, `PrimeRetail Distributors` ranks #1; at `150`, `BulkBridge Trading` activates its `18.0%` bulk discount (`-$607.50`) and jumps to #1 `Recommended` |
| **3. Speed-vs-Cost & Strict Deadline** | `P003` — Smart LED Shelf Strip | `Balanced` (`7` days) → `Urgent Restock` (`4` days), `Strict Deadline` off vs. on | `SwiftCargo Wholesale` (`2` days) moves to #1 `Recommended`; the 4 slower suppliers shift from `Caution` (toggle off) to `Rejected` (toggle on) |
| **4. Over-Budget & Fallback** | `P004` — Cold-Chain Insulated Shipping Tote | `Balanced`, Budget Cap `$7,000` vs. `$6,500` | At `$7,000`, top 3 WSM candidates are `Over Budget` and `ValueDirect Mart` (`$6,750`, Rank #4) is highlighted as the best in-budget alternative; at `$6,500`, all 5 are `Rejected` (`No Compliant Supplier Available`) |
