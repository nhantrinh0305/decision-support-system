from dataclasses import dataclass
import math

import pandas as pd

from src.knowledge_base.rule_engine import (
    FLAG_OVER_BUDGET,
    STATUS_CAUTION,
    STATUS_RECOMMENDED,
    ScreeningRulesConfig,
    _validate_required_columns,
    find_best_in_budget_alternative,
    select_recommended_supplier,
)

CRITERION_KEYS: tuple[str, ...] = ("cost", "lead_time", "quality", "reliability")

CRITERION_LABELS: dict[str, str] = {
    "cost": "Cost",
    "lead_time": "Lead Time",
    "quality": "Quality",
    "reliability": "Reliability",
}

CRITERION_SCORE_COLUMNS: dict[str, str] = {
    "cost": "cost_score",
    "lead_time": "lead_time_score",
    "quality": "quality_score",
    "reliability": "reliability_score",
}

DEFAULT_EXPLAINER_WEIGHTS: dict[str, float] = {
    "cost": 0.35,
    "lead_time": 0.25,
    "quality": 0.25,
    "reliability": 0.15,
}

STATUS_NO_COMPLIANT_SUPPLIER: str = "No Compliant Supplier"

REQUIRED_EXPLANATION_COLUMNS: tuple[str, ...] = (
    "supplier_name",
    "total_cost",
    "lead_time_days",
    "defect_rate_pct",
    "weighted_score",
    "rank",
    "compliance_status",
    "risk_flags",
    "rule_reasons",
)


@dataclass(frozen=True)
class RecommendationExplanation:
    headline: str
    recommended_supplier_id: str | None
    recommended_supplier_name: str | None
    recommended_status: str
    top_scored_supplier_name: str
    in_budget_alternative_name: str | None
    primary_reason: str
    tradeoff_notes: tuple[str, ...]
    summary_text: str


def _normalize_explanation_weights(
    weights: dict[str, float] | None,
) -> dict[str, float]:
    if weights is None:
        return DEFAULT_EXPLAINER_WEIGHTS.copy()

    expected_keys = set(CRITERION_KEYS)
    if set(weights.keys()) != expected_keys:
        expected_list = ", ".join(CRITERION_KEYS)
        raise ValueError(f"weights must contain exact keys: {expected_list}")

    cleaned_weights: dict[str, float] = {}
    for key in CRITERION_KEYS:
        raw_value = weights[key]
        if isinstance(raw_value, bool):
            raise ValueError(f"weight for '{key}' must be numeric, got bool")
        try:
            numeric_value = float(raw_value)
        except (TypeError, ValueError) as error:
            raise ValueError(f"weight for '{key}' must be numeric") from error
        if not math.isfinite(numeric_value):
            raise ValueError(f"weight for '{key}' must be finite")
        if numeric_value < 0.0:
            raise ValueError(f"weight for '{key}' must be >= 0")
        cleaned_weights[key] = numeric_value

    total_weight = sum(cleaned_weights.values())
    if total_weight == 0.0:
        equal_weight = 1.0 / len(CRITERION_KEYS)
        return {key: equal_weight for key in CRITERION_KEYS}

    return {key: cleaned_weights[key] / total_weight for key in CRITERION_KEYS}


def _format_criterion_detail(
    criterion_key: str,
    supplier_row: dict[str, object],
    normalized_weights: dict[str, float],
) -> str:
    weight_pct = normalized_weights[criterion_key] * 100.0
    if criterion_key == "cost":
        total_cost = float(supplier_row["total_cost"])
        return f"Cost ({weight_pct:.0f}%, ${total_cost:,.2f})"
    if criterion_key == "lead_time":
        lead_time_days = int(supplier_row["lead_time_days"])
        return f"Lead Time ({weight_pct:.0f}%, {lead_time_days} days)"
    if criterion_key == "quality":
        defect_rate_pct = float(supplier_row["defect_rate_pct"])
        return f"Quality ({weight_pct:.0f}%, {defect_rate_pct:.1f}% defect rate)"
    if "raw_reliability" in supplier_row and supplier_row["raw_reliability"] is not None:
        reliability_pct = float(supplier_row["raw_reliability"]) * 100.0
        return f"Reliability ({weight_pct:.0f}%, {reliability_pct:.1f}% reliability)"
    return f"Reliability ({weight_pct:.0f}%)"


def _format_supplier_strengths(
    supplier_row: dict[str, object],
    normalized_weights: dict[str, float],
) -> str:
    has_all_score_columns = all(
        score_column in supplier_row and supplier_row[score_column] is not None
        for score_column in CRITERION_SCORE_COLUMNS.values()
    )

    if has_all_score_columns:
        ranked_criteria = sorted(
            CRITERION_KEYS,
            key=lambda key: (
                normalized_weights[key] * float(supplier_row[CRITERION_SCORE_COLUMNS[key]]),
                normalized_weights[key],
            ),
            reverse=True,
        )
    else:
        ranked_criteria = sorted(
            CRITERION_KEYS,
            key=lambda key: normalized_weights[key],
            reverse=True,
        )

    top_two = ranked_criteria[:2]
    first_detail = _format_criterion_detail(top_two[0], supplier_row, normalized_weights)
    second_detail = _format_criterion_detail(top_two[1], supplier_row, normalized_weights)
    return f"{first_detail} and {second_detail}"


