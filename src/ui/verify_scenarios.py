from dataclasses import dataclass
import sys

import pandas as pd

from src.data_management import get_supplier_candidates
from src.knowledge_base import (
    FLAG_LATE_DELIVERY_RISK,
    FLAG_LOW_RELIABILITY_RISK,
    FLAG_OVER_BUDGET,
    FLAG_POOR_QUALITY_RISK,
    STATUS_CAUTION,
    STATUS_NO_COMPLIANT_SUPPLIER,
    STATUS_RECOMMENDED,
    STATUS_REJECTED,
)
from src.model_management import (
    WhatIfEvaluationResult,
    WhatIfScenario,
    evaluate_what_if_scenario,
)
from src.ui.cli import (
    format_comparison_table,
    format_evaluation_summary,
    format_weights_summary,
)


@dataclass(frozen=True)
class VerificationCheck:
    description: str
    passed: bool
    detail: str


def _get_supplier_row(
    evaluated_candidates: pd.DataFrame,
    supplier_id: str,
) -> dict[str, object]:
    matches = evaluated_candidates[evaluated_candidates["supplier_id"] == supplier_id]
    if matches.empty:
        raise KeyError(f"Supplier {supplier_id} not found in evaluated candidates")
    return dict(matches.iloc[0].to_dict())


def _render_scenario_case(
    title: str,
    product_id: str,
    result: WhatIfEvaluationResult,
    checks: list[VerificationCheck],
) -> None:
    budget_text = (
        f"${result.rules_config.budget_limit:,.2f}"
        if result.rules_config.budget_limit is not None
        else "No Cap"
    )
    deadline_mode = (
        "Strict (Rejected)" if result.rules_config.strict_deadline else "Soft (Caution)"
    )
    max_days_text = (
        f"{result.rules_config.max_allowed_days} days ({deadline_mode})"
        if result.rules_config.max_allowed_days is not None
        else "Disabled"
    )

    print()
    print("=" * 96)
    print(title)
    print(
        f"Product: {product_id} | Quantity: {result.scenario.quantity} units | "
        f"Budget Cap: {budget_text} | Max Lead Time: {max_days_text}"
    )
    print(f"Normalized Weights: {format_weights_summary(result.normalized_weights)}")
    print("-" * 96)
    print(format_comparison_table(result.evaluated_candidates))
    print("-" * 96)
    print(format_evaluation_summary(result))
    print("Checks:")
    for check in checks:
        marker = "PASS" if check.passed else "FAIL"
        print(f"  [{marker}] {check.description} ({check.detail})")


