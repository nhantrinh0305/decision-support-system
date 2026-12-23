 Mở đầu 
Chào hỏi & giới thiệu nhóm: 
Giới thiệu xem buổi thuyết trình có bao nhiêu phần

Phần 1 — Bài toán thực tế & Mục tiêu dự án (01:30 – 04:00 | 2.5 phút)
Bối cảnh bài toán: Chọn nhà cung cấp trong bán lẻ luôn phải cân bằng 4 tiêu chí xung đột nhau: Chi phí (Cost), Thời gian giao hàng (Lead Time), Chất lượng / Tỷ lệ lỗi (Quality) và Độ tin cậy (Reliability).
Hạn chế của cách làm truyền thống (cảm tính / Excel thủ công):
Dễ rơi vào "bẫy giá rẻ" (chọn nhà cung cấp rẻ nhất nhưng hàng lỗi nhiều hoặc giao trễ gây đứt hàng).
Dễ bỏ sót điểm bùng phát của chiết khấu mua sỉ (bulk discount) khi thay đổi số lượng đặt.
Không có cơ chế thử kịch bản What-If nhanh và rất khó giải trình minh bạch lý do chọn nhà cung cấp.
Mục tiêu dự án (Objectives):
Xây dựng công cụ chấm điểm và xếp hạng nhà cung cấp đa tiêu chí một cách định lượng, minh bạch.
Cho phép mô phỏng What-If tức thì theo từng bối cảnh (tiết kiệm chi phí, nhập gấp, ưu tiên chất lượng, bị giới hạn ngân sách).
Tích hợp rào chắn tuân thủ tự động để loại bỏ nhà cung cấp rủi ro và tự sinh lời giải thích bằng ngôn ngữ dễ hiểu.

Phần 2 — Các khái niệm cốt lõi (Main Concepts) (04:00 – 07:00 | 3.0 phút)
Vì sao đây là bài toán bán cấu trúc (Semi-Structured Decision)?
Phần có cấu trúc: tính tổng tiền, chiết khấu, chuẩn hóa điểm số và kiểm tra ngưỡng vi phạm bằng công thức/luật rõ ràng.
Phần phi cấu trúc: ngữ cảnh kinh doanh thay đổi theo từng đợt nhập hàng và các yếu tố định tính như khu vực kho vận (Region) hay điều khoản công nợ (Payment Terms: Net 15/30/45/60 days) cần con người cân nhắc.
Khung DSS 4 thành phần kinh điển áp dụng vào hệ thống:
Data Management (Type 2 — Relational DB): lưu trữ dữ liệu sản phẩm, báo giá và lịch sử giao hàng trong SQLite.
Model Management (Type 1 — Spreadsheet / What-If): tính toán mô hình WSM và chạy kịch bản giả định.
Knowledge Base (Type 3 — Light Expert System): hệ luật IF–THEN kiểm tra rủi ro và sinh giải thích.
User Interface (Dialog Layer): giao diện web tương tác trực quan.
Điểm nhấn học thuật — Mô hình lai (Hybrid Decision Logic):
Giải thích sự khác nhau giữa Compensatory (WSM — có bù trừ) và Non-Compensatory (IF–THEN — không bù trừ): WSM giúp cân đối tổng thể, còn IF–THEN ngăn việc giá quá rẻ che lấp chất lượng kém.
Triết lý Human-in-the-Loop: Hệ thống hỗ trợ và giải thích, nhưng quyết định ký hợp đồng cuối cùng vẫn có sự phán đoán của con người.

Phần 3 — Quy trình cốt lõi & Kiến trúc hệ thống (Core Process & Architecture) (07:00 – 09:30 | 2.5 phút)
Kể lại luồng dữ liệu cốt lõi 4 bước từ đầu đến cuối:
Quản lý dữ liệu: Dữ liệu thô từ các file CSV (danh mục sản phẩm, hồ sơ nhà cung cấp, báo giá RFQ, lịch sử giao hàng) đi qua bước kiểm tra hợp lệ nghiêm ngặt (khóa chính/khóa ngoại, không rỗng, đúng miền giá trị) rồi mới nạp vào CSDL SQLite gồm 4 bảng liên kết (products, suppliers, supplier_products, delivery_history). Khi người dùng chọn một sản phẩm, hệ thống thực hiện INNER JOIN 4 bảng để lấy hồ sơ đầy đủ của tất cả ứng viên.
Quản lý mô hình: Nhận tham số What-If từ người dùng (số lượng, trọng số, ngân sách, hạn giao) để tính chi phí thực, chuẩn hóa và chấm điểm WSM.
Cơ sở tri thức: Quét từng ứng viên qua 4 luật sàng lọc, gán nhãn trạng thái, tìm phương án dự phòng nếu vượt ngân sách và sinh đoạn giải thích tự động.
Giao diện đối thoại: Trả kết quả lên bảng điều khiển tương tác và các biểu đồ phân tích đánh đổi.
Ưu điểm thiết kế: 4 phân hệ tách rời hoàn toàn trong 4 thư mục mã nguồn (data_management, model_management, knowledge_base, ui), giúp thay đổi luật nghiệp vụ hay nâng cấp giao diện mà không ảnh hưởng đến lõi tính toán.

