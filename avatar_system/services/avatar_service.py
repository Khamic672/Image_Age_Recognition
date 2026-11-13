import logging
from avatar_system.face_processing.face_detector import decode_image, detect_face
from avatar_system.face_processing.face_normalizer import normalize_face
from avatar_system.face_processing.dimension_extractor import extract_dimensions
from avatar_system.face_processing.gender_classifier import classify_gender
from avatar_system.avatar_mapping.avatar_library import filter_avatar_category
from avatar_system.avatar_mapping.avatar_matcher import rank_avatars
from avatar_system.schemas.avatar_schema import AnalysisResponse, Suggestion
from avatar_system.schemas.face_schema import FaceInputError

logger = logging.getLogger(__name__)


class AvatarService:
    def __init__(self, extractor, library, default_id, settings):
        self.extractor = extractor
        self.library = library
        self.default_id = default_id
        self.settings = settings

    def fallback(self, reason, message, detected=False, status="fallback", category=None):
        return AnalysisResponse(status=status, reason=reason, message=message,
                                face_detected=detected, avatar_category=category,
                                suggestions=[Suggestion(avatar_id=self.default_id)])

    def suggest_avatar(self, data, category=None):
        image = decode_image(data, self.settings.max_pixels)
        if self.extractor is None:
            return self.fallback("model_unavailable", "Photo analysis is unavailable. Choose an avatar below.",
                                 status="error", category=category)
        detected = False
        try:
            meshes = self.extractor.extract_mesh(image)
            detected = detect_face(meshes)
            if not detected:
                return self.fallback("no_face", "No face found. Try another photo or choose an avatar.", category=category)
            if len(meshes) > 1:
                return self.fallback("multiple_faces", "Use a photo with just one person.", True, "retry", category)
            points = normalize_face(meshes[0], image.shape[1], image.shape[0],
                                    self.settings.max_yaw, self.settings.max_pitch)
            dimensions = extract_dimensions(points)
            category = category or classify_gender(image)
            ranked = rank_avatars(dimensions, filter_avatar_category(category, self.library))
            if not ranked or ranked[0].distance > self.settings.max_distance:
                return self.fallback("no_suitable_avatar", "No close match found. Choose an avatar below.", True, category=category)
            return AnalysisResponse(status="success", message="Your suggested avatar is ready. You can choose any avatar.",
                                    face_detected=True, avatar_category=category,
                                    dimension_map=dimensions, suggestions=ranked[:3])
        except FaceInputError as exc:
            return self.fallback(exc.reason, str(exc), detected,
                                 "retry" if exc.reason == "excessive_rotation" else "fallback", category)
        except Exception:
            # Inference is an external native boundary. Keep manual selection usable on failure.
            logger.exception("Avatar analysis failed")
            return self.fallback("processing_failure", "Photo analysis failed. Try again or choose an avatar.",
                                 detected, "error", category)
