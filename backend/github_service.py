
import json
import re

from urllib.error import HTTPError, URLError
from urllib.parse import quote, urlsplit
from urllib.request import Request, urlopen


class GitHubRepositoryError(Exception):
    """Error raised while validating a public GitHub repository."""

    def __init__(self, status_code: int, message: str):
        super().__init__(message)
        self.status_code = status_code
        self.message = message


def parse_github_repository_url(repository_url: str):
    """Validate and extract owner and repository from a GitHub URL."""

    if not isinstance(repository_url, str):
        raise GitHubRepositoryError(422, "Repository URL must be text.")

    repository_url = repository_url.strip()

    if not repository_url or len(repository_url) > 300:
        raise GitHubRepositoryError(422, "Invalid repository URL length.")

    try:
        parsed = urlsplit(repository_url)
        port = parsed.port
    except ValueError:
        raise GitHubRepositoryError(422, "Invalid repository URL.")

    if (
        parsed.scheme != "https"
        or parsed.hostname is None
        or parsed.hostname.lower() != "github.com"
        or parsed.username is not None
        or parsed.password is not None
        or port not in (None, 443)
        or parsed.query
        or parsed.fragment
    ):
        raise GitHubRepositoryError(
            422,
            "Provide an HTTPS URL from github.com."
        )

    if "//" in parsed.path:
        raise GitHubRepositoryError(422, "Invalid repository path.")

    path = parsed.path.strip("/")
    parts = path.split("/")

    if len(parts) != 2:
        raise GitHubRepositoryError(
            422,
            "Repository URL must contain an owner and repository name."
        )

    owner, repository = parts

    if not re.fullmatch(
        r"[A-Za-z0-9](?:[A-Za-z0-9-]{0,37}[A-Za-z0-9])?",
        owner
    ):
        raise GitHubRepositoryError(422, "Invalid GitHub owner name.")

    if repository.endswith(".git"):
        repository = repository[:-4]

    if (
        not repository
        or repository in {".", ".."}
        or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,99}", repository)
    ):
        raise GitHubRepositoryError(422, "Invalid repository name.")

    return owner, repository


def get_public_github_repository(repository_url: str):
    """Retrieve metadata for a public GitHub repository."""

    owner, repository = parse_github_repository_url(repository_url)

    api_url = (
        "https://api.github.com/repos/"
        f"{quote(owner, safe='')}/{quote(repository, safe='')}"
    )

    request = Request(
        api_url,
        headers={
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2026-03-10",
            "User-Agent": "PHOENIX-Cloud-Platform",
        },
        method="GET",
    )

    try:
        with urlopen(request, timeout=8) as response:
            raw_data = response.read(1_048_577)

        if len(raw_data) > 1_048_576:
            raise GitHubRepositoryError(
                502,
                "GitHub returned an unexpectedly large response."
            )

        data = json.loads(raw_data)

    except HTTPError as error:
        if error.code == 404:
            raise GitHubRepositoryError(
                404,
                "Repository not found or it is private. "
                "Only public repositories are supported currently."
            )

        if error.code in (403, 429):
            remaining = error.headers.get("X-RateLimit-Remaining", "")

            if remaining == "0" or error.code == 429:
                raise GitHubRepositoryError(
                    429,
                    "GitHub API rate limit reached. Try again later."
                )

        raise GitHubRepositoryError(
            502,
            f"GitHub returned an unexpected HTTP error: {error.code}."
        )

    except (URLError, TimeoutError, OSError):
        raise GitHubRepositoryError(
            503,
            "Unable to connect to GitHub. Check your network connection."
        )

    except json.JSONDecodeError:
        raise GitHubRepositoryError(
            502,
            "GitHub returned an invalid JSON response."
        )

    if data.get("private") is True:
        raise GitHubRepositoryError(
            404,
            "Only public GitHub repositories are supported currently."
        )

    owner_data = data.get("owner") or {}

    return {
        "name": data.get("name"),
        "full_name": data.get("full_name"),
        "owner": owner_data.get("login"),
        "html_url": data.get("html_url"),
        "clone_url": data.get("clone_url"),
        "description": data.get("description"),
        "default_branch": data.get("default_branch"),
        "language": data.get("language"),
        "visibility": data.get("visibility", "public"),
    }
