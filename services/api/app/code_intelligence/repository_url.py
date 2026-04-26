from dataclasses import dataclass
import subprocess
from urllib.parse import urlparse

from app.core.errors import ApiError


@dataclass(frozen=True)
class ParsedRepositoryUrl:
    owner: str
    name: str
    url: str


def parse_github_repository_url(raw_url: str) -> ParsedRepositoryUrl:
    value = raw_url.strip()
    parsed = urlparse(value)

    if parsed.scheme != "https":
        raise ApiError(400, "仅支持 https://github.com/{owner}/{repo} 格式的公开仓库")
    if parsed.netloc.lower() != "github.com":
        raise ApiError(400, "仅支持 GitHub 公开仓库")
    if parsed.username or parsed.password:
        raise ApiError(400, "仓库 URL 不能包含凭据")
    if parsed.params or parsed.query or parsed.fragment:
        raise ApiError(400, "仓库 URL 不能包含参数或片段")

    parts = [part for part in parsed.path.split("/") if part]
    if len(parts) != 2:
        raise ApiError(400, "仓库 URL 必须只包含 owner 和 repo")

    owner, repo = parts
    if repo.endswith(".git"):
        repo = repo[:-4]

    if not _is_valid_slug(owner) or not _is_valid_slug(repo):
        raise ApiError(400, "仓库 owner 或 repo 名称无效")

    return ParsedRepositoryUrl(
        owner=owner,
        name=repo,
        url=f"https://github.com/{owner}/{repo}",
    )


def ensure_public_github_repository_available(repository: ParsedRepositoryUrl) -> None:
    try:
        completed = subprocess.run(
            ["git", "ls-remote", "--heads", repository.url],
            check=False,
            capture_output=True,
            text=True,
            timeout=20,
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise ApiError(400, "无法验证 GitHub 仓库是否公开可访问，请稍后重试") from exc

    if completed.returncode != 0 or not completed.stdout.strip():
        raise ApiError(400, "仓库不存在、不是公开仓库，或当前网络无法访问")


def _is_valid_slug(value: str) -> bool:
    if not value or value.startswith(".") or value.endswith("."):
        return False
    allowed = set("abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789-_.")
    return all(char in allowed for char in value)
