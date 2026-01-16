from __future__ import annotations

import argparse
import json
import os
import sys
import textwrap
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any


GITHUB_API = "https://api.github.com"
DEFAULT_LIMIT = 100
USER_AGENT = "gh-star-top/1.0"


@dataclass(frozen=True)
class Repo:
    full_name: str
    html_url: str
    description: str | None
    stargazers_count: int
    language: str | None
    forks_count: int
    open_issues_count: int
    updated_at: str

    @staticmethod
    def from_api(item: dict[str, Any]) -> "Repo":
        return Repo(
            full_name=str(item["full_name"]),
            html_url=str(item["html_url"]),
            description=item.get("description"),
            stargazers_count=int(item["stargazers_count"]),
            language=item.get("language"),
            forks_count=int(item["forks_count"]),
            open_issues_count=int(item["open_issues_count"]),
            updated_at=str(item["updated_at"]),
        )

    def to_api_dict(self) -> dict[str, Any]:
        return {
            "full_name": self.full_name,
            "html_url": self.html_url,
            "description": self.description,
            "stargazers_count": self.stargazers_count,
            "language": self.language,
            "forks_count": self.forks_count,
            "open_issues_count": self.open_issues_count,
            "updated_at": self.updated_at,
        }


def build_search_query(*, language: str | None, extra: str | None) -> str:
    parts: list[str] = ["stars:>0"]
    if language:
        parts.append(f"language:{language}")
    if extra:
        parts.append(extra)
    return " ".join(parts)


def _github_headers(token: str | None) -> dict[str, str]:
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": USER_AGENT,
    }
    if token:
        headers["Authorization"] = f"Bearer {token}"
    return headers


def github_search_repositories(
    query: str,
    *,
    token: str | None,
    limit: int,
    timeout_s: float = 30.0,
) -> dict[str, Any]:
    params = {
        "q": query,
        "sort": "stars",
        "order": "desc",
        "per_page": str(limit),
    }
    url = f"{GITHUB_API}/search/repositories?{urllib.parse.urlencode(params)}"
    request = urllib.request.Request(url=url, headers=_github_headers(token))
    try:
        with urllib.request.urlopen(request, timeout=timeout_s) as response:
            payload = response.read()
    except urllib.error.HTTPError as exc:
        body = exc.read()
        raise RuntimeError(_format_github_http_error(exc, body)) from None
    except urllib.error.URLError as exc:
        raise RuntimeError(f"Network error: {exc.reason}") from None

    try:
        return json.loads(payload.decode("utf-8"))
    except json.JSONDecodeError as exc:
        raise RuntimeError(f"Invalid JSON from GitHub API: {exc}") from None


def _format_github_http_error(exc: urllib.error.HTTPError, body: bytes) -> str:
    message = f"GitHub API request failed: HTTP {exc.code}"
    try:
        data = json.loads(body.decode("utf-8"))
        api_message = data.get("message")
        if isinstance(api_message, str) and api_message.strip():
            message = f"{message}: {api_message}"
    except Exception:
        pass

    remaining = exc.headers.get("X-RateLimit-Remaining")
    if exc.code == 403 and remaining == "0":
        message = f"{message}. Rate limit exceeded; set GITHUB_TOKEN to increase limits."
    elif exc.code in (401, 403):
        message = f"{message}. If this is an auth error, set GITHUB_TOKEN."
    return message


def extract_repos(search_response: dict[str, Any]) -> list[Repo]:
    items = search_response.get("items")
    if not isinstance(items, list):
        raise RuntimeError("Unexpected GitHub API response: missing 'items' list.")
    repos: list[Repo] = []
    for item in items:
        if not isinstance(item, dict):
            continue
        try:
            repos.append(Repo.from_api(item))
        except KeyError as exc:
            raise RuntimeError(f"Unexpected repo schema: missing {exc.args[0]!r}.") from None
        except (TypeError, ValueError) as exc:
            raise RuntimeError(f"Unexpected repo schema: {exc}") from None
    return repos


def _escape_md_cell(text: str) -> str:
    return text.replace("\n", " ").replace("\r", " ").replace("|", "\\|")


def _truncate(text: str, limit: int) -> str:
    if len(text) <= limit:
        return text
    return text[: max(0, limit - 1)] + "…"


def render_markdown(*, repos: list[Repo], query: str) -> str:
    generated_at = datetime.now(tz=UTC).replace(microsecond=0).isoformat()
    lines = [
        "# GitHub Star Top 100",
        "",
        f"- Generated: `{generated_at}`",
        f"- Query: `{query}`",
        "",
        "| Rank | Repo | Stars | Language | Updated | Description |",
        "| ---: | ---- | ----: | -------- | ------- | ----------- |",
    ]
    for idx, repo in enumerate(repos, start=1):
        description = _truncate(_escape_md_cell(repo.description or ""), 120)
        language = _escape_md_cell(repo.language or "")
        updated = _escape_md_cell(repo.updated_at)
        repo_cell = f"[{_escape_md_cell(repo.full_name)}]({_escape_md_cell(repo.html_url)})"
        lines.append(
            f"| {idx} | {repo_cell} | {repo.stargazers_count} | {language} | {updated} | {description} |"
        )
    lines.append("")
    return "\n".join(lines)


def _write_text(path: Path, content: str) -> None:
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8", newline="\n")
    except OSError as exc:
        raise RuntimeError(f"Failed to write text output to {path}: {exc}") from None


def _write_json(path: Path, payload: Any) -> None:
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    except OSError as exc:
        raise RuntimeError(f"Failed to write JSON output to {path}: {exc}") from None


def parse_args(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        prog="gh_star_top",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        description="Fetch GitHub top repositories by stars (Top 100).",
        epilog=textwrap.dedent(
            """\
            Examples:
              python gh_star_top.py
              python gh_star_top.py --language Python
              python gh_star_top.py --q "topic:cli archived:false"
            """
        ),
    )
    parser.add_argument("--language", help="Add language:<x> to the search query.")
    parser.add_argument("--q", dest="extra_q", help="Append extra GitHub search qualifiers.")
    parser.add_argument(
        "--limit",
        type=int,
        default=DEFAULT_LIMIT,
        help="Number of repos to fetch (1-100). Default: 100.",
    )
    parser.add_argument(
        "--json-out",
        type=Path,
        default=Path("top100.json"),
        help="Output path for JSON. Default: top100.json",
    )
    parser.add_argument(
        "--md-out",
        type=Path,
        default=Path("top100.md"),
        help="Output path for Markdown. Default: top100.md",
    )
    return parser.parse_args(argv)


def main(argv: list[str]) -> int:
    args = parse_args(argv)
    if not (1 <= args.limit <= 100):
        print("Error: --limit must be between 1 and 100.", file=sys.stderr)
        return 2

    query = build_search_query(language=args.language, extra=args.extra_q)
    token = os.environ.get("GITHUB_TOKEN")

    try:
        response = github_search_repositories(query, token=token, limit=args.limit)
        repos = extract_repos(response)
        json_payload = [repo.to_api_dict() for repo in repos]
        markdown = render_markdown(repos=repos, query=query)
        _write_json(args.json_out, json_payload)
        _write_text(args.md_out, markdown)
    except RuntimeError as exc:
        print(str(exc), file=sys.stderr)
        return 1

    print(f"Wrote JSON: {args.json_out}", file=sys.stderr)
    print(f"Wrote Markdown: {args.md_out}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
