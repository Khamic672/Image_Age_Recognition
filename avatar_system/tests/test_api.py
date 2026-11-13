from dataclasses import replace
from fastapi.testclient import TestClient
from avatar_system.config import Settings
from avatar_system.main import create_app


def analyze(client, data, **kwargs):
    return client.post("/api/avatar/analyze", files={"image": ("photo.png", data, "image/png")}, **kwargs)


def test_success_contract(client, image_bytes):
    response = analyze(client, image_bytes)
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "success"
    assert body["face_detected"] is True
    assert body["avatar_category"] is None
    assert body["suggestions"][0]["avatar_id"] == "fern"
    assert "landmarks" not in body


def test_category_override(client, image_bytes):
    body = analyze(client, image_bytes, data={"category": "feminine"}).json()
    assert body["avatar_category"] == "feminine"
    assert {a["avatar_id"] for a in body["suggestions"]} <= {"iris", "sage"}


def test_no_face_multiple_faces_and_processing_failure(client, image_bytes, mesh):
    extractor = client.app.state.service.extractor
    extractor.meshes = []
    assert analyze(client, image_bytes).json()["reason"] == "no_face"
    extractor.meshes = [mesh, mesh]
    assert analyze(client, image_bytes).json()["reason"] == "multiple_faces"
    extractor.failure = True
    assert analyze(client, image_bytes).json()["reason"] == "processing_failure"


def test_invalid_inputs(client, image_bytes):
    assert analyze(client, b"garbage").status_code == 422
    assert analyze(client, image_bytes, data={"category": "invalid"}).status_code == 422
    assert analyze(client, b"x" * (8 * 1024 * 1024 + 1)).status_code == 413
    assert analyze(client, b"x" * (10 * 1024 * 1024)).status_code == 413


def test_chunked_upload_limit(client):
    response = client.post("/api/avatar/analyze", content=iter([b"x" * (10 * 1024 * 1024)]),
                           headers={"Content-Type": "multipart/form-data; boundary=example"})
    assert response.status_code == 413


def test_no_suitable_avatar_and_insufficient_quality(client, image_bytes):
    service = client.app.state.service
    original = service.library
    service.library = []
    assert analyze(client, image_bytes).json()["reason"] == "no_suitable_avatar"
    service.library = original
    service.extractor.meshes[0].landmarks[33, 0] = -1
    assert analyze(client, image_bytes).json()["reason"] == "insufficient_quality"


def test_local_profile_requires_session_and_valid_avatar(client):
    assert client.post("/api/avatar/confirm", json={"avatar_id": "fern"}).status_code == 401
    assert client.get("/api/avatar/profile").json()["avatar_id"] is None
    cookie = client.cookies.get("avatar_session")
    response = client.post("/api/avatar/confirm", json={"avatar_id": "iris"})
    assert response.status_code == 200
    assert client.get("/api/avatar/profile").json()["avatar_id"] == "iris"
    assert client.post("/api/avatar/confirm", json={"avatar_id": "unknown"}).status_code == 404
    client.cookies.clear()
    assert client.get("/api/avatar/profile").json()["avatar_id"] is None
    client.cookies.set("avatar_session", cookie)
    assert client.get("/api/avatar/profile").json()["avatar_id"] == "iris"


def test_cross_origin_confirm_is_rejected(client):
    client.get("/api/avatar/profile")
    assert client.post("/api/avatar/confirm", json={"avatar_id": "fern"},
                       headers={"Origin": "https://elsewhere.example"}).status_code == 403


def test_missing_model_degrades_to_manual_selection(tmp_path, image_bytes):
    settings = replace(Settings(), model_path=tmp_path / "missing.task", database_path=tmp_path / "profiles.db")
    def unavailable(path):
        raise FileNotFoundError(path)
    with TestClient(create_app(settings, unavailable)) as client:
        assert client.get("/health").json()["analysis_available"] is False
        assert analyze(client, image_bytes).json()["reason"] == "model_unavailable"
        client.get("/api/avatar/profile")
        assert client.post("/api/avatar/confirm", json={"avatar_id": "fern"}).status_code == 200


def test_gallery_assets_and_ui(client):
    assert client.get("/").status_code == 200
    for avatar in client.get("/api/avatar/library").json()["avatars"]:
        assert client.get('/' + avatar["asset_path"]).status_code == 200