def verify_scenario_1() -> list[VerificationCheck]:
    candidates = get_supplier_candidates("P001")

    result_1a = evaluate_what_if_scenario(
        candidates,
        WhatIfScenario(
            quantity=100,
            preset_name="Balanced",
            max_allowed_days=7,
            strict_deadline=False,
        ),
    )
    s001_1a = _get_supplier_row(result_1a.evaluated_candidates, "S001")
    cheapest_id_1a = str(
        result_1a.evaluated_candidates.sort_values(by="total_cost").iloc[0]["supplier_id"]
    )
    s001_flags_1a = tuple(s001_1a["risk_flags"])
    checks_1a = [
        VerificationCheck(
            description="S001 is cheapest candidate for P001",
            passed=cheapest_id_1a == "S001",
            detail=f"cheapest={cheapest_id_1a}, total_cost=${float(s001_1a['total_cost']):,.2f}",
        ),
        VerificationCheck(
            description="S001 is Rejected with Poor Quality, Late Delivery, and Low Reliability flags",
            passed=(
                str(s001_1a["compliance_status"]) == STATUS_REJECTED
                and FLAG_POOR_QUALITY_RISK in s001_flags_1a
                and FLAG_LATE_DELIVERY_RISK in s001_flags_1a
                and FLAG_LOW_RELIABILITY_RISK in s001_flags_1a
            ),
            detail=f"status={s001_1a['compliance_status']}, flags={s001_flags_1a}",
        ),
        VerificationCheck(
            description="S002 PrimeRetail Distributors is Recommended",
            passed=(
                result_1a.recommended_supplier is not None
                and str(result_1a.recommended_supplier["supplier_id"]) == "S002"
                and str(result_1a.recommended_supplier["compliance_status"]) == STATUS_RECOMMENDED
            ),
            detail=f"recommended={result_1a.recommended_supplier['supplier_id'] if result_1a.recommended_supplier else None}",
        ),
        VerificationCheck(
            description="Explanation names BudgetLink Supply and Poor Quality Risk",
            passed=(
                "BudgetLink Supply" in result_1a.explanation.summary_text
                and FLAG_POOR_QUALITY_RISK in result_1a.explanation.summary_text
            ),
            detail="verified in summary_text",
        ),
    ]
    _render_scenario_case(
        "Scenario 1A — Cheapest-Supplier Quality Trap (Balanced)",
        "P001",
        result_1a,
        checks_1a,
    )

    result_1b = evaluate_what_if_scenario(
        candidates,
        WhatIfScenario(
            quantity=100,
            weights={"cost": 80, "lead_time": 5, "quality": 10, "reliability": 5},
            max_allowed_days=7,
            strict_deadline=False,
        ),
    )
    checks_1b = [
        VerificationCheck(
            description="S001 reaches WSM Rank #1 under extreme 80% cost weight",
            passed=(
                str(result_1b.top_scored_supplier["supplier_id"]) == "S001"
                and abs(float(result_1b.top_scored_supplier["weighted_score"]) - 80.0) < 1e-6
            ),
            detail=(
                f"top_scored={result_1b.top_scored_supplier['supplier_id']}, "
                f"score={float(result_1b.top_scored_supplier['weighted_score']):.2f}"
            ),
        ),
        VerificationCheck(
            description="Screening rules still reject S001 and recommend Rank #2 S002",
            passed=(
                result_1b.recommended_supplier is not None
                and str(result_1b.recommended_supplier["supplier_id"]) == "S002"
                and int(result_1b.recommended_supplier["rank"]) == 2
            ),
            detail=(
                f"recommended={result_1b.recommended_supplier['supplier_id'] if result_1b.recommended_supplier else None}, "
                f"rank={result_1b.recommended_supplier['rank'] if result_1b.recommended_supplier else None}"
            ),
        ),
        VerificationCheck(
            description="Explanation reports BudgetLink Supply was bypassed",
            passed=(
                "BudgetLink Supply" in result_1b.explanation.summary_text
                and "bypassed" in result_1b.explanation.summary_text
            ),
            detail="verified in summary_text",
        ),
    ]
    _render_scenario_case(
        "Scenario 1B — Cheapest-Supplier Quality Trap (Extreme Cost 80/5/10/5)",
        "P001",
        result_1b,
        checks_1b,
    )

    return checks_1a + checks_1b


