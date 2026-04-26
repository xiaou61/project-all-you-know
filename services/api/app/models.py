from __future__ import annotations

from datetime import datetime
from typing import Optional
from uuid import uuid4

from pgvector.sqlalchemy import Vector
from sqlalchemy import (
    Boolean,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    JSON,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship

from app.core.config import get_settings


def new_id() -> str:
    return str(uuid4())


def embedding_column_type():
    if get_settings().use_pgvector:
        return Vector(1536).with_variant(JSON(), "sqlite")
    return JSON()


class Base(DeclarativeBase):
    pass


class TimestampMixin:
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
    )


class User(Base, TimestampMixin):
    __tablename__ = "users"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    email: Mapped[str] = mapped_column(String(320), unique=True, index=True)
    password_hash: Mapped[str] = mapped_column(String(255))
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)

    repositories: Mapped[list["UserRepository"]] = relationship(back_populates="user")
    ai_settings: Mapped[Optional["UserAiSetting"]] = relationship(back_populates="user")


class UserAiSetting(Base, TimestampMixin):
    __tablename__ = "user_ai_settings"
    __table_args__ = (UniqueConstraint("user_id", name="uq_user_ai_setting_user"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    provider: Mapped[str] = mapped_column(String(40), default="openai")
    base_url: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    model: Mapped[str] = mapped_column(String(120), default="gpt-5.5")
    embedding_model: Mapped[str] = mapped_column(String(120), default="text-embedding-3-small")
    encrypted_api_key: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    api_key_hint: Mapped[Optional[str]] = mapped_column(String(80), nullable=True)
    is_valid: Mapped[bool] = mapped_column(Boolean, default=False)
    last_tested_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    last_error: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    user: Mapped[User] = relationship(back_populates="ai_settings")


class Repository(Base, TimestampMixin):
    __tablename__ = "repositories"
    __table_args__ = (UniqueConstraint("provider", "owner", "name", name="uq_repository_slug"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    provider: Mapped[str] = mapped_column(String(50), default="github")
    owner: Mapped[str] = mapped_column(String(120), index=True)
    name: Mapped[str] = mapped_column(String(120), index=True)
    url: Mapped[str] = mapped_column(String(500))
    default_branch: Mapped[Optional[str]] = mapped_column(String(120), nullable=True)
    last_commit_sha: Mapped[Optional[str]] = mapped_column(String(80), nullable=True)
    last_fetched_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    last_analyzed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    last_wiki_published_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )
    analysis_status: Mapped[str] = mapped_column(String(40), default="pending")

    users: Mapped[list["UserRepository"]] = relationship(back_populates="repository")
    jobs: Mapped[list["AnalysisJob"]] = relationship(back_populates="repository")
    artifacts: Mapped[list["AnalysisArtifact"]] = relationship(back_populates="repository")
    wiki_versions: Mapped[list["WikiVersion"]] = relationship(back_populates="repository")


class UserRepository(Base, TimestampMixin):
    __tablename__ = "user_repositories"
    __table_args__ = (UniqueConstraint("user_id", "repository_id", name="uq_user_repository"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    repository_id: Mapped[str] = mapped_column(ForeignKey("repositories.id", ondelete="CASCADE"))
    role: Mapped[str] = mapped_column(String(40), default="viewer")

    user: Mapped[User] = relationship(back_populates="repositories")
    repository: Mapped[Repository] = relationship(back_populates="users")


class AnalysisJob(Base, TimestampMixin):
    __tablename__ = "analysis_jobs"
    __table_args__ = (Index("ix_analysis_jobs_repository_created", "repository_id", "created_at"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    repository_id: Mapped[str] = mapped_column(ForeignKey("repositories.id", ondelete="CASCADE"))
    requested_by_user_id: Mapped[Optional[str]] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )
    status: Mapped[str] = mapped_column(String(40), default="queued")
    stage: Mapped[str] = mapped_column(String(80), default="queued")
    commit_sha: Mapped[Optional[str]] = mapped_column(String(80), nullable=True)
    force_rebuild: Mapped[bool] = mapped_column(Boolean, default=False)
    error_message: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    started_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    finished_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)

    repository: Mapped[Repository] = relationship(back_populates="jobs")


class AnalysisArtifact(Base, TimestampMixin):
    __tablename__ = "analysis_artifacts"
    __table_args__ = (
        Index("ix_analysis_artifacts_repository_type", "repository_id", "artifact_type"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    repository_id: Mapped[str] = mapped_column(ForeignKey("repositories.id", ondelete="CASCADE"))
    analysis_job_id: Mapped[str] = mapped_column(ForeignKey("analysis_jobs.id", ondelete="CASCADE"))
    artifact_type: Mapped[str] = mapped_column(String(80))
    schema_version: Mapped[str] = mapped_column(String(40), default="1.0")
    title: Mapped[Optional[str]] = mapped_column(String(160), nullable=True)
    renderer: Mapped[Optional[str]] = mapped_column(String(80), nullable=True)
    content: Mapped[dict] = mapped_column(JSON)

    repository: Mapped[Repository] = relationship(back_populates="artifacts")


class WikiVersion(Base, TimestampMixin):
    __tablename__ = "wiki_versions"
    __table_args__ = (
        Index("ix_wiki_versions_repository_current", "repository_id", "is_current"),
        Index("ix_wiki_versions_repository_created", "repository_id", "created_at"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    repository_id: Mapped[str] = mapped_column(ForeignKey("repositories.id", ondelete="CASCADE"))
    analysis_job_id: Mapped[str] = mapped_column(ForeignKey("analysis_jobs.id", ondelete="CASCADE"))
    commit_sha: Mapped[Optional[str]] = mapped_column(String(80), nullable=True)
    schema_version: Mapped[str] = mapped_column(String(40), default="1.0")
    generator: Mapped[str] = mapped_column(String(120), default="repo_wiki_v1")
    is_current: Mapped[bool] = mapped_column(Boolean, default=True)
    page_count: Mapped[int] = mapped_column(Integer, default=0)
    nav: Mapped[list] = mapped_column(JSON, default=list)
    source_artifacts: Mapped[list] = mapped_column(JSON, default=list)

    repository: Mapped[Repository] = relationship(back_populates="wiki_versions")
    pages: Mapped[list["WikiPage"]] = relationship(back_populates="wiki_version")


class WikiPage(Base, TimestampMixin):
    __tablename__ = "wiki_pages"
    __table_args__ = (
        UniqueConstraint("wiki_version_id", "slug", name="uq_wiki_page_version_slug"),
        Index("ix_wiki_pages_repository_type", "repository_id", "page_type"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    repository_id: Mapped[str] = mapped_column(ForeignKey("repositories.id", ondelete="CASCADE"))
    wiki_version_id: Mapped[str] = mapped_column(ForeignKey("wiki_versions.id", ondelete="CASCADE"))
    page_type: Mapped[str] = mapped_column(String(80))
    slug: Mapped[str] = mapped_column(String(140))
    title: Mapped[str] = mapped_column(String(200))
    summary: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    body: Mapped[str] = mapped_column(Text)
    order_index: Mapped[int] = mapped_column(Integer, default=0)
    source_artifacts: Mapped[list] = mapped_column(JSON, default=list)

    wiki_version: Mapped[WikiVersion] = relationship(back_populates="pages")


class CodeChunk(Base, TimestampMixin):
    __tablename__ = "code_chunks"
    __table_args__ = (
        Index("ix_code_chunks_repository_path", "repository_id", "file_path"),
        Index("ix_code_chunks_content_hash", "content_hash"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    repository_id: Mapped[str] = mapped_column(ForeignKey("repositories.id", ondelete="CASCADE"))
    analysis_job_id: Mapped[str] = mapped_column(ForeignKey("analysis_jobs.id", ondelete="CASCADE"))
    file_path: Mapped[str] = mapped_column(String(1000))
    symbol_name: Mapped[Optional[str]] = mapped_column(String(300), nullable=True)
    language: Mapped[Optional[str]] = mapped_column(String(80), nullable=True)
    content: Mapped[str] = mapped_column(Text)
    content_hash: Mapped[str] = mapped_column(String(80))
    embedding: Mapped[Optional[list[float]]] = mapped_column(
        embedding_column_type(),
        nullable=True,
    )
    chunk_metadata: Mapped[dict] = mapped_column(JSON, default=dict)


class ChatSession(Base, TimestampMixin):
    __tablename__ = "chat_sessions"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    repository_id: Mapped[str] = mapped_column(ForeignKey("repositories.id", ondelete="CASCADE"))
    title: Mapped[str] = mapped_column(String(200), default="项目对话")


class ChatMessage(Base, TimestampMixin):
    __tablename__ = "chat_messages"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    session_id: Mapped[str] = mapped_column(ForeignKey("chat_sessions.id", ondelete="CASCADE"))
    role: Mapped[str] = mapped_column(String(20))
    content: Mapped[str] = mapped_column(Text)
    citations: Mapped[list] = mapped_column(JSON, default=list)
    token_usage: Mapped[dict] = mapped_column(JSON, default=dict)