Phần 4 — Phương pháp luận (Methodology) (09:30 – 13:30 | 4.0 phút)
Nửa đầu (2 phút) — Chấm điểm định lượng (WSM & What-If):
Bước 1 — Tổng chi phí ước tính: Áp dụng chiết khấu mua sỉ khi quantity >= discount_min_qty, rồi cộng phí vận chuyển (total_cost = unit_price × qty × (1 - discount) + shipping_cost).
Bước 2 — Độ tin cậy tổng hợp & Chuẩn hóa Min–Max (0–100): Gộp đều 50% điểm đánh giá định kỳ (thang 1–5) và 50% tỷ lệ giao đúng hạn trong lịch sử. Sau đó chuẩn hóa cả 4 tiêu chí về thang 0–100 (chi phí, thời gian giao, tỷ lệ lỗi: càng thấp càng tốt; độ tin cậy: càng cao càng tốt; xử lý ngoại lệ khi các giá trị bằng nhau để tránh chia cho 0).
Bước 3 — Tính điểm WSM & Trọng số linh hoạt: Tổng có trọng số của 4 tiêu chí. Người dùng kéo 4 thanh trượt độc lập và hệ thống tự động chuẩn hóa tổng về 100%, kèm 4 cấu hình nhanh (Balanced, Cost-Focused, Urgent Restock, Quality-First).
Nửa sau (2 phút) — Sàng lọc IF–THEN & Tự động giải thích:
Câu chuyển ý: "WSM tính điểm rất tốt, nhưng có một điểm yếu chí mạng là tính bù trừ — một nhà cung cấp bán cực rẻ vẫn có thể đứng hạng nhất dù hàng lỗi rất nhiều."
4 luật sàng lọc không bù trừ:
R1_QUALITY: Tỷ lệ lỗi > 5.0% → cờ Poor Quality Risk → Rejected.
R2_LEAD_TIME: Thời gian giao > max_allowed_days → cờ Late Delivery Risk → mặc định Caution, nhưng nếu bật Strict Deadline sẽ chuyển thành Rejected.
R3_BUDGET: Tổng chi phí > budget_cap → cờ Over Budget → Rejected, đồng thời kích hoạt cơ chế tự tìm nhà cung cấp đạt chuẩn tốt nhất trong ngân sách.
R4_RELIABILITY: Độ tin cậy < 75.0% → cờ Low Reliability Risk → Rejected.
Quy tắc chốt kết quả: Thứ tự ưu tiên nghiêm ngặt Rejected > Caution > Recommended, ưu tiên chọn NCC đạt Recommended có hạng WSM cao nhất; nếu tất cả bị loại thì báo No Compliant Supplier Available.
Tự động giải thích (Explainer): Tự viết lý do chọn NCC #1, ghi nhận mức tiết kiệm từ chiết khấu sỉ, và giải thích rõ tại sao các NCC rẻ hơn hoặc điểm WSM cao hơn bị loại/cảnh báo

Phần 5 — Ứng dụng thực tế & Hướng phát triển (Applications & Future Work) (17:00 – 18:45 | 1.75 phút)
Ứng dụng thực tế trong doanh nghiệp bán lẻ SME:
Chuẩn hóa quy trình đánh giá nhà cung cấp giữa các phòng ban (Mua hàng, Kho vận, Tài chính) trên cùng một bộ tiêu chí minh bạch.
Giảm thiểu rủi ro đứt hàng và tỷ lệ hoàn trả sản phẩm do chọn nhầm nhà cung cấp giá rẻ kém chất lượng.
Hỗ trợ lập kế hoạch đặt hàng linh hoạt theo mùa cao điểm, tận dụng ngưỡng chiết khấu và kiểm soát dòng tiền.
Giới hạn hiện tại & Hướng mở rộng:
Hiện tại dùng bộ dữ liệu mô phỏng (4 sản phẩm, 6 nhà cung cấp, báo giá tĩnh); tương lai có thể kết nối trực tiếp dữ liệu ERP/POS theo thời gian thực, bổ sung tiêu chí ESG/công nợ và chức năng xuất đơn đặt hàng (PO).

HẾT- PHẦN 6 CHỈ ĐỂ CHỮ LIVE DEMO

---

## Script (English)

### Slide 1 — Title Slide (`00:00 – 00:45`)

Good morning, everyone, and welcome to our final project seminar for **Information System Management (IT094IU)**.

We are **[Member 1], [Member 2], [Member 3], and [Member 4]**, and today we are excited to present our project: **Supplier Selection Decision Support System (DSS) for Retail SMEs**.