def verify_scenario_2() -> list[VerificationCheck]:
    candidates = get_supplier_candidates("P002")

    result_2a = evaluate_what_if_scenario(
        candidates,
        WhatIfScenario(
            quantity=149,
            preset_name="Balanced",
            max_allowed_days=7,
            strict_deadline=False,
        ),
    )
    s004_2a = _get_supplier_row(result_2a.evaluated_candidates, "S004")
    checks_2a = [
        VerificationCheck(
            description="At qty=149, S002 PrimeRetail Distributors is Rank #1 and Recommended",
            passed=(
                str(result_2a.top_scored_supplier["supplier_id"]) == "S002"
                and result_2a.recommended_supplier is not None
                and str(result_2a.recommended_supplier["supplier_id"]) == "S002"
            ),
            detail=f"rank_1={result_2a.top_scored_supplier['supplier_id']}",
        ),
        VerificationCheck(
            description="At qty=149, S004 is Rank #2 with no bulk discount applied",
            passed=(
                int(s004_2a["rank"]) == 2
                and not bool(s004_2a["discount_applied"])
            ),
            detail=f"rank={s004_2a['rank']}, discount_applied={s004_2a['discount_applied']}",
        ),
    ]
    _render_scenario_case(
        "Scenario 2A — Bulk-Discount Tipping Point (Below Threshold: qty=149)",
        "P002",
        result_2a,
        checks_2a,
    )

    result_2b = evaluate_what_if_scenario(
        candidates,
        WhatIfScenario(
            quantity=150,
            preset_name="Balanced",
            max_allowed_days=7,
            strict_deadline=False,
        ),
    )
    s004_2b = _get_supplier_row(result_2b.evaluated_candidates, "S004")
    s002_2b = _get_supplier_row(result_2b.evaluated_candidates, "S002")
    checks_2b = [
        VerificationCheck(
            description="At qty=150, S004 activates 18.0% bulk discount saving $607.50 (total $2,857.50)",
            passed=(
                bool(s004_2b["discount_applied"])
                and abs(float(s004_2b["effective_discount_pct"]) - 18.0) < 1e-6
                and abs(float(s004_2b["discount_savings"]) - 607.50) < 1e-6
                and abs(float(s004_2b["total_cost"]) - 2857.50) < 1e-6
            ),
            detail=(
                f"discount={s004_2b['effective_discount_pct']}%, "
                f"savings=${float(s004_2b['discount_savings']):,.2f}, "
                f"total=${float(s004_2b['total_cost']):,.2f}"
            ),
        ),
        VerificationCheck(
            description="At qty=150, S004 shifts to Rank #1 Recommended overtaking S002 at Rank #2",
            passed=(
                int(s004_2b["rank"]) == 1
                and int(s002_2b["rank"]) == 2
                and result_2b.recommended_supplier is not None
                and str(result_2b.recommended_supplier["supplier_id"]) == "S004"
            ),
            detail=f"S004_rank={s004_2b['rank']}, S002_rank={s002_2b['rank']}",
        ),
        VerificationCheck(
            description="Explanation cites 18.0% bulk discount and 150-unit threshold",
            passed=(
                "18.0% bulk discount" in result_2b.explanation.summary_text
                and "150-unit threshold" in result_2b.explanation.summary_text
            ),
            detail="verified in summary_text",
        ),
    ]
    _render_scenario_case(
        "Scenario 2B — Bulk-Discount Tipping Point (At Threshold: qty=150)",
        "P002",
        result_2b,
        checks_2b,
    )

    return checks_2a + checks_2b


