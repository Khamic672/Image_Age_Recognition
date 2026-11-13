import numpy as np
from avatar_system.face_processing.dimension_extractor import FEATURE_NAMES

# Engineering tolerances, not population statistics. Identical for faces and templates.
FEATURE_SCALES = np.array([0.20, 0.08, 0.05, 0.06, 0.08])
DEFAULT_WEIGHTS = np.array([2.0, 1.0, 1.0, 1.0, 1.0])


def normalize_features(features):
    values = np.array([features[name] for name in FEATURE_NAMES], dtype=float)
    if not np.isfinite(values).all() or (values <= 0).any():
        raise ValueError("All required feature ratios must be finite and positive")
    return values / FEATURE_SCALES
