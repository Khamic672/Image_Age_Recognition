from typing import Literal
from pydantic import BaseModel, Field

Category = Literal["neutral", "masculine", "feminine"]


class Avatar(BaseModel):
    avatar_id: str
    name: str
    category: Category
    asset_path: str
    features: dict[str, float]


class Suggestion(BaseModel):
    avatar_id: str
    distance: float | None = None


class AnalysisResponse(BaseModel):
    status: Literal["success", "fallback", "retry", "error"]
    reason: str | None = None
    message: str
    face_detected: bool = False
    avatar_category: Category | None = None
    dimension_map: dict[str, float] = Field(default_factory=dict)
    grid_overlay: str | None = None
    suggestions: list[Suggestion] = Field(default_factory=list)
    algorithm_version: str = "geometry-v1"


class ConfirmRequest(BaseModel):
    avatar_id: str = Field(min_length=1, max_length=100)
