import pytest

from app.code_intelligence.repository_url import (
    ParsedRepositoryUrl,
    ensure_public_github_repository_available,
    parse_github_repository_url,
)
from app.core.errors import ApiError


def test_parse_valid_github_url() -> None:
    parsed = parse_github_repository_url("https://github.com/openai/openai-python.git")

    assert parsed.owner == "openai"
    assert parsed.name == "openai-python"
    assert parsed.url == "https://github.com/openai/openai-python"


@pytest.mark.parametrize(
    "url",
    [
        "http://github.com/openai/openai-python",
        "https://evil.example/openai/openai-python",
        "git@github.com:openai/openai-python.git",
        "https://token@github.com/openai/openai-python",
        "https://github.com/openai/openai-python?tab=readme",
        "https://github.com/openai/openai-python/issues",
    ],
)
def test_rejects_unsafe_or_unsupported_urls(url: str) -> None:
    with pytest.raises(ApiError):
        parse_github_repository_url(url)


def test_public_repository_check_accepts_git_output(monkeypatch) -> None:
    class Completed:
        returncode = 0
        stdout = "abc refs/heads/main\n"

    monkeypatch.setattr("subprocess.run", lambda *args, **kwargs: Completed())

    ensure_public_github_repository_available(
        ParsedRepositoryUrl(owner="openai", name="openai-python", url="https://github.com/openai/openai-python")
    )


def test_public_repository_check_rejects_empty_output(monkeypatch) -> None:
    class Completed:
        returncode = 0
        stdout = ""

    monkeypatch.setattr("subprocess.run", lambda *args, **kwargs: Completed())

    with pytest.raises(ApiError):
        ensure_public_github_repository_available(
            ParsedRepositoryUrl(owner="missing", name="repo", url="https://github.com/missing/repo")
        )
