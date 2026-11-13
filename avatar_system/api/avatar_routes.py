from typing import Annotated
from fastapi import APIRouter, File, Form, HTTPException, Request, Response, UploadFile
from starlette.concurrency import run_in_threadpool
from avatar_system.schemas.avatar_schema import AnalysisResponse, Category, ConfirmRequest
from avatar_system.schemas.face_schema import FaceInputError

router = APIRouter(prefix="/api/avatar")
COOKIE = "avatar_session"


def require_same_origin(request):
    origin = request.headers.get("origin")
    if request.headers.get("sec-fetch-site") == "cross-site" or (origin and origin != str(request.base_url).rstrip("/")):
        raise HTTPException(403, "Use this application's own page.")


@router.get("/library")
def library(request: Request):
    service = request.app.state.service
    return {"avatars": service.library, "default_avatar_id": service.default_id,
            "sample_catalog": False}


@router.get("/profile")
def profile(request: Request, response: Response):
    store = request.app.state.profiles
    row = store.get(request.cookies.get(COOKIE))
    if row is None:
        token = store.create()
        response.set_cookie(COOKIE, token, httponly=True, samesite="strict",
                            secure=request.app.state.settings.secure_cookie, max_age=60 * 60 * 24 * 365)
    response.headers["Cache-Control"] = "no-store"
    return {"avatar_id": row[0] if row else None, "profile_type": "local_anonymous"}


@router.post("/analyze", response_model=AnalysisResponse)
async def analyze(request: Request, image: Annotated[UploadFile, File()],
                  category: Annotated[Category | None, Form()] = None):
    require_same_origin(request)
    try:
        data = await image.read(request.app.state.settings.max_upload_bytes + 1)
    finally:
        await image.close()
    if len(data) > request.app.state.settings.max_upload_bytes:
        raise HTTPException(413, "Use an image smaller than 8 MB.")
    try:
        result = await run_in_threadpool(request.app.state.service.suggest_avatar, data, category)
    except FaceInputError as exc:
        raise HTTPException(422, {"reason": exc.reason, "message": str(exc)}) from exc
    return result


@router.post("/confirm")
def confirm(body: ConfirmRequest, request: Request):
    require_same_origin(request)
    token = request.cookies.get(COOKIE)
    store = request.app.state.profiles
    if store.get(token) is None:
        raise HTTPException(401, "Open the avatar page to initialize a local profile.")
    if body.avatar_id not in {a.avatar_id for a in request.app.state.service.library}:
        raise HTTPException(404, "Unknown avatar.")
    store.save(token, body.avatar_id)
    return {"status": "saved", "avatar_id": body.avatar_id}