Over the next 15 to 20 minutes, we will walk you through the business problem, the core DSS concepts, our system architecture, the hybrid decision methodology, and real-world applications — before jumping straight into a **Live Demo** and **Q&A session**.

---

### Slide 2 — Presentation Roadmap (`00:45 – 01:30`)

Before we dive into the technical details, imagine this everyday scenario for a retail store.

Your store is running low on wireless barcode scanners, and you need to restock **100 units** urgently. You collect quotes from **five suppliers**. The cheapest vendor actually has the highest defect rate. The fastest vendor is expensive. Meanwhile, another vendor offers a big bulk discount if you buy slightly more.

*Which supplier do you choose — and more importantly, how do you clearly explain that choice to your manager or finance team?*

To answer that, our presentation covers five main parts:
1. **Business Problem & Project Objectives** — why manual spreadsheets are not enough.
2. **Main DSS Concepts** — how semi-structured decisions and hybrid logic work.
3. **Core Process & Architecture** — how data flows through our four subsystems.
4. **Decision Methodology** — the quantitative scoring model and `IF–THEN` screening rules.
5. **Applications & Future Work** — practical business value before our **Live Demo**.

---

### Slide 3 — Business Problem: Why Supplier Selection Is Hard (`01:30 – 03:00`)

In retail procurement, choosing a supplier is rarely about picking a single number. Buyers constantly balance **four conflicting criteria**:
- **Cost:** unit price, shipping fees, and bulk-discount thresholds.
- **Lead Time:** how many calendar days delivery takes versus an urgent restock deadline.
- **Quality:** how often products arrive defective, causing returns and rework.
- **Reliability:** how consistently a supplier delivers on time and keeps high ratings.

When small and medium retail businesses manage this using guesswork or manual spreadsheets, three common problems happen:
1. **The Cheapest-Supplier Quality Trap:** picking the lowest price often hides high defect rates or late deliveries, causing the store to run out of stock.
2. **Missed Bulk-Discount Thresholds:** static tables easily miss bulk discounts when order quantities change.
3. **No Fast What-If Testing or Clear Explanation:** managers cannot quickly test urgent or budget-limited scenarios, or clearly explain why one supplier was chosen over another.

---

### Slide 4 — Project Objectives (`03:00 – 04:00`)

To solve these problems, we set **three clear objectives** for our Decision Support System:

- **First, Quantitative Multi-Criteria Ranking:** consistently score and rank every supplier across Cost, Lead Time, Quality, and Reliability on a clear `0–100` scale, removing guesswork and personal bias.
- **Second, Instant What-If Simulation:** allow decision-makers to shift business priorities in real time — whether the priority today is cutting costs, handling an urgent restock, or enforcing strict quality — while recalculating discounts, deadlines, and budget limits immediately.
- **Third, Automated Hard Rules and Clear Explanations:** apply strict screening rules that automatically block risky suppliers, and write simple reasons explaining every ranking and trade-off.

---

### Slide 5 — Semi-Structured Decision & 4-Component DSS (`04:00 – 05:30`)

From an Information System Management perspective, why is supplier selection a **semi-structured decision**?

Because it combines two halves:
- **A Structured Core**, where total order cost, bulk discounts, score normalization, and rule threshold checks can be calculated with exact formulas and clear rules.
- **An Unstructured Context**, where restock urgency changes from week to week, and qualitative factors — such as the supplier's **shipping Region** and **Net Payment Terms (15 to 60 days)** — still require human judgment.

To support this, we built our system around the **classic 4-component DSS architecture**:
1. **Data Management (Relational Database):** stores products, vendor profiles, quotes, and delivery logs in SQLite.
2. **Model Management (Spreadsheet / What-If Model):** computes discounted costs, normalizes scores, and ranks suppliers.
3. **Knowledge Base (Light Expert System):** applies `IF–THEN` risk rules and generates simple, clear explanations.
4. **User Interface (Dialog Layer):** gives managers an interactive workspace with controls, comparison tables, and comparison charts.

---

### Slide 6 — Hybrid Decision Logic & Human-in-the-Loop (`05:30 – 07:00`)

One of the main ideas in our project is our **Hybrid Decision Logic**, which combines two methods that work together:

- On the left, **Compensatory Scoring via the Weighted Sum Model (WSM)**. WSM is great at balancing trade-offs across all four weighted criteria on a single `0–100` scale. However, its main weakness is *compensation*: a very low price can still cancel out a very high defect rate.
- On the right, **Non-Compensatory Screening via `IF–THEN` Rules**. These act as hard limits — on defect rate, lead time, budget, and reliability — that cannot be bypassed. A risky supplier is flagged or rejected no matter how cheap its price is.

Finally, both methods follow a **Human-in-the-Loop** approach. The DSS calculates scores, applies hard rules, and explains trade-offs, while managers review those results alongside qualitative **Region** and **Payment Terms** before signing the final contract.
 
---

### Slide 7 — Core Process & 4-Subsystem Architecture (`07:00 – 08:30`)