def _is_same_supplier(
    first_row: dict[str, object],
    second_row: dict[str, object],
) -> bool:
    if (
        "supplier_id" in first_row
        and "supplier_id" in second_row
        and first_row["supplier_id"] is not None
        and second_row["supplier_id"] is not None
    ):
        return str(first_row["supplier_id"]) == str(second_row["supplier_id"])
    return (
        str(first_row["supplier_name"]) == str(second_row["supplier_name"])
        and int(first_row["rank"]) == int(second_row["rank"])
    )


def _format_flags_and_reasons(row: dict[str, object]) -> str:
    flags = tuple(row["risk_flags"])
    reasons = tuple(row["rule_reasons"])
    flags_text = ", ".join(str(flag) for flag in flags)
    reasons_text = "; ".join(str(reason) for reason in reasons)
    if flags_text and reasons_text:
        return f"{flags_text} ({reasons_text})"
    if flags_text:
        return flags_text
    if reasons_text:
        return reasons_text
    return "screening rule violation"


def generate_recommendation_explanation(
    screened_candidates: pd.DataFrame,
    weights: dict[str, float] | None = None,
    config: ScreeningRulesConfig | None = None,
) -> RecommendationExplanation:
    _validate_required_columns(screened_candidates, REQUIRED_EXPLANATION_COLUMNS)

    active_config = ScreeningRulesConfig() if config is None else config
    normalized_weights = _normalize_explanation_weights(weights)

    records = [
        dict(record)
        for record in screened_candidates.to_dict(orient="records")
    ]
    sorted_records = sorted(records, key=lambda record: int(record["rank"]))
    top_scored_row = sorted_records[0]
    top_scored_name = str(top_scored_row["supplier_name"])

    recommended_row = select_recommended_supplier(screened_candidates)
    over_budget_rows = [
        record
        for record in sorted_records
        if FLAG_OVER_BUDGET in tuple(record["risk_flags"])
    ]
    in_budget_alternative = (
        find_best_in_budget_alternative(screened_candidates, active_config.budget_limit)
        if active_config.budget_limit is not None and over_budget_rows
        else None
    )
    in_budget_alternative_name = (
        None
        if in_budget_alternative is None
        else str(in_budget_alternative["supplier_name"])
    )

    tradeoff_notes: list[str] = []

    if recommended_row is not None:
        recommended_id = (
            str(recommended_row["supplier_id"])
            if "supplier_id" in recommended_row
            and recommended_row["supplier_id"] is not None
            else None
        )
        recommended_name = str(recommended_row["supplier_name"])
        recommended_status = str(recommended_row["compliance_status"])
        recommended_rank = int(recommended_row["rank"])
        recommended_score = float(recommended_row["weighted_score"])
        recommended_cost = float(recommended_row["total_cost"])
        recommended_days = int(recommended_row["lead_time_days"])
        recommended_defect = float(recommended_row["defect_rate_pct"])

        if recommended_status == STATUS_RECOMMENDED:
            headline = (
                f"Recommended Supplier: {recommended_name} "
                f"(WSM Score: {recommended_score:.2f}/100)"
            )
        else:
            headline = (
                f"Caution Recommendation: {recommended_name} "
                f"(WSM Score: {recommended_score:.2f}/100)"
            )

        strengths_text = _format_supplier_strengths(
            recommended_row,
            normalized_weights,
        )
        primary_reason = (
            f"{recommended_name} is recommended at rank #{recommended_rank} "
            f"with a WSM score of {recommended_score:.2f}/100 and status {recommended_status}, "
            f"driven by {strengths_text} "
            f"(Total Cost: ${recommended_cost:,.2f}, Lead Time: {recommended_days} days, "
            f"Defect Rate: {recommended_defect:.1f}%)."
        )

        if bool(recommended_row.get("discount_applied", False)):
            discount_pct = float(recommended_row.get("effective_discount_pct", 0.0))
            discount_savings = float(recommended_row.get("discount_savings", 0.0))
            discount_min_qty = recommended_row.get("discount_min_qty")
            if discount_min_qty is not None:
                tradeoff_notes.append(
                    f"{recommended_name} qualified for a {discount_pct:.1f}% bulk discount "
                    f"(saving ${discount_savings:,.2f} by meeting the {int(discount_min_qty)}-unit threshold)."
                )
            else:
                tradeoff_notes.append(
                    f"{recommended_name} qualified for a {discount_pct:.1f}% bulk discount "
                    f"(saving ${discount_savings:,.2f})."
                )

        if not _is_same_supplier(top_scored_row, recommended_row):
            top_status = str(top_scored_row["compliance_status"])
            top_score = float(top_scored_row["weighted_score"])
            top_cost = float(top_scored_row["total_cost"])
            top_details = _format_flags_and_reasons(top_scored_row)
            tradeoff_notes.append(
                f"Top WSM candidate {top_scored_name} (Rank #1, {top_score:.2f}/100, "
                f"${top_cost:,.2f}) was bypassed with status {top_status} due to {top_details}."
            )

        for candidate in sorted_records:
            if _is_same_supplier(candidate, recommended_row):
                continue
            if not _is_same_supplier(top_scored_row, recommended_row) and _is_same_supplier(
                candidate, top_scored_row
            ):
                continue
            candidate_cost = float(candidate["total_cost"])
            candidate_status = str(candidate["compliance_status"])
            if candidate_cost < recommended_cost and candidate_status != STATUS_RECOMMENDED:
                candidate_name = str(candidate["supplier_name"])
                cost_gap_pct = (
                    ((recommended_cost - candidate_cost) / recommended_cost) * 100.0
                    if recommended_cost > 0.0
                    else 0.0
                )
                candidate_details = _format_flags_and_reasons(candidate)
                tradeoff_notes.append(
                    f"Cheaper candidate {candidate_name} (${candidate_cost:,.2f} vs. "
                    f"${recommended_cost:,.2f}, {cost_gap_pct:.1f}% cheaper) received status "
                    f"{candidate_status} due to {candidate_details}."
                )

        if recommended_status == STATUS_CAUTION:
            caution_reasons = "; ".join(
                str(reason) for reason in tuple(recommended_row["rule_reasons"])
            )
            tradeoff_notes.append(
                f"Caution notice: {recommended_name} triggered {caution_reasons}. "
                "Enable Strict Deadline to reject late deliveries."
            )
    else:
        recommended_id = None
        recommended_name = None
        recommended_status = STATUS_NO_COMPLIANT_SUPPLIER
        headline = "No Compliant Supplier Available"

        top_score = float(top_scored_row["weighted_score"])
        top_details = _format_flags_and_reasons(top_scored_row)
        primary_reason = (
            f"All {len(sorted_records)} candidate suppliers were Rejected by active screening rules; "
            f"rank #1 WSM candidate {top_scored_name} ({top_score:.2f}/100) was rejected for {top_details}."
        )

        for candidate in sorted_records:
            candidate_name = str(candidate["supplier_name"])
            candidate_rank = int(candidate["rank"])
            candidate_cost = float(candidate["total_cost"])
            candidate_details = _format_flags_and_reasons(candidate)
            tradeoff_notes.append(
                f"Rank #{candidate_rank} {candidate_name} (${candidate_cost:,.2f}) was Rejected: "
                f"{candidate_details}."
            )

        tradeoff_notes.append(
            "Consider increasing the budget cap, extending the maximum allowed lead time, "
            "relaxing the reliability threshold, or disabling Strict Deadline to identify a viable supplier."
        )

    if active_config.budget_limit is not None and over_budget_rows:
        over_budget_names = ", ".join(
            f"{str(row['supplier_name'])} (${float(row['total_cost']):,.2f})"
            for row in over_budget_rows
        )
        if in_budget_alternative is not None:
            alt_name = str(in_budget_alternative["supplier_name"])
            alt_cost = float(in_budget_alternative["total_cost"])
            alt_score = float(in_budget_alternative["weighted_score"])
            alt_status = str(in_budget_alternative["compliance_status"])
            tradeoff_notes.append(
                f"Over-budget candidates excluded above ${active_config.budget_limit:,.2f}: "
                f"{over_budget_names}. Best compliant alternative within budget: {alt_name} "
                f"(${alt_cost:,.2f}, WSM Score: {alt_score:.2f}/100, Status: {alt_status})."
            )
        else:
            tradeoff_notes.append(
                f"Over-budget candidates excluded above ${active_config.budget_limit:,.2f}: "
                f"{over_budget_names}. No compliant supplier fits within the "
                f"${active_config.budget_limit:,.2f} budget cap."
            )

    summary_parts = [primary_reason, *tradeoff_notes]
    summary_text = " ".join(summary_parts)

    return RecommendationExplanation(
        headline=headline,
        recommended_supplier_id=recommended_id,
        recommended_supplier_name=recommended_name,
        recommended_status=recommended_status,
        top_scored_supplier_name=top_scored_name,
        in_budget_alternative_name=in_budget_alternative_name,
        primary_reason=primary_reason,
        tradeoff_notes=tuple(tradeoff_notes),
        summary_text=summary_text,
    )
