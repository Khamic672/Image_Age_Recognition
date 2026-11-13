import numpy as np
import logging
from avatar_system.schemas.face_schema import FaceInputError, Mesh
from avatar_system.face_processing.dimension_extractor import LANDMARKS


def normalize_face(mesh: Mesh, width: int, height: int, max_yaw=20, max_pitch=20):
    points = mesh.landmarks
    if points.shape != (478, 3) or not np.isfinite(points).all():
        raise FaceInputError("insufficient_quality", "Face landmarks are incomplete.")
    matrix = mesh.transform
    if matrix.shape != (4, 4) or not np.isfinite(matrix).all():
        raise FaceInputError("insufficient_quality", "Face orientation is unavailable.")
    # Remove scale from the canonical-to-camera transform before extracting Euler angles.
    rotation = matrix[:3, :3]
    u, _, vt = np.linalg.svd(rotation)
    rotation = u @ vt
    yaw = np.degrees(np.arctan2(-rotation[2, 0], np.hypot(rotation[0, 0], rotation[1, 0])))
    pitch = np.degrees(np.arctan2(rotation[2, 1], rotation[2, 2]))
    logging.getLogger(__name__).debug("Step 5: orientation yaw=%.2f pitch=%.2f degrees; limits yaw=%.2f pitch=%.2f",
                                      yaw, pitch, max_yaw, max_pitch)
    if abs(yaw) > max_yaw or abs(pitch) > max_pitch:
        raise FaceInputError("excessive_rotation", "Look straight at the camera and try again.")
    indices = sorted({i for pair in LANDMARKS.values() for i in pair})
    if ((points[indices, :2] < 0) | (points[indices, :2] > 1)).any():
        raise FaceInputError("insufficient_quality", "Keep your whole face inside the photo.")
    # Pixel coordinates prevent distortion on non-square images.
    xy = points[:, :2] * [width, height]
    left = xy[list(LANDMARKS["left_eye"])].mean(axis=0)
    right = xy[list(LANDMARKS["right_eye"])].mean(axis=0)
    eye_axis = right - left
    if np.linalg.norm(eye_axis) < 5:
        raise FaceInputError("insufficient_quality", "Move closer and try another photo.")
    angle = np.arctan2(eye_axis[1], eye_axis[0])
    logging.getLogger(__name__).debug("Step 5: align roll=%.2f degrees; image aspect ratio corrected using %dx%d pixels",
                                      np.degrees(angle), width, height)
    c, s = np.cos(angle), np.sin(angle)
    return (xy - (left + right) / 2) @ np.array([[c, -s], [s, c]])
