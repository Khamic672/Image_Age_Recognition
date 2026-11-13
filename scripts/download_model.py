"""Download the official float16 Face Landmarker model. Run from any directory."""
from pathlib import Path
import hashlib
import urllib.request

URL = "https://storage.googleapis.com/mediapipe-models/face_landmarker/face_landmarker/float16/1/face_landmarker.task"
TARGET = Path(__file__).resolve().parents[1] / "avatar_system/assets/models/face_landmarker.task"
SHA256 = "64184e229b263107bc2b804c6625db1341ff2bb731874b0bcc2fe6544e0bc9ff"


if __name__ == "__main__":
    TARGET.parent.mkdir(parents=True, exist_ok=True)
    temporary = TARGET.with_suffix(".download")
    try:
        urllib.request.urlretrieve(URL, temporary)
        if hashlib.sha256(temporary.read_bytes()).hexdigest() != SHA256:
            raise RuntimeError("Downloaded model checksum does not match the verified model")
        temporary.replace(TARGET)
    finally:
        temporary.unlink(missing_ok=True)
    print(f"Saved {TARGET}")
    print(f"SHA256: {hashlib.sha256(TARGET.read_bytes()).hexdigest()}")
