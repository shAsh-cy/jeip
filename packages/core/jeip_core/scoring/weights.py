"""Weight configurations for overall quality scoring.

Defines the mathematical weights allocated to each quality sub-score category.
All values are validated at import time to guarantee they sum to exactly 1.0 (100%).
"""

import math

# Programmatic weights for sub-score categories
COMPLETENESS_WEIGHT = 0.35
CLARITY_WEIGHT = 0.25
ACTIONABILITY_WEIGHT = 0.15
REPRODUCIBILITY_WEIGHT = 0.15
SPECIFICITY_WEIGHT = 0.10

# Access mapping for programmatic score aggregators
WEIGHTS = {
    "completeness": COMPLETENESS_WEIGHT,
    "clarity": CLARITY_WEIGHT,
    "actionability": ACTIONABILITY_WEIGHT,
    "reproducibility": REPRODUCIBILITY_WEIGHT,
    "specificity": SPECIFICITY_WEIGHT,
}

# Strict import-time validation to catch incorrect configurations early
total_weight = sum(WEIGHTS.values())
assert math.isclose(total_weight, 1.0), (
    f"Platform weights configuration is corrupted: must sum to 1.0, got {total_weight}"
)
