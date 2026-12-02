from dataclasses import dataclass

import pandas as pd

from src.knowledge_base import (
    DEFAULT_MAX_ALLOWED_DAYS,
    DEFAULT_MAX_DEFECT_RATE_PCT,
    DEFAULT_MIN_RELIABILITY,
    DEFAULT_STRICT_DEADLINE,
    FLAG_OVER_BUDGET,
    STATUS_CAUTION,
    STATUS_RECOMMENDED,
    STATUS_REJECTED,
    RecommendationExplanation,
    ScreeningRulesConfig,
    find_best_in_budget_alternative,
    generate_recommendation_explanation,
    screen_supplier_candidates,
    select_recommended_supplier,
)
from src.model_management.presets import (
    DEFAULT_WEIGHTS,
    get_preset_weights,
    normalize_weights,
)
from src.model_management.wsm_scorer import score_supplier_candidates


@dataclass(frozen=True)
class WhatIfScenario:
    quantity: int = 100
    weights: dict[str, float] | None = None
    preset_name: str | None = None
    max_allowed_days: int | None = DEFAULT_MAX_ALLOWED_DAYS
    budget_limit: float | None = None
    strict_deadline: bool = DEFAULT_STRICT_DEADLINE
    max_defect_rate_pct: float = DEFAULT_MAX_DEFECT_RATE_PCT
    min_reliability: float | None = DEFAULT_MIN_RELIABILITY

    def __post_init__(self) -> None:
        if (
            isinstance(self.quantity, bool)
            or not isinstance(self.quantity, int)
            or self.quantity <= 0
        ):
            raise ValueError(f"quantity must be a positive integer, got {self.quantity}")

        if self.weights is not None and self.preset_name is not None:
            raise ValueError("Specify either weights or preset_name, not both")

        if self.preset_name is not None:
            get_preset_weights(self.preset_name)

        if self.weights is not None:
            normalize_weights(self.weights)
            object.__setattr__(self, "weights", dict(self.weights))

        self.to_rules_config()

    def resolve_weights(self) -> dict[str, float]:
        if self.weights is not None:
            return normalize_weights(self.weights)
        if self.preset_name is not None:
            return get_preset_weights(self.preset_name)
        return DEFAULT_WEIGHTS.copy()

    def to_rules_config(self) -> ScreeningRulesConfig:
        return ScreeningRulesConfig(
            max_defect_rate_pct=self.max_defect_rate_pct,
            max_allowed_days=self.max_allowed_days,
            budget_limit=self.budget_limit,
            min_reliability=self.min_reliability,
            strict_deadline=self.strict_deadline,
        )


@dataclass(frozen=True)
class WhatIfEvaluationResult:
    scenario: WhatIfScenario
    normalized_weights: dict[str, float]
    rules_config: ScreeningRulesConfig
    evaluated_candidates: pd.DataFrame
    top_scored_supplier: dict[str, object]
    recommended_supplier: dict[str, object] | None
    in_budget_alternative: dict[str, object] | None
    explanation: RecommendationExplanation
    status_counts: dict[str, int]


def evaluate_what_if_scenario(
    candidates: pd.DataFrame,
    scenario: WhatIfScenario | None = None,
) -> WhatIfEvaluationResult:
    active_scenario = WhatIfScenario() if scenario is None else scenario
    normalized_weights = active_scenario.resolve_weights()
    rules_config = active_scenario.to_rules_config()

    scored_candidates = score_supplier_candidates(
        candidates,
        quantity=active_scenario.quantity,
        weights=normalized_weights,
    )
    evaluated_candidates = screen_supplier_candidates(
        scored_candidates,
        config=rules_config,
    )

    top_scored_supplier = dict(evaluated_candidates.iloc[0].to_dict())
    recommended_supplier = select_recommended_supplier(evaluated_candidates)

    has_over_budget = any(
        FLAG_OVER_BUDGET in tuple(flags)
        for flags in evaluated_candidates["risk_flags"]
    )
    in_budget_alternative = (
        find_best_in_budget_alternative(evaluated_candidates, rules_config.budget_limit)
        if rules_config.budget_limit is not None and has_over_budget
        else None
    )

    explanation = generate_recommendation_explanation(
        evaluated_candidates,
        weights=normalized_weights,
        config=rules_config,
    )

    status_counts = {
        STATUS_RECOMMENDED: int(
            (evaluated_candidates["compliance_status"] == STATUS_RECOMMENDED).sum()
        ),
        STATUS_CAUTION: int(
            (evaluated_candidates["compliance_status"] == STATUS_CAUTION).sum()
        ),
        STATUS_REJECTED: int(
            (evaluated_candidates["compliance_status"] == STATUS_REJECTED).sum()
        ),
    }

    return WhatIfEvaluationResult(
        scenario=active_scenario,
        normalized_weights=normalized_weights,
        rules_config=rules_config,
        evaluated_candidates=evaluated_candidates,
        top_scored_supplier=top_scored_supplier,
        recommended_supplier=recommended_supplier,
        in_budget_alternative=in_budget_alternative,
        explanation=explanation,
        status_counts=status_counts,
    )
