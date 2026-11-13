import numpy as np
import pytest
from avatar_system.config import Settings
from avatar_system.avatar_mapping.avatar_library import load_avatar_library, filter_avatar_category
from avatar_system.avatar_mapping.avatar_matcher import rank_avatars
from avatar_system.avatar_mapping.distance_calculator import calculate_distance
from avatar_system.avatar_mapping.feature_normalizer import normalize_features


def test_identical_template_wins_and_unknown_category_searches_all():
    library, _ = load_avatar_library(Settings().catalog_path)
    candidates = filter_avatar_category(None, library)
    ranked = rank_avatars(library[0].features, candidates)
    assert len(ranked) == len(library)
    assert ranked[0].avatar_id == library[0].avatar_id
    assert ranked[0].distance == 0
    assert ranked == rank_avatars(library[0].features, list(reversed(candidates)))
    assert all(a.category == "feminine" for a in filter_avatar_category("feminine", library))


def test_ties_are_sorted_by_id():
    library, _ = load_avatar_library(Settings().catalog_path)
    duplicate = library[0].model_copy(update={"avatar_id": "aaa"})
    assert rank_avatars(library[0].features, [library[0], duplicate])[0].avatar_id == "aaa"


def test_weighted_rms_equation():
    assert calculate_distance(np.array([0., 0.]), np.array([3., 4.]), [2, 1]) == pytest.approx(np.sqrt(34 / 3))


@pytest.mark.parametrize("weights", [[0, 0], [-1, 1], [float("nan"), 1], [1]])
def test_invalid_weights(weights):
    with pytest.raises(ValueError):
        calculate_distance(np.zeros(2), np.ones(2), weights)


def test_missing_feature_is_not_silently_ignored():
    with pytest.raises(KeyError):
        normalize_features({"face_aspect_ratio": 1.3})
