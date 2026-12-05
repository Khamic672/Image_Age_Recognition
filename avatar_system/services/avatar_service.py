from base64 import b64encode
import logging

import cv2
import numpy as np
from time import perf_counter
from uuid import uuid4
from avatar_system.debug_logging import request_id
from avatar_system.face_processing.face_detector import decode_image, detect_face
from avatar_system.face_processing.face_normalizer import normalize_face
from avatar_system.face_processing.dimension_extractor import LANDMARKS, extract_dimensions
from avatar_system.face_processing.gender_classifier import classify_gender
from avatar_system.avatar_mapping.avatar_library import filter_avatar_category
from avatar_system.avatar_mapping.avatar_matcher import rank_avatars
from avatar_system.schemas.avatar_schema import AnalysisResponse, Suggestion
from avatar_system.schemas.face_schema import FaceInputError

logger = logging.getLogger(__name__)


def render_grid_overlay(image, landmarks):
    from mediapipe.tasks.python.vision.face_landmarker import FaceLandmarksConnections

    height, width = image.shape[:2]
    pixels = np.rint(landmarks[:, :2] * [width, height]).astype(np.int32)
    overlay = image.copy()
    edges = [[edge.start, edge.end] for edge in FaceLandmarksConnections.FACE_LANDMARKS_TESSELATION]
    cv2.polylines(overlay, pixels[edges], False, (126, 230, 186), 1, cv2.LINE_AA)
    for start, end in LANDMARKS.values():
        cv2.line(overlay, pixels[start], pixels[end], (37, 52, 47), 4, cv2.LINE_AA)
        cv2.line(overlay, pixels[start], pixels[end], (255, 214, 106), 2, cv2.LINE_AA)
    ok, jpeg = cv2.imencode(".jpg", cv2.cvtColor(overlay, cv2.COLOR_RGB2BGR))
    return b64encode(jpeg).decode("ascii") if ok else None


class AvatarService:
    def __init__(self, extractor, library, default_id, settings):
        self.extractor = extractor
        self.library = library
        self.default_id = default_id
        self.settings = settings

    def fallback(self, reason, message, detected=False, status="fallback", category=None):
        logger.debug("Step 9: fallback status=%s reason=%s face_detected=%s default_avatar=%s; remaining stages skipped",
                     status, reason, detected, self.default_id)
        return AnalysisResponse(status=status, reason=reason, message=message,
                                face_detected=detected, avatar_category=category,
                                suggestions=[Suggestion(avatar_id=self.default_id)])

    def suggest_avatar(self, data, category=None):
        token = request_id.set(uuid4().hex[:12])
        started = perf_counter()
        logger.debug("Step 1: image received bytes=%d requested_category=%s", len(data), category)
        try:
            result = self._process_image(data, category)
            logger.debug("Step 10: complete status=%s reason=%s face_detected=%s elapsed_ms=%.1f",
                         result.status, result.reason, result.face_detected, (perf_counter() - started) * 1000)
            return result
        except FaceInputError as exc:
            logger.debug("Step 10: rejected reason=%s message=%s elapsed_ms=%.1f; remaining stages skipped",
                         exc.reason, exc, (perf_counter() - started) * 1000)
            raise
        finally:
            request_id.reset(token)

    def _process_image(self, data, category=None):
        image = decode_image(data, self.settings.max_pixels)
        logger.debug("Step 2: validation/preprocessing passed output_size=%dx%d channels=%d",
                     image.shape[1], image.shape[0], image.shape[2])
        if self.extractor is None:
            return self.fallback("model_unavailable", "Photo analysis is unavailable. Choose an avatar below.",
                                 status="error", category=category)
        detected = False
        try:
            logger.debug("Step 3: running MediaPipe face detection and mesh inference")
            meshes = self.extractor.extract_mesh(image)
            detected = detect_face(meshes)
            logger.debug("Step 3: face_detected=%s face_count=%d", detected, len(meshes))
            if not detected:
                return self.fallback("no_face", "No face found. Try another photo or choose an avatar.", category=category)
            if len(meshes) > 1:
                return self.fallback("multiple_faces", "Use a photo with just one person.", True, "retry", category)
            logger.debug("Step 4: mesh landmark_count=%d coordinate_shape=%s transform_shape=%s",
                         len(meshes[0].landmarks), meshes[0].landmarks.shape, meshes[0].transform.shape)
            points = normalize_face(meshes[0], image.shape[1], image.shape[0],
                                    self.settings.max_yaw, self.settings.max_pitch)
            dimensions = extract_dimensions(points)
            logger.debug("Step 6: dimension_map=%s", {key: round(value, 6) for key, value in dimensions.items()})
            override = category is not None
            category = category or classify_gender(image)
            logger.debug("Step 7: category=%s source=%s", category,
                         "user_override" if override else "classifier_unavailable; searching_all_categories")
            candidates = filter_avatar_category(category, self.library)
            logger.debug("Step 8: matching candidate_count=%d max_distance=%.4f", len(candidates), self.settings.max_distance)
            ranked = rank_avatars(dimensions, candidates)
            logger.debug("Step 8: ranked_distances=%s", [(item.avatar_id, round(item.distance, 6)) for item in ranked])
            grid_overlay = render_grid_overlay(image, meshes[0].landmarks)
            if not ranked or ranked[0].distance > self.settings.max_distance:
                result = self.fallback("no_suitable_avatar", "No close match found. Choose an avatar below.", True, category=category)
                result.dimension_map = dimensions
                result.grid_overlay = grid_overlay
                return result
            logger.debug("Step 9: selected_avatar=%s distance=%.6f suggestion_count=%d",
                         ranked[0].avatar_id, ranked[0].distance, min(3, len(ranked)))
            return AnalysisResponse(status="success", message="Face detected. Face mesh validated and five facial proportions measured. Your suggested avatar is ready; accept it or choose another.",
                                    face_detected=True, avatar_category=category,
                                    dimension_map=dimensions, grid_overlay=grid_overlay, suggestions=ranked[:3])
        except FaceInputError as exc:
            return self.fallback(exc.reason, str(exc), detected,
                                 "retry" if exc.reason == "excessive_rotation" else "fallback", category)
        except Exception:
            # Inference is an external native boundary. Keep manual selection usable on failure.
            logger.exception("Avatar analysis failed")
            return self.fallback("processing_failure", "Photo analysis failed. Try again or choose an avatar.",
                                 detected, "error", category)