Let's walk through the **core end-to-end process** across our four separate subsystems:

1. **Data Management (`data_management`):** Raw CSV files for products, suppliers, price quotes, and delivery logs first pass strict validation — checking primary keys, foreign keys, and valid number ranges — before loading into our 4-table SQLite database. Whenever a user picks a product, the system runs a 4-table `INNER JOIN` to pull the full profile of every supplier.
2. **Model Management (`model_management`):** Takes the user's What-If inputs — order quantity, criterion weights, budget cap, and max lead time — calculates bulk-discounted costs, normalizes criteria to `0–100`, and computes WSM scores.
3. **Knowledge Base (`knowledge_base`):** Checks each scored supplier against four `IF–THEN` hard rules, sets the final status, finds the best backup option within budget if needed, and writes simple reasons for the choice.
4. **Dialog Layer (`ui`):** Shows a unified result card, a compact 7-column color-coded comparison table, and a **Detailed Analysis** tab with trade-off charts and supplier contract context.

Because these four modules are kept separate, we can update business rules, scoring weights, or the interface without breaking the core calculation logic.

---

### Slide 8 — Data Management: 4-Table SQLite Relational Schema (`08:30 – 09:45`)

Looking closer at the database layer, our SQLite schema has **four normalized tables**:

- **`products`:** stores our product list — `product_id`, name, category, and ordering unit.
- **`suppliers`:** stores supplier profiles — including qualitative `region`, `payment_terms_days`, and periodic `reliability_rating` from `1.0` to `5.0`.
- **`supplier_products`:** connects products and suppliers (many-to-many), storing each supplier's quote terms per product: `unit_price`, `shipping_cost`, `bulk_discount_pct`, `discount_min_qty`, and `lead_time_days`.
- **`delivery_history`:** links `1-to-1` with each supplier to record `total_orders`, `on_time_orders`, and past `defect_rate_pct`.

Strict data checks before loading prevent missing fields or invalid numbers from entering the database, and our 4-table `INNER JOIN` pulls a clean 18-column supplier table in one step — replacing manual spreadsheet lookups.

---

### Slide 9 — Methodology (1/2): Quantitative WSM & What-If Model (`09:45 – 11:45`)

Now let's look at the **scoring process** in three steps:

- **Step 1 — Estimated Total Order Cost:** When the requested order quantity reaches a supplier's `discount_min_qty`, the bulk discount activates automatically:
  `Total Cost = Unit Price × Quantity × (1 − Discount Rate) + Shipping Cost`.
- **Step 2 — Composite Reliability & Min–Max Normalization (`0–100`):** Before normalizing, we combine vendor ratings (`50%`) and past on-time delivery rate (`50%`) into one overall reliability score. Next, Min–Max normalization converts all four criteria onto a `0–100` scale — where lower is better for Cost, Lead Time, and Defect Rate, and higher is better for Reliability. If all candidates tie on a criterion (`max = min`), the system safely assigns `100` to avoid division by zero.
- **Step 3 — Weighted Sum Model & Auto-Normalization:** Each normalized score is multiplied by its criterion weight. Users adjust four independent sliders that automatically normalize to `100%` (setting all four to `25%` if every slider is zero). As shown in the chart on the right, we also provide **four instant presets**: *Balanced* (`35/25/25/15`), *Cost-Focused* (`55/15/20/10`), *Urgent Restock* (`15/50/20/15`), and *Quality-First* (`15/15/45/25`).

---

### Slide 10 — Methodology (2/2): IF–THEN Screening & Explanations (`11:45 – 13:45`)

As we noted earlier, WSM alone is compensatory — a supplier with high defect rates could still rank #1 if its price is low enough. That is why Step 4 applies **four non-compensatory `IF–THEN` hard rules**:

1. **`R1_QUALITY`:** If `Defect Rate > 5.0%` (default), flag **Poor Quality Risk** and mark **`Rejected`**.
2. **`R2_LEAD_TIME`:** If `Lead Time > Max Allowed Days`, flag **Late Delivery Risk**. By default, this marks the vendor as **`Caution`**; however, toggling **`Strict Deadline`** on switches late suppliers directly to **`Rejected`**.
3. **`R3_BUDGET`:** When Budget Cap is enabled, if `Total Cost > Budget Cap`, flag **Over Budget**, mark **`Rejected`**, and automatically search for the highest-ranked qualified supplier within budget.
4. **`R4_RELIABILITY`:** If `Composite Reliability < 75.0%`, flag **Low Reliability Risk** and mark **`Rejected`**.

Final statuses follow a strict priority order: **`Rejected > Caution > Recommended`**. Among suppliers that are not rejected, the system prefers `Recommended` over `Caution` by WSM rank — or clearly shows **`No Compliant Supplier Available`** if every supplier fails.

Finally, our **Automatic Explainer** summarizes why Rank #1 won, highlights any active bulk-discount savings, and clearly states which rules ruled out cheaper or higher-scoring suppliers.

