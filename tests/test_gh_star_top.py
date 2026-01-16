import io
import json
import tempfile
import unittest
from contextlib import redirect_stderr
from pathlib import Path
from unittest import mock

import gh_star_top
from gh_star_top import Repo, build_search_query, render_markdown


class BuildSearchQueryTests(unittest.TestCase):
    def test_default(self) -> None:
        self.assertEqual(build_search_query(language=None, extra=None), "stars:>0")

    def test_language(self) -> None:
        self.assertEqual(build_search_query(language="Python", extra=None), "stars:>0 language:Python")

    def test_extra_query(self) -> None:
        self.assertEqual(build_search_query(language=None, extra="topic:cli"), "stars:>0 topic:cli")

    def test_language_and_extra(self) -> None:
        self.assertEqual(
            build_search_query(language="Go", extra="archived:false"),
            "stars:>0 language:Go archived:false",
        )


class RenderMarkdownTests(unittest.TestCase):
    def test_renders_table(self) -> None:
        repos = [
            Repo(
                full_name="octo/hello",
                html_url="https://github.com/octo/hello",
                description="demo",
                stargazers_count=123,
                language="Python",
                forks_count=1,
                open_issues_count=2,
                updated_at="2026-01-01T00:00:00Z",
            )
        ]
        md = render_markdown(repos=repos, query="stars:>0 language:Python")
        self.assertIn("| Rank | Repo | Stars | Language | Updated | Description |", md)
        self.assertIn("[octo/hello](https://github.com/octo/hello)", md)


class WriteOutputsTests(unittest.TestCase):
    def test_write_text_creates_parent_dirs(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            out_path = Path(temp_dir) / "nested" / "out.md"
            gh_star_top._write_text(out_path, "hello")
            self.assertEqual(out_path.read_text(encoding="utf-8"), "hello")

    def test_write_json_creates_parent_dirs(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            out_path = Path(temp_dir) / "nested" / "out.json"
            gh_star_top._write_json(out_path, [{"a": 1}])
            self.assertEqual(json.loads(out_path.read_text(encoding="utf-8")), [{"a": 1}])


class MainTests(unittest.TestCase):
    def test_main_returns_error_on_write_failure(self) -> None:
        fake_response = {
            "items": [
                {
                    "full_name": "octo/hello",
                    "html_url": "https://github.com/octo/hello",
                    "description": "demo",
                    "stargazers_count": 1,
                    "language": "Python",
                    "forks_count": 0,
                    "open_issues_count": 0,
                    "updated_at": "2026-01-01T00:00:00Z",
                }
            ]
        }
        with tempfile.TemporaryDirectory() as temp_dir:
            json_out_dir = Path(temp_dir) / "json-out"
            json_out_dir.mkdir()
            md_out = Path(temp_dir) / "out.md"
            stderr = io.StringIO()
            with mock.patch.object(gh_star_top, "github_search_repositories", return_value=fake_response):
                with redirect_stderr(stderr):
                    exit_code = gh_star_top.main(
                        ["--limit", "1", "--json-out", str(json_out_dir), "--md-out", str(md_out)]
                    )
            self.assertEqual(exit_code, 1)
            self.assertIn("Failed to write JSON output", stderr.getvalue())


if __name__ == "__main__":
    unittest.main()
