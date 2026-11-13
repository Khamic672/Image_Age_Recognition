import numpy as np
from avatar_system.schemas.face_schema import FaceInputError

# Surface landmarks only. Jaw and forehead measurements are excluded pending validation.
LANDMARKS = {
    "face_width": (234, 454), "face_height": (10, 152),
    "left_eye": (33, 133), "right_eye": (362, 263),
    "nose_width": (98, 327), "mouth_width": (61, 291),
}
FEATURE_NAMES = ("face_aspect_ratio", "eye_distance_ratio", "eye_width_ratio",
                 "nose_width_ratio", "mouth_width_ratio")


def extract_dimensions(points: np.ndarray) -> dict[str, float]:
    def distance(pair):
        return float(np.linalg.norm(points[pair[0]] - points[pair[1]]))

    width = distance(LANDMARKS["face_width"])
    if width <= 1e-6:
        raise FaceInputError("insufficient_quality", "Face geometry is incomplete. Try another photo.")
    left = points[list(LANDMARKS["left_eye"])].mean(axis=0)
    right = points[list(LANDMARKS["right_eye"])].mean(axis=0)
    values = [distance(LANDMARKS["face_height"]) / width,
              float(np.linalg.norm(right - left)) / width,
              (distance(LANDMARKS["left_eye"]) + distance(LANDMARKS["right_eye"])) / (2 * width),
              distance(LANDMARKS["nose_width"]) / width,
              distance(LANDMARKS["mouth_width"]) / width]
    if not np.isfinite(values).all() or any(v <= 0 for v in values):
        raise FaceInputError("insufficient_quality", "Face geometry is incomplete. Try another photo.")
    return dict(zip(FEATURE_NAMES, values))