---

### Slide 11 — Real-World Applications & Future Work (`13:45 – 15:30`)

In practice, this DSS brings three clear benefits for **Retail SMEs**:
1. **Shared Standard Across Teams:** helps Purchasing, Operations, and Finance evaluate suppliers using the same clear rules.
2. **Fewer Defects and Empty Shelves:** blocks low-price traps that cause defective goods, customer returns, and out-of-stock items.
3. **Flexible Peak-Season & Budget Planning:** lets managers test urgent restocks, bulk discounts, and strict budget caps in seconds.

At the same time, we recognize our **current prototype scope**: the system currently uses a sample retail dataset (`4` products, `6` suppliers, and fixed price quotes) built to test our hybrid WSM + `IF–THEN` logic across key buying scenarios.

In the future, we can expand the system by connecting to live ERP or POS data for real-time stock and pricing, adding ESG sustainability and vendor credit-risk criteria, and generating Purchase Orders (PO) with one click.

---

### Slide 12 — LIVE DEMO (`15:30 – 20:00`)

To wrap up our presentation, the best way to understand a decision support system is to see it in action.

Let's switch over to our **Live Demo** to walk through real procurement scenarios on the system — and then we will be happy to take your questions in the **Q&A session**. Thank you!

---

## Q&A Preparation (Prepared Question for Peer Group)

### Question to Send to the Other Group

> "Why did your team combine the Weighted Sum Model (WSM) with `IF–THEN` screening rules instead of using WSM alone — and what happens if all suppliers fail your rules?"

### Prepared Spoken Answer (`~45–60 seconds`)

"Thank you for that great question.

First, on **why we combine WSM with `IF–THEN` rules**: WSM by itself is a **compensatory** scoring model. That means a very low unit price can hide a high defect rate or poor on-time delivery and still push an unsafe supplier to Rank #1. To prevent that 'cheapest-supplier trap,' our **Knowledge Base** pairs WSM with four **non-compensatory `IF–THEN` hard rules**: `R1_QUALITY` (`Defect Rate > 5.0%`), `R2_LEAD_TIME` (`Lead Time > Max Allowed Days`), `R3_BUDGET` (`Total Cost > Budget Cap`), and `R4_RELIABILITY` (`Composite Reliability < 75.0%`). WSM ranks trade-offs, while `IF–THEN` hard rules enforce strict risk limits regardless of price.

Second, on **what happens when suppliers fail the rules**: the system follows a strict status priority order — **`Rejected > Caution > Recommended`**. If the #1 WSM supplier exceeds the budget cap, `R3_BUDGET` marks it `Rejected` and automatically picks the highest-ranked qualified supplier within budget. For deadlines, `R2_LEAD_TIME` flags late suppliers as `Caution` by default, or `Rejected` when `Strict Deadline` is enabled. And if **all** suppliers are rejected, our DSS never forces a risky pick — it displays **`No Compliant Supplier Available`** along with the exact rules each supplier failed, so the manager can use What-If controls to adjust the limits or ask for new price quotes before making the final human decision."

### Quick Key Points (Delivery Cheat Sheet)

- **WSM = Compensatory:** Balances Cost, Lead Time, Quality, and Reliability (`0–100`), but very low cost can hide high risk.
- **`IF–THEN` = Non-Compensatory Hard Rules:** Strict risk limits (`R1`–`R4`) block unsafe or over-budget suppliers regardless of WSM rank; `Rejected > Caution > Recommended`.
- **When All Suppliers Fail:** Never picks an unsafe winner — shows **`No Compliant Supplier Available`** + exact failed rules so the manager decides what to do next.

### Additional Anticipated Questions from Other Groups

#### Q1 — Small Sample Dataset & Scalability
> *"Your dataset only has 4 products and 6 suppliers. Can your system handle hundreds of suppliers or real company data?"*

**Answer (`~25s`):**  
"Yes. The 4 products and 6 suppliers are a sample dataset designed to clearly test key buying cases — like quality traps, bulk-discount thresholds, and budget caps — within a short demo. Under the hood, Data Management uses a 4-table SQLite schema with strict CSV validation and a single 4-table `INNER JOIN`. To scale up to hundreds of products or suppliers, we only need to load larger CSV files or connect to an ERP database — the scoring model, screening rules, and UI work right away without changing any code."

#### Q2 — Why WSM + Min–Max Instead of AHP, TOPSIS, or Machine Learning?
> *"Why did you choose WSM with Min–Max normalization instead of AHP, TOPSIS, or Machine Learning?"*

**Answer (`~30s`):**  
"For retail SMEs, transparency and speed matter most. WSM on a `0–100` scale is easy for store managers to understand, justify to Finance, and test live with sliders. Machine Learning needs large historical datasets that most small retailers don't have, and AHP requires rebuilding pairwise comparison matrices every time priorities shift. Also, because our `model_management` folder is kept separate from data and UI, we can swap in TOPSIS or AHP later without touching the database or dashboard."

