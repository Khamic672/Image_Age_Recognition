"""Measure manually marked avatar points using the production feature definitions.

Usage: python scripts/measure_avatar.py reference_points.json
Input: object mapping MediaPipe index strings to [x, y] in image pixels.
Required indices are listed in face_processing/dimension_extractor.py.
"""
import json
from pathlib import Path
import sys
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from avatar_system.face_processing.dimension_extractor import LANDMARKS, extract_dimensions


if __name__ == "__main__":
    raw = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    points = np.zeros((478, 2))
    for index in {i for pair in LANDMARKS.values() for i in pair}:
        points[index] = raw[str(index)]
    print(json.dumps(extract_dimensions(points), indent=2))
