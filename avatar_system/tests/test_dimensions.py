import numpy as np
import pytest
from avatar_system.face_processing.dimension_extractor import extract_dimensions
from avatar_system.face_processing.face_normalizer import normalize_face
from avatar_system.schemas.face_schema import Mesh, FaceInputError


def test_known_ratios_and_scale_translation_invariance(mesh):
    points = normalize_face(mesh, 200, 220)
    actual = extract_dimensions(points)
    assert actual == pytest.approx({"face_aspect_ratio": 1.25, "eye_distance_ratio": .44,
                                    "eye_width_ratio": .21, "nose_width_ratio": .25,
                                    "mouth_width_ratio": .40})
    assert extract_dimensions(points * 3 + [25, -70]) == pytest.approx(actual)


def test_non_square_images_and_roll(mesh):
    reference = extract_dimensions(normalize_face(mesh, 200, 220))
    pixel = mesh.landmarks[:, :2] * [200, 220]
    angle = np.radians(25)
    rotation = np.array([[np.cos(angle), -np.sin(angle)], [np.sin(angle), np.cos(angle)]])
    pixel = (pixel - [100, 110]) @ rotation + [200, 150]
    rotated = mesh.landmarks.copy()
    rotated[:, :2] = pixel / [400, 300]
    aligned = normalize_face(Mesh(rotated, np.eye(4)), 400, 300)
    assert extract_dimensions(aligned) == pytest.approx(reference)
    assert abs(aligned[33:34, 1].mean() - aligned[263:264, 1].mean()) < 1e-8


@pytest.mark.parametrize("axis", ["yaw", "pitch"])
def test_reject_out_of_plane_rotation(mesh, axis):
    c, s = np.cos(np.radians(30)), np.sin(np.radians(30))
    mesh.transform[:3, :3] = ([[c, 0, s], [0, 1, 0], [-s, 0, c]] if axis == "yaw"
                              else [[1, 0, 0], [0, c, -s], [0, s, c]])
    with pytest.raises(FaceInputError, match="Look straight"):
        normalize_face(mesh, 200, 220)


def test_incomplete_landmarks(mesh):
    mesh.landmarks = mesh.landmarks[:100]
    with pytest.raises(FaceInputError):
        normalize_face(mesh, 200, 220)


def test_degenerate_dimensions():
    with pytest.raises(FaceInputError):
        extract_dimensions(np.zeros((478, 2)))