#### Q3 — Math Edge Cases (`max == min` Tie & All Sliders = 0)
> *"What happens if all suppliers tie on a criterion (division by zero in Min–Max) or if someone sets all four weight sliders to zero?"*

**Answer (`~25s`):**  
"Both edge cases are handled safely in code. In Min–Max normalization, if all suppliers have the exact same value on a criterion (`max == min`), the system assigns a score of `100` to all of them instead of dividing by zero. And for weights, our auto-normalizer divides by the sum of the four sliders — if all four are set to `0`, it automatically applies equal `25%` weights and displays a notice in the sidebar."

#### Q4 — Why Exclude `Region` and `Payment Terms` from the WSM Score?
> *"You stored `Region` and `Payment Terms` in the database — why didn't you include them in the WSM score?"*

**Answer (`~25s`):**  
"Because supplier selection is a **semi-structured decision**. Price, lead time, defect rate, and on-time delivery can be measured and scored directly. By contrast, `Region` and `Payment Terms` (`Net 15` to `Net 60 days`) depend on changing business context — like current cash flow, warehouse location, or supplier relationships. Showing them in the Result Card and Detailed Analysis keeps a **Human-in-the-Loop**, so the manager combines quantitative scores with business judgment."

#### Q5 — Why Not Just Use Excel or a BI Dashboard?
> *"Couldn't a retail business just do this in Excel or Power BI? What makes this a real DSS?"*

**Answer (`~25s`):**  
"BI tools mainly report past data, and manual Excel sheets easily break or miss bulk-discount thresholds when edited by different staff. Our app connects all four classic DSS components in one workflow: validated relational storage (SQLite), instant What-If modeling with auto-normalizing weights and bulk-discount triggers, a Knowledge Base with non-compensatory `IF–THEN` hard rules and automatic explanations, and a clean interactive interface."

---

## Live Demo Walkthrough (`~4.5 minutes`)

### Before the First Order — Quick Interface Tour (`~0:30`)

**On screen**

1. Start in **Decision Overview** with `P001`, `Order Quantity = 100`, `Purchasing Priority = Balanced`, `Max Allowed Lead Time = 7 days`, `Enable Budget Cap` off, `Strict Deadline` off, and **Advanced Settings** collapsed.
2. Point briefly to the three main zones:
   - Left **What-If Controls** sidebar (`Product` → `Order Quantity` → `Purchasing Priority`, the live normalized `Weights:` line below it, budget and lead-time constraints, and **Advanced Settings**).
   - Top **Result Card** showing the recommended supplier, key metrics, qualitative `Region · Net X days` context, and primary reason.
   - Compact 7-column **Supplier Comparison** table with `Risk Flags` placed right beside `Status`. Mention that **Detailed Analysis** holds the charts and full supplier profiles.

**Spoken script**

> "Let's say you're a store manager placing a restock order. On the left, you choose the **Product**, **Order Quantity**, and **Purchasing Priority**, then set your **Budget Cap** and **Lead Time** limits below. The **Weights** line updates live to 100%, and **Advanced Settings** holds custom weight sliders and screening limits.
>
> On the right, **Decision Overview** gives you one **Result Card** with the winning supplier, cost, delivery time, defect rate, score, plus **Region** and **Payment Terms**. Right below it is a 7-column comparison table with **Risk Flags** next to **Status**. If you want charts or full quote details, they are in **Detailed Analysis**."

---

### 1. `P001` — Wireless Barcode Scanner: Cheapest-Supplier Quality Trap & `Custom` Weights (`~1:00`)

**Question:** *Should we buy 100 scanners from the lowest-priced supplier — even if Cost is our overwhelming priority?*

**On screen**

1. Stay on `P001`, `Order Quantity = 100`, `Balanced`. Point to `BudgetLink Supply` (`$4,080.00`, `6.5%` defect rate, `Rejected` with `Poor Quality Risk, Late Delivery Risk, Low Reliability Risk`) and the recommended winner `PrimeRetail Distributors` (`#1`, `71.86/100`, `$4,770.00`, `4 days`, `1.4%` defect rate).
2. Expand **Advanced Settings** and point briefly to the 4 auto-normalizing weight sliders and the 2 screening limits (`Max Defect Rate = 5.0%`, `Min Reliability = 75.0%`).
3. Set the weight sliders to **`Cost = 80, Lead Time = 5, Quality = 10, Reliability = 5`**. Point out that `Purchasing Priority` switches automatically to **`Custom`**, `BudgetLink Supply` climbs to **WSM Rank #1 (`80.00/100`)**, and the yellow warning inside the result card explains that Rank #1 was **bypassed (`Rejected`)** so **Rank #2 `PrimeRetail Distributors` (`61.52/100`)** stays recommended.
4. Collapse **Advanced Settings** and reset `Purchasing Priority` to `Balanced`.

