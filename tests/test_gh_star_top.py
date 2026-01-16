import unittest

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


if __name__ == "__main__":
    unittest.main()