def verify_scenario_3() -> list[VerificationCheck]:
    candidates = get_supplier_candidates("P003")

    result_3a = evaluate_what_if_scenario(
        candidates,
        WhatIfScenario(
            quantity=100,
            preset_name="Balanced",
            max_allowed_days=7,
            strict_deadline=False,
        ),
    )
    s006_3a = _get_supplier_row(result_3a.evaluated_candidates, "S006")
    checks_3a = [
        VerificationCheck(
            description="At 7d Balanced, S002 (5 days) is Rank #1 Recommended",
            passed=(
                result_3a.recommended_supplier is not None
                and str(result_3a.recommended_supplier["supplier_id"]) == "S002"
                and int(result_3a.recommended_supplier["rank"]) == 1
                and str(result_3a.recommended_supplier["compliance_status"]) == STATUS_RECOMMENDED
            ),
            detail=f"recommended={result_3a.recommended_supplier['supplier_id'] if result_3a.recommended_supplier else None}",
        ),
        VerificationCheck(
            description="Cheapest S006 (9 days) is Caution with Late Delivery Risk",
            passed=(
                str(s006_3a["compliance_status"]) == STATUS_CAUTION
                and FLAG_LATE_DELIVERY_RISK in tuple(s006_3a["risk_flags"])
            ),
            detail=f"status={s006_3a['compliance_status']}, flags={s006_3a['risk_flags']}",
        ),
    ]
    _render_scenario_case(
        "Scenario 3A — Speed-vs-Cost Trade-Off (Standard: Balanced, max_days=7, Soft)",
        "P003",
        result_3a,
        checks_3a,
    )

    result_3b = evaluate_what_if_scenario(
        candidates,
        WhatIfScenario(
            quantity=100,
            preset_name="Urgent Restock",
            max_allowed_days=4,
            strict_deadline=False,
        ),
    )
    slower_ids = ("S002", "S004", "S005", "S006")
    slower_caution_ok = all(
        str(_get_supplier_row(result_3b.evaluated_candidates, sid)["compliance_status"]) == STATUS_CAUTION
        and FLAG_LATE_DELIVERY_RISK in tuple(_get_supplier_row(result_3b.evaluated_candidates, sid)["risk_flags"])
        for sid in slower_ids
    )
    checks_3b = [
        VerificationCheck(
            description="Under Urgent Restock (4d, soft), S003 (2 days) shifts to Rank #1 Recommended",
            passed=(
                result_3b.recommended_supplier is not None
                and str(result_3b.recommended_supplier["supplier_id"]) == "S003"
                and int(result_3b.recommended_supplier["rank"]) == 1
                and str(result_3b.recommended_supplier["compliance_status"]) == STATUS_RECOMMENDED
            ),
            detail=f"recommended={result_3b.recommended_supplier['supplier_id'] if result_3b.recommended_supplier else None}",
        ),
        VerificationCheck(
            description="All 4 slower suppliers (S002, S004, S005, S006) are Caution with Late Delivery Risk",
            passed=(
                slower_caution_ok
                and result_3b.status_counts == {STATUS_RECOMMENDED: 1, STATUS_CAUTION: 4, STATUS_REJECTED: 0}
            ),
            detail=f"status_counts={result_3b.status_counts}",
        ),
    ]
    _render_scenario_case(
        "Scenario 3B — Speed-vs-Cost Trade-Off (Urgent Restock, max_days=4, Soft)",
        "P003",
        result_3b,
        checks_3b,
    )

    result_3c = evaluate_what_if_scenario(
        candidates,
        WhatIfScenario(
            quantity=100,
            preset_name="Urgent Restock",
            max_allowed_days=4,
            strict_deadline=True,
        ),
    )
    slower_rejected_ok = all(
        str(_get_supplier_row(result_3c.evaluated_candidates, sid)["compliance_status"]) == STATUS_REJECTED
        and FLAG_LATE_DELIVERY_RISK in tuple(_get_supplier_row(result_3c.evaluated_candidates, sid)["risk_flags"])
        for sid in slower_ids
    )
    checks_3c = [
        VerificationCheck(
            description="Under Urgent Restock (4d, strict), S003 remains Rank #1 Recommended",
            passed=(
                result_3c.recommended_supplier is not None
                and str(result_3c.recommended_supplier["supplier_id"]) == "S003"
                and int(result_3c.recommended_supplier["rank"]) == 1
            ),
            detail=f"recommended={result_3c.recommended_supplier['supplier_id'] if result_3c.recommended_supplier else None}",
        ),
        VerificationCheck(
            description="Strict Deadline escalates all 4 slower suppliers to Rejected",
            passed=(
                slower_rejected_ok
                and result_3c.status_counts == {STATUS_RECOMMENDED: 1, STATUS_CAUTION: 0, STATUS_REJECTED: 4}
            ),
            detail=f"status_counts={result_3c.status_counts}",
        ),
    ]
    _render_scenario_case(
        "Scenario 3C — Speed-vs-Cost Trade-Off (Urgent Restock, max_days=4, Strict)",
        "P003",
        result_3c,
        checks_3c,
    )

    return checks_3a + checks_3b + checks_3c


