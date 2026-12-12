from typing import Literal
from pydantic import BaseModel, Field, ConfigDict, field_validator

class ProviderIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    id: str = Field(min_length=1, max_length=128)
    display_name: str = Field(min_length=1, max_length=200)
    provider_type: Literal["artisan", "digital_freelancer"]
    profession: str = Field(min_length=1, max_length=120)
    services: list[str] = Field(default_factory=list)
    skills: list[str] = Field(default_factory=list)
    description: str = Field(default="", max_length=3000)
    location: str | None = Field(default=None, max_length=200)
    service_areas: list[str] = Field(default_factory=list)
    min_price: float | None = Field(default=None, ge=0)
    max_price: float | None = Field(default=None, ge=0)
    currency: str | None = Field(default="NGN", max_length=8)
    rating: float | None = Field(default=None, ge=0, le=5)
    review_count: int | None = Field(default=None, ge=0)
    is_available: bool | None = None
    is_verified: bool | None = None
    profile_status: Literal["active", "inactive", "suspended"] = "active"

    @field_validator("services", "skills", "service_areas")
    @classmethod
    def clean_list(cls, values):
        return list(dict.fromkeys(v.strip() for v in values if v and v.strip()))

class Filters(BaseModel):
    provider_type: Literal["artisan", "digital_freelancer"] | None = None
    profession: str | None = None
    service: str | None = None
    location: str | None = None
    max_budget: float | None = Field(default=None, ge=0)
    min_rating: float | None = Field(default=None, ge=0, le=5)
    available_only: bool = False
    verified_only: bool = False

class SearchRequest(BaseModel):
    query: str = Field(min_length=2, max_length=1000)
    filters: Filters | None = None
    top_k: int = Field(default=10, ge=1, le=50)

class SyncRequest(BaseModel):
    providers: list[ProviderIn]

class SearchResult(BaseModel):
    provider_id: str
    display_name: str
    provider_type: str
    profession: str
    services: list[str]
    location: str | None
    rating: float | None
    review_count: int | None
    is_available: bool | None
    is_verified: bool | None
    score: float
    match_reasons: list[str]

class SearchResponse(BaseModel):
    query: str
    total: int
    results: list[SearchResult]
