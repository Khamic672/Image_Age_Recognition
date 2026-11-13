from avatar_system.avatar_mapping.feature_normalizer import normalize_features, DEFAULT_WEIGHTS
from avatar_system.avatar_mapping.distance_calculator import calculate_distance
from avatar_system.schemas.avatar_schema import Suggestion


def rank_avatars(features, candidates, weights=DEFAULT_WEIGHTS):
    user = normalize_features(features)
    scores = [Suggestion(avatar_id=a.avatar_id,
                         distance=calculate_distance(user, normalize_features(a.features), weights))
              for a in candidates]
    return sorted(scores, key=lambda item: (item.distance, item.avatar_id))


def select_avatar(ranked):
    return ranked[0] if ranked else None
