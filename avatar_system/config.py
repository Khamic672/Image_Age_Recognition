from dataclasses import dataclass
from pathlib import Path
import os

ROOT = Path(__file__).resolve().parent


@dataclass(frozen=True)
class Settings:
    model_path: Path = ROOT / "assets/models/face_landmarker.task"
    catalog_path: Path = ROOT / "assets/avatar_metadata.json"
    database_path: Path = Path("data/profiles.sqlite3")
    max_upload_bytes: int = 8 * 1024 * 1024
    max_pixels: int = 16_000_000
    max_yaw: float = 20.0
    max_pitch: float = 20.0
    max_distance: float = 2.5
    secure_cookie: bool = False

    @classmethod
    def from_env(cls):
        return cls(
            model_path=Path(os.getenv("AVATAR_MODEL_PATH", str(cls.model_path))),
            database_path=Path(os.getenv("AVATAR_DATABASE_PATH", str(cls.database_path))),
            max_yaw=float(os.getenv("AVATAR_MAX_YAW", "20")),
            max_pitch=float(os.getenv("AVATAR_MAX_PITCH", "20")),
            max_distance=float(os.getenv("AVATAR_MAX_DISTANCE", "2.5")),
            secure_cookie=os.getenv("AVATAR_SECURE_COOKIE", "0") == "1",
        )
