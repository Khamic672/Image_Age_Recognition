import numpy as np
from avatar_system.avatar_mapping.feature_normalizer import DEFAULT_WEIGHTS


def calculate_distance(user, avatar, weights=DEFAULT_WEIGHTS):
    weights = np.asarray(weights, dtype=float)
    if weights.shape != user.shape or not np.isfinite(weights).all() or (weights < 0).any() or weights.sum() <= 0:
        raise ValueError("Weights must match features, be nonnegative, and have a positive sum")
    return float(np.sqrt(np.sum(weights * (user - avatar) ** 2) / weights.sum()))
