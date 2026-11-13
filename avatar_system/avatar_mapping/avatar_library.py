import json
from pathlib import Path
from avatar_system.schemas.avatar_schema import Avatar
from avatar_system.avatar_mapping.feature_normalizer import normalize_features


def load_avatar_library(path):
    raw = json.loads(Path(path).read_text(encoding="utf-8"))
    avatars = [Avatar.model_validate(item) for item in raw["avatars"]]
    ids = [avatar.avatar_id for avatar in avatars]
    if len(ids) != len(set(ids)) or raw["default_avatar_id"] not in ids:
        raise ValueError("Catalog needs unique IDs and a valid default avatar")
    for avatar in avatars:
        normalize_features(avatar.features)
        asset = Path(path).parent / avatar.asset_path
        if not asset.resolve().is_relative_to((Path(path).parent / "avatars").resolve()) or not asset.is_file():
            raise ValueError("Avatar asset must exist inside assets/avatars")
    return avatars, raw["default_avatar_id"]


def filter_avatar_category(category, library):
    return [avatar for avatar in library if category is None or avatar.category == category]
