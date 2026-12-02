import argparse

import pandas as pd

from src.data_management import get_supplier_candidates, list_products
from src.knowledge_base import (
    STATUS_CAUTION,
    STATUS_RECOMMENDED,
    STATUS_REJECTED,
)
from src.model_management import (
    CRITERION_KEYS,
    WEIGHT_PRESETS,
    WhatIfEvaluationResult,
    WhatIfScenario,
    evaluate_what_if_scenario,
)


def format_weights_summary(weights: dict[str, float]) -> str:
    return (
        f"Cost {weights['cost'] * 100:.1f}% | "
        f"Lead Time {weights['lead_time'] * 100:.1f}% | "
        f"Quality {weights['quality'] * 100:.1f}% | "
        f"Reliability {weights['reliability'] * 100:.1f}%"
    )


def parse_weights_argument(raw_weights: str) -> dict[str, float]:
    parts = [part.strip() for part in raw_weights.split(",")]
    if len(parts) != len(CRITERION_KEYS):
        expected_order = ",".join(CRITERION_KEYS)
        raise ValueError(
            f"--weights must contain exactly 4 comma-separated numbers ({expected_order})"
        )
    parsed: dict[str, float] = {}
    for key, part in zip(CRITERION_KEYS, parts):
        try:
            parsed[key] = float(part)
        except ValueError as error:
            raise ValueError(
                f"Invalid numeric weight '{part}' for criterion '{key}'"
            ) from error
    return parsed


def format_comparison_table(evaluated_candidates: pd.DataFrame) -> str:
    headers = [
        "Rank",
        "Supplier",
        "Total Cost ($)",
        "Discount",
        "Lead Time (d)",
        "Defect (%)",
        "Reliability",
        "WSM Score",
        "Status",
        "Risk Flags",
    ]
    rows: list[list[str]] = []
    for row in evaluated_candidates.itertuples(index=False):
        discount_text = (
            f"{row.effective_discount_pct:.1f}%"
            if bool(row.discount_applied)
            else "None"
        )
        rows.append(
            [
                str(row.rank),
                str(row.supplier_name),
                f"${row.total_cost:,.2f}",
                discount_text,
                str(int(row.lead_time_days)),
                f"{row.defect_rate_pct:.1f}%",
                f"{row.raw_reliability * 100:.1f}%",
                f"{row.weighted_score:.2f}",
                str(row.compliance_status),
                str(row.risk_flags_text),
            ]
        )

    widths = [
        max(len(header), *(len(record[index]) for record in rows))
        for index, header in enumerate(headers)
    ]
    right_aligned = {0, 2, 3, 4, 5, 6, 7}

    def format_line(values: list[str]) -> str:
        cells = [
            value.rjust(widths[index])
            if index in right_aligned
            else value.ljust(widths[index])
            for index, value in enumerate(values)
        ]
        return " | ".join(cells)

    separator = "-+-".join("-" * width for width in widths)
    lines = [format_line(headers), separator]
    lines.extend(format_line(record) for record in rows)
    return "\n".join(lines)


def format_evaluation_summary(result: WhatIfEvaluationResult) -> str:
    lines = [
        result.explanation.headline,
        (
            f"Status Breakdown: "
            f"{STATUS_RECOMMENDED}: {result.status_counts[STATUS_RECOMMENDED]} | "
            f"{STATUS_CAUTION}: {result.status_counts[STATUS_CAUTION]} | "
            f"{STATUS_REJECTED}: {result.status_counts[STATUS_REJECTED]}"
        ),
        f"Primary Reason: {result.explanation.primary_reason}",
    ]
    for note in result.explanation.tradeoff_notes:
        lines.append(f"- {note}")
    return "\n".join(lines)


def build_argument_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Supplier Selection DSS"
    )
    parser.add_argument(
        "--product-id",
        type=str,
        default=None,
        help="Optional product ID to evaluate (defaults to all available products).",
    )
    parser.add_argument(
        "--quantity",
        type=int,
        default=100,
        help="Order quantity in units (default: 100).",
    )
    parser.add_argument(
        "--preset",
        type=str,
        choices=tuple(WEIGHT_PRESETS.keys()),
        default="Balanced",
        help="Criterion weight preset (default: Balanced).",
    )
    parser.add_argument(
        "--weights",
        type=str,
        default=None,
        help="Custom comma-separated weights: cost,lead_time,quality,reliability (overrides --preset).",
    )
    parser.add_argument(
        "--budget-limit",
        type=float,
        default=None,
        help="Optional maximum total order budget in USD.",
    )
    parser.add_argument(
        "--max-days",
        type=int,
        default=7,
        help="Maximum allowed delivery lead time in days (default: 7).",
    )
    parser.add_argument(
        "--strict-deadline",
        action="store_true",
        default=False,
        help="Treat lead_time_days > max_days as Rejected instead of Caution.",
    )
    return parser


def run_cli(
    product_id: str | None = None,
    quantity: int = 100,
    preset: str = "Balanced",
    weights: str | None = None,
    budget_limit: float | None = None,
    max_days: int = 7,
    strict_deadline: bool = False,
) -> None:
    if weights is not None:
        parsed_weights = parse_weights_argument(weights)
        scenario = WhatIfScenario(
            quantity=quantity,
            weights=parsed_weights,
            preset_name=None,
            max_allowed_days=max_days,
            budget_limit=budget_limit,
            strict_deadline=strict_deadline,
        )
        weight_source = "Custom"
    else:
        scenario = WhatIfScenario(
            quantity=quantity,
            weights=None,
            preset_name=preset,
            max_allowed_days=max_days,
            budget_limit=budget_limit,
            strict_deadline=strict_deadline,
        )
        weight_source = f"Preset ({preset})"

    products = list_products()
    if product_id is not None:
        selected_products = products[products["product_id"] == product_id]
        if selected_products.empty:
            raise ValueError(f"Unknown product_id: {product_id}")
    else:
        selected_products = products

    active_weights = scenario.resolve_weights()
    budget_text = (
        f"${budget_limit:,.2f}" if budget_limit is not None else "No Cap"
    )
    deadline_mode = "Strict (Rejected)" if strict_deadline else "Soft (Caution)"

    print("Supplier Selection DSS — What-If Evaluation")
    print(f"Order Quantity: {quantity} units | Budget Cap: {budget_text}")
    print(f"Max Lead Time: {max_days} days ({deadline_mode})")
    print(f"Active Weights [{weight_source}]: {format_weights_summary(active_weights)}")

    for product in selected_products.itertuples(index=False):
        candidates = get_supplier_candidates(str(product.product_id))
        result = evaluate_what_if_scenario(candidates, scenario)
        print()
        print(f"Product: {product.product_id} — {product.name} ({product.category})")
        print(format_comparison_table(result.evaluated_candidates))
        print(format_evaluation_summary(result))


def main() -> None:
    parser = build_argument_parser()
    arguments = parser.parse_args()
    run_cli(
        product_id=arguments.product_id,
        quantity=arguments.quantity,
        preset=arguments.preset,
        weights=arguments.weights,
        budget_limit=arguments.budget_limit,
        max_days=arguments.max_days,
        strict_deadline=arguments.strict_deadline,
    )


if __name__ == "__main__":
    main()
