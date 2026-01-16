import unittest

from github_star_top100 import Repo, build_query, render_markdown


class TestBuildQuery(unittest.TestCase):
    def test_default_query(self) -> None:
        self.assertEqual(build_query(None, None), "stars:>0")

    def test_empty_base_query_falls_back(self) -> None:
        self.assertEqual(build_query("   ", None), "stars:>0")

    def test_language_appended(self) -> None:
        self.assertEqual(build_query("stars:>100", "Python"), "stars:>100 language:Python")


class TestMarkdown(unittest.TestCase):
    def test_markdown_escapes_pipes_and_newlines(self) -> None:
        repos = [
            Repo(
                full_name="octo/repo",
                html_url="https://example.com/octo/repo",
                description="hello | world\nnext",
                stargazers_count=123,
                language="Python",
            )
        ]
        md = render_markdown("stars:>0", repos)
        self.assertIn("hello \\| world next", md)
        self.assertIn("[octo/repo](https://example.com/octo/repo)", md)

