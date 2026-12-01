import math

CRITERION_KEYS: tuple[str, ...] = ("cost", "lead_time", "quality", "reliability")

WEIGHT_PRESETS: dict[str, dict[str, float]] = {
    "Balanced": {
        "cost": 0.35,
        "lead_time": 0.25,
        "quality": 0.25,
        "reliability": 0.15,
    },
    "Cost-Focused": {
        "cost": 0.55,
        "lead_time": 0.15,
        "quality": 0.20,
        "reliability": 0.10,
    },
    "Urgent Restock": {
        "cost": 0.15,
        "lead_time": 0.50,
        "quality": 0.20,
        "reliability": 0.15,
    },
    "Quality-First": {
        "cost": 0.15,
        "lead_time": 0.15,
        "quality": 0.45,
        "reliability": 0.25,
    },
}

DEFAULT_WEIGHTS: dict[str, float] = WEIGHT_PRESETS["Balanced"].copy()


def get_preset_weights(preset_name: str) -> dict[str, float]:
    if preset_name not in WEIGHT_PRESETS:
        raise ValueError(f"Unknown weight preset: {preset_name}")
    return WEIGHT_PRESETS[preset_name].copy()


def normalize_weights(weights: dict[str, float]) -> dict[str, float]:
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
