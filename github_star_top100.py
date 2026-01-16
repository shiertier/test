#!/usr/bin/env python3
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass
from typing import Any

API_URL = "https://api.github.com/search/repositories"
API_VERSION = "2022-11-28"
DEFAULT_PER_PAGE = 100
DEFAULT_TIMEOUT_SECONDS = 30


@dataclass(frozen=True, slots=True)
class Repo:
    full_name: str
    html_url: str
    description: str
    stargazers_count: int
    language: str | None


def build_query(base_query: str | None, language: str | None) -> str:
    query = (base_query or "stars:>0").strip()
    if not query:
        query = "stars:>0"
    language = (language or "").strip()
    if language:
        return f"{query} language:{language}"
    return query


def _github_token() -> str | None:
    return os.getenv("GITHUB_TOKEN") or os.getenv("GH_TOKEN")


def _api_request_url(query: str) -> str:
    params = {
        "q": query,
        "sort": "stars",
        "order": "desc",
        "per_page": str(DEFAULT_PER_PAGE),
        "page": "1",
    }
    return f"{API_URL}?{urllib.parse.urlencode(params)}"


def fetch_top_repos(query: str, *, timeout_seconds: int = DEFAULT_TIMEOUT_SECONDS) -> list[Repo]:
    url = _api_request_url(query)
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": "github-star-top100",
        "X-GitHub-Api-Version": API_VERSION,
    }
    token = _github_token()
    if token:
        headers["Authorization"] = f"Bearer {token}"

    request = urllib.request.Request(url, headers=headers)
    try:
        with urllib.request.urlopen(request, timeout=timeout_seconds) as response:
            payload = json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        details = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"GitHub API error {exc.code}: {details}") from exc
    except urllib.error.URLError as exc:
        raise RuntimeError(f"Network error: {exc}") from exc
    except json.JSONDecodeError as exc:
        raise RuntimeError(f"Invalid JSON response: {exc}") from exc

    if not isinstance(payload, dict):
        raise RuntimeError("Unexpected GitHub API response shape (payload is not an object)")

    items = payload.get("items", [])
    if not isinstance(items, list):
        raise RuntimeError("Unexpected GitHub API response shape (items is not a list)")

    repos: list[Repo] = []
    for item in items:
        if not isinstance(item, dict):
            continue
        full_name = item.get("full_name")
        html_url = item.get("html_url")
        stargazers_count = item.get("stargazers_count")
        if (
            not isinstance(full_name, str)
            or not isinstance(html_url, str)
            or not isinstance(stargazers_count, int)
        ):
            continue
        description = item.get("description")
        if not isinstance(description, str):
            description = ""
        repos.append(
            Repo(
                full_name=full_name,
                html_url=html_url,
                description=description.strip(),
                stargazers_count=stargazers_count,
                language=item.get("language") if isinstance(item.get("language"), str) else None,
            )
        )

    repos.sort(key=lambda repo: (-repo.stargazers_count, repo.full_name))
    return repos[:DEFAULT_PER_PAGE]


def _to_json_data(query: str, repos: list[Repo]) -> dict[str, Any]:
    generated_at = dt.datetime.now(dt.UTC).isoformat(timespec="seconds")
    return {
        "query": query,
        "generated_at": generated_at,
        "count": len(repos),
        "items": [
            {
                "rank": idx + 1,
                "full_name": repo.full_name,
                "html_url": repo.html_url,
                "description": repo.description,
                "stargazers_count": repo.stargazers_count,
                "language": repo.language,
            }
            for idx, repo in enumerate(repos)
        ],
    }


def _md_escape(text: str) -> str:
    return text.replace("\r", " ").replace("\n", " ").replace("|", "\\|").strip()


def render_markdown(query: str, repos: list[Repo]) -> str:
    generated_at = dt.datetime.now(dt.UTC).isoformat(timespec="seconds")
    lines = [
        "# GitHub Star Top 100",
        "",
        f"- Query: `{query}`",
        f"- Generated: `{generated_at}`",
        "",
        "| # | Repo | Stars | Language | Description |",
        "|---:|---|---:|---|---|",
    ]
    for idx, repo in enumerate(repos, start=1):
        language = repo.language or ""
        description = _md_escape(repo.description)
        lines.append(
            f"| {idx} | [{repo.full_name}]({repo.html_url}) | {repo.stargazers_count} |"
            f" {language} | {description} |"
        )
    return "\n".join(lines).rstrip() + "\n"


def write_outputs(query: str, repos: list[Repo], *, json_path: str, markdown_path: str) -> None:
    json_data = _to_json_data(query, repos)
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(json_data, f, ensure_ascii=False, indent=2)
        f.write("\n")

    markdown = render_markdown(query, repos)
    with open(markdown_path, "w", encoding="utf-8") as f:
        f.write(markdown)


def parse_args(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Fetch GitHub star top 100 repositories (GitHub Search API)."
    )
    parser.add_argument(
        "--language",
        help="Filter by programming language (appended as language:<LANG> to the query).",
    )
    parser.add_argument(
        "--q",
        dest="query",
        help="Base GitHub search query (default: stars:>0).",
    )
    parser.add_argument(
        "--json",
        dest="json_path",
        default="top100.json",
        help="Output JSON path (default: top100.json).",
    )
    parser.add_argument(
        "--markdown",
        dest="markdown_path",
        default="top100.md",
        help="Output Markdown path (default: top100.md).",
    )
    parser.add_argument(
        "--timeout",
        dest="timeout_seconds",
        type=int,
        default=DEFAULT_TIMEOUT_SECONDS,
        help=f"HTTP timeout in seconds (default: {DEFAULT_TIMEOUT_SECONDS}).",
    )
    return parser.parse_args(argv)


def main(argv: list[str]) -> int:
    args = parse_args(argv)
    query = build_query(args.query, args.language)
    try:
        repos = fetch_top_repos(query, timeout_seconds=args.timeout_seconds)
        write_outputs(query, repos, json_path=args.json_path, markdown_path=args.markdown_path)
    except RuntimeError as exc:
        print(str(exc), file=sys.stderr)
        return 1

    print(f"Wrote JSON: {args.json_path}")
    print(f"Wrote Markdown: {args.markdown_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
