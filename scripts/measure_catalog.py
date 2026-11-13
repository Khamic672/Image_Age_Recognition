"""Measure PNG avatar references using the same pipeline as uploaded photos."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from avatar_system.config import ROOT, Settings
from avatar_system.face_processing.mesh_extractor import MeshExtractor
from avatar_system.face_processing.face_detector import decode_image
from avatar_system.face_processing.face_normalizer import normalize_face
from avatar_system.face_processing.dimension_extractor import extract_dimensions


if __name__ == "__main__":
    model = MeshExtractor(Settings().model_path)
    avatars = []
    try:
        for path in sorted((ROOT / "assets/avatars").glob("*.png")):
            image = decode_image(path.read_bytes(), Settings().max_pixels)
            meshes = model.extract_mesh(image)
            if len(meshes) != 1:
                raise ValueError(f"Expected one measurable face in {path.name}")
            points = normalize_face(meshes[0], image.shape[1], image.shape[0])
            avatars.append({"avatar_id": path.stem, "name": path.stem.replace("-", " ").title(),
                            "category": "masculine" if path.stem.startswith("man-") else "feminine",
                            "asset_path": f"avatars/{path.name}",
                            "features": extract_dimensions(points),
                            "measurement_source": "mediapipe-reference-image"})
        if not avatars:
            raise ValueError("No PNG avatars found")
        catalog = {"default_avatar_id": avatars[0]["avatar_id"], "feature_version": "geometry-v1",
                   "sample_catalog": False, "avatars": avatars}
        (ROOT / "assets/avatar_metadata.json").write_text(json.dumps(catalog, indent=2) + "\n", encoding="utf-8")
        print(f"Measured {len(avatars)} avatars. Stylized landmark accuracy still needs visual validation.")
    finally:
        model.close()
