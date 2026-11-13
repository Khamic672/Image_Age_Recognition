# Avatar Studio

A Python application that suggests a predefined avatar by comparing facial proportions. Despite the repository name, the current implementation does not estimate age. It uses FastAPI, MediaPipe Face Landmarker, OpenCV, NumPy, and a browser interface.

## Current status

- All six sample avatar SVG files have been removed. The catalog still references them, so **you must supply avatar assets and update the catalog before the app can start**.
- Automatic gender classification is not implemented. Users can choose a presentation category, or search all categories.
- Profiles are local anonymous browser sessions backed by SQLite. Integration with an existing account system is not implemented.
- Real face inference has not been verified on this machine: Windows Application Control blocked MediaPipe's native library.
- The last automated run, before the avatar assets were removed, had 27 passing tests and 2 failures caused by a test-helper argument conflict. Those failures remain unresolved. Tests that load the catalog also require its referenced assets.

## 1. Install dependencies

Use Python 3.11. The commands below use Windows PowerShell and run from the repository root. A separate frontend installation is not required.

```powershell
cd 'C:\Coding projects\Image_Age_Recognition'
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

The virtual environment keeps dependencies separate from other projects. These commands call its Python directly, so activation is optional.

For development and automated tests, install the additional dependencies:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
```

`requirements.txt` pins the application dependencies. `requirements-lock.txt` records the full environment installed during initial setup, including development and transitive dependencies. It is a setup snapshot, not proof that real inference passed.

Download the official MediaPipe model:

```powershell
.\.venv\Scripts\python.exe scripts\download_model.py
```

The script downloads the model into `avatar_system/assets/models/face_landmarker.task` and verifies its SHA-256 checksum. Internet access is needed for dependency installation and this download. The model is excluded from Git.

## 2. Supply an avatar library

Place your avatar images in `avatar_system/assets/avatars/`. PNG, WebP, or other browser-supported image assets can be used; SVG is not required.

Edit `avatar_system/assets/avatar_metadata.json` so that:

- Every avatar has a unique `avatar_id`, a `name`, and a category of `neutral`, `masculine`, or `feminine`.
- Every `asset_path` points to an existing file inside `assets/avatars`, relative to `assets`.
- Every avatar has all five feature ratios shown below, measured using the same landmark definitions as the photo pipeline.
- `default_avatar_id` refers to an avatar in the catalog.

Example structure, with illustrative feature values:

```json
{
  "default_avatar_id": "avatar_001",
  "avatars": [
    {
      "avatar_id": "avatar_001",
      "name": "My Avatar",
      "category": "neutral",
      "asset_path": "avatars/avatar_001.png",
      "features": {
        "face_aspect_ratio": 1.25,
        "eye_distance_ratio": 0.44,
        "eye_width_ratio": 0.21,
        "nose_width_ratio": 0.25,
        "mouth_width_ratio": 0.40
      }
    }
  ]
}
```

For manually marked avatar images, put the required landmark indices and their `[x, y]` pixel coordinates in a JSON file. The required indices are `10`, `33`, `61`, `98`, `133`, `152`, `234`, `263`, `291`, `327`, `362`, and `454`. Then calculate the ratios with:

```powershell
.\.venv\Scripts\python.exe scripts\measure_avatar.py reference_points.json
```

Copy the resulting feature object into the avatar's metadata. The point definitions are centralized in `avatar_system/face_processing/dimension_extractor.py`.

The existing `scripts/build_sample_catalog.py` generator can recreate the six removed sample SVGs and overwrite the catalog. It is not part of the required setup and should only be run if you intentionally want those sample assets back.

## 3. Run the app

After supplying a valid avatar library, start the server from the repository root:

```powershell
.\.venv\Scripts\python.exe -m uvicorn avatar_system.main:app --host 127.0.0.1 --port 8000 --reload
```

Open these addresses in your browser:

- App: <http://127.0.0.1:8000/>
- Interactive API documentation: <http://127.0.0.1:8000/docs>
- Health check: <http://127.0.0.1:8000/health>

The same server serves the backend and frontend. `--reload` restarts it when code changes during development. Press `Ctrl+C` in the terminal to stop it.

Camera capture requires browser permission. Use localhost for local development; hosted camera access requires HTTPS.

## 4. How the app works