**Spoken script**

> "First, let's look at `P001 — Wireless Barcode Scanner` for 100 units, where the cheapest supplier is actually risky. `BudgetLink Supply` has the lowest cost at **$4,080**, compared to **$4,770** from `PrimeRetail Distributors`. However, its defect rate is **6.5%** — above our 5% limit — and it is slow and less reliable. So the system marks it **`Rejected`** and recommends `PrimeRetail`.
>
> Now, what if we care mostly about price? Let's open **Advanced Settings** and push **Cost** up to `80` (`80 / 5 / 10 / 5`). As you can see, **Purchasing Priority** switches to **`Custom`**, and `BudgetLink Supply` jumps to **Rank #1 by score (`80.00`)**. Even then, our rules still block it, show a warning in the Result Card that Rank #1 was **bypassed**, and safely recommend **Rank #2 `PrimeRetail Distributors` (`61.52`)** instead."

---

### 2. `P002` — Thermal Receipt Paper Rolls: Bulk-Discount Tipping Point (`~0:45`)

**Question:** *Can adding just one extra box justify switching suppliers?*

**On screen**

1. Select `P002`, keep `Balanced`, and set `Order Quantity = 149`. Point to `PrimeRetail Distributors` at `#1` and `BulkBridge Trading` at `#2`.
2. Switch to **Detailed Analysis** → **Supplier Profile & Contract Context**. Point to `BulkBridge Trading`'s `$22.50` unit price and its `Bulk Discount` cell showing `None (min 150)`.
3. Change `Order Quantity` to **`150`** in the sidebar. Show the discount cell update to **`18.0% (-$607.50)`** (bringing total cost with `$90` shipping to **`$2,857.50`**).
4. Point briefly to the **Cost** vs. **Lead Time** bars in **Visual Trade-Off Analysis**, then return to **Decision Overview** showing `BulkBridge Trading` jumping to **`#1 Recommended` (`83.76/100`)** with **`$2,857.50 (-18%)`** and the bulk-discount badge right on the Result Card.

**Spoken script**

> "Next, let's look at `P002 — Thermal Receipt Paper Rolls`. For **149 boxes**, `PrimeRetail Distributors` ranks **#1**.
>
> Let's open **Detailed Analysis** and check `BulkBridge Trading`: its unit price is **$22.50**, and its bulk discount says `None (min 150)`. Watch what happens when I add just one box and change **Order Quantity** to **150**. It unlocks an **18.0% bulk discount**, saving **$607.50** and dropping the total cost to **$2,857.50**.
>
> On the bar chart right above, `BulkBridge` pulls ahead on **Cost** while still delivering on time. Back in **Decision Overview**, `BulkBridge Trading` jumps from #2 to **#1 Recommended (`83.76`)** — just from adding one box."

---

### 3. `P003` — Smart LED Shelf Strip: All 4 Purchasing Priorities & `Strict Deadline` (`~1:15`)

**Question:** *How do rankings shift across all four purchasing priorities, and what happens when a 4-day delivery deadline becomes mandatory?*

**Part A — Quick-Reference Table (`Order Quantity = 100`, `Max Allowed Lead Time = 7 days`)**

| Purchasing Priority | Normalized Weights (Cost / Lead / Qual / Rel) | #1 Recommended Supplier | WSM Score | Why It Wins |
| :--- | :---: | :--- | :---: | :--- |
| **`Balanced`** | `35% / 25% / 25% / 15%` | **PrimeRetail Distributors** (`S002`) | `65.28` | Best all-around balance (`$3,450`, `5 days`, `1.4%` defect) |
| **`Cost-Focused`** | `55% / 15% / 20% / 10%` | **BulkBridge Trading** (`S004`) | `64.42` | Rises from `#2` to `#1` on lower cost (`$3,210`) while still on time (`6 days`); cheaper `ValueDirect Mart` (`$2,920`) rises to `#3` with `Caution` (`9 days`) |
| **`Urgent Restock`** | `15% / 50% / 20% / 15%` | **SwiftCargo Wholesale** (`S003`) | `69.53` | Rises from `#3` to `#1` for fastest delivery (`2 days`, `$3,875`) |
| **`Quality-First`** | `15% / 15% / 45% / 25%` | **ApexQuality Imports** (`S005`) | `74.29` | Rises from `#4` to `#1` with lowest defect rate (`0.8%`) and highest reliability (`97.9%`, `$4,080`) |

**On screen**

1. Select `P003`, reset `Order Quantity = 100`, keep `Max Allowed Lead Time = 7 days`, `Enable Budget Cap` off, and `Strict Deadline` off.
2. Cycle through **`Balanced`** → **`Cost-Focused`** → **`Urgent Restock`** → **`Quality-First`** in `Purchasing Priority`, pausing briefly after each selection so the audience sees all 4 different `#1 Recommended` winners.
3. Switch back to **`Urgent Restock`** and lower `Max Allowed Lead Time` to **`4 days`** (`Strict Deadline` off): `SwiftCargo Wholesale` (`2 days`) stays `#1 Recommended`, while the 4 slower suppliers shift to **`Caution`** (`Late Delivery Risk`).
4. Turn **`Strict Deadline` ON**: all 4 late suppliers immediately escalate from `Caution` to **`Rejected`**.

