from io import BytesIO
from PIL import Image
import pytest
from avatar_system.face_processing.face_detector import decode_image
from avatar_system.schemas.face_schema import FaceInputError


def test_exif_orientation_is_applied():
    image = Image.new("RGB", (80, 120))
    exif = Image.Exif()
    exif[274] = 6
    buffer = BytesIO()
    image.save(buffer, format="JPEG", exif=exif)
    assert decode_image(buffer.getvalue(), 100_000).shape == (80, 120, 3)


@pytest.mark.parametrize("data", [b"", b"not an image", b"<svg></svg>"])
def test_invalid_image(data):
    with pytest.raises(FaceInputError):
        decode_image(data, 100_000)


def test_pixel_limit(image_bytes):
    with pytest.raises(FaceInputError, match="megapixels"):
        decode_image(image_bytes, 100)