1. **Choose an image.** Upload a JPEG, PNG, or WebP photo, or capture a camera snapshot. Images must be at least 64 pixels on each side, at most 16 megapixels, and no larger than 8 MiB.
2. **Choose a presentation category.** Use all styles or manually select neutral, masculine, or feminine. This filters matching candidates; it does not determine gender identity.
3. **Validate and preprocess.** The backend decodes the image, applies EXIF orientation, and resizes large images for processing.
4. **Extract the face mesh.** MediaPipe is initialized once at backend startup and reused. It looks for up to two faces so the app can request a single-person image when needed.
5. **Normalize geometry.** The pipeline accounts for image aspect ratio, checks yaw and pitch, and aligns in-plane rotation. The default yaw and pitch limits are 20 degrees.
6. **Calculate dimensions.** It measures face height, eye-center distance, average eye width, nose width, and mouth width relative to face width. Jaw and forehead measurements are excluded pending validation.
7. **Rank avatars.** User and avatar feature vectors use the same fixed scales. A weighted root-mean-square distance ranks candidates, with lower scores indicating closer geometric matches. The API returns up to three suggestions. Ties are sorted by avatar ID.
8. **Confirm, change, or skip.** Preview the suggestion or select any avatar in the gallery. Save stores the chosen avatar ID. Skip leaves the saved selection unchanged.

Matching is experimental. Feature scales, weights, pose limits, and the maximum acceptable distance need evaluation against the intended avatar library. Distance scores are not probabilities or confidence percentages.

If no face is detected, landmarks are unreliable, or no suitable match is found, the app offers the default avatar and manual selection. Multiple faces or excessive rotation prompt another photo. If the model cannot load or inference fails, manual selection remains available, provided the avatar catalog is valid.

### Storage and privacy

Uploaded photos and extracted facial measurements are not retained by application code after the request. Multipart uploads may use temporary files during request processing. Raw landmarks are not returned by the analysis API.

The selected avatar ID and a hashed session token are stored in `data/profiles.sqlite3`. An HttpOnly cookie identifies the local browser profile. Clearing the cookie creates a new profile on the next visit; this is not cross-device account storage. The `data/` directory is excluded from Git.

### API endpoints

| Method | Endpoint | Purpose |
| --- | --- | --- |
| GET | `/api/avatar/library` | List avatars and the default avatar ID. |
| GET | `/api/avatar/profile` | Read the selection and initialize a local session if needed. |
| POST | `/api/avatar/analyze` | Submit multipart field `image` and optional `category`. |
| POST | `/api/avatar/confirm` | Save JSON such as `{"avatar_id": "avatar_001"}` for the current session. |
| GET | `/health` | Report whether face analysis is available. |

Call the profile endpoint before confirming an avatar, and preserve its session cookie. The browser interface handles this automatically.

## Configuration

Set environment variables in PowerShell before starting the server, for example:

```powershell
$env:AVATAR_MAX_YAW = '15'
$env:AVATAR_MAX_PITCH = '15'
```

| Variable | Default | Purpose |
| --- | --- | --- |
| `AVATAR_MODEL_PATH` | `avatar_system/assets/models/face_landmarker.task` | Override the model location. |
| `AVATAR_DATABASE_PATH` | `data/profiles.sqlite3` | Override the SQLite database location. |
| `AVATAR_MAX_YAW` | `20` | Maximum absolute yaw in degrees. |
| `AVATAR_MAX_PITCH` | `20` | Maximum absolute pitch in degrees. |
| `AVATAR_MAX_DISTANCE` | `2.5` | Maximum accepted normalized matching distance. |
| `AVATAR_SECURE_COOKIE` | `0` | Set to `1` when serving over HTTPS. |

Relative database paths resolve from the directory where the server starts. Feature weights and scales are defined in `avatar_system/avatar_mapping/feature_normalizer.py`.

## Tests and troubleshooting

Run automated tests from the repository root:

```powershell
.\.venv\Scripts\python.exe -m pytest -q
```

Most tests use synthetic landmarks or a fake extractor; they do not establish real model accuracy. See the current-status notes above for unresolved failures.

- **Startup reports a missing avatar asset:** supply the referenced image or update its catalog entry. Removing the SVGs does not remove their metadata references.
- **Health reports `degraded`:** check the server log, model path, and native library loading. A valid catalog still allows manual selection when the model is unavailable.
- **Windows reports an Application Control block:** dependency installation can succeed while native DLL loading is blocked. Use an environment where the libraries are permitted or consult the machine administrator. The app does not change system security policy.
- **Camera is unavailable:** allow camera permission, use localhost or HTTPS, or upload a photo instead.
- **Confirmation returns 401:** initialize the local profile and retain its session cookie.
