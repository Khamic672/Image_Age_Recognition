from dataclasses import replace
from io import BytesIO
import json
import numpy as np
import pytest
from PIL import Image
from fastapi.testclient import TestClient
from avatar_system.config import ROOT, Settings
from avatar_system.main import create_app
from avatar_system.schemas.face_schema import Mesh


@pytest.fixture
def mesh():
    avatar = json.loads((ROOT / "assets/avatar_metadata.json").read_text())["avatars"][0]
    points = np.full((478, 3), 0.5)
    for key, value in avatar["manual_landmarks"].items():
        points[int(key), :2] = np.array(value) / [200, 220]
    return Mesh(points, np.eye(4))


@pytest.fixture
def image_bytes():
    buffer = BytesIO()
    Image.new("RGB", (200, 220), "white").save(buffer, format="PNG")
    return buffer.getvalue()


@pytest.fixture
def client(tmp_path, mesh):
    class FakeExtractor:
        def __init__(self, path):
            self.meshes = [mesh]
            self.failure = False
            self.closed = False

        def extract_mesh(self, image):
            if self.failure:
                raise RuntimeError("Simulated native inference failure")
            return self.meshes

        def close(self):
            self.closed = True

    app = create_app(replace(Settings(), database_path=tmp_path / "profiles.db"), FakeExtractor)
    with TestClient(app) as test_client:
        yield test_client
