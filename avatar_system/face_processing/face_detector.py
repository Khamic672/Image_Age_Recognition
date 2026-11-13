from io import BytesIO
import warnings
import cv2
import numpy as np
from PIL import Image, ImageOps, UnidentifiedImageError
from avatar_system.schemas.face_schema import FaceInputError


def decode_image(data: bytes, max_pixels: int) -> np.ndarray:
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("error", Image.DecompressionBombWarning)
            with Image.open(BytesIO(data)) as source:
                if source.format not in {"JPEG", "PNG", "WEBP"}:
                    raise FaceInputError("invalid_image", "Use a JPEG, PNG, or WebP photo.")
                if source.width * source.height > max_pixels:
                    raise FaceInputError("image_too_large", "Use a photo under 16 megapixels.")
                # EXIF orientation is applied before OpenCV preprocessing.
                rgb = np.asarray(ImageOps.exif_transpose(source).convert("RGB"))
    except (UnidentifiedImageError, OSError, Image.DecompressionBombError,
            Image.DecompressionBombWarning) as exc:
        raise FaceInputError("invalid_image", "The photo could not be decoded.") from exc
    height, width = rgb.shape[:2]
    if min(height, width) < 64:
        raise FaceInputError("image_too_small", "Use a photo at least 64 pixels on each side.")
    scale = min(1.0, 1600 / max(height, width))
    if scale < 1:
        rgb = cv2.resize(rgb, None, fx=scale, fy=scale, interpolation=cv2.INTER_AREA)
    return np.ascontiguousarray(rgb)


def detect_face(meshes: list) -> bool:
    return len(meshes) > 0
