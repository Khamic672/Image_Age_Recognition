"""Build demonstrator SVGs and metadata from the same explicit 2D reference points."""
from pathlib import Path
import json
import sys
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from avatar_system.face_processing.dimension_extractor import extract_dimensions

ROOT = Path(__file__).resolve().parents[1] / "avatar_system/assets"


def build():
    avatars = []
    specs = [
        ("fern", "Fern", "neutral", 1.25, .44, .21, .25, .40, "#b7c7a2", "#e5b89a"),
        ("river", "River", "neutral", 1.40, .46, .22, .23, .38, "#b3c9ce", "#bb8163"),
        ("reed", "Reed", "masculine", 1.32, .43, .20, .27, .42, "#d9c5a5", "#d59d78"),
        ("ash", "Ash", "masculine", 1.48, .42, .19, .25, .36, "#bec4d4", "#885842"),
        ("iris", "Iris", "feminine", 1.30, .47, .23, .21, .41, "#d8bec6", "#edc5a8"),
        ("sage", "Sage", "feminine", 1.42, .45, .21, .22, .39, "#c9c5a2", "#ad7455"),
    ]
    (ROOT / "avatars").mkdir(parents=True, exist_ok=True)
    for key, name, category, aspect, eye_distance, eye_width, nose, mouth, background, skin in specs:
        width, cx, cy = 100, 100, 94
        top, bottom = cy - width * aspect / 2, cy + width * aspect / 2
        left_eye, right_eye, eye_y = cx - width * eye_distance / 2, cx + width * eye_distance / 2, cy - 12
        points = np.zeros((478, 2))
        points[234], points[454] = [50, cy], [150, cy]
        points[10], points[152] = [cx, top], [cx, bottom]
        points[33], points[133] = [left_eye - width * eye_width / 2, eye_y], [left_eye + width * eye_width / 2, eye_y]
        points[362], points[263] = [right_eye - width * eye_width / 2, eye_y], [right_eye + width * eye_width / 2, eye_y]
        points[98], points[327] = [cx - width * nose / 2, cy + 10], [cx + width * nose / 2, cy + 10]
        points[61], points[291] = [cx - width * mouth / 2, cy + 32], [cx + width * mouth / 2, cy + 32]
        svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="200" height="220" viewBox="0 0 200 220" role="img" aria-label="{name} avatar">
<rect width="200" height="220" rx="30" fill="{background}"/>
<path d="M20 220 Q22 163 100 164 Q178 163 180 220" fill="#355748"/>
<path d="M87 148V177Q100 188 113 177V148" fill="{skin}"/>
<ellipse cx="100" cy="94" rx="50" ry="{width * aspect / 2}" fill="{skin}"/>
<path d="M50 {top + 30}Q45 {top - 10} 100 {top}Q157 {top - 10} 150 {top + 34}Q125 {top + 26} 105 {top + 13}Q75 {top + 35} 50 {top + 30}" fill="#453c32"/>
<path d="M{points[33,0]} {eye_y}h{width * eye_width}M{points[362,0]} {eye_y}h{width * eye_width}" stroke="#4b3c32" stroke-width="3" stroke-linecap="round"/>
<circle cx="{left_eye}" cy="{eye_y}" r="3" fill="#332c28"/><circle cx="{right_eye}" cy="{eye_y}" r="3" fill="#332c28"/>
<path d="M{cx - width * nose / 2} {cy + 10}Q{cx} {cy + 17} {cx + width * nose / 2} {cy + 10}" fill="none" stroke="#8c5b45" stroke-width="2"/>
<path d="M{cx - width * mouth / 2} {cy + 32}Q100 {cy + 44} {cx + width * mouth / 2} {cy + 32}" fill="none" stroke="#804b42" stroke-width="2.5" stroke-linecap="round"/>
</svg>'''
        (ROOT / f"avatars/{key}.svg").write_text(svg, encoding="utf-8")
        used = [10, 33, 61, 98, 133, 152, 234, 263, 291, 327, 362, 454]
        avatars.append({"avatar_id": key, "name": name, "category": category,
                        "features": extract_dimensions(points), "asset_path": f"avatars/{key}.svg",
                        "manual_landmarks": {str(i): points[i].tolist() for i in used}})
    catalog = {"default_avatar_id": "fern", "feature_version": "geometry-v1",
               "sample_catalog": True, "avatars": avatars}
    (ROOT / "avatar_metadata.json").write_text(json.dumps(catalog, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    build()