**Spoken script**

> "Now let's test how business priorities reshape the ranking on `P003 — Smart LED Shelf Strip` for 100 packs. Under **Balanced** priority, `PrimeRetail Distributors` ranks **#1** (`65.28`) thanks to an even mix of **$3,450** cost, **5-day** delivery, and **1.4%** defects.
>
> As you can see, when I change the priority to **Cost-Focused**, `BulkBridge Trading` moves up from #2 to **#1** (`64.42`) because it cuts cost to **$3,210** while staying within our 7-day limit — and notice cheaper `ValueDirect Mart` (`$2,920`) climbs to #3, though it still carries a **Caution** flag for taking 9 days.
>
> Next, when I switch to **Urgent Restock** (`50%` weight on Lead Time), `SwiftCargo Wholesale` jumps from #3 to **#1** (`69.53`) because it delivers in just **2 days** despite costing **$3,875**.
>
> And when I switch to **Quality-First**, `ApexQuality Imports` rises all the way from #4 to **#1** (`74.29`) thanks to the lowest defect rate (**0.8%**) and highest reliability (**97.9%**), even at **$4,080**.
>
> Finally, let's switch back to **Urgent Restock** and tighten **Max Allowed Lead Time** to **4 days**. Right now, the four slower suppliers are marked yellow **`Caution`** (`Late Delivery Risk`). If our opening-day shelf reset cannot tolerate any delay, turning **Strict Deadline** on immediately escalates all four late suppliers to red **`Rejected`**, leaving `SwiftCargo Wholesale` as the sole compliant choice."

---

### 4. `P004` — Cold-Chain Insulated Shipping Tote: Budget Cap Fallback, Visual Trade-Off & All-Rejected Edge Case (`~1:00`)

**Question:** *Who can supply 100 totes within a `$7,000` budget, and what happens if we cut the budget to `$6,500`?*

**On screen**

1. Select `P004`, keep `Order Quantity = 100`, reset `Purchasing Priority = Balanced`, `Max Allowed Lead Time = 7 days`, and turn `Strict Deadline` off.
2. Turn **`Enable Budget Cap` ON** at **`$7,000`**. Point out that the top 3 WSM suppliers (`SwiftCargo Wholesale` `$7,240`, `PrimeRetail Distributors` `$7,960`, `ApexQuality Imports` `$8,380`) are `Rejected` (`Over Budget`) and cheapest `BudgetLink Supply` (`$6,100`) is still `Rejected` for quality, lead time, and reliability — so **Rank #4 `ValueDirect Mart` (`$6,750`, `51.27/100`)** is selected as the **Best In-Budget Alternative**.
3. Open **Detailed Analysis** briefly: point to the **Total Order Cost vs. WSM Score** scatter chart showing the red dashed **`$7,000` Budget Cap** line (with `ValueDirect Mart` as the only green compliant dot inside budget) and point to `Region` (`Eastern Industrial Zone`) and `Payment Terms` (`Net 15 days`) in **Supplier Profile & Contract Context**.
4. Return to **Decision Overview** and lower `Budget Cap` to **`$6,500`**. Pause on the red **`No Compliant Supplier Available`** card.

**Spoken script**

> "In our final scenario on `P004 — Cold-Chain Insulated Shipping Tote`, suppose Finance caps our order at **$7,000**. Enabling **Budget Cap** immediately rejects the top three WSM suppliers (`SwiftCargo` at **$7,240**, `PrimeRetail` at **$7,960**, and `ApexQuality` at **$8,380**) as **Over Budget**, while `BudgetLink` at **$6,100** is still blocked by quality and reliability rules. The DSS automatically falls back to **Rank #4 `ValueDirect Mart` (`$6,750`, WSM `51.27/100`)** as our **Best In-Budget Alternative**.
>
> Switching briefly to **Detailed Analysis**, the **Total Order Cost vs. WSM Score** scatter plot makes this trade-off visible at a glance: the red dashed **$7,000** line separates the over-budget vendors on the right from `ValueDirect Mart`, the only compliant green point on the left. And before signing any contract, the manager still checks **Region** (`Eastern Industrial Zone`) and **Payment Terms** (`Net 15 days`) — keeping a **Human-in-the-Loop**.
>
> Back in **Decision Overview**, what if Finance cuts the cap further to **$6,500**? Every supplier fails either budget or quality, so the card turns red with **`No Compliant Supplier Available`**. Our DSS never forces an unsafe supplier just to show a winner — it surfaces the exact constraint violations so the procurement team can adjust limits or renegotiate quotes. Thank you, and we are ready for your questions!"