def verify_scenario_4() -> list[VerificationCheck]:
    candidates = get_supplier_candidates("P004")

    result_4a = evaluate_what_if_scenario(
        candidates,
        WhatIfScenario(
            quantity=100,
            preset_name="Balanced",
            budget_limit=7000.0,
            max_allowed_days=7,
            strict_deadline=False,
        ),
    )
    over_budget_top3_ok = all(
        str(_get_supplier_row(result_4a.evaluated_candidates, sid)["compliance_status"]) == STATUS_REJECTED
        and FLAG_OVER_BUDGET in tuple(_get_supplier_row(result_4a.evaluated_candidates, sid)["risk_flags"])
        for sid in ("S003", "S002", "S005")
    )
    s001_4a = _get_supplier_row(result_4a.evaluated_candidates, "S001")
    s001_flags_4a = tuple(s001_4a["risk_flags"])
    checks_4a = [
        VerificationCheck(
            description="Top 3 WSM suppliers (S003, S002, S005) are Rejected with Over Budget above $7,000",
            passed=over_budget_top3_ok,
            detail="S003=$7,240, S002=$7,960, S005=$8,380",
        ),
        VerificationCheck(
            description="Cheapest in-budget S001 ($6,100) is still Rejected for quality, lead time, and reliability",
            passed=(
                str(s001_4a["compliance_status"]) == STATUS_REJECTED
                and FLAG_POOR_QUALITY_RISK in s001_flags_4a
                and FLAG_LATE_DELIVERY_RISK in s001_flags_4a
                and FLAG_LOW_RELIABILITY_RISK in s001_flags_4a
            ),
            detail=f"status={s001_4a['compliance_status']}, flags={s001_flags_4a}",
        ),
        VerificationCheck(
            description="S006 ValueDirect Mart ($6,750, Rank #4) is Recommended and matched as in-budget alternative",
            passed=(
                result_4a.recommended_supplier is not None
                and str(result_4a.recommended_supplier["supplier_id"]) == "S006"
                and int(result_4a.recommended_supplier["rank"]) == 4
                and result_4a.in_budget_alternative is not None
                and str(result_4a.in_budget_alternative["supplier_id"]) == "S006"
            ),
            detail=(
                f"recommended={result_4a.recommended_supplier['supplier_id'] if result_4a.recommended_supplier else None}, "
                f"in_budget_alt={result_4a.in_budget_alternative['supplier_id'] if result_4a.in_budget_alternative else None}"
            ),
        ),
        VerificationCheck(
            description="Explanation names ValueDirect Mart as in-budget alternative and lists excluded candidates",
            passed=(
                result_4a.explanation.in_budget_alternative_name == "ValueDirect Mart"
                and "Over-budget candidates excluded" in result_4a.explanation.summary_text
            ),
            detail=f"in_budget_alternative_name={result_4a.explanation.in_budget_alternative_name}",
        ),
    ]
    _render_scenario_case(
        "Scenario 4A — Over-Budget Warning & In-Budget Fallback (budget=$7,000)",
        "P004",
        result_4a,
        checks_4a,
    )

    result_4b = evaluate_what_if_scenario(
        candidates,
        WhatIfScenario(
            quantity=100,
            preset_name="Balanced",
            budget_limit=6500.0,
            max_allowed_days=7,
            strict_deadline=False,
        ),
    )
    checks_4b = [
        VerificationCheck(
            description="At budget=$6,500, all 5 suppliers are Rejected with no compliant alternative",
            passed=(
                result_4b.status_counts[STATUS_REJECTED] == 5
                and result_4b.recommended_supplier is None
                and result_4b.in_budget_alternative is None
                and result_4b.explanation.recommended_status == STATUS_NO_COMPLIANT_SUPPLIER
            ),
            detail=(
                f"status_counts={result_4b.status_counts}, "
                f"recommended_status={result_4b.explanation.recommended_status}"
            ),
        ),
    ]
    _render_scenario_case(
        "Scenario 4B — Over-Budget Warning (No Compliant In-Budget Option: budget=$6,500)",
        "P004",
        result_4b,
        checks_4b,
    )

    return checks_4a + checks_4b


def run_all_scenario_verifications() -> int:
    print("Supplier Selection DSS — 4-Scenario CLI Verification")
    all_checks: list[VerificationCheck] = []
    all_checks.extend(verify_scenario_1())
    all_checks.extend(verify_scenario_2())
    all_checks.extend(verify_scenario_3())
    all_checks.extend(verify_scenario_4())

    passed_count = sum(1 for check in all_checks if check.passed)
    total_count = len(all_checks)
    print()
    print("=" * 96)
    print(f"Verification Summary: {passed_count}/{total_count} checks passed.")

    if passed_count != total_count:
        return 1
    return 0


def main() -> None:
    sys.exit(run_all_scenario_verifications())


if __name__ == "__main__":
    main()
