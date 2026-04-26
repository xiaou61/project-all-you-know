from __future__ import annotations

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class OrmModel(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class UserRead(OrmModel):
    id: str
    email: EmailStr
    created_at: datetime


class RegisterRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserRead


class RepositoryCreateRequest(BaseModel):
    url: str = Field(min_length=1, max_length=500)


class RepositoryRefreshRequest(BaseModel):
    force_rebuild: bool = False


class AiSettingsRead(OrmModel):
    provider: str
    base_url: Optional[str]
    model: str
    embedding_model: str
    api_key_configured: bool
    api_key_hint: Optional[str]
    is_valid: bool
    last_tested_at: Optional[datetime]
    last_error: Optional[str]


class AiSettingsUpsertRequest(BaseModel):
    base_url: Optional[str] = Field(default=None, max_length=500)
    api_key: Optional[str] = Field(default=None, max_length=4000)
    model: str = Field(default="gpt-5.5", min_length=1, max_length=120)
    embedding_model: str = Field(default="text-embedding-3-small", min_length=1, max_length=120)


class AiSettingsTestRequest(BaseModel):
    base_url: Optional[str] = Field(default=None, max_length=500)
    api_key: Optional[str] = Field(default=None, max_length=4000)
    model: str = Field(default="gpt-5.5", min_length=1, max_length=120)


class AiSettingsTestResponse(BaseModel):
    ok: bool
    message: str
    model: str
    base_url: Optional[str]
    latency_ms: Optional[int] = None


class RepositoryRead(OrmModel):
    id: str
    provider: str
    owner: str
    name: str
    url: str
    default_branch: Optional[str]
    last_commit_sha: Optional[str]
    last_fetched_at: Optional[datetime]
    last_analyzed_at: Optional[datetime]
    last_wiki_published_at: Optional[datetime]
    analysis_status: str
    created_at: datetime
    updated_at: datetime


class AnalysisJobRead(OrmModel):
    id: str
    repository_id: str
    status: str
    stage: str
    commit_sha: Optional[str]
    force_rebuild: bool
    error_message: Optional[str]
    started_at: Optional[datetime]
    finished_at: Optional[datetime]
    created_at: datetime
    updated_at: datetime


class ArtifactRead(OrmModel):
    id: str
    artifact_type: str
    schema_version: str
    title: Optional[str]
    renderer: Optional[str]
    content: dict
    created_at: datetime


class WikiPageRead(OrmModel):
    id: str
    page_type: str
    slug: str
    title: str
    summary: Optional[str]
    body: str
    order_index: int
    source_artifacts: list[dict] = Field(default_factory=list)
    created_at: datetime
    updated_at: datetime


class WikiVersionRead(OrmModel):
    id: str
    repository_id: str
    analysis_job_id: str
    commit_sha: Optional[str]
    schema_version: str
    generator: str
    page_count: int
    nav: list[dict] = Field(default_factory=list)
    source_artifacts: list[dict] = Field(default_factory=list)
    created_at: datetime
    updated_at: datetime
    pages: list[WikiPageRead] = Field(default_factory=list)


class RepositoryDetail(RepositoryRead):
    latest_job: Optional[AnalysisJobRead] = None
    artifacts: list[ArtifactRead] = Field(default_factory=list)
    wiki_version: Optional[WikiVersionRead] = None


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=4000)
    session_id: Optional[str] = None


class ChatResponse(BaseModel):
    session_id: str
    message: str
    citations: list[dict] = Field(default_factory=list)
